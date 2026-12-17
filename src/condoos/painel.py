"""JSON da semana do painel (formato versão 4): esquema, validação, montagem determinística e gravação em CSV.

O painel monta sozinho, direto das planilhas, tudo o que é dado (título, situação, próxima ação, selos, manutenção,
financeiro). O JSON da semana só traz a CURADORIA: as até 3 ações da semana, o que mostrar em cada seção, a fila,
mensagens prontas e perguntas. `montar_semana()` faz uma curadoria por regras (sem LLM): o que está vencido ou
com prazo de aviso perdido vem primeiro. Um LLM ou uma pessoa pode refinar o resultado; `validar()` confere.
Especificação: core/interfaces/painel-formato-v4.md.
"""
from __future__ import annotations

import csv
import io
import json
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select

from . import vencimentos
from .config import Config
from .modelos import Contrato, ManutencaoItem, Pendencia
from .repositorio import Repositorio

SELOS = {"vencido", "vence", "cotacao", "aguardando", "semregistro", "concluido", "emdia", "seguranca", "economia",
         "cobranca", "agendado", "novo"}
SECOES = ("extra", "manutencao", "contratos", "limpeza", "orcamentos", "melhorias", "outros", "atencao")
PROCESSO_SECAO = {"extraordinário": "extra", "extraordinario": "extra", "manutenção": "manutencao", "manutencao": "manutencao",
                  "contratos": "contratos", "material de limpeza": "limpeza", "limpeza": "limpeza", "melhorias": "melhorias",
                  "outros": "outros", "atenção": "atencao", "atencao": "atencao"}
EM_COTACAO = ("orçamentos pedidos", "propostas pedidas", "em cotação")
MAX_ACOES = MAX_ATENCAO = MAX_PERGUNTAS = 3
TAMANHO_PEDACO = 40_000  # caracteres por célula na planilha semanal


class _Estrito(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Mensagem(_Estrito):
    canal: Literal["whatsapp", "email", "link"]
    rotulo: str = ""
    para: str = ""
    cc: str = ""
    bcc: str = ""
    assunto: str = ""
    texto: str = ""
    href: str = ""

    @model_validator(mode="after")
    def _coerente(self):
        if self.canal == "whatsapp" and not (self.para.isdigit() and len(self.para) in (10, 11)):
            raise ValueError("whatsapp: 'para' precisa ser DDD + número, só dígitos (10 ou 11)")
        if self.canal == "link" and not self.href.startswith("https://"):
            raise ValueError("link: 'href' precisa começar com https://")
        if self.canal == "email" and not (self.texto and (self.para or self.bcc)):
            raise ValueError("email: precisa de destinatário e texto")
        return self


class Ref(_Estrito):
    ref: str
    rotulo: str = ""


MsgOuRef = str | Ref | Mensagem


class Acao(_Estrito):
    cod: str
    texto: str
    msgs: list[MsgOuRef] = Field(default_factory=list)


class Link(_Estrito):
    rotulo: str
    href: str


class Item(_Estrito):
    titulo: str = ""
    status: list[str] = Field(default_factory=list)
    resumo: str = ""
    proximo: str = ""
    contato: str = ""
    linhas: list[str] = Field(default_factory=list)
    secao: str = ""
    controle: str = ""
    pergunta: str = ""
    link: Link | None = None
    msgs: list[MsgOuRef] = Field(default_factory=list)


class Fundo(_Estrito):
    valor: str
    nota: str = ""


class FinanceiroPainel(_Estrito):
    links: list[Link] = Field(default_factory=list)
    faixa: str = ""
    fundo: Fundo | None = None
    dividas: list[tuple[str, str]] = Field(default_factory=list)
    nota: str = ""


class Pergunta(_Estrito):
    id: str
    texto: str


class Semana(_Estrito):
    versao: Literal[4] = 4
    semana: str = ""
    atualizado: str = ""
    conta_email: str = ""
    acoes: list[Acao] = Field(default_factory=list, max_length=MAX_ACOES)
    mostrar: dict[str, list[str]] = Field(default_factory=dict)
    fila: list[str] = Field(default_factory=list)
    itens: dict[str, Item] = Field(default_factory=dict)
    msgs: dict[str, Mensagem] = Field(default_factory=dict)
    financeiro: FinanceiroPainel | None = None
    perguntas: list[Pergunta] = Field(default_factory=list, max_length=MAX_PERGUNTAS)

    @model_validator(mode="after")
    def _referencias(self):
        erros = []
        for s in self.mostrar:
            if s not in SECOES:
                erros.append(f"mostrar: seção desconhecida '{s}'")
        if len(self.mostrar.get("atencao", [])) > MAX_ATENCAO:
            erros.append(f"mostrar.atencao: no máximo {MAX_ATENCAO} pontos de atenção")
        for cod, it in self.itens.items():
            erros += [f"itens.{cod}: selo desconhecido '{st}'" for st in it.status if st not in SELOS]
            if it.secao and it.secao not in SECOES:
                erros.append(f"itens.{cod}: seção desconhecida '{it.secao}'")
        usados = [m for a in self.acoes for m in a.msgs] + [m for it in self.itens.values() for m in it.msgs]
        for m in usados:
            chave = m if isinstance(m, str) else m.ref if isinstance(m, Ref) else None
            if chave is not None and chave not in self.msgs:
                erros.append(f"mensagem '{chave}' citada mas não definida em 'msgs'")
        if erros:
            raise ValueError("; ".join(erros))
        return self


def validar(dados: dict | str) -> Semana:
    """Lança ValueError (pydantic.ValidationError) com todos os problemas encontrados."""
    return Semana.model_validate(json.loads(dados) if isinstance(dados, str) else dados)


def secao_de(p: Pendencia) -> str:
    if p.codigo.upper().startswith("B"):
        return "melhorias"
    situacao = (p.situacao_atual or "").lower()
    if p.codigo[:1].upper() in "MC" and any(t in situacao for t in EM_COTACAO):
        return "orcamentos"
    return PROCESSO_SECAO.get((p.processo or "").lower(), "outros")


def _so_digitos(tel: str | None, ddd: str) -> str:
    d = "".join(c for c in (tel or "") if c.isdigit())
    if d.startswith("55") and len(d) >= 12:
        d = d[2:]
    return ddd + d if len(d) in (8, 9) else d


def montar_semana(repo: Repositorio, cfg: Config, hoje: date, conta_email: str = "", max_por_secao: int = 6) -> Semana:
    """Curadoria por regras: urgência primeiro, no máximo 3 ações, o resto vai para a fila (o painel a percorre)."""
    extra = cfg.model_extra or {}
    gestao = extra.get("gestao", {}) or {}
    ddd = str((extra.get("whatsapp", {}) or {}).get("ddd_padrao", ""))
    with repo.leitura() as s:
        abertas = list(s.execute(select(Pendencia).filter_by(status="Aberto").order_by(Pendencia.codigo)).scalars())
        manut = [m for m in s.execute(select(ManutencaoItem).order_by(ManutencaoItem.proxima_data)).scalars()
                 if m.situacao in ("Vencido", "Vence em breve")]
        contratos = [c for c in s.execute(select(Contrato).order_by(Contrato.vencimento)).scalars() if c.situacao in vencimentos.ALERTAS]

    sem = Semana(semana=f"{hoje - timedelta(days=hoje.weekday()):%d/%m} a {hoje - timedelta(days=hoje.weekday()) + timedelta(days=6):%d/%m}",
                 atualizado=hoje.isoformat(), conta_email=conta_email)
    acoes: list[Acao] = []
    for m in manut:
        tel = _so_digitos(m.telefone, ddd)
        chave = f"MANUT_{len(sem.msgs) + 1}"
        if len(tel) in (10, 11):
            sem.msgs[chave] = Mensagem(canal="whatsapp", rotulo="💬 Pedir data", para=tel,
                                       texto=(f"Bom dia! Aqui é {gestao.get('cargo_com_artigo', 'a gestão')} do {cfg.condominio.nome}. "
                                              f"Está na hora de {m.item}. Você consegue me passar uma data? {gestao.get('agradecimento', 'Obrigado!')}"))
        if m.situacao == "Vencido" and len(acoes) < MAX_ACOES:
            acoes.append(Acao(cod=m.grupo, texto=f"marcar {m.item} (vencida desde {m.proxima_data:%d/%m})." if m.proxima_data else f"marcar {m.item}.",
                              msgs=[chave] if chave in sem.msgs else []))
        sem.mostrar.setdefault("manutencao", [])
        if m.grupo not in sem.mostrar["manutencao"]:
            sem.mostrar["manutencao"].append(m.grupo)
            sem.itens[m.grupo] = Item(status=["vencido" if m.situacao == "Vencido" else "vence"], msgs=[chave] if chave in sem.msgs else [])
    for c in contratos:
        if len(acoes) < MAX_ACOES:
            limite = f" (aviso até {c.data_limite_aviso:%d/%m})" if c.data_limite_aviso else ""
            acoes.append(Acao(cod="Contratos", texto=f"decidir sobre o contrato de {c.o_que}: {c.situacao.lower()}{limite}."))

    por_secao: dict[str, list[str]] = {}
    for p in abertas:
        por_secao.setdefault(secao_de(p), []).append(p.codigo)
    for secao, cods in por_secao.items():
        limite = MAX_ATENCAO if secao == "atencao" else max_por_secao
        sem.mostrar.setdefault(secao, []).extend(cods[:limite])
        sem.fila.extend(cods[limite:])
    sem.acoes = acoes
    return Semana.model_validate(sem.model_dump(exclude_none=True))


def para_json(sem: Semana) -> str:
    return json.dumps(sem.model_dump(exclude_defaults=True, exclude_none=True) | {"versao": 4}, ensure_ascii=False, indent=1)


def para_csv(texto_json: str, tamanho: int = TAMANHO_PEDACO) -> str:
    """Uma coluna, o JSON em pedaços (o painel concatena A1:A30). Importar o CSV vira a planilha semanal sem digitar nada."""
    buf = io.StringIO()
    w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\n")
    for i in range(0, len(texto_json), tamanho):
        w.writerow([texto_json[i:i + tamanho]])
    return buf.getvalue()


def de_csv(texto_csv: str) -> str:
    return "".join(linha[0] for linha in csv.reader(io.StringIO(texto_csv)) if linha)
