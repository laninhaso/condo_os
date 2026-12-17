"""Inadimplência: lê o relatório de unidades em débito da administradora (PDF, qualquer layout) e guarda só o que passa do limite.

Não existe layout padrão: cada administradora (e cada versão do sistema dela) monta o relatório de um jeito. Por isso o
analisador NÃO depende de colunas fixas. Ele transforma o texto numa sequência de "fichas" tipadas e interpreta a sequência:

  - unidade: rótulo ("Unidade 101", "Apto 402", "Bloco B - 12", "Casa 7") ou um número solto logo antes de uma data/competência;
  - competência: "Out/2026", "outubro/26", "10/2026", ou uma data de vencimento "10/10/2026";
  - valor: "R$ 1.530,00" ou "1.530,00";
  - totais: "Subtotal", "Total da unidade", "Total geral" (usados para conferir a conta, nunca como parcela).

Layouts cobertos (cada um tem teste com PDF sintético): uma linha por unidade com várias parcelas; uma linha por parcela com a
unidade repetida; seções "Unidade N" com as parcelas embaixo; blocos ("Bloco A" no cabeçalho); colunas de multa e juros;
coluna de nome (o nome é ignorado, nunca lido nem guardado). CPF, CNPJ e telefone são removidos antes de qualquer leitura.

Segurança contra erro silencioso: se a conta não fecha (parcelas × valor ≠ total, soma ≠ "Total geral"), se falta data de
referência ou se há ambiguidade, o relatório é RECUSADO com a lista das unidades problemáticas e nada é gravado. Ele nunca vira
"zero inadimplentes". `condoos inadimplencia <id> arquivo.pdf --diagnostico` mostra o que foi entendido (só unidade, data e valor).

Só entra no banco parcela com mais de `financeiro.inadimplencia_dias` de atraso, contados do vencimento (data explícita do
relatório ou, na falta, o dia `financeiro.dia_vencimento` do mês da parcela).
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from .config import Config
from .modelos import Inadimplencia
from .repositorio import Repositorio

MESES = {"jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6, "jul": 7, "ago": 8, "set": 9, "out": 10, "nov": 11, "dez": 12}


class ErroRelatorio(ValueError):
    pass


@dataclass(frozen=True)
class Parcela:
    ano: int
    mes: int
    valor: Decimal
    vencimento: date | None = None  # explícito no relatório, quando houver


@dataclass(frozen=True)
class LinhaDebito:
    unidade: str
    parcelas: tuple[Parcela, ...]

    @property
    def total(self) -> Decimal:
        return sum((p.valor for p in self.parcelas), Decimal("0"))


@dataclass(frozen=True)
class Relatorio:
    ref_data: date
    linhas: tuple[LinhaDebito, ...]


def dinheiro(txt: str) -> Decimal:
    return Decimal(txt.replace(".", "").replace(",", "."))


# ----------------------------------------------------------------------------- leitura do PDF

def textos_do_pdf(caminho: Path) -> list[str]:
    """Duas extrações do mesmo PDF (padrão e por posição): layouts diferentes saem melhor em uma ou na outra."""
    from pypdf import PdfReader
    leitor = PdfReader(str(caminho))
    saidas = []
    for modo in (None, "layout"):
        partes = [(p.extract_text(extraction_mode=modo) if modo else p.extract_text()) or "" for p in leitor.pages]
        texto = "\n".join(partes)
        if texto.strip() and texto not in saidas:
            saidas.append(texto)
    if not saidas:
        raise ErroRelatorio("o PDF não tem texto (digitalizado?): leitura por OCR ainda não existe; peça o PDF original à administradora")
    return saidas


def ler_pdf(caminho: Path) -> str:
    return textos_do_pdf(caminho)[0]


def analisar_pdf(caminho: Path, ref_padrao: date | None = None) -> Relatorio:
    erros = []
    for texto in textos_do_pdf(caminho):
        try:
            return analisar(texto, ref_padrao)
        except ErroRelatorio as e:
            erros.append(str(e))
    raise ErroRelatorio(erros[0])


# ----------------------------------------------------------------------------- fichas

_MES_NOME = r"(?:jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)[a-zç]*"
_DATA = r"(?P<data>(?<![\d/])\d{2}/\d{2}/\d{4}(?![\d/]))"
_COMP_NOME = rf"(?P<cn>\b{_MES_NOME}\.?\s*[/\-. ]\s*(?:\d{{4}}|\d{{2}})(?!\d))"
_COMP_NUM = r"(?P<cm>(?<![\d/])(?:0?[1-9]|1[0-2])/\d{4}(?![\d/]))"
_VALOR = r"(?P<valor>(?<![\d.,])(?:R\$\s*)?(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}(?!\d)(?!\s*%))"
_TOTAL = r"(?P<total>\b(?:sub\s*-?\s*total|total\s+(?:geral|do\s+relat[oó]rio|do\s+condom[ií]nio|inadimpl[eê]ncia)|total)\b)"
_UNID_UN = r"(?:unidade|unid\.?|apartamento|apto?\.?|ap\.?|casa|lote|sala|conjunto|conj\.?)"
_ID = r"[A-Za-z]{0,2}-?\d{1,4}[A-Za-z]?"
_U_BLOCO = rf"(?P<ub>\b(?:bloco|torre|bl\.?)\s*(?P<b>[A-Za-z0-9]{{1,3}})\s*[-/,–:]?\s*(?:{_UNID_UN}\s*)?[:nº°.-]*\s*(?P<bn>\d{{1,4}}[A-Za-z]?)\b)"
_U_ROTULO = rf"(?P<ur>\b{_UNID_UN}\s*[:nº°.-]*\s*(?P<rn>{_ID})\b)"
_BLOCO_CAB = r"(?P<bc>\b(?:bloco|torre|bl\.?)\s*(?P<bcn>[A-Za-z0-9]{1,3})\b)"
_DATA_OU_COMP = rf"(?:\d{{2}}/\d{{2}}/\d{{4}}|{_MES_NOME}\.?\s*[/\-. ]\s*\d{{2,4}}|(?:0?[1-9]|1[0-2])/\d{{4}})"
# número solto = unidade quando vem colado numa data/competência, ou no início da linha com só texto (nome) no meio
_U_SOLTA = (rf"(?P<uo>(?:(?<![\w/.,-])(?P<on>{_ID})(?=[\s|;]+{_DATA_OU_COMP})"
            rf"|(?m:^)[ \t|]*(?P<on2>{_ID})(?=[\s|;]+[^\W\d_][^\d]{{0,60}}?[\s|;]+{_DATA_OU_COMP})))")
FICHA = re.compile("|".join((_DATA, _COMP_NOME, _COMP_NUM, _VALOR, _TOTAL, _U_BLOCO, _U_ROTULO, _BLOCO_CAB, _U_SOLTA)), re.I)
_REF = re.compile(r"(?:refer[êe]ncia|posi[cç][aã]o|data\s+base|emitido|emiss[aã]o|atualizad[oa]|at[ée])(?:[\s:\-–]|\bem\b|\bde\b|\bdo\s+dia\b|\bat[ée]\b){0,6}(\d{2}/\d{2}/\d{4})", re.I)
_SENSIVEL = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b|\(?\b\d{2}\)?[\s.-]?9?\d{4}-\d{4}\b")


@dataclass
class _Ficha:
    tipo: str   # data | comp | valor | total | unidade | bloco
    valor: object
    pos: int


def _ano(txt: str) -> int:
    n = int(txt)
    return n + 2000 if n < 100 else n


def _fichas(texto: str) -> list[_Ficha]:
    texto = _SENSIVEL.sub(" ", texto)
    saida = []
    for m in FICHA.finditer(texto):
        g = m.lastgroup
        if m["data"]:
            d, mm, a = (int(x) for x in m["data"].split("/"))
            try:
                saida.append(_Ficha("data", date(a, mm, d), m.start()))
            except ValueError:
                continue
        elif m["cn"]:
            mes = re.match(r"[A-Za-zç]{3}", m["cn"].lower().replace("ç", "c"))
            ano = re.search(r"(\d{2,4})$", m["cn"].strip())
            if mes and mes.group(0) in MESES and ano:
                saida.append(_Ficha("comp", (_ano(ano.group(1)), MESES[mes.group(0)]), m.start()))
        elif m["cm"]:
            mm, a = m["cm"].split("/")
            saida.append(_Ficha("comp", (int(a), int(mm)), m.start()))
        elif m["valor"]:
            saida.append(_Ficha("valor", dinheiro(re.sub(r"[^\d.,]", "", m["valor"])), m.start()))
        elif m["total"]:
            saida.append(_Ficha("total", re.sub(r"\s+", "", m["total"].lower()), m.start()))
        elif m["ub"]:
            saida.append(_Ficha("unidade", f"{m['b'].upper()}-{m['bn'].upper()}", m.start()))
        elif m["ur"]:
            saida.append(_Ficha("unidade", m["rn"].upper(), m.start()))
        elif m["bc"]:
            saida.append(_Ficha("bloco", m["bcn"].upper(), m.start()))
        elif m["uo"]:
            saida.append(_Ficha("unidade", (m["on"] or m["on2"]).upper(), m.start()))
        else:  # pragma: no cover
            raise AssertionError(g)
    return saida


# ----------------------------------------------------------------------------- interpretação

@dataclass
class _Registro:
    unidade: str
    itens: list[_Ficha] = field(default_factory=list)  # data, comp, valor na ordem em que aparecem
    total_declarado: Decimal | None = None


def _data_de_referencia(texto: str, fichas: list[_Ficha], ref_padrao: date | None) -> date:
    achadas = _REF.findall(texto)
    if achadas:
        return Counter(datetime.strptime(a, "%d/%m/%Y").date() for a in achadas).most_common(1)[0][0]
    datas = Counter(f.valor for f in fichas if f.tipo == "data")
    unidades = sum(1 for f in fichas if f.tipo == "unidade")
    if datas and unidades >= 2:
        d, n = datas.most_common(1)[0]
        if n >= unidades:  # a mesma data em todas as linhas só pode ser a data do relatório
            return d
    if ref_padrao:
        return ref_padrao
    raise ErroRelatorio("não encontrei a data de referência do relatório (use --ref AAAA-MM-DD)")


def _registros(fichas: list[_Ficha], ref: date) -> tuple[list[_Registro], Decimal | None]:
    registros: list[_Registro] = []
    atual: _Registro | None = None
    bloco = ""
    total_geral: Decimal | None = None
    i = 0
    while i < len(fichas):
        f = fichas[i]
        if f.tipo == "bloco":
            bloco, atual = f.valor, None
        elif f.tipo == "unidade":
            if i + 1 < len(fichas) and fichas[i + 1].tipo == "bloco":  # "Apto 506 Bloco C": o bloco vem depois da unidade
                uid = f"{fichas[i + 1].valor}-{f.valor}"
                i += 1
            else:
                uid = f.valor if "-" in f.valor and bloco == "" else (f"{bloco}-{f.valor}" if bloco and "-" not in f.valor else f.valor)
            atual = next((r for r in registros if r.unidade == uid), None) or _Registro(uid)
            if atual not in registros:
                registros.append(atual)
        elif f.tipo == "total":
            valores = []
            j = i + 1
            while j < len(fichas) and fichas[j].tipo == "valor":
                valores.append(fichas[j].valor)
                j += 1
            geral = bool(re.search(r"geral|relat|condom|inadimpl", f.valor))
            if valores:
                if geral or atual is None:
                    total_geral = valores[-1]
                    atual = None
                else:
                    atual.total_declarado = valores[-1]
            i = j
            continue
        elif atual is not None and not (f.tipo == "data" and f.valor == ref):
            atual.itens.append(f)
        i += 1
    return registros, total_geral


def _parcelas_do_registro(reg: _Registro) -> list[Parcela]:  # noqa: C901
    # grupos: competências/datas seguidas, sem valor no meio, dividem os valores que vêm depois
    grupos: list[tuple[list[_Ficha], list[Decimal]]] = []
    for f in reg.itens:
        if f.tipo in ("comp", "data"):
            if not grupos or grupos[-1][1]:
                grupos.append(([], []))
            grupos[-1][0].append(f)
        elif f.tipo == "valor" and grupos:
            grupos[-1][1].append(f.valor)
    if not grupos:
        raise ErroRelatorio(f"unidade {reg.unidade}: sem nenhuma competência/vencimento reconhecível")
    parcelas: dict[tuple[int, int], Parcela] = {}
    for datas, valores in grupos:
        comps = [(f.valor, None) for f in datas if f.tipo == "comp"]
        venc = [f.valor for f in datas if f.tipo == "data"]
        if not comps:
            comps = [((d.year, d.month), d) for d in venc]
        elif len(comps) == 1 and venc:
            comps = [(comps[0][0], venc[0])]
        c, m = len(comps), len(valores)
        if m == 0:
            raise ErroRelatorio(f"unidade {reg.unidade}: parcela sem valor")
        if c == 1:
            vals = [max(valores)]  # original, multa, juros e total na mesma linha: o maior é o devido
        elif m == 1 and len(grupos) == 1 and reg.total_declarado is not None and valores[0] * c == reg.total_declarado:
            vals = [valores[0]] * c  # "2 parcelas de 535,00 - total 1.070,00"
        elif m == 2 and max(valores) == min(valores) * c:
            vals = [min(valores)] * c  # valor por parcela e total (tem prioridade: é o formato mais comum)
        elif m == c:
            vals = list(valores)
        else:
            raise ErroRelatorio(f"unidade {reg.unidade}: {c} parcelas e {m} valor(es) que não fecham a conta")
        for ((ano, mes), vcto), v in zip(comps, vals):
            nova = Parcela(ano, mes, v, vcto)
            antiga = parcelas.get((ano, mes))
            if antiga and antiga.valor != v:
                raise ErroRelatorio(f"unidade {reg.unidade}: competência {mes:02d}/{ano} com dois valores diferentes")
            parcelas[(ano, mes)] = antiga or nova
    return sorted(parcelas.values(), key=lambda p: (p.ano, p.mes))


def analisar(texto: str, ref_padrao: date | None = None) -> Relatorio:
    fichas = _fichas(texto)
    ref = _data_de_referencia(_SENSIVEL.sub(" ", texto), fichas, ref_padrao)
    registros, total_geral = _registros(fichas, ref)
    if not registros:
        raise ErroRelatorio("não encontrei nenhuma unidade no relatório; nada foi gravado (rode com --diagnostico)")
    linhas, problemas = [], []
    for reg in registros:
        try:
            parcelas = _parcelas_do_registro(reg)
            soma = sum((p.valor for p in parcelas), Decimal("0"))
            if reg.total_declarado is not None and reg.total_declarado != soma:
                raise ErroRelatorio(f"unidade {reg.unidade}: parcelas somam {soma} e o relatório diz {reg.total_declarado}")
            linhas.append(LinhaDebito(reg.unidade, tuple(parcelas)))
        except ErroRelatorio as e:
            problemas.append(str(e))
    if problemas:
        raise ErroRelatorio("relatório recusado, nada foi gravado: " + "; ".join(problemas))
    soma_total = sum((linha.total for linha in linhas), Decimal("0"))
    if total_geral is not None and total_geral != soma_total:
        raise ErroRelatorio(f"relatório recusado: as unidades somam {soma_total} e o total geral diz {total_geral} (alguma linha não foi lida)")
    return Relatorio(ref, tuple(linhas))


def diagnosticar(texto: str, ref_padrao: date | None = None) -> str:
    """O que o analisador entendeu (só unidade, data e valor; nunca texto livre do PDF)."""
    try:
        fichas = _fichas(texto)
        ref = _data_de_referencia(_SENSIVEL.sub(" ", texto), fichas, ref_padrao)
        registros, total_geral = _registros(fichas, ref)
    except ErroRelatorio as e:
        return f"erro: {e}"
    saida = [f"data de referência: {ref}", f"unidades: {len(registros)}; total geral declarado: {total_geral}"]
    for r in registros:
        itens = ", ".join(f"{f.tipo}={f.valor}" for f in r.itens)
        saida.append(f"  {r.unidade}: {itens}" + (f" | total declarado {r.total_declarado}" if r.total_declarado is not None else ""))
    return "\n".join(saida)


def registrar(repo: Repositorio, cfg: Config, rel: Relatorio, origem: str = "inadimplencia") -> dict:
    """Grava as parcelas acima do limite. Idempotente: o mesmo relatório não duplica nem altera nada."""
    limite = cfg.financeiro.inadimplencia_dias
    gravadas = ignoradas = 0
    with repo.escrita(origem) as w:
        for linha in rel.linhas:
            for parcela in linha.parcelas:
                ano, mes = parcela.ano, parcela.mes
                venc = parcela.vencimento or date(ano, mes, cfg.financeiro.dia_vencimento)
                atraso = (rel.ref_data - venc).days
                if atraso <= limite:
                    ignoradas += 1
                    continue
                _, criada = w.upsert(Inadimplencia, {"unidade": linha.unidade, "competencia": f"{ano}-{mes:02d}", "ref_data": rel.ref_data},
                                     {"valor": parcela.valor, "vencimento": venc, "dias_atraso": atraso})
                gravadas += criada
    return {"ref_data": rel.ref_data.isoformat(), "unidades_no_relatorio": len(rel.linhas), "parcelas_novas": gravadas,
            "parcelas_abaixo_do_limite": ignoradas}


def ultimo_relatorio(repo: Repositorio) -> tuple[date | None, list[dict]]:
    """Parcelas do relatório mais recente, agrupadas por unidade (sem nomes)."""
    with repo.leitura() as s:
        ref = s.scalar(select(Inadimplencia.ref_data).order_by(Inadimplencia.ref_data.desc()).limit(1))
        if ref is None:
            return None, []
        por_unidade: dict[str, dict] = {}
        for r in s.execute(select(Inadimplencia).filter_by(ref_data=ref).order_by(Inadimplencia.unidade, Inadimplencia.competencia)).scalars():
            u = por_unidade.setdefault(r.unidade, {"unidade": r.unidade, "parcelas": 0, "total": Decimal("0"), "maior_atraso": 0})
            u["parcelas"] += 1
            u["total"] += r.valor
            u["maior_atraso"] = max(u["maior_atraso"], r.dias_atraso)
    return ref, sorted(por_unidade.values(), key=lambda u: -u["maior_atraso"])
