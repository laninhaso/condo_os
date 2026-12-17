"""Dias úteis: feriados nacionais (Páscoa calculada), pontos facultativos e feriados locais vindos da config.

Só o que é nacional vem pronto. Feriado estadual e municipal muda por cidade e por lei: fica em `calendario.feriados_locais`
da config do condomínio e quem opera confere na fonte oficial (o sistema não inventa feriado).
"""
from __future__ import annotations

from datetime import date, timedelta

from .config import Calendario

FIXOS_NACIONAIS = {(1, 1): "Confraternização Universal", (4, 21): "Tiradentes", (5, 1): "Dia do Trabalho",
                   (9, 7): "Independência", (10, 12): "Nossa Senhora Aparecida", (11, 2): "Finados",
                   (11, 15): "Proclamação da República", (11, 20): "Consciência Negra", (12, 25): "Natal"}


def pascoa(ano: int) -> date:
    """Domingo de Páscoa (algoritmo gregoriano anônimo)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    ell = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ell) // 451
    mes, dia = divmod(h + ell - 7 * m + 114, 31)
    return date(ano, mes, dia + 1)


def feriados_nacionais(ano: int) -> dict[date, str]:
    p = pascoa(ano)
    dias = {date(ano, m, d): nome for (m, d), nome in FIXOS_NACIONAIS.items()}
    dias[p - timedelta(days=2)] = "Sexta-feira Santa"
    return dias


def pontos_facultativos(ano: int) -> dict[date, str]:
    p = pascoa(ano)
    return {p - timedelta(days=48): "Carnaval (segunda)", p - timedelta(days=47): "Carnaval (terça)",
            p + timedelta(days=60): "Corpus Christi"}


def feriados_locais(ano: int, cal: Calendario) -> dict[date, str]:
    saida = {}
    for f in cal.feriados_locais:
        if "/" in f.data:
            dia, mes = (int(x) for x in f.data.split("/"))
            saida[date(ano, mes, dia)] = f.nome or "feriado local"
        elif f.data.startswith(str(ano)):
            saida[date.fromisoformat(f.data)] = f.nome or "feriado local"
    return saida


def motivo_nao_util(d: date, cal: Calendario | None = None) -> str | None:
    """None se for dia útil; senão o motivo ("sábado", "Tiradentes", ...)."""
    cal = cal or Calendario()
    if d.weekday() >= 5:
        return "sábado" if d.weekday() == 5 else "domingo"
    for tabela in (feriados_nacionais(d.year), feriados_locais(d.year, cal)):
        if d in tabela:
            return tabela[d]
    if cal.pontos_facultativos_nao_uteis and d in pontos_facultativos(d.year):
        return pontos_facultativos(d.year)[d]
    return None


def eh_dia_util(d: date, cal: Calendario | None = None) -> bool:
    return motivo_nao_util(d, cal) is None


def primeiro_dia_util(ano: int, mes: int, a_partir_do_dia: int, cal: Calendario | None = None) -> date:
    d = date(ano, mes, a_partir_do_dia)
    while not eh_dia_util(d, cal):
        d += timedelta(days=1)
    return d
