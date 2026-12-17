"""O relatório de inadimplência é achado por probabilidade, não por nome de arquivo."""
import sys
import unittest
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from condoos import localizador  # noqa: E402

FIX = RAIZ / "tests" / "fixtures"
HOJE = date(2026, 12, 11)


class GmailFalso:
    """Caixa de entrada simulada: mensagens com anexos (arquivo do disco + metadados)."""

    def __init__(self, msgs):
        self.msgs = msgs  # id -> dict(assunto, de, data, anexos=[(nome, arquivo)])

    def buscar(self, consulta, maximo=10):
        return list(self.msgs)

    def mensagem(self, id_msg):
        m = self.msgs[id_msg]
        return {"assunto": m["assunto"], "de": m["de"], "data": m["data"],
                "anexos": [{"nome": n, "id_anexo": f"{id_msg}:{i}", "mime": "application/pdf", "tamanho": 1000}
                           for i, (n, _) in enumerate(m["anexos"])]}

    def baixar_anexo(self, id_msg, id_anexo):
        return (FIX / self.msgs[id_msg]["anexos"][int(id_anexo.split(":")[1])][1]).read_bytes()


def msg(assunto, nome, arquivo, de="alguem@exemplo.com", dia=date(2026, 12, 10)):
    return {"assunto": assunto, "de": de, "data": dia, "anexos": [(nome, arquivo)]}


class Localizador(unittest.TestCase):
    def test_acha_o_relatorio_com_nome_generico_pelo_conteudo(self):
        g = GmailFalso({"1": msg("Documentos do mês", "relatorio.pdf", "inadimplencia_layout_c.pdf")})
        escolhido, avisos, _ = localizador.localizar(g, "x", HOJE)
        self.assertEqual(escolhido.nome, "relatorio.pdf")
        self.assertGreaterEqual(escolhido.probabilidade, 0.7)
        self.assertTrue(any("analisador leu" in r for r in escolhido.razoes))

    def test_descarta_balancete_e_boleto_mesmo_com_valores_e_datas(self):
        g = GmailFalso({"1": msg("Balancete", "balancete_outubro.pdf", "balancete_sintetico.pdf"),
                        "2": msg("Sua cobrança", "boleto.pdf", "boleto_sintetico.pdf")})
        escolhido, avisos, candidatos = localizador.localizar(g, "x", HOJE)
        self.assertIsNone(escolhido)
        self.assertTrue(all(c.probabilidade < localizador.LIMITE_PROBABILIDADE for c in candidatos))
        self.assertIn("nenhum anexo recente parece ser o relatório de inadimplência", avisos)

    def test_escolhe_o_relatorio_certo_no_meio_de_outros_anexos(self):
        g = GmailFalso({"1": msg("Balancete", "balancete_outubro.pdf", "balancete_sintetico.pdf"),
                        "2": msg("Unidades em débito", "Unidades em débito.pdf", "inadimplencia_layout_b.pdf", de="adm@" + "administradora.exemplo.com"),
                        "3": msg("Boleto", "boleto.pdf", "boleto_sintetico.pdf")})
        escolhido, _, _ = localizador.localizar(g, "x", HOJE, "administradora.exemplo.com")
        self.assertEqual(escolhido.nome, "Unidades em débito.pdf")
        self.assertEqual({x.unidade for x in escolhido.relatorio.linhas}, {"A-101", "B-203"})

    def test_dois_relatorios_vence_a_data_de_referencia_mais_nova(self):
        g = GmailFalso({"1": msg("a", "um.pdf", "inadimplencia_layout_c.pdf"), "2": msg("b", "dois.pdf", "unidades_em_debito_sintetico.pdf")})
        # os dois têm data de referência 11/12/2026: sem diferença, escolhe o de maior probabilidade, sem erro
        escolhido, _, _ = localizador.localizar(g, "x", HOJE)
        self.assertIsNotNone(escolhido)

    def test_relatorio_ja_registrado_nao_se_repete(self):
        g = GmailFalso({"1": msg("a", "debitos.pdf", "inadimplencia_layout_c.pdf")})
        escolhido, avisos, _ = localizador.localizar(g, "x", HOJE, ja_registrado=date(2026, 12, 11))
        self.assertIsNone(escolhido)
        self.assertTrue(any("já estava registrado" in a for a in avisos))

    def test_caixa_sem_pdf(self):
        escolhido, avisos, _ = localizador.localizar(GmailFalso({}), "x", HOJE)
        self.assertIsNone(escolhido)
        self.assertEqual(avisos, ["nenhum PDF recente na caixa de entrada"])

    def test_pontuacao_de_metadados(self):
        c = localizador.Candidato("1", "Inadimplência dezembro.pdf", "a", "Relatório", "adm@" + "administradora.exemplo.com", HOJE, "application/pdf")
        localizador.pontuar_metadados(c, "administradora.exemplo.com", HOJE)
        self.assertGreater(c.probabilidade, 0.5)
        ruim = localizador.Candidato("1", "balancete.pdf", "a", "", "x@exemplo.com", HOJE, "application/pdf")
        localizador.pontuar_metadados(ruim, "", HOJE)
        self.assertLess(ruim.probabilidade, 0.1)
        img = localizador.Candidato("1", "foto.png", "a", mime="image/png")
        localizador.pontuar_metadados(img, "", HOJE)
        self.assertLess(img.pontos, -8)


if __name__ == "__main__":
    unittest.main()
