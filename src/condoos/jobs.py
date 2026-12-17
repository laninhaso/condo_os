"""Executor de jobs: idempotente, com registro do que fez e recuperação de execuções perdidas.

O notebook dorme e desliga. Por isso nada depende de um processo ligado na hora exata: o agendador do sistema
(launchd/cron) chama `condoos executar <id>` com frequência, e este módulo descobre o que venceu desde a
última vez (janela de recuperação) e roda o que ainda não tem execução registrada com sucesso.

Idempotência = (job, chave) único em `job_runs`. A chave sai do instante agendado (semana, dia, mês),
então rodar de novo o mesmo período não repete o efeito.
"""
from __future__ import annotations

import json
import traceback
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Callable
from zoneinfo import ZoneInfo

from croniter import croniter
from sqlalchemy import select

from .config import Config
from .modelos import JobRun
from .repositorio import Repositorio
from .seguranca import exigir_producao

JANELA_RECUPERACAO_DIAS = 7
EXECUCAO_TRAVADA_MIN = 30  # "executando" mais velho que isso é tratado como queda do processo


@dataclass
class Contexto:
    repo: Repositorio
    config: Config
    agora: datetime          # relógio da execução (injetável: é assim que os testes e o modo sombra funcionam)
    agendado_para: datetime  # instante que o cron mandou rodar (pode ser anterior a `agora`, na recuperação)
    chave: str
    origem: str = ""
    avisos: list[str] = field(default_factory=list)

    def exigir_producao(self, acao: str) -> None:
        """Todo job que tem efeito fora do banco (e-mail real, mensagem, escrita no Drive) chama isto antes."""
        exigir_producao(self.config.estado, acao)


@dataclass
class Job:
    nome: str
    funcao: Callable[[Contexto], dict | None]
    agenda: Callable[[Config], str] | None = None       # devolve o cron (com CRON_TZ opcional) a partir da config
    chave: Callable[[datetime], str] = lambda d: d.date().isoformat()
    # "já posso rodar?" (cfg, instante agendado, agora): permite agendar em janela e agir só no dia certo, sem registrar execução
    pronto: Callable[[Config, datetime, datetime], bool] | None = None


REGISTRO: dict[str, Job] = {}


def job(nome: str, agenda: Callable[[Config], str | None] | None = None, chave: Callable[[datetime], str] | None = None,
        pronto: Callable[[Config, datetime, datetime], bool] | None = None):
    def deco(fn):
        REGISTRO[nome] = Job(nome, fn, agenda, chave or (lambda d: d.date().isoformat()), pronto)
        return fn
    return deco


def chave_semana(d: datetime) -> str:
    ano, semana, _ = d.isocalendar()
    return f"{ano}-S{semana:02d}"


def chave_mes(d: datetime) -> str:
    return f"{d.year}-{d.month:02d}"


def separar_cron(texto: str, fuso_padrao: ZoneInfo) -> tuple[str, ZoneInfo]:
    """"CRON_TZ=America/Sao_Paulo 43 7 * * 1" → ("43 7 * * 1", fuso)."""
    if texto.startswith("CRON_TZ="):
        prefixo, _, resto = texto.partition(" ")
        return resto.strip(), ZoneInfo(prefixo.split("=", 1)[1])
    return texto.strip(), fuso_padrao


def disparos(cron_texto: str, fuso_padrao: ZoneInfo, agora: datetime, janela_dias: int) -> list[datetime]:
    """Todos os instantes agendados em (agora - janela, agora], do mais antigo ao mais novo."""
    expr, fuso = separar_cron(cron_texto, fuso_padrao)
    fim = agora.astimezone(fuso)
    inicio = fim - timedelta(days=janela_dias)
    it = croniter(expr, fim + timedelta(seconds=1))
    saida = []
    while True:
        d = it.get_prev(datetime)
        if d <= inicio:
            break
        saida.append(d)
    return sorted(saida)


def _agora_tz(cfg: Config, agora: datetime | None) -> datetime:
    return (agora or datetime.now(cfg.fuso)).astimezone(cfg.fuso)


def executar(repo: Repositorio, cfg: Config, j: Job, agendado_para: datetime, agora: datetime,
             forcar: bool = False) -> str:
    """Roda um job para um período. Devolve 'ok', 'erro', 'pulado' (já feito) ou 'em-execucao' (outro processo)."""
    chave = j.chave(agendado_para)
    naive = agora.replace(tzinfo=None)
    # a decisão "já foi feito / alguém está fazendo" é tomada DENTRO da escrita (com lock), para que
    # dois processos não comecem o mesmo job ao mesmo tempo
    with repo.escrita(f"job:{j.nome}") as w:
        run = w.sessao.execute(select(JobRun).filter_by(job=j.nome, chave=chave)).scalar_one_or_none()
        if run is not None and not forcar:
            if run.status == "ok":
                return "pulado"
            if run.status == "executando" and naive - run.iniciado_em < timedelta(minutes=EXECUCAO_TRAVADA_MIN):
                return "em-execucao"
        run, criada = w.upsert(JobRun, {"job": j.nome, "chave": chave},
                               {"status": "executando", "iniciado_em": naive, "terminado_em": None, "erro": None})
        if not criada:
            run.tentativas += 1
    ctx = Contexto(repo, cfg, agora, agendado_para, chave, origem=f"job:{j.nome}")
    try:
        resumo = j.funcao(ctx) or {}
        if ctx.avisos:
            resumo = {**resumo, "avisos": ctx.avisos}
        status, erro = "ok", None
    except Exception:  # o job falhou: fica registrado e a próxima passada tenta de novo
        resumo, status, erro = {}, "erro", traceback.format_exc(limit=8)
    with repo.escrita(f"job:{j.nome}") as w:
        w.upsert(JobRun, {"job": j.nome, "chave": chave},
                 {"status": status, "terminado_em": naive,
                  "resumo": json.dumps(resumo, ensure_ascii=False, default=str), "erro": erro})
    return status


def devidos(repo: Repositorio, cfg: Config, agora: datetime | None = None,
            janela_dias: int = JANELA_RECUPERACAO_DIAS, so: str | None = None) -> list[tuple[Job, datetime]]:
    """Jobs agendados que venceram na janela e ainda não têm execução 'ok' registrada."""
    agora = _agora_tz(cfg, agora)
    pendentes: list[tuple[Job, datetime]] = []
    with repo.leitura() as s:
        feitos = {(r.job, r.chave) for r in s.execute(select(JobRun).filter_by(status="ok")).scalars()}
    for j in REGISTRO.values():
        if (so and j.nome != so) or j.agenda is None:
            continue
        expr = j.agenda(cfg)
        if not expr:  # módulo desligado nesta instância
            continue
        for d in disparos(expr, cfg.fuso, agora, janela_dias):
            if (j.nome, j.chave(d)) not in feitos and (j.pronto is None or j.pronto(cfg, d, agora)):
                pendentes.append((j, d))
    # mesmo período com vários disparos (cron de dias seguidos): roda só o mais antigo de cada chave
    vistos, unicos = set(), []
    for j, d in pendentes:
        if (j.nome, j.chave(d)) not in vistos:
            vistos.add((j.nome, j.chave(d)))
            unicos.append((j, d))
    return unicos


def rodar_devidos(repo: Repositorio, cfg: Config, agora: datetime | None = None, so: str | None = None) -> list[tuple[str, str, str]]:
    """Recupera e roda o que venceu. Devolve [(job, chave, resultado)]."""
    agora = _agora_tz(cfg, agora)
    saida = []
    for j, d in devidos(repo, cfg, agora, so=so):
        saida.append((j.nome, j.chave(d), executar(repo, cfg, j, d, agora)))
    return saida
