"""Gera os PDFs sintéticos de layouts diferentes (uso de desenvolvimento; os testes leem os PDFs prontos).

Rode: python3 tests/fixtures/gerar_pdfs.py   (precisa de reportlab). Nomes e valores são inventados.
"""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

PASTA = Path(__file__).parent


def pdf(nome, linhas):
    """linhas: lista de listas de (x, texto); cada lista é uma linha da página."""
    c = canvas.Canvas(str(PASTA / nome), pagesize=A4)
    y = 800
    for linha in linhas:
        for x, txt in linha:
            c.drawString(x, y, txt)
        y -= 18
        if y < 60:
            c.showPage()
            y = 800
    c.save()


# Layout B: blocos no cabeçalho, uma linha por parcela, unidade repetida, coluna de nome, multa e juros, total geral.
pdf("inadimplencia_layout_b.pdf", [
    [(40, "Relatório de inadimplência - Posição em 11/12/2026")],
    [(40, "Bloco A")],
    [(40, "Un."), (90, "Morador"), (230, "Vencimento"), (310, "Original"), (380, "Multa"), (440, "Juros"), (500, "Total")],
    [(40, "101"), (90, "Morador Alfa"), (230, "10/10/2026"), (310, "R$ 480,00"), (380, "R$ 9,60"), (440, "R$ 14,40"), (500, "R$ 504,00")],
    [(40, "101"), (90, "Morador Alfa"), (230, "10/11/2026"), (310, "R$ 480,00"), (380, "R$ 9,60"), (440, "R$ 4,80"), (500, "R$ 494,40")],
    [(40, "Bloco B")],
    [(40, "203"), (90, "Morador Beta"), (230, "10/09/2026"), (310, "R$ 520,00"), (380, "R$ 10,40"), (440, "R$ 31,20"), (500, "R$ 561,60")],
    [(40, "Total geral"), (500, "R$ 1.560,00")],
])

# Layout C: seções "Unidade N", competências MM/AAAA embaixo, subtotal por unidade.
pdf("inadimplencia_layout_c.pdf", [
    [(40, "Unidades inadimplentes - emitido em 11/12/2026")],
    [(40, "Unidade 305 - Proprietário: Morador Gama")],
    [(60, "09/2026"), (160, "R$ 495,00")],
    [(60, "10/2026"), (160, "R$ 495,00")],
    [(60, "Subtotal da unidade"), (260, "R$ 990,00")],
    [(40, "Unidade 402 - Proprietário: Morador Delta CPF 123.456." + "789-09 tel (31) 9" + "9876-5432")],
    [(60, "08/2026"), (160, "R$ 510,00")],
    [(60, "09/2026"), (160, "R$ 510,00")],
    [(60, "10/2026"), (160, "R$ 510,00")],
    [(60, "Subtotal da unidade"), (260, "R$ 1.530,00")],
    [(40, "Total geral do relatório"), (260, "R$ 2.520,00")],
])

# Layout D: uma linha corrida por unidade, meses por extenso e anos curtos, valor em texto livre.
pdf("inadimplencia_layout_d.pdf", [
    [(40, "RELAÇÃO DE DÉBITOS - data base 11/12/2026")],
    [(40, "Apto 506 Bloco C: novembro/26 - 1 parcela de 465,00 - total 465,00")],
    [(40, "Apto 608 Bloco C: outubro/26 e novembro/26 - 2 parcelas de 535,00 - total 1.070,00")],
    [(40, "Apto 101 Bloco D: agosto/26, setembro/26 e outubro/26 - 3 parcelas de 500,00 - total 1.500,00")],
])

# Layout E: PDF problemático (total geral não bate com as linhas): precisa ser recusado.
pdf("inadimplencia_layout_e_invalido.pdf", [
    [(40, "Unidades em débito - Referência: 11/12/2026")],
    [(40, "101"), (100, "10/10/2026"), (200, "R$ 480,00")],
    [(40, "203"), (100, "10/09/2026"), (200, "R$ 520,00")],
    [(40, "Total geral"), (200, "R$ 9.999,00")],
])
# Documentos que NÃO são o relatório (o localizador precisa descartá-los, mesmo com valores e datas).
pdf("balancete_sintetico.pdf", [
    [(40, "Balancete - Outubro/2026 - Residencial Sintético")],
    [(40, "Saldo anterior"), (300, "R$ 10.000,00")],
    [(40, "Receitas"), (300, "R$ 42.000,00")],
    [(40, "01 Taxa condominial 05/10/2026"), (400, "R$ 38.000,00")],
    [(40, "02 Fundo de reserva 05/10/2026"), (400, "R$ 4.000,00")],
    [(40, "Despesas"), (300, "R$ 35.500,00")],
    [(40, "03 Salários 06/10/2026"), (400, "R$ 15.000,00")],
    [(40, "04 Energia elétrica 07/10/2026"), (400, "R$ 2.500,00")],
    [(40, "Saldo final"), (300, "R$ 16.500,00")],
])
pdf("boleto_sintetico.pdf", [
    [(40, "Boleto de cobrança - Taxa condominial Nov/2026")],
    [(40, "Vencimento 10/11/2026   Valor R$ 480,00")],
    [(40, "Código de barras 00000.00000 00000.000000 00000.000000 0 00000000000000")],
])
print("ok")
