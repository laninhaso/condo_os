"""Pedido mensal de material de limpeza: calcula o dia, monta a mensagem aprovada e os links, entrega.

O pedido sai no primeiro dia útil a partir de `compras.limpeza.dia_inicio` (seg–sex, fora feriado nacional, local e ponto
facultativo). Dados vêm do banco (lista de itens e fornecedores, importados da planilha); as automações nunca alteram a planilha.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from jinja2 import Environment, PackageLoader, StrictUndefined, select_autoescape
from sqlalchemy import select

from . import calendario
from .config import Config
from .email_semanal import link_whatsapp
from .gmail import Mensagem
from .modelos import Fornecedor, ItemLimpeza
from .repositorio import Repositorio

_ENV = Environment(loader=PackageLoader("condoos", "templates"), autoescape=select_autoescape(["html"]), undefined=StrictUndefined,
                   trim_blocks=True, lstrip_blocks=True)


def _extra(cfg: Config, bloco: str) -> dict:
    return (cfg.model_extra or {}).get(bloco, {}) or {}


def data_do_pedido(cfg: Config, ano: int, mes: int) -> date:
    inicio = int(_extra(cfg, "compras").get("limpeza", {}).get("dia_inicio", 20))
    return calendario.primeiro_dia_util(ano, mes, inicio, cfg.calendario)


def janela_aberta(cfg: Config, agendado_para, agora) -> bool:
    """Para o executor: só roda quando já chegou o dia do pedido do mês do disparo."""
    return agora.date() >= data_do_pedido(cfg, agendado_para.year, agendado_para.month)


def mensagem_aprovada(cfg: Config, itens: list[str]) -> str:
    gestao, limpeza = _extra(cfg, "gestao"), _extra(cfg, "compras").get("limpeza", {})
    lista = "\n".join(f"- {i}" for i in itens)
    return (f"Bom dia! Aqui é {gestao.get('cargo_com_artigo', 'o síndico')} do {cfg.condominio.nome}, em "
            f"{(cfg.condominio.model_extra or {}).get('cidade', '')}. "
            f"Gostaria de um orçamento para o pedido de material de limpeza do próximo mês:\n{lista}\n\n"
            f"Por favor, me informe também: 1. Valor de cada item e o total 2. Prazo de entrega no condomínio "
            f"3. Se aceitam pagamento por {limpeza.get('pagamento_preferido', 'boleto')} e com quantos dias 4. Se há taxa de entrega\n\n"
            f"Se algum item estiver em falta ou tiver outra marca, pode sugerir o similar. "
            f"{gestao.get('agradecimento', 'Obrigado!')} {gestao.get('assinatura_cargo', '')}").strip()


@dataclass
class Pedido:
    mes_ref: str                 # MM/AAAA
    data_pedido: date
    itens: list[str]
    mensagem: str
    fornecedores: list[dict]     # nome, preferencial, whatsapp (link|None), email (str|None)
    avisos: list[str]


def montar(repo: Repositorio, cfg: Config, hoje: date) -> Pedido:
    with repo.leitura() as s:
        itens = [i.descricao for i in s.execute(select(ItemLimpeza).order_by(ItemLimpeza.id)).scalars()]
        forn = list(s.execute(select(Fornecedor).filter_by(categoria="limpeza").order_by(Fornecedor.id)).scalars())
    if not itens:
        raise ValueError("a lista de itens de limpeza está vazia (importe material-limpeza-lista.csv)")
    if not forn:
        raise ValueError("não há fornecedores de limpeza (importe material-limpeza-fornecedor.csv)")
    ddd = str(_extra(cfg, "whatsapp").get("ddd_padrao", ""))
    msg = mensagem_aprovada(cfg, itens)
    fornecedores, avisos = [], []
    for f in forn:
        link = link_whatsapp(f.telefone, msg, ddd)
        if not link and not f.email:
            avisos.append(f"{f.nome}: sem telefone nem e-mail utilizável")
        fornecedores.append({"nome": f.nome, "preferencial": bool(f.preferencia and "pref" in f.preferencia.lower()),
                             "whatsapp": link, "email": f.email})
    return Pedido(f"{hoje.month:02d}/{hoje.year}", data_do_pedido(cfg, hoje.year, hoje.month), itens, msg, fornecedores, avisos)


def assunto_resumo(p: Pedido) -> str:
    return f"Material de limpeza – pedido de orçamento ({p.mes_ref})"


def assunto_fornecedor(cfg: Config, p: Pedido) -> str:
    return f"Pedido de orçamento – material de limpeza – {cfg.condominio.nome} ({p.mes_ref})"


def mensagem_resumo(cfg: Config, p: Pedido, para: str, enviados_por_email: list[str]) -> Mensagem:
    dados = {"condominio": cfg.condominio, "pedido": p, "enviados": enviados_por_email,
             "paleta": {"primaria": "#1f3a5f", "fundo": "#f5f7fa", **(cfg.email_semanal.model_extra or {}).get("paleta", {})}}
    return Mensagem(assunto_resumo(p), _ENV.get_template("limpeza.html.j2").render(**dados),
                    _ENV.get_template("limpeza.txt.j2").render(**dados), [para], de=para)


def mensagem_fornecedor(cfg: Config, p: Pedido, email: str, de: str) -> Mensagem:
    html = "<p>" + p.mensagem.replace("&", "&amp;").replace("<", "&lt;").replace("\n", "<br>") + "</p>"
    return Mensagem(assunto_fornecedor(cfg, p), html, p.mensagem, [email], de=de)
