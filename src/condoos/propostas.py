"""Propostas: nada sugerido (por LLM ou por pessoa) muda o banco sem aprovação.

- `criar` só grava a proposta.
- `decidir` aprova ou rejeita (e registra quem).
- `aplicar` só age sobre proposta *aprovada* e de tipo aplicável (hoje: `pendencia-concluida`). Mudança estrutural
  (regra, job, esquema) nunca é aplicada por código: a aprovação só autoriza o desenvolvedor a implementá-la.
"""
from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy import select

from .modelos import Pendencia, Proposta

APLICAVEIS = {"pendencia-concluida"}
NIVEIS = ("baixo", "medio", "alto")


def criar(repo, origem: str, tipo: str, titulo: str, agora: datetime, alvo: str | None = None, detalhes: dict | None = None,
          risco: str = "baixo", retorno: str = "medio", autor: str = "llm") -> int:
    if risco not in NIVEIS or retorno not in NIVEIS:
        raise ValueError("risco e retorno: baixo, medio ou alto")
    with repo.escrita(origem) as w:
        p = w.adicionar(Proposta(tipo=tipo, titulo=titulo[:200], alvo=alvo, risco=risco, retorno=retorno, origem=autor,
                                 detalhes=json.dumps(detalhes, ensure_ascii=False) if detalhes else None, criada_em=agora.replace(tzinfo=None)))
        return p.id


def abertas(repo, tipo: str | None = None) -> list[Proposta]:
    with repo.leitura() as s:
        q = select(Proposta).where(Proposta.estado == "aberta")
        if tipo:
            q = q.where(Proposta.tipo == tipo)
        return list(s.execute(q.order_by(Proposta.id)).scalars())


def decidir(repo, numero: int, aprovar: bool, por: str, agora: datetime, origem: str = "cli") -> str:
    with repo.escrita(origem) as w:
        p = w.sessao.get(Proposta, numero)
        if p is None:
            raise ValueError(f"proposta {numero} não existe")
        if p.estado != "aberta":
            raise ValueError(f"proposta {numero} já está {p.estado}")
        w.upsert(Proposta, {"id": numero}, {"estado": "aprovada" if aprovar else "rejeitada",
                                           "decidida_em": agora.replace(tzinfo=None), "decidida_por": por})
    return aplicar(repo, numero, agora, origem) if aprovar else "rejeitada"


def aplicar(repo, numero: int, agora: datetime, origem: str = "cli") -> str:
    with repo.escrita(origem) as w:
        p = w.sessao.get(Proposta, numero)
        if p is None or p.estado != "aprovada":
            return "não aprovada: nada foi alterado"
        if p.tipo not in APLICAVEIS:
            return "aprovada: mudança estrutural é implementada pelo desenvolvedor, nada foi alterado automaticamente"
        pend = w.sessao.execute(select(Pendencia).filter_by(codigo=p.alvo)).scalar_one_or_none()
        if pend is None:
            return f"pendência {p.alvo} não existe: nada foi alterado"
        w.upsert(Pendencia, {"codigo": p.alvo}, {"status": "Resolvido"})
        w.anexar_historico(pend, "marcada como resolvida (confirmado por pessoa; sugestão de LLM)", fonte=f"proposta {numero}")
        w.upsert(Proposta, {"id": numero}, {"estado": "aplicada"})
    return f"{p.alvo} marcada como Resolvida"
