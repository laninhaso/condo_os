"""Conciliação bancária independente da administradora: extrato do banco (OFX ou CSV) × razão/relatório da administradora (CSV).

Só data e valor entram na conta; a descrição do extrato (que pode ter nome de morador) é lida e descartada (LGPD).
Casamento: mesmo valor, datas a até `tolerancia_dias` uma da outra, o mais próximo primeiro; cada lançamento casa uma vez só.
Tudo em Decimal: diferenças apontadas ao centavo.
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path


class ErroExtrato(ValueError):
    pass


@dataclass(frozen=True)
class Lancamento:
    data: date
    valor: Decimal
    id: str = ""  # FITID do banco, quando há


@dataclass
class Resultado:
    conciliados: int = 0
    so_banco: list[Lancamento] = field(default_factory=list)
    so_razao: list[Lancamento] = field(default_factory=list)
    duplicados_banco: list[str] = field(default_factory=list)
    total_banco: Decimal = Decimal("0")
    total_razao: Decimal = Decimal("0")
    saldo_ofx: Decimal | None = None

    @property
    def diferenca(self) -> Decimal:
        return self.total_banco - self.total_razao

    @property
    def fecha(self) -> bool:
        return not self.so_banco and not self.so_razao and not self.duplicados_banco and self.diferenca == 0


def valor(txt: str) -> Decimal:
    """'1.234,56', '-1234.56', '(120,00)', 'R$ 10,00 D' -> Decimal."""
    t = txt.strip().replace("R$", "").replace(" ", "")
    neg = t.startswith("(") and t.endswith(")") or t.endswith("D") or t.startswith("-")
    t = re.sub(r"[()DCdc\-+]", "", t)
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        v = Decimal(t)
    except InvalidOperation:
        raise ErroExtrato(f"valor ilegível: {txt!r}") from None
    return -v if neg else v


def _data(txt: str) -> date:
    t = txt.strip()[:10]
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(t, fmt).date()
        except ValueError:
            pass
    raise ErroExtrato(f"data ilegível: {txt!r}")


def ler_ofx(texto: str) -> tuple[list[Lancamento], Decimal | None]:
    """OFX 1.x (SGML, sem tags de fechamento) ou 2.x (XML)."""
    saida = []
    for bloco in re.findall(r"<STMTTRN>(.*?)(?=</STMTTRN>|<STMTTRN>|</BANKTRANLIST>|$)", texto, re.S | re.I):
        def tag(nome):
            m = re.search(rf"<{nome}>\s*([^<\r\n]+)", bloco, re.I)
            return m.group(1).strip() if m else None
        d, v = tag("DTPOSTED"), tag("TRNAMT")
        if not d or v is None:
            raise ErroExtrato("lançamento OFX sem data ou valor")
        saida.append(Lancamento(datetime.strptime(d[:8], "%Y%m%d").date(), valor(v), tag("FITID") or ""))
    if not saida and "<OFX" not in texto.upper():
        raise ErroExtrato("não parece um arquivo OFX")
    m = re.search(r"<LEDGERBAL>.*?<BALAMT>\s*([^<\r\n]+)", texto, re.S | re.I)
    return saida, valor(m.group(1)) if m else None


def ler_csv(texto: str) -> list[Lancamento]:
    """Detecta separador e as colunas de data e valor pelo cabeçalho; qualquer outra coluna (descrição) é ignorada."""
    amostra = texto[:2000]
    sep = ";" if amostra.count(";") >= amostra.count(",") else ","
    linhas = list(csv.reader(io.StringIO(texto), delimiter=sep))
    if not linhas:
        raise ErroExtrato("CSV vazio")
    cab = [c.strip().lower() for c in linhas[0]]
    try:
        ic = next(i for i, c in enumerate(cab) if c.startswith(("data", "date", "dt")))
        iv = next(i for i, c in enumerate(cab) if c.startswith(("valor", "amount", "vlr", "value")))
    except StopIteration:
        raise ErroExtrato("CSV sem coluna de data e de valor no cabeçalho") from None
    iid = next((i for i, c in enumerate(cab) if c in ("id", "fitid", "documento", "doc")), None)
    return [Lancamento(_data(r[ic]), valor(r[iv]), r[iid].strip() if iid is not None and iid < len(r) else "")
            for r in linhas[1:] if len(r) > max(ic, iv) and r[ic].strip()]


def ler_arquivo(caminho: Path) -> tuple[list[Lancamento], Decimal | None]:
    texto = caminho.read_text(encoding="utf-8-sig", errors="replace")
    if caminho.suffix.lower() in (".ofx", ".qfx"):
        return ler_ofx(texto)
    return ler_csv(texto), None


def conciliar(banco: list[Lancamento], razao: list[Lancamento], tolerancia_dias: int = 3, saldo_ofx: Decimal | None = None) -> Resultado:
    r = Resultado(total_banco=sum((b.valor for b in banco), Decimal("0")), total_razao=sum((x.valor for x in razao), Decimal("0")),
                  saldo_ofx=saldo_ofx)
    vistos: set[str] = set()
    for b in banco:
        if b.id and b.id in vistos:
            r.duplicados_banco.append(b.id)
        vistos.add(b.id)
    livres = sorted(banco, key=lambda x: x.data)
    for x in sorted(razao, key=lambda x: x.data):
        melhor = None
        for b in livres:
            gap = abs((b.data - x.data).days)
            if b.valor == x.valor and gap <= tolerancia_dias and (melhor is None or gap < melhor[0]):
                melhor = (gap, b)
        if melhor:
            livres.remove(melhor[1])
            r.conciliados += 1
        else:
            r.so_razao.append(x)
    r.so_banco = livres
    return r


def relatorio(r: Resultado) -> str:
    f = lambda d: f"{d:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")  # noqa: E731
    linhas = [f"Conciliados: {r.conciliados}", f"Total no banco: R$ {f(r.total_banco)}", f"Total na administradora: R$ {f(r.total_razao)}",
              f"Diferença: R$ {f(r.diferenca)}"]
    if r.saldo_ofx is not None:
        linhas.append(f"Saldo final informado no OFX: R$ {f(r.saldo_ofx)}")
    for titulo, itens in (("Só no banco (falta na administradora)", r.so_banco), ("Só na administradora (falta no banco)", r.so_razao)):
        if itens:
            linhas.append(f"\n{titulo}:")
            linhas += [f"  {i.data:%d/%m/%Y}  R$ {f(i.valor)}" for i in sorted(itens, key=lambda i: i.data)]
    if r.duplicados_banco:
        linhas.append("\nLançamentos repetidos no extrato (mesmo id): " + ", ".join(r.duplicados_banco))
    linhas.append("\nFECHA: tudo conferido ao centavo." if r.fecha else "\nNÃO FECHA: confira os itens acima.")
    return "\n".join(linhas)
