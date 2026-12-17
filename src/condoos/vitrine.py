"""Vitrine da gestão: o e-mail semanal que mostra o que FOI FEITO (as pendências ficam no painel).

Dois passos, os dois sem LLM:
1. `montar_dados()` lê o banco e devolve `DadosVitrine` (números, feitos da semana, manutenção do ano,
   financeiro, próximos passos). O que exige julgamento (o "Você sabia?") entra pronto, de fora, ou fica de fora.
2. `html()` e `texto()` desenham o e-mail: HTML só com estilos inline (Gmail), paleta da config.

Privacidade: inadimplência só em dois totais anônimos (antigas e recentes); textos passam por `llm.anonimizar`
(CPF, CNPJ, telefone, e-mail) antes de entrar no e-mail.
"""
from __future__ import annotations

import html as _html
import re
from datetime import date, timedelta
from decimal import Decimal

from pydantic import BaseModel, Field
from sqlalchemy import select

from .config import Config
from .email_semanal import brl
from .llm import anonimizar
from .modelos import Inadimplencia, ManutencaoHistorico, Pendencia
from .repositorio import Repositorio

MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro")
CONCLUIDO = ("Resolvido", "Concluído", "Concluido")
GRUPOS = {  # processo da pendência -> grupo do "Feito nesta semana"
    "financeiro": "Finanças e administradora", "contratos": "Contratos", "manutencao": "Manutenção e obras",
    "manutenção": "Manutenção e obras", "melhorias": "Manutenção e obras", "normas": "Normas",
    "material de limpeza": "Material de limpeza", "limpeza": "Material de limpeza",
}
ORDEM_GRUPOS = ("Finanças e administradora", "Contratos", "Manutenção e obras", "Normas", "Material de limpeza", "Outros")
_ENTRADA = re.compile(r"(\d{2}/\d{2}/\d{4}):\s*([^;]+)")
_CODIGO = re.compile(r"\b[A-Z]{1,2}\d{1,3}\b\s*[:–-]?\s*")
NEUTROS = {"linha": "#e6e1d6", "tinta": "#1f2a24", "mudo": "#5f6b64", "pos": "#2e7d4f", "neg": "#a3352a"}
SERIF = "Georgia,'Times New Roman',Times,serif"
SANS = "Arial,Helvetica,sans-serif"


class Kpi(BaseModel):
    rotulo: str
    valor: str
    nota: str = ""
    cor: str = ""  # pos | neg | ""


class ItemFeito(BaseModel):
    t: str
    obs: str = ""


class GrupoFeito(BaseModel):
    grupo: str
    itens: list[ItemFeito]


class Tabela(BaseModel):
    titulo: str
    sub: str = ""
    linhas: list[list[str]]  # [rótulo, valor] ou [rótulo, valor, "pos"|"neg"|"b"]
    nota: str = ""


class VoceSabia(BaseModel):
    texto: str
    fonte: str = ""


class DadosVitrine(BaseModel):
    titulo: str
    kpis: list[Kpi]
    barra: tuple[int, int, str]
    feitos: list[GrupoFeito]
    tabelas: list[Tabela] = Field(default_factory=list)
    voce_sabia: VoceSabia | None = None
    proximos: list[str] = Field(default_factory=list, max_length=3)
    proximos_nota: str = ""
    painel_url: str = ""
    manutencao_url: str = ""
    rodape: str = ""


class Financeiro(BaseModel):
    """O que vem do Histórico financeiro (ou da planilha). Valores em reais; tudo opcional."""
    mes: str = ""                       # "novembro de 2026"
    receitas: Decimal | None = None
    despesas: Decimal | None = None
    fundo_valor: Decimal | None = None  # saldo REAL do fundo (extrato do banco), nunca o saldo contábil
    fundo_data: str = ""
    dividas_antigas: Decimal | None = None
    dividas_recentes: Decimal | None = None
    nota: str = ""


# --------------------------------------------------------------------------- dados

def _entradas(historico: str | None, ini: date, fim: date) -> list[str]:
    out = []
    for d, txt in _ENTRADA.findall(historico or ""):
        dia, mes, ano = map(int, d.split("/"))
        if ini <= date(ano, mes, dia) <= fim:
            out.append(_limpar(txt))
    return out


def _limpar(txt: str) -> str:
    txt = re.sub(r"\s*\(fonte:[^)]*\)", "", txt).strip().rstrip(".")
    txt = _CODIGO.sub("", txt) if _CODIGO.match(txt) else txt
    return anonimizar(txt[:1].upper() + txt[1:])


def resultado(fin: Financeiro) -> tuple[str, str]:
    if fin.receitas is None or fin.despesas is None:
        return "—", ""
    r = fin.receitas - fin.despesas
    return ("Superávit de " if r >= 0 else "Déficit de ") + brl(abs(r)), "pos" if r >= 0 else "neg"


def manutencao_no_ano(linhas: list[ManutencaoHistorico], ano: int, excluir_grupos: tuple[str, ...]) -> tuple[int, list[list[str]]]:
    """Serviços do ano sem os grupos excluídos (ex.: seguro) e sem mensalidade de contrato. Mesma regra do painel."""
    validos = [h for h in linhas if h.data and h.data.year == ano and h.grupo.lower() not in excluir_grupos
               and "mensal" not in (h.servico or "").lower()]
    por_grupo: dict[str, Decimal] = {}
    for h in validos:
        if h.valor is not None:
            por_grupo[h.grupo] = por_grupo.get(h.grupo, Decimal("0")) + h.valor
    tab = [[g, brl(v)] for g, v in sorted(por_grupo.items(), key=lambda x: -x[1])]
    if por_grupo:
        tab.append(["Total com valor", brl(sum(por_grupo.values(), Decimal("0"))), "b"])
    return len(validos), tab


def montar_dados(repo: Repositorio, cfg: Config, hoje: date, financeiro: Financeiro | None = None,
                 voce_sabia: VoceSabia | None = None, painel_url: str = "", desde: date | None = None) -> DadosVitrine:
    extra = cfg.model_extra or {}
    vit = extra.get("vitrine", {}) or {}
    excluir = tuple(g.lower() for g in vit.get("excluir_grupos_manutencao", ["Seguro"]))
    gestao = extra.get("gestao", {}) or {}
    fin = financeiro or Financeiro()
    ini, fim = hoje - timedelta(days=7), hoje
    segunda = hoje - timedelta(days=hoje.weekday())

    with repo.leitura() as s:
        pend = list(s.execute(select(Pendencia).order_by(Pendencia.codigo)).scalars())
        hist = list(s.execute(select(ManutencaoHistorico)).scalars())
        inad = list(s.execute(select(Inadimplencia)).scalars())

    registradas = [p for p in pend if not desde or (p.aberto_em or hoje) >= desde]
    concl_mes = [p for p in pend if p.status in CONCLUIDO and p.atualizado_em
                 and (p.atualizado_em.year, p.atualizado_em.month) == (hoje.year, hoje.month)]
    abertas = [p for p in pend if p.status == "Aberto"]
    espera = [p for p in pend if p.status == "Em espera"]
    resolvidas = [p for p in registradas if p.status in CONCLUIDO]
    res_txt, res_cor = resultado(fin)
    fundo = brl(fin.fundo_valor) if fin.fundo_valor is not None else "—"
    kpis = [
        Kpi(rotulo="Concluídos no mês", valor=str(len(concl_mes)), nota=f"pendências resolvidas em {MESES[hoje.month - 1]}",
            cor="pos" if concl_mes else ""),
        Kpi(rotulo="Em andamento", valor=str(len(abertas)), nota="itens abertos com próximo passo no painel"),
        Kpi(rotulo=f"Resultado de {fin.mes or 'último mês'}", valor=res_txt, nota="receitas ordinárias menos despesas", cor=res_cor),
        Kpi(rotulo="Fundo de reserva", valor=fundo, nota=f"saldo no banco em {fin.fundo_data}" if fin.fundo_data else "saldo no banco"),
    ]
    desde_txt = f" desde {desde:%d/%m}" if desde else ""
    barra = (len(resolvidas), len(registradas),
             f"{len(resolvidas)} de {len(registradas)} pendências registradas{desde_txt} já estão resolvidas"
             + (f" ({len(espera)} em espera por decisão {gestao.get('do_cargo', 'da gestão')})." if espera else "."))

    grupos: dict[str, list[ItemFeito]] = {}
    for p in pend:
        for txt in _entradas(p.historico, ini, fim):
            grupos.setdefault(GRUPOS.get((p.processo or "").lower(), "Outros"), []).append(ItemFeito(t=txt))
    for h in hist:
        if h.data and ini <= h.data <= fim:
            grupos.setdefault("Manutenção e obras", []).append(ItemFeito(t=anonimizar(f"{h.servico} ({h.item})"), obs=f"em {h.data:%d/%m}"))
    feitos = [GrupoFeito(grupo=g, itens=grupos[g]) for g in ORDEM_GRUPOS if g in grupos]

    tabelas = []
    n, tab = manutencao_no_ano(hist, hoje.year, excluir)
    tabelas.append(Tabela(titulo=f"🔧  Manutenção em {hoje.year}", sub=f"{n} serviço(s) registrados no ano",
                          linhas=tab or [["Sem serviços com valor no ano", "—"]], nota=vit.get("nota_manutencao", "")))
    antigas = fin.dividas_antigas
    if antigas is None and inad:
        ref = max(i.ref_data for i in inad)
        antigas = sum((i.valor for i in inad if i.ref_data == ref), Decimal("0"))
    linhas_fin = [["Receitas ordinárias", brl(fin.receitas) if fin.receitas is not None else "—"],
                  ["Despesas", brl(fin.despesas) if fin.despesas is not None else "—"],
                  ["Resultado", res_txt, res_cor or "b"],
                  ["Dívidas antigas (mais de " + str(cfg.financeiro.inadimplencia_dias) + " dias)", brl(antigas) if antigas is not None else "—"],
                  ["Dívidas recentes", brl(fin.dividas_recentes) if fin.dividas_recentes is not None else "—"]]
    tabelas.append(Tabela(titulo="💰  Financeiro", sub=f"referência: {fin.mes}" if fin.mes else "", linhas=linhas_fin, nota=fin.nota))

    proximos = [anonimizar(p.proxima_acao) for p in abertas if p.proxima_acao][:3]
    proximo_email = segunda + timedelta(days=7)
    return DadosVitrine(
        titulo=f"{cfg.condominio.nome} – vitrine da semana de {segunda:%d/%m} a {segunda + timedelta(days=6):%d/%m}",
        kpis=kpis, barra=barra, feitos=feitos, tabelas=tabelas, voce_sabia=voce_sabia, proximos=proximos,
        proximos_nota="A lista completa, com as mensagens prontas, fica no painel." if painel_url else "",
        painel_url=painel_url, rodape=f"Próximo e-mail: {proximo_email:%d/%m/%Y}.")


# --------------------------------------------------------------------------- desenho

def _paleta(cfg: Config) -> dict:
    p = (cfg.email_semanal.model_extra or {}).get("paleta", {}) or {}
    return {"pri": p.get("primaria", "#173d2c"), "dest": p.get("destaque", "#b08d57"), "fundo": p.get("fundo", "#f3f0e8"), **NEUTROS}


def _e(s) -> str:
    return _html.escape(str(s), quote=True)


def html(d: DadosVitrine, cfg: Config) -> str:
    c = _paleta(cfg)

    def cartao(titulo, corpo, sub="", topo=False):
        bt = f"border-top:3px solid {c['dest']};" if topo else ""
        s = f'<div style="font-family:{SANS};font-size:14px;letter-spacing:1.2px;text-transform:uppercase;color:{c["mudo"]};margin:6px 0 0 0">{_e(sub)}</div>' if sub else ""
        return (f'<tr><td style="padding:0 0 18px 0"><table width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;border-collapse:collapse;background-color:#ffffff;border:1px solid {c["linha"]};{bt}" bgcolor="#ffffff"><tr><td style="padding:26px 22px 24px 22px;font-family:{SANS};font-size:17px;line-height:1.55;color:{c["tinta"]};word-break:break-word">'
                f'<div style="font-family:{SERIF};font-size:24px;line-height:1.25;color:{c["pri"]}">{_e(titulo)}</div>{s}'
                f'<div style="width:48px;height:0;border-top:2px solid {c["dest"]};margin:12px 0 0 0;font-size:0;line-height:0">&nbsp;</div><div style="margin:18px 0 0 0">{corpo}</div></td></tr></table></td></tr>')

    def kpi(k: Kpi):
        cor = {"pos": c["pos"], "neg": c["neg"]}.get(k.cor, c["pri"])
        return (f'<td width="50%" valign="top" style="padding:6px"><table width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;border-collapse:collapse;border:1px solid {c["linha"]};background-color:#fbfaf6"><tr><td style="padding:14px">'
                f'<div style="font-family:{SANS};font-size:13px;text-transform:uppercase;color:{c["mudo"]}">{_e(k.rotulo)}</div>'
                f'<div style="font-family:{SERIF};font-size:24px;color:{cor};margin:6px 0 0 0">{_e(k.valor)}</div>'
                f'<div style="font-family:{SANS};font-size:13px;color:{c["mudo"]};margin:6px 0 0 0">{_e(k.nota)}</div></td></tr></table></td>')

    linhas = "".join("<tr>" + "".join(kpi(k) for k in d.kpis[i:i + 2]) + ('<td width="50%"></td>' if len(d.kpis[i:i + 2]) < 2 else "") + "</tr>"
                     for i in range(0, len(d.kpis), 2))
    feitos_n, total, legenda = d.barra
    pct = max(1, min(100, round(100 * feitos_n / total))) if total else 0
    barra = ('<table width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;border-collapse:collapse;margin:14px 0 0 0"><tr>'
             + (f'<td width="{pct}%" bgcolor="{c["pos"]}" style="height:10px;font-size:0">&nbsp;</td>' if pct else "")
             + f'<td bgcolor="#ece7db" style="height:10px;font-size:0">&nbsp;</td></tr></table><div style="font-size:14px;color:{c["mudo"]};margin:6px 0 0 0">{_e(legenda)}</div>')
    corpo = cartao("📊  A semana em números", f'<table width="100%" cellpadding="0" cellspacing="0" border="0">{linhas}</table>' + barra, topo=True)

    if d.feitos:
        f = ""
        for i, g in enumerate(d.feitos):
            f += f'<div style="font-size:14px;font-weight:bold;text-transform:uppercase;color:{c["pri"]};margin:{0 if i == 0 else 18}px 0 4px 0">{_e(g.grupo)}</div>'
            for it in g.itens:
                obs = f'<div style="font-size:14px;color:{c["mudo"]}">{_e(it.obs)}</div>' if it.obs else ""
                f += f'<table width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td width="26" valign="top" style="padding:8px 0;color:{c["pos"]};font-weight:bold">✓</td><td style="padding:8px 0">{_e(it.t)}{obs}</td></tr></table>'
    else:
        f = "<div>Semana sem conclusões registradas.</div>"
    corpo += cartao("✅  Feito nesta semana", f)

    for t in d.tabelas:
        tr = ""
        for linha in t.linhas:
            marca = linha[2] if len(linha) > 2 else ""
            cor = {"pos": c["pos"], "neg": c["neg"]}.get(marca, c["tinta"])
            negrito = "font-weight:bold;" if marca == "b" else ""
            tr += (f'<tr><td style="border-top:1px solid {c["linha"]};padding:8px 0;font-size:15px;{negrito}">{_e(linha[0])}</td>'
                   f'<td align="right" style="border-top:1px solid {c["linha"]};padding:8px 0 8px 12px;font-size:15px;white-space:nowrap;color:{cor};{negrito}">{_e(linha[1])}</td></tr>')
        nota = f'<div style="font-size:14px;color:{c["mudo"]};margin:8px 0 0 0">{_e(t.nota)}</div>' if t.nota else ""
        botao = (f'<div style="margin:12px 0 0 0"><a href="{_e(d.manutencao_url)}" style="color:{c["pri"]}">Ver o detalhamento no painel</a></div>'
                 if d.manutencao_url and "Manutenção" in t.titulo else "")
        corpo += cartao(t.titulo, f'<table width="100%" cellpadding="0" cellspacing="0" border="0">{tr}</table>{nota}{botao}', sub=t.sub)

    if d.voce_sabia:
        fonte = f'<div style="font-size:14px;color:{c["mudo"]};margin:10px 0 0 0">Fonte: {_e(d.voce_sabia.fonte)}</div>' if d.voce_sabia.fonte else ""
        corpo += cartao("💡  Você sabia?", f"<div>{_e(d.voce_sabia.texto)}</div>{fonte}")
    if d.proximos:
        li = "".join(f'<tr><td width="22" valign="top" style="padding:5px 0;color:{c["dest"]};font-weight:bold">›</td><td style="padding:5px 0">{_e(x)}</td></tr>' for x in d.proximos)
        nota = f'<div style="font-size:14px;color:{c["mudo"]};margin:8px 0 0 0">{_e(d.proximos_nota)}</div>' if d.proximos_nota else ""
        corpo += cartao("⏭️  Próximos passos", f'<table width="100%" cellpadding="0" cellspacing="0" border="0">{li}</table>{nota}')
    if d.painel_url:
        corpo += (f'<tr><td style="padding:0 0 18px 0"><table width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:{c["pri"]}" bgcolor="{c["pri"]}"><tr><td align="center" style="padding:30px 22px;font-family:{SANS};color:#ffffff">'
                  f'<div style="font-family:{SERIF};font-size:24px;color:#ffffff">📋  Painel</div>'
                  f'<div style="margin:14px 0 0 0"><a href="{_e(d.painel_url)}" style="display:inline-block;padding:13px 22px;background-color:#ffffff;color:{c["pri"]};font-weight:bold;text-decoration:none">Abrir o painel</a></div></td></tr></table></td></tr>')
    cab = (f'<tr><td style="padding:0 0 18px 0"><table width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:{c["pri"]};border-top:4px solid {c["dest"]}" bgcolor="{c["pri"]}"><tr><td style="padding:22px;font-family:{SERIF};font-size:22px;color:#ffffff">{_e(d.titulo)}</td></tr></table></td></tr>')
    rod = f'<tr><td align="center" style="padding:6px 18px 20px 18px;font-family:{SANS};font-size:14px;color:{c["mudo"]}">{_e(d.rodape)}</td></tr>'
    return (f'<div style="background-color:{c["fundo"]};margin:0;padding:0"><table width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{c["fundo"]}"><tr><td align="center" style="padding:16px 10px 8px 10px">'
            f'<table width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:640px;margin:0 auto" align="center">{cab}{corpo}{rod}</table></td></tr></table></div>')


def texto(d: DadosVitrine) -> str:
    out = [d.titulo, "", "A SEMANA EM NÚMEROS"]
    out += [f"- {k.rotulo}: {k.valor}" + (f" ({k.nota})" if k.nota else "") for k in d.kpis]
    out += [d.barra[2], "", "FEITO NESTA SEMANA"]
    out += [f"{g.grupo}:\n" + "\n".join(f"  ✓ {i.t}" + (f" ({i.obs})" if i.obs else "") for i in g.itens) for g in d.feitos] or ["Semana sem conclusões registradas."]
    for t in d.tabelas:
        out += ["", t.titulo.split("  ", 1)[-1].upper()] + [f"- {linha[0]}: {linha[1]}" for linha in t.linhas] + ([t.nota] if t.nota else [])
    if d.voce_sabia:
        out += ["", "VOCÊ SABIA?", d.voce_sabia.texto] + ([f"Fonte: {d.voce_sabia.fonte}"] if d.voce_sabia.fonte else [])
    if d.proximos:
        out += ["", "PRÓXIMOS PASSOS"] + [f"› {x}" for x in d.proximos] + ([d.proximos_nota] if d.proximos_nota else [])
    if d.painel_url:
        out += ["", f"Painel: {d.painel_url}"]
    return "\n".join(out + ["", d.rodape])
