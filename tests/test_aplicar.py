import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ferramentas"))
import aplicar  # noqa: E402


def rend(texto, cfg, rascunho=False):
    faltas = []
    return aplicar.renderizar_texto(texto, cfg, faltas, rascunho), faltas


class Motor(unittest.TestCase):
    def test_variavel_e_lista(self):
        out, f = rend("{{a.b}} / {{l}}", {"a": {"b": "x"}, "l": ["um", "dois"]})
        self.assertEqual(out, "x / um, dois")
        self.assertEqual(f, [])

    def test_falta_estrita_e_rascunho(self):
        out, f = rend("[{{x.y}}]", {})
        self.assertEqual(out, "[{{x.y}}]")
        self.assertEqual(f, ["x.y"])
        out, _ = rend("[{{x.y}}]", {}, rascunho=True)
        self.assertEqual(out, "[— (preencher x.y)]")

    def test_se_senao(self):
        t = "{{#se m.a}}SIM{{senao}}NAO{{/se}}"
        self.assertEqual(rend(t, {"m": {"a": True}})[0], "SIM")
        self.assertEqual(rend(t, {"m": {"a": False}})[0], "NAO")
        self.assertEqual(rend("{{#se v}}x{{/se}}", {"v": ""})[0], "")

    def test_cada_aninhado(self):
        cfg = {"q": [{"t": "A", "r": "1"}, {"t": "B", "r": "2"}], "n": "N"}
        out, f = rend("{{#cada q}}{{item.t}}={{item.r}}({{n}});{{/cada}}", cfg)
        self.assertEqual(out, "A=1(N);B=2(N);")
        self.assertEqual(f, [])

    def test_bloco_mal_formado(self):
        with self.assertRaises(aplicar.ErroModelo):
            aplicar.analisar("{{#se a}}sem fim")
        with self.assertRaises(aplicar.ErroModelo):
            aplicar.analisar("{{/cada}}")

    def test_variaveis_usadas_ignora_item(self):
        usadas = aplicar.variaveis_usadas("{{#cada l}}{{item.x}}{{/cada}}{{a}}{{#se b}}{{c}}{{/se}}")
        self.assertEqual(usadas, {"l", "a", "b", "c"})


class Condominios(unittest.TestCase):
    def test_validacao_completa(self):
        erros = aplicar.validar_documentacao()
        for cid in aplicar.listar_condominios():
            erros += aplicar.validar_condominio(cid)
        self.assertEqual(erros, [])

    def test_varredura_limpa(self):
        self.assertEqual(aplicar.varrer(), [])

    def test_exemplo_renderiza_sem_lacunas(self):
        cfg = aplicar.carregar_condominio("_exemplo", usar_exemplo_privado=True)
        with tempfile.TemporaryDirectory() as d:
            faltas = aplicar.renderizar("_exemplo", Path(d), cfg=cfg)
            self.assertEqual(faltas, {})
            email = (Path(d) / "prompts/email-semanal.md").read_text(encoding="utf-8")
            self.assertIn("Residencial Exemplo", email)
            self.assertNotIn("{{", email)
            # módulos desligados no _exemplo somem do texto
            self.assertNotIn("MATERIAL DE LIMPEZA", email)
            self.assertNotIn("MELHORIAS E EVENTOS", email)
            self.assertIn("o síndico", email)
            self.assertTrue((Path(d) / "memoria/CLAUDE.md").exists())

    def test_green_village_so_falta_privado(self):
        cfg = aplicar.carregar_condominio("green-village")
        cfg["privado"] = {}
        with tempfile.TemporaryDirectory() as d:
            faltas = aplicar.renderizar("green-village", Path(d), rascunho=True, cfg=cfg)
            nao_privadas = {v for vs in faltas.values() for v in vs if not v.startswith("privado.")}
            self.assertEqual(nao_privadas, set())
            email = (Path(d) / "prompts/email-semanal.md").read_text(encoding="utf-8")
            self.assertIn("Ed. Green Village", email)
            self.assertIn("da síndica", email)
            self.assertNotIn("de a síndica", email)
            self.assertIn("MATERIAL DE LIMPEZA", email)

    def test_core_sem_dados_do_condominio(self):
        termos = aplicar.termos_exclusivos()
        self.assertIn("Green Village", termos)
        for p in aplicar.CORE.rglob("*"):
            if p.is_file():
                texto = p.read_text(encoding="utf-8", errors="ignore").lower()
                for t in termos:
                    self.assertNotIn(t.lower(), texto, f"{t} em {p}")


class Seguranca(unittest.TestCase):
    def test_padroes(self):
        # valores inventados, montados aqui para a varredura do repositório não acusar este arquivo
        P = aplicar.PADROES_PROIBIDOS
        self.assertTrue(P["CPF"].search("cpf " + "000.000." + "000-00"))
        self.assertTrue(P["e-mail"].search("fulano" + "@" + "provedor.com"))
        self.assertFalse(P["e-mail"].search("ana@exemplo.com"))
        self.assertTrue(P["id do Google"].search("id " + "1Abc" * 8))
        self.assertFalse(P["id do Google"].search("core/prompts/plano-b-site-administradora.md"))
        self.assertTrue(P["telefone"].search("(00) " + "0000-0000"))
        self.assertTrue(P["tarefa agendada"].search("trig" + "_0ABCDEFGHIJKL"))

    def test_config_com_segredo_ou_email_e_rejeitada(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            shutil.copytree(aplicar.CONDOMINIOS / "_exemplo", base / "_exemplo")
            cfg = base / "_exemplo/config.yaml"
            cfg.write_text(cfg.read_text(encoding="utf-8") + "\ncpf: \"123\"\ncontato: \"alguem" + "@" + "provedor.com\"\n",
                           encoding="utf-8")
            original = aplicar.CONDOMINIOS
            aplicar.CONDOMINIOS = base
            try:
                erros = aplicar.validar_condominio("_exemplo")
            finally:
                aplicar.CONDOMINIOS = original
            self.assertTrue(any("parece segredo" in e for e in erros), erros)
            self.assertTrue(any("e-mail encontrado" in e for e in erros), erros)

    def test_privado_ignorado_pelo_git(self):
        gi = (RAIZ / ".gitignore").read_text()
        self.assertIn("condominios/*/privado.yaml", gi)
        self.assertIn("saida/", gi)
        self.assertIn(".env", gi)


if __name__ == "__main__":
    unittest.main()
