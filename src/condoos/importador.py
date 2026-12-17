"""Importa os CSVs (exportados das planilhas, no formato de core/planilhas/*.csv) para o banco.

Idempotente: cada linha é identificada por uma chave natural (código, grupo+item…), então importar de novo
altera só o que mudou e não duplica. Linha sem chave é ignorada e vira aviso. Nunca apaga nada.
"""
from __future__ import annotations

import csv
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .modelos import ItemLimpeza, Contrato, Fornecedor, ManutencaoHistorico, ManutencaoItem, Pendencia
from .repositorio import Repositorio


def data(txt: str) -> date | None:
    txt = (txt or "").strip()
    for formato in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(txt, formato).date()
        except ValueError:
            pass
    return None


def valor(txt: str) -> Decimal | None:
    limpo = re.sub(r"[^\d,.-]", "", txt or "")
    if not limpo:
        return None
    limpo = limpo.replace(".", "").replace(",", ".")
    try:
        return Decimal(limpo)
    except InvalidOperation:
        return None


def inteiro(txt: str) -> int | None:
    m = re.search(r"\d+", txt or "")
    return int(m.group(0)) if m else None


def dias(txt: str) -> int | None:
    """"30 dias" → 30; "2 meses" → 60; sem número → None."""
    n = inteiro(txt)
    if n is None:
        return None
    return n * 30 if re.search(r"m[eê]s", txt or "", re.I) else n


def texto(txt: str) -> str | None:
    t = (txt or "").strip()
    return t or None


# arquivo → (modelo, campos da chave natural, {coluna do CSV: (campo, conversor)})
MAPAS: dict[str, tuple[type, tuple[str, ...], dict[str, tuple[str, callable]]]] = {
    "pendencias.csv": (Pendencia, ("codigo",), {
        "Código": ("codigo", texto), "Processo": ("processo", texto), "Assunto": ("assunto", texto),
        "Situação atual": ("situacao_atual", texto), "Próxima ação": ("proxima_acao", texto),
        "Contato": ("contato", texto), "Status": ("status", texto), "Aberto em": ("aberto_em", data),
        "Última atualização": ("atualizado_em", data), "Histórico": ("historico", texto)}),
    "manutencao-controle.csv": (ManutencaoItem, ("grupo", "item"), {
        "Grupo": ("grupo", texto), "Item / equipamento": ("item", texto), "Próxima data": ("proxima_data", data),
        "Situação": ("situacao", texto), "Última execução": ("ultima_execucao", data),
        "Periodicidade (meses)": ("periodicidade_meses", inteiro), "Prestador": ("prestador", texto),
        "Telefone": ("telefone", texto), "E-mail do prestador": ("email_prestador", texto),
        "Avisar com (dias)": ("avisar_dias", inteiro), "Observações": ("observacoes", texto)}),
    "manutencao-historico.csv": (ManutencaoHistorico, ("data", "grupo", "item", "servico"), {
        "Data": ("data", data), "Grupo": ("grupo", texto), "Item": ("item", texto), "Serviço": ("servico", texto),
        "Prestador": ("prestador", texto), "Valor": ("valor", valor), "Situação": ("situacao", texto),
        "Garantia/NF": ("garantia_nf", texto), "Obs": ("obs", texto),
        "Garantia da peça trocada (válida até)": ("garantia_ate", data)}),
    "contratos.csv": (Contrato, ("o_que", "prestador"), {
        "O que": ("o_que", texto), "Prestador": ("prestador", texto), "Valor": ("valor", valor),
        "Data de vencimento": ("vencimento", data), "Data de início": ("inicio", data),
        "Renova sozinho?": ("renova_sozinho", texto), "Aviso prévio": ("aviso_previo", texto),
        "Contato": ("contato", texto), "Observação": ("observacao", texto), "Situação": ("situacao", texto),
        "Data limite para avisar": ("data_limite_aviso", data), "Reajuste (índice e mês)": ("reajuste", texto),
        "E-mail do prestador": ("email_prestador", texto), "Mercado e cotações": ("mercado", texto),
        "Pontos de atenção e oportunidades": ("pontos_atencao", texto), "Última revisão": ("ultima_revisao", data)}),
    "material-limpeza-lista.csv": (ItemLimpeza, ("descricao",), {"Quantidade e item": ("descricao", texto)}),
    "material-limpeza-fornecedor.csv": (Fornecedor, ("nome",), {
        "Nome": ("nome", texto), "Telefone": ("telefone", texto), "Preferência": ("preferencia", texto),
        "Pagamento": ("pagamento", texto), "E-mail": ("email", texto), "Observação": ("observacao", texto)}),
}
FIXOS = {"material-limpeza-fornecedor.csv": {"categoria": "limpeza"}}


def ler_csv(caminho: Path) -> list[dict[str, str]]:
    bruto = caminho.read_text(encoding="utf-8-sig")
    cabecalho = bruto.splitlines()[0] if bruto.strip() else ""
    delim = ";" if cabecalho.count(";") >= cabecalho.count(",") else ","
    return [{(k or "").strip(): v for k, v in linha.items()} for linha in csv.DictReader(bruto.splitlines(), delimiter=delim)]


def importar(repo: Repositorio, pasta: Path, origem: str = "importacao") -> dict:
    """Importa os CSVs que existirem em `pasta`. Devolve {'arquivos': {nome: {'criadas': n, 'alteradas': n}}, 'avisos': [...]}."""
    resultado: dict = {"arquivos": {}, "avisos": []}
    with repo.escrita(origem) as w:
        for nome, (modelo, chave_campos, colunas) in MAPAS.items():
            arq = pasta / nome
            if not arq.exists():
                continue
            criadas = alteradas = 0
            for n, linha in enumerate(ler_csv(arq), start=2):
                valores = {campo: conv(linha.get(col, "")) for col, (campo, conv) in colunas.items() if col in linha}
                valores.update(FIXOS.get(nome, {}))
                if "aviso_previo" in valores:
                    valores["aviso_previo_dias"] = dias(valores["aviso_previo"] or "")
                chave = {c: valores.pop(c, None) for c in chave_campos}
                if any(v is None for v in chave.values()):
                    resultado["avisos"].append(f"{nome}:{n}: linha sem {', '.join(chave_campos)}; ignorada")
                    continue
                if modelo is Pendencia:
                    valores.setdefault("processo", "Outros")
                    valores["processo"] = valores["processo"] or "Outros"
                    valores["assunto"] = valores.get("assunto") or "(sem assunto)"
                    valores["status"] = valores.get("status") or "Aberto"
                _, criada = w.upsert(modelo, chave, valores)
                criadas += criada
                alteradas += w.mudou and not criada
            resultado["arquivos"][nome] = {"criadas": criadas, "alteradas": alteradas}
    return resultado
