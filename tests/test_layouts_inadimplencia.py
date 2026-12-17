"""Relatórios de inadimplência não têm padrão: o analisador precisa entender layouts diferentes e recusar o que não fecha."""
import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from condoos import inadimplencia as i  # noqa: E402

FIX = RAIZ / "tests" / "fixtures"


def canon(rel):
    return {(l.unidade, p.ano, p.mes, p.valor) for l in rel.linhas for p in l.parcelas}  # noqa: E741


D = Decimal
ESPERADO = {
    "unidades_em_debito_sintetico.pdf": {("101", 2026, 10, D("480.00")), ("203", 2026, 11, D("520.00")), ("305", 2026, 9, D("495.00")),
                                         ("305", 2026, 10, D("495.00")), ("402", 2026, 8, D("510.00")), ("402", 2026, 9, D("510.00")),
                                         ("402", 2026, 10, D("510.00")), ("506", 2026, 11, D("465.00")), ("608", 2026, 10, D("535.00")),
                                         ("608", 2026, 11, D("535.00"))},
    "inadimplencia_layout_b.pdf": {("A-101", 2026, 10, D("504.00")), ("A-101", 2026, 11, D("494.40")), ("B-203", 2026, 9, D("561.60"))},
    "inadimplencia_layout_c.pdf": {("305", 2026, 9, D("495.00")), ("305", 2026, 10, D("495.00")), ("402", 2026, 8, D("510.00")),
                                   ("402", 2026, 9, D("510.00")), ("402", 2026, 10, D("510.00"))},
    "inadimplencia_layout_d.pdf": {("C-506", 2026, 11, D("465.00")), ("C-608", 2026, 10, D("535.00")), ("C-608", 2026, 11, D("535.00")),
                                   ("D-101", 2026, 8, D("500.00")), ("D-101", 2026, 9, D("500.00")), ("D-101", 2026, 10, D("500.00"))},
}


class Layouts(unittest.TestCase):
    def test_cada_layout_vira_o_mesmo_modelo(self):
        for nome, esperado in ESPERADO.items():
            rel = i.analisar_pdf(FIX / nome)
            self.assertEqual(rel.ref_data, date(2026, 12, 11), nome)
            self.assertEqual(canon(rel), esperado, nome)

    def test_vencimento_explicito_do_relatorio_e_usado(self):
        rel = i.analisar_pdf(FIX / "inadimplencia_layout_b.pdf")
        venc = {(l.unidade, p.mes): p.vencimento for l in rel.linhas for p in l.parcelas}  # noqa: E741
        self.assertEqual(venc[("A-101", 10)], date(2026, 10, 10))

    def test_nomes_cpf_e_telefone_nao_aparecem_em_lugar_nenhum(self):
        for nome in ESPERADO:
            texto = repr(i.analisar_pdf(FIX / nome)) + i.diagnosticar(i.textos_do_pdf(FIX / nome)[0])
            for proibido in ("Morador", "Alfa", "Gama", "Delta", "789-09", "9876"):
                self.assertNotIn(proibido, texto, nome)

    def test_total_geral_que_nao_bate_e_recusado(self):
        with self.assertRaisesRegex(i.ErroRelatorio, "total geral diz 9999"):
            i.analisar_pdf(FIX / "inadimplencia_layout_e_invalido.pdf")

    def test_unidade_sem_competencia_e_recusada(self):
        with self.assertRaisesRegex(i.ErroRelatorio, "sem nenhuma competência"):
            i.analisar("Referência: 11/12/2026\nUnidade 101 R$ 480,00")

    def test_sem_data_de_referencia_pede_ref_e_aceita_o_padrao(self):
        texto = "Unidade 101 Out/2026 R$ 480,00"
        with self.assertRaisesRegex(i.ErroRelatorio, "data de referência"):
            i.analisar(texto)
        self.assertEqual(i.analisar(texto, date(2026, 12, 11)).linhas[0].unidade, "101")

    def test_formatos_de_competencia(self):
        for comp in ("Out/2026", "outubro/2026", "out/26", "10/2026", "10/10/2026"):
            rel = i.analisar(f"Referência: 11/12/2026\nApto 7 {comp} R$ 100,00")
            self.assertEqual(canon(rel), {("7", 2026, 10, D("100.00"))}, comp)

    def test_valor_sem_cifrao_e_com_milhar(self):
        rel = i.analisar("Referência: 11/12/2026\nUnidade 12 Out/2026 1.234,56")
        self.assertEqual(canon(rel), {("12", 2026, 10, D("1234.56"))})

    def test_duas_linhas_da_mesma_competencia_com_valores_diferentes_sao_recusadas(self):
        with self.assertRaisesRegex(i.ErroRelatorio, "dois valores diferentes"):
            i.analisar("Referência: 11/12/2026\nUnidade 5 Out/2026 R$ 100,00\nUnidade 5 Out/2026 R$ 200,00")

    def test_pdf_sem_texto_e_recusado_com_mensagem_clara(self):
        import tempfile
        try:
            from reportlab.pdfgen import canvas
        except ImportError:
            self.skipTest("reportlab não instalado")
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "vazio.pdf"
            c = canvas.Canvas(str(arq))
            c.save()
            with self.assertRaisesRegex(i.ErroRelatorio, "não tem texto"):
                i.analisar_pdf(arq)


if __name__ == "__main__":
    unittest.main()
