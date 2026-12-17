"""Relatos da síndica pelo Telegram: coletar -> transcrever -> aplicar.

- Só quem está em `privado.yaml: telegram.autorizados` (ids numéricos) e em conversa privada é ouvido; o resto é ignorado
  e NADA dele é gravado (LGPD).
- A fila é a própria tabela `relatos`; `(canal, update_id)` é único, então reiniciar ou reler nunca duplica.
- Áudio: baixado para data/<id>/audio (pasta 700), transcrito localmente; o original fica ligado ao relato em `audio_ref`.
- Aplicar (determinístico): "M3: fornecedor confirmou para sexta" acrescenta ao histórico da pendência M3, com a fonte.
  O que não segue esse formato fica como relato não processado (a fase do LLM trata depois, com revisão humana).
- Só responde à síndica em `producao`.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from . import config as cfgmod
from . import propostas
from .modelos import Pendencia, Relato
from .telegram import ErroTelegram, Telegram
from .transcricao import SemTranscritor, Transcritor

CANAL = "telegram"
PADRAO_DECISAO = re.compile(r"^\s*(ok|sim|n[aã]o)\s+P(\d{1,5})\s*$", re.IGNORECASE)
PADRAO_CODIGO = re.compile(r"^\s*([MCLOE]\d{1,3})\s*[:\-–]\s*(.+)$", re.IGNORECASE | re.DOTALL)


@dataclass
class Resultado:
    novos: int = 0
    ignorados: int = 0
    transcritos: int = 0
    aplicados: int = 0
    avisos: list[str] = field(default_factory=list)


def autorizados(cfg) -> set[str]:
    return {str(x) for x in ((cfg.privado.get("telegram") or {}).get("autorizados") or [])}


def coletar(repo, cfg, api: Telegram, agora: datetime, espera: int = 0) -> Resultado:
    res, liberados = Resultado(), autorizados(cfg)
    with repo.leitura() as s:
        ultimo = max((u for u in s.execute(select(Relato.update_id).filter_by(canal=CANAL)).scalars() if u is not None), default=None)
    for up in api.atualizacoes(None if ultimo is None else ultimo + 1, espera):
        m = up.get("message") or {}
        de, chat = str((m.get("from") or {}).get("id", "")), m.get("chat") or {}
        if de not in liberados or chat.get("type") != "private":
            res.ignorados += 1
            continue
        voz = m.get("voice") or m.get("audio")
        texto = (m.get("text") or "").strip() or None
        if not texto and not voz:
            res.ignorados += 1
            continue
        with repo.escrita("telegram") as w:
            if w.sessao.execute(select(Relato).filter_by(canal=CANAL, update_id=up["update_id"])).first():
                continue
            w.adicionar(Relato(recebido_em=agora.replace(tzinfo=None), canal=CANAL, autor_ref=de, texto=texto,
                               audio_ref=voz["file_id"] if voz else None, update_id=up["update_id"]))
        res.novos += 1
    return res


def _pasta_audio(cfg) -> Path:
    p = cfgmod.pasta_dados(cfg.id) / "audio"
    p.mkdir(parents=True, exist_ok=True)
    os.chmod(p, 0o700)
    return p


def transcrever_pendentes(repo, cfg, api: Telegram, transcritor: Transcritor, res: Resultado) -> None:
    with repo.leitura() as s:
        pendentes = [(r.id, r.audio_ref, r.update_id) for r in
                     s.execute(select(Relato).where(Relato.audio_ref.is_not(None), Relato.texto.is_(None), Relato.erro.is_(None))).scalars()]
    for rid, file_id, upd in pendentes:
        try:
            arq = _pasta_audio(cfg) / f"telegram-{upd}.ogg"
            if not arq.exists():
                arq.write_bytes(api.baixar(file_id))
                os.chmod(arq, 0o600)
            texto = transcritor.transcrever(arq)
        except SemTranscritor as e:
            res.avisos.append(str(e))
            return  # sem motor: o áudio fica na fila até instalarem
        except (ErroTelegram, OSError, RuntimeError, ValueError) as e:
            texto, erro = None, f"{type(e).__name__}: {e}"
        else:
            erro = None if texto else "áudio sem fala reconhecida"
        with repo.escrita("telegram") as w:
            r = w.sessao.get(Relato, rid)
            r.texto, r.erro = texto, erro
            w.sessao.flush()
        res.transcritos += 1 if texto else 0
        if erro:
            res.avisos.append(f"relato {rid}: {erro}")


def aplicar(repo, cfg, api: Telegram | None, res: Resultado, agora: datetime) -> None:
    with repo.leitura() as s:
        ids = [r.id for r in s.execute(select(Relato).where(Relato.processado.is_(False), Relato.texto.is_not(None))).scalars()]
    for rid in ids:
        resposta = None
        with repo.escrita("telegram") as w:
            r = w.sessao.get(Relato, rid)
            d = PADRAO_DECISAO.match(r.texto or "")
            if d:
                decisao = (int(d.group(2)), d.group(1).lower() in ("ok", "sim"), r.autor_ref)
                r.processado = True
                w.sessao.flush()
                m = None
            else:
                decisao = None
                m = PADRAO_CODIGO.match(r.texto or "")
                if not m:
                    continue
        if decisao:
            try:
                resposta = propostas.decidir(repo, decisao[0], decisao[1], f"telegram:{decisao[2]}", agora, "telegram")
            except ValueError as e:
                resposta = str(e)
            if api is not None and cfg.estado == "producao":
                api.enviar(decisao[2], resposta[:300])
            continue
        with repo.escrita("telegram") as w:
            r = w.sessao.get(Relato, rid)
            p = w.sessao.execute(select(Pendencia).filter_by(codigo=m.group(1).upper())).scalar_one_or_none()
            if p is None:
                resposta = f"Não achei a pendência {m.group(1).upper()}."
            else:
                w.anexar_historico(p, m.group(2).strip(), fonte="Telegram")
                r.processado = True
                w.sessao.flush()
                res.aplicados += 1
                resposta = f"Registrado em {p.codigo}."
            autor = r.autor_ref
        if resposta and api is not None and cfg.estado == "producao":
            api.enviar(autor, resposta)


def passar(repo, cfg, api: Telegram, transcritor: Transcritor | None, agora: datetime, espera: int = 0, llm=None) -> Resultado:
    """Uma passada completa (a CLI repete). Segura de rodar a qualquer momento: tudo é idempotente."""
    res = coletar(repo, cfg, api, agora, espera)
    if transcritor is not None:
        transcrever_pendentes(repo, cfg, api, transcritor, res)
    aplicar(repo, cfg, api, res, agora)
    if llm is not None:
        _sugerir(repo, cfg, api, llm, agora, res)
    return res


def _sugerir(repo, cfg, api, llm, agora: datetime, res: Resultado) -> None:
    """LLM opcional: relato livre que parece concluir uma pendência vira PROPOSTA e a síndica confirma ("ok P3")."""
    from . import inferencia
    r = inferencia.sugerir_concluidas(repo, cfg, llm, agora)
    res.avisos.extend(r["erros"])
    for p in r["propostas"]:
        if api is not None and cfg.estado == "producao":
            api.enviar(p["autor"], f"Parece que {p['alvo']} foi concluída ({p['motivo']}). Responda 'ok P{p['numero']}' para confirmar ou 'não P{p['numero']}'.")
