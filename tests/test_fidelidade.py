import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ferramentas"))
sys.path.insert(0, str(RAIZ / "scripts"))
import aplicar  # noqa: E402
import check_fidelidade as cf  # noqa: E402

ATUAL = """# MEMORIA – Condominio X (memória única)

> Registro de edições: enxugado em 01/01/2026.

## 1. Contexto
- Portaria: Alfa Servicos (4 porteiros 12x36), contrato 224/99.
- Rascunhos de cobrança vão para a administradora, nunca direto ao advogado.

## 2. Regras
- Orçamentos: pedir 3 propostas; fundo de reserva R$ 1.234,56 até 15/03/2027 (aprovado em 02/02/2026; erro do teste antigo).
"""


class Comparacao(unittest.TestCase):
    def verificar(self, gerado, exc=None):
        exc = exc or {"regras": [], "trechos": []}
        return cf.verificar(ATUAL, gerado, exc)[0]

    GERADO_OK = """# MEMORIA – Condominio X
## 1. Contexto
- Portaria: Alfa Servicos (4 porteiros 12x36), contrato 224/99.
- Rascunhos de cobrança vão para a administradora, nunca direto ao advogado.
## 2. Regras
- Orçamentos: pedir 3 propostas; fundo de reserva R$ 1.234,56 até 15/03/2027 (aprovado em 02/02/2026; erro do teste antigo).
"""
    EXC = {"regras": [{"secao": 0, "inicio": "Registro de edições", "motivo": "log"}], "trechos": []}

    def test_gerado_completo_passa(self):
        self.assertEqual(self.verificar(self.GERADO_OK, self.EXC), [])

    def test_regra_inteira_ausente_falha(self):
        gerado = self.GERADO_OK.replace("- Rascunhos de cobrança vão para a administradora, nunca direto ao advogado.\n", "")
        probs = self.verificar(gerado, self.EXC)
        self.assertEqual(len(probs), 1)
        self.assertIn("seção 1", probs[0])

    def test_valor_ou_data_trocados_falham(self):
        for velho, novo in (("R$ 1.234,56", "R$ 1.000,00"), ("15/03/2027", "15/03/2028"), ("224/99", "225/99")):
            with self.subTest(velho=velho):
                self.assertEqual(len(self.verificar(self.GERADO_OK.replace(velho, novo), self.EXC)), 1)

    def test_nome_proprio_ausente_falha(self):
        self.assertEqual(len(self.verificar(self.GERADO_OK.replace("Alfa Servicos", "a terceirizada"), self.EXC)), 1)

    def test_regra_na_secao_errada_falha(self):
        gerado = self.GERADO_OK.replace("## 2. Regras\n- Orçamentos", "- Orçamentos").replace(
            "## 1. Contexto", "## 1. Contexto\n- Orçamentos: pedir 3 propostas; fundo de reserva R$ 1.234,56 até 15/03/2027 (aprovado em 02/02/2026; erro do teste antigo).", 1)
        # a regra de orçamentos existe, mas na seção 1: a seção 2 fica sem ela
        self.assertTrue(any("seção 2" in p for p in self.verificar(gerado, self.EXC)))

    def test_excecao_de_regra_dispensa_so_a_regra_marcada(self):
        sem_log = self.GERADO_OK  # o log ("Registro de edições") nunca esteve no gerado
        self.assertEqual(self.verificar(sem_log, self.EXC), [])
        self.assertTrue(self.verificar(sem_log, {"regras": [], "trechos": []}))  # sem a exceção, o log faltaria

    def test_excecao_de_trecho(self):
        gerado = self.GERADO_OK.replace("; erro do teste antigo", "")
        exc = {"regras": self.EXC["regras"], "trechos": [{"secao": 2, "trecho": "; erro do teste antigo", "motivo": "histórico"}]}
        self.assertEqual(self.verificar(gerado, exc), [])
        self.assertTrue(self.verificar(gerado, self.EXC))  # sem a exceção, o trecho falta

    def test_excecao_velha_falha(self):
        exc = {"regras": self.EXC["regras"], "trechos": [{"secao": 2, "trecho": "texto que não existe", "motivo": "x"}]}
        self.assertTrue(any("EXCEÇÃO VELHA" in p for p in self.verificar(self.GERADO_OK, exc)))

    def test_excecao_resolve_variaveis(self):
        cfg = {"privado": {"gestor": {"nome": "Fulana"}}}
        exc = cf.resolver_variaveis({"regras": [{"secao": 1, "inicio": "{{privado.gestor.nome}} disse"}],
                                     "trechos": [{"secao": 1, "trecho": "de {{privado.gestor.nome}}"}]}, cfg)
        self.assertEqual(exc["regras"][0]["inicio"], "Fulana disse")
        self.assertEqual(exc["trechos"][0]["trecho"], "de Fulana")

    def test_referencia_ao_repositorio_e_detectada(self):
        for t in ("ver core/regras/memoria.md", "conforme apply.md", "ver condominios/x/config.yaml"):
            self.assertTrue(cf.REFERENCIAS_AO_REPOSITORIO.search(t), t)
        self.assertFalse(cf.REFERENCIAS_AO_REPOSITORIO.search("Ler componentes.md na pasta do template no Drive"))


class RegrasLocais(unittest.TestCase):
    def test_bloco_repetido_e_erro(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            (base / "x").mkdir()
            (base / "x/regras-locais.md").write_text("<!-- local: a -->\num\n<!-- local: a -->\ndois\n", encoding="utf-8")
            original = aplicar.CONDOMINIOS
            aplicar.CONDOMINIOS = base
            try:
                with self.assertRaises(aplicar.ErroModelo):
                    aplicar.ler_locais("x")
            finally:
                aplicar.CONDOMINIOS = original

    def test_exemplo_nao_tem_bloco_local_e_usa_o_texto_generico(self):
        cfg = aplicar.carregar_condominio("_exemplo", usar_exemplo_privado=True)
        texto, faltas = aplicar.renderizar_memoria("_exemplo", cfg=cfg)
        self.assertEqual(faltas, [])
        self.assertIn("Residencial Exemplo", texto)
        self.assertIn("Decisões encerradas", texto)  # fallback genérico da seção 1
        self.assertTrue(texto.rstrip().endswith("FIM DO CLAUDE.md"))
        self.assertNotIn("{{", texto)

    def test_modulo_desligado_tira_a_secao(self):
        cfg = aplicar.carregar_condominio("_exemplo", usar_exemplo_privado=True)
        texto, _ = aplicar.renderizar_memoria("_exemplo", cfg=cfg)
        self.assertNotIn("## 11. Material de limpeza", texto)
        self.assertNotIn("## 12. Melhorias", texto)
        self.assertIn("## 9. Manutenção", texto)

    def test_concordancia_de_genero_no_exemplo(self):
        cfg = aplicar.carregar_condominio("_exemplo", usar_exemplo_privado=True)
        texto, _ = aplicar.renderizar_memoria("_exemplo", cfg=cfg)
        self.assertIn("o síndico decide sozinho", texto)
        self.assertNotIn("síndico decide sozinha", texto)

    def test_memoria_nao_cita_arquivo_do_repositorio(self):
        for cid in ("_exemplo", "green-village"):
            cfg = aplicar.carregar_condominio(cid, usar_exemplo_privado=True)
            texto, _ = aplicar.renderizar_memoria(cid, rascunho=True, cfg=cfg)
            self.assertIsNone(cf.REFERENCIAS_AO_REPOSITORIO.search(texto), cid)


@unittest.skipUnless((aplicar.CONDOMINIOS / "green-village/CLAUDE.atual.md").exists()
                     and (aplicar.CONDOMINIOS / "green-village/privado.yaml").exists(),
                     "CLAUDE.atual.md e privado.yaml do Green são locais (fora do Git)")
class GreenVillageReal(unittest.TestCase):
    def test_nenhuma_regra_ativa_se_perde(self):
        self.assertEqual(cf.main(["green-village"]), 0)


if __name__ == "__main__":
    unittest.main()
