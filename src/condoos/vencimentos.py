"""Vencimentos: regras de data puras (sem banco) e a rotina que atualiza as situações.

Aritmética de datas com cuidado: somar meses a 31/01 dá 28 ou 29/02 (nunca estoura), e ano bissexto é respeitado.
"""
from __future__ import annotations

import calendar
from datetime import date, timedelta

from sqlalchemy import select

from .config import Config
from .modelos import Contrato, ManutencaoHistorico, ManutencaoItem
from .repositorio import Repositorio

# estados que entram no e-mail e nas ações da semana
ALERTAS = ("Vencido", "Vence em breve", "Prazo de aviso perdido")


def somar_meses(d: date, n: int) -> date:
    indice = d.year * 12 + (d.month - 1) + n
    ano, mes = divmod(indice, 12)
    mes += 1
    return date(ano, mes, min(d.day, calendar.monthrange(ano, mes)[1]))


def data_limite_aviso(vencimento: date | None, aviso_previo_dias: int | None) -> date | None:
    if vencimento is None or aviso_previo_dias is None:
        return None
    return vencimento - timedelta(days=aviso_previo_dias)


def proxima_manutencao(ultima: date | None, periodicidade_meses: int | None) -> date | None:
    if ultima is None or not periodicidade_meses:
        return None
    return somar_meses(ultima, periodicidade_meses)


def situacao_manutencao(proxima: date | None, hoje: date, janela_dias: int, avisar_dias: int | None = None) -> str:
    if proxima is None:
        return "Sem registro"
    if proxima < hoje:
        return "Vencido"
    if (proxima - hoje).days <= (avisar_dias if avisar_dias is not None else janela_dias):
        return "Vence em breve"
    return "Em dia"


def situacao_contrato(vencimento: date | None, limite_aviso: date | None, hoje: date, janela_dias: int) -> str:
    if vencimento is None:
        return "Sem registro"
    if hoje > vencimento:
        return "Vencido"
    if limite_aviso is not None and hoje > limite_aviso:
        return "Prazo de aviso perdido"
    referencia = limite_aviso or vencimento
    if (referencia - hoje).days <= janela_dias:
        return "Vence em breve"
    return "Em dia"


def atualizar(repo: Repositorio, cfg: Config, hoje: date, origem: str = "job:vencimentos") -> dict:
    """Recalcula situação de manutenção e de contratos. Idempotente: sem mudança de data, não grava nada."""
    v = cfg.vencimentos
    alterados = 0
    with repo.escrita(origem) as w:
        for it in list(w.sessao.execute(select(ManutencaoItem)).scalars()):
            proxima = it.proxima_data or proxima_manutencao(it.ultima_execucao, it.periodicidade_meses)
            valores = {"situacao": situacao_manutencao(proxima, hoje, v.janela_manutencao_dias, it.avisar_dias)}
            if it.proxima_data is None and proxima is not None:
                valores["proxima_data"] = proxima
            w.upsert(ManutencaoItem, {"grupo": it.grupo, "item": it.item}, valores)
            alterados += w.mudou
        for c in list(w.sessao.execute(select(Contrato)).scalars()):
            limite = data_limite_aviso(c.vencimento, c.aviso_previo_dias)
            w.upsert(Contrato, {"o_que": c.o_que, "prestador": c.prestador},
                     {"data_limite_aviso": limite, "situacao": situacao_contrato(c.vencimento, limite, hoje, v.janela_contrato_dias)})
            alterados += w.mudou
    return {"hoje": hoje.isoformat(), "alterados": alterados}


def garantias_a_vencer(repo: Repositorio, cfg: Config, hoje: date) -> list[ManutencaoHistorico]:
    fim = hoje + timedelta(days=cfg.vencimentos.janela_garantia_dias)
    with repo.leitura() as s:
        return list(s.execute(select(ManutencaoHistorico).where(ManutencaoHistorico.garantia_ate.is_not(None),
                                                                ManutencaoHistorico.garantia_ate >= hoje,
                                                                ManutencaoHistorico.garantia_ate <= fim)
                              .order_by(ManutencaoHistorico.garantia_ate)).scalars())
