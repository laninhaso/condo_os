"""Uso 1 do LLM: "este relato indica que alguma pendência aberta foi concluída?". Só gera PROPOSTAS (nunca altera a pendência).

Defesas: o código sugerido precisa ser de uma pendência aberta que o modelo recebeu (nada de código inventado);
confiança abaixo do limite é descartada; o mesmo (relato, pendência) não gera proposta duas vezes.
`avaliar` mede o acerto contra um conjunto pequeno de casos conhecidos (tests/fixtures/avaliacao_pendencias.json).
"""
from __future__ import annotations

import json
from datetime import datetime

from pydantic import BaseModel, Field
from sqlalchemy import select

from . import llm, propostas
from .modelos import Pendencia, Proposta, Relato

SISTEMA = ("Você ajuda a síndica de um condomínio. Receberá um relato e uma lista de pendências abertas (código e assunto). "
           "Indique SOMENTE pendências que o relato diz claramente que foram concluídas. Na dúvida, não indique. "
           "Use apenas códigos da lista. Responda no esquema pedido.")
LIMITE_PADRAO = 0.7


class Sugestao(BaseModel):
    codigo: str
    confianca: float = Field(ge=0, le=1)
    motivo: str = Field(max_length=300)


class Saida(BaseModel):
    concluidas: list[Sugestao] = []


def _prompt(texto: str, abertas: list[tuple[str, str]]) -> str:
    lista = "\n".join(f"- {c}: {a}" for c, a in abertas)
    return f"Pendências abertas:\n{lista}\n\nRelato:\n{texto}"


def sugerir_do_texto(backend, texto: str, abertas: list[tuple[str, str]], limite: float = LIMITE_PADRAO) -> list[Sugestao]:
    validos = {c for c, _ in abertas}
    saida = llm.completar(backend, _prompt(texto, abertas), Saida, SISTEMA)
    return [s for s in saida.concluidas if s.codigo in validos and s.confianca >= limite]


def sugerir_concluidas(repo, cfg, backend, agora: datetime) -> dict:
    limite = float(((cfg.model_extra or {}).get("llm") or {}).get("limite_confianca", LIMITE_PADRAO))
    with repo.leitura() as s:
        abertas = [(p.codigo, p.assunto) for p in s.execute(select(Pendencia).where(Pendencia.status != "Resolvido")).scalars()]
        relatos = [(r.id, r.texto, r.autor_ref) for r in
                   s.execute(select(Relato).where(Relato.processado.is_(False), Relato.texto.is_not(None))).scalars()]
        existentes = {(json.loads(p.detalhes or "{}").get("relato"), p.alvo) for p in s.execute(select(Proposta)).scalars()}
    res = {"relatos": 0, "propostas": [], "erros": []}
    if not abertas:
        return res
    for rid, texto, autor in relatos:
        res["relatos"] += 1
        try:
            sug = sugerir_do_texto(backend, texto, abertas, limite)
        except llm.ErroLLM as e:
            res["erros"].append(f"relato {rid}: {e}")
            continue
        for x in sug:
            if (rid, x.codigo) in existentes:
                continue
            n = propostas.criar(repo, "inferencia", "pendencia-concluida", f"{x.codigo} parece concluída", agora, alvo=x.codigo,
                                detalhes={"relato": rid, "confianca": x.confianca, "motivo": x.motivo, "autor": autor},
                                risco="baixo", retorno="medio")
            res["propostas"].append({"numero": n, "alvo": x.codigo, "autor": autor, "motivo": x.motivo})
        with repo.escrita("inferencia") as w:
            w.upsert(Relato, {"id": rid}, {"processado": True})
    return res


def avaliar(backend, casos: list[dict], limite: float = LIMITE_PADRAO) -> dict:
    """Cada caso: {"texto", "abertas": [[codigo, assunto]], "esperado": [codigos]}. Devolve acerto e erros."""
    certos, erros = 0, []
    for c in casos:
        achou = sorted(s.codigo for s in sugerir_do_texto(backend, c["texto"], [tuple(a) for a in c["abertas"]], limite))
        if achou == sorted(c["esperado"]):
            certos += 1
        else:
            erros.append({"texto": c["texto"], "esperado": c["esperado"], "obtido": achou})
    return {"casos": len(casos), "acertos": certos, "acerto": round(certos / len(casos), 2) if casos else None, "erros": erros}
