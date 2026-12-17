"""Convite de autorização do Gmail: a síndica só clica e devolve um endereço; o operador conclui."""
import base64
import hashlib
import json
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "tests"))

from test_fase1 import FalsoHttp  # noqa: E402
from test_seguranca import AmbienteFalso, FalsoCofre  # noqa: E402

from condoos import config, gmail, onboarding  # noqa: E402


def cenario(amb, conta="condo@exemplo.com"):
    amb.privado_real()
    import yaml
    arq = amb.pasta / "privado.yaml"
    d = yaml.safe_load(arq.read_text())
    d["conta"]["email_condominio"] = conta
    arq.write_text(yaml.safe_dump(d, allow_unicode=True))
    arq.chmod(0o600)
    cofre_falso = FalsoCofre()
    onboarding.guardar_app_operador("id-do-app", "segredo-do-app", cofre_falso)
    return config.carregar("teste-p0"), cofre_falso


class Convite(unittest.TestCase):
    def test_pkce_s256(self):
        verifier, challenge = gmail.gerar_pkce()
        esperado = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        self.assertEqual(challenge, esperado)
        self.assertNotIn(verifier, challenge)

    def test_link_e_mensagem(self):
        with AmbienteFalso() as amb:
            cfg, cofre_falso = cenario(amb)
            link, msg = onboarding.criar_convite(cfg, ambiente={}, backend=cofre_falso)
            q = urllib.parse.parse_qs(urllib.parse.urlparse(link).query)
            self.assertEqual(q["code_challenge_method"], ["S256"])
            self.assertEqual(q["login_hint"], ["condo@exemplo.com"])
            self.assertEqual(q["scope"], [gmail.ESCOPO])
            self.assertIn(link, msg)
            self.assertIn("Nunca peço a sua senha", msg)
            self.assertNotIn("segredo-do-app", link + msg)  # o secret nunca vai para a síndica

    def test_sem_app_do_operador_da_erro_claro(self):
        with AmbienteFalso() as amb:
            amb.privado_real()
            with self.assertRaisesRegex(gmail.ErroGmail, "gmail-operador"):
                onboarding.criar_convite(config.carregar("teste-p0"), ambiente={}, backend=FalsoCofre())

    def conclusao(self, amb, conta_devolvida="condo@exemplo.com"):
        cfg, cofre_falso = cenario(amb)
        link, _ = onboarding.criar_convite(cfg, ambiente={}, backend=cofre_falso)
        state = urllib.parse.parse_qs(urllib.parse.urlparse(link).query)["state"][0]
        http = FalsoHttp({"oauth2.googleapis.com/token": {"refresh_token": "RT", "access_token": "AT"},
                          "/profile": {"emailAddress": conta_devolvida}})
        return cfg, cofre_falso, state, http

    def test_conclui_guarda_o_token_e_apaga_o_convite(self):
        with AmbienteFalso() as amb:
            cfg, cofre_falso, state, http = self.conclusao(amb)
            colado = f"http://127.0.0.1:8765/?state={state}&code=4%2F0AbCdEf&scope=x"
            self.assertEqual(onboarding.concluir_convite(cfg, colado, http, {}, cofre_falso), "condo@exemplo.com")
            self.assertEqual(cofre_falso.ler("condoos:teste-p0", "gmail_refresh_token"), "RT")
            troca = next(c for c in http.chamadas if "oauth2" in c[1] and b"authorization_code" in c[2])
            self.assertIn(b"code_verifier=", troca[2])  # PKCE enviado na troca
            self.assertFalse((config.pasta_dados("teste-p0") / "convite-gmail.json").exists())

    def test_conta_errada_nao_e_guardada(self):
        with AmbienteFalso() as amb:
            cfg, cofre_falso, state, http = self.conclusao(amb, conta_devolvida="outra@exemplo.com")
            with self.assertRaisesRegex(gmail.ErroGmail, "nada foi guardado"):
                onboarding.concluir_convite(cfg, f"http://127.0.0.1:8765/?state={state}&code=ABC", http, {}, cofre_falso)
            self.assertIsNone(cofre_falso.ler("condoos:teste-p0", "gmail_refresh_token"))

    def test_endereco_de_outro_convite_e_recusado(self):
        with AmbienteFalso() as amb:
            cfg, cofre_falso, state, http = self.conclusao(amb)
            with self.assertRaisesRegex(gmail.ErroGmail, "não é deste convite"):
                onboarding.concluir_convite(cfg, "http://127.0.0.1:8765/?state=outro&code=ABC", http, {}, cofre_falso)

    def test_autorizacao_negada(self):
        with self.assertRaisesRegex(gmail.ErroGmail, "negada"):
            gmail.extrair_codigo("http://127.0.0.1:8765/?error=access_denied")

    def test_convite_expirado_e_sem_convite(self):
        with AmbienteFalso() as amb:
            cfg, cofre_falso, state, http = self.conclusao(amb)
            with self.assertRaisesRegex(gmail.ErroGmail, "mais de 24 horas"):
                onboarding.concluir_convite(cfg, f"?state={state}&code=ABC", http, {}, cofre_falso, agora=lambda: 9e12)
        with AmbienteFalso() as amb:
            amb.privado_real()
            with self.assertRaisesRegex(gmail.ErroGmail, "convite pendente"):
                onboarding.concluir_convite(config.carregar("teste-p0"), "x", None, {}, FalsoCofre())

    def test_aceita_so_o_codigo_e_endereco_com_aspas(self):
        self.assertEqual(gmail.extrair_codigo("4/0AbCdEfGhIjKlMnOpQrSt"), "4/0AbCdEfGhIjKlMnOpQrSt")
        self.assertEqual(gmail.extrair_codigo('"http://127.0.0.1:8765/?code=ABC&state=s"', "s"), "ABC")

    def test_arquivo_do_convite_so_do_dono(self):
        with AmbienteFalso() as amb:
            cfg, cofre_falso = cenario(amb)
            onboarding.criar_convite(cfg, ambiente={}, backend=cofre_falso)
            arq = config.pasta_dados("teste-p0") / "convite-gmail.json"
            self.assertEqual(arq.stat().st_mode & 0o077, 0)
            self.assertIn("verifier", json.loads(arq.read_text()))
            with tempfile.TemporaryDirectory():
                pass


if __name__ == "__main__":
    unittest.main()
