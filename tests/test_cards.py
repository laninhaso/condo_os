"""Mantém o plano de cards (docs/plano) consistente: dependências, ciclos, fases e critérios de aceite."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ferramentas"))
import cards  # noqa: E402


class PlanoDeCards(unittest.TestCase):
    def test_cards_validos(self):
        c = cards.ler_cards()
        self.assertGreaterEqual(len(c), 50)
        self.assertEqual(cards.validar(c), [])

    def test_ciclo_e_dependencia_inexistente_sao_detectados(self):
        base = {"A": {"id": "A", "linha": 1, "arquivo": "F0-x.md", "titulo": "", "aceite": ["1", "2", "3"],
                      "campos": {"Fase": "F0", "Depende de": "HAR-02"}},
                "HAR-02": {"id": "HAR-02", "linha": 2, "arquivo": "F0-x.md", "titulo": "", "aceite": [],
                           "campos": {"Fase": "F0", "Depende de": "HAR-02"}}}
        self.assertTrue(any("ciclo" in e for e in cards.ciclos(base)))

    def test_desbloqueia_gerado_esta_em_dia(self):
        c = cards.ler_cards()
        desb = cards.desbloqueia(c)
        for cid, card in c.items():
            esperado = ", ".join(desb.get(cid, [])) or "—"
            self.assertEqual(card["campos"]["Desbloqueia"], esperado, f"{cid}: rode ferramentas/cards.py --escrever")

    def test_indice_em_dia(self):
        atual = (cards.PASTA / "INDICE.md").read_text(encoding="utf-8")
        self.assertEqual(atual, cards.indice(cards.ler_cards()), "rode ferramentas/cards.py --escrever")


if __name__ == "__main__":
    unittest.main()
