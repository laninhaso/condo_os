"""E-mail semanal: monta a mensagem a partir do banco (Jinja2) e entrega.

O MESMO `montar()` serve ao teste, ao modo sombra e à produção: o que muda é só quem recebe (`entregar`).
Nada aqui chama LLM: os números e as ações da semana saem de regras determinísticas.
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote

from jinja2 import Environment, PackageLoader, StrictUndefined, select_autoescape
from sqlalchemy import select

from . import inadimplencia, vencimentos
from .config import Config, pasta_dados
from .gmail import Mensagem
from .modelos import Contrato, ManutencaoItem, Pendencia
from .repositorio import Repositorio

_ENV = Environment(loader=PackageLoader("condoos", "templates"), autoescape=select_autoescape(["html"]), undefined=StrictUndefined,
                   trim_blocks=True, lstrip_blocks=True)
MAX_ACOES = 3
PALETA_PADRAO = {"primaria": "#1f3a5f", "fundo": "#f5f7fa", "destaque": "#c27c0e"}


def brl(v: Decimal | float | int) -> str:
    inteiro, frac = f"{Decimal(v):.2f}".split(".")
    return "R$ " + f"{int(inteiro):,}".replace(",", ".") + "," + frac


def data_br(d: date | None) -> str:
    return d.strftime("%d/%m/%Y") if d else "—"


def link_whatsapp(telefone: str | None, texto: str, ddd_padrao: str) -> str | None:
    digitos = "".join(c for c in (telefone or "") if c.isdigit())
    if len(digitos) in (8, 9):
        digitos = ddd_padrao + digitos
    if digitos.startswith("55") and len(digitos) >= 12:
        digitos = digitos[2:]
    if len(digitos) not in (10, 11):
        return None
    return f"https://wa.me/55{digitos}?text={quote(texto)}"


def semana_de(hoje: date) -> tuple[date, date]:
    segunda = hoje - timedelta(days=hoje.weekday())
    return segunda, segunda + timedelta(days=6)


def coletar(repo: Repositorio, cfg: Config, hoje: date) -> dict:
    """Tudo que o e-mail mostra, em estruturas simples. Sem HTML aqui."""
    gestao = (cfg.model_extra or {}).get("gestao", {})
    ddd = str((cfg.model_extra or {}).get("whatsapp", {}).get("ddd_padrao", ""))
    with repo.leitura() as s:
        manutencao = [it for it in s.execute(select(ManutencaoItem).order_by(ManutencaoItem.proxima_data)).scalars()
                      if it.situacao in ("Vencido", "Vence em breve")]
        contratos = [c for c in s.execute(select(Contrato).order_by(Contrato.vencimento)).scalars() if c.situacao in vencimentos.ALERTAS]
        pendencias = list(s.execute(select(Pendencia).filter_by(status="Aberto").order_by(Pendencia.codigo)).scalars())

    itens_manut = []
    for it in manutencao:
        texto = (f"Bom dia! Aqui é {gestao.get('cargo_com_artigo', 'o síndico')} do {cfg.condominio.nome}. "
                 f"Está na hora de fazer {it.item}. Você consegue me passar uma data? {gestao.get('agradecimento', 'Obrigado!')}")
        itens_manut.append({"item": it.item, "grupo": it.grupo, "situacao": it.situacao, "proxima": data_br(it.proxima_data),
                            "prestador": it.prestador, "telefone": it.telefone, "email": it.email_prestador,
                            "whatsapp": link_whatsapp(it.telefone, texto, ddd)})
    itens_contrato = [{"o_que": c.o_que, "prestador": c.prestador, "situacao": c.situacao, "vencimento": data_br(c.vencimento),
                       "limite_aviso": data_br(c.data_limite_aviso), "valor": brl(c.valor) if c.valor is not None else None}
                      for c in contratos]
    garantias = [{"item": g.item, "servico": g.servico, "ate": data_br(g.garantia_ate), "prestador": g.prestador}
                 for g in vencimentos.garantias_a_vencer(repo, cfg, hoje)]
    ref, devedores = inadimplencia.ultimo_relatorio(repo)
    deb = {"ref": data_br(ref) if ref else None, "dias": cfg.financeiro.inadimplencia_dias,
           "unidades": [{**u, "total": brl(u["total"])} for u in devedores],
           "total": brl(sum((u["total"] for u in devedores), Decimal("0")))}

    ini, fim = semana_de(hoje)
    acoes = []
    for it in itens_manut:
        if it["situacao"] == "Vencido":
            acoes.append(f"Manutenção: pedir data para {it['item']}, vencida em {it['proxima']}")
    for c in itens_contrato:
        if c["situacao"] in ("Vencido", "Prazo de aviso perdido"):
            acoes.append(f"Contrato: {c['o_que']} ({c['prestador']}), {c['situacao'].lower()}; vencimento {c['vencimento']}")
    for c in itens_contrato:
        if c["situacao"] == "Vence em breve":
            acoes.append(f"Contrato: decidir sobre {c['o_que']} ({c['prestador']}) até {c['limite_aviso']}")
    for it in itens_manut:
        if it["situacao"] == "Vence em breve":
            acoes.append(f"Manutenção: combinar {it['item']} para {it['proxima']}")
    if deb["unidades"]:
        acoes.append(f"Inadimplência: {len(deb['unidades'])} unidade(s) com mais de {deb['dias']} dias de atraso")

    return {
        "condominio": cfg.condominio, "gestao": gestao, "paleta": {**PALETA_PADRAO, **(cfg.email_semanal.model_extra or {}).get("paleta", {})},
        "semana_ini": data_br(ini), "semana_fim": data_br(fim), "hoje": data_br(hoje),
        "acoes": acoes[:MAX_ACOES], "manutencao": itens_manut, "contratos": itens_contrato, "garantias": garantias,
        "inadimplencia": deb, "pendencias": [{"codigo": p.codigo, "assunto": p.assunto, "situacao": p.situacao_atual,
                                              "proxima": p.proxima_acao} for p in pendencias],
        "ini": ini, "fim": fim,
    }


def montar(repo: Repositorio, cfg: Config, hoje: date, para: list[str], de: str = "", prefixo: str = "") -> Mensagem:
    dados = coletar(repo, cfg, hoje)
    html = _ENV.get_template("email_semanal.html.j2").render(**dados)
    texto = _ENV.get_template("email_semanal.txt.j2").render(**dados)
    assunto = f"{prefixo}{cfg.condominio.nome_curto} – semana de {dados['semana_ini'][:5]} a {dados['semana_fim'][:5]}"
    return Mensagem(assunto=assunto, html=html, texto=texto, para=para, de=de)


def gravar_arquivo(cfg: Config, msg: Mensagem, nome: str) -> Path:
    """Modo sombra: a mensagem completa vai para data/<id>/saida/, sem sair da máquina."""
    pasta = pasta_dados(cfg.id) / "saida"
    pasta.mkdir(parents=True, exist_ok=True)
    pasta.chmod(0o700)
    (pasta / f"{nome}.html").write_text(msg.html, encoding="utf-8")
    (pasta / f"{nome}.txt").write_text(f"Assunto: {msg.assunto}\nPara: {', '.join(msg.para)}\n\n{msg.texto}", encoding="utf-8")
    for arq in pasta.glob(f"{nome}.*"):
        arq.chmod(0o600)
    return pasta / f"{nome}.html"
