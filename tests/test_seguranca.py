"""P0: estados da instância, prontidão, permissões, pasta sincronizada, cofre e varredura de segredos."""
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "ferramentas"))

import aplicar  # noqa: E402
from condoos import cli, cofre, config, jobs, seguranca  # noqa: E402
from condoos.repositorio import Repositorio  # noqa: E402


def copiar_condominio(destino: Path, cid="_exemplo", novo="teste-p0") -> Path:
    """Cópia do _exemplo como condomínio 'real' (id sem '_'), com privado.yaml sintético preenchido."""
    pasta = destino / novo
    shutil.copytree(RAIZ / "condominios" / cid, pasta)
    txt = (pasta / "config.yaml").read_text().replace("id: _exemplo", f"id: {novo}")
    (pasta / "config.yaml").write_text(txt)
    return pasta


class AmbienteFalso:
    """Redireciona condominios/ e data/ para uma pasta temporária."""

    def __enter__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        (self.raiz / "condominios").mkdir()
        (self.raiz / "data").mkdir()
        self.pasta = copiar_condominio(self.raiz / "condominios")
        self.patches = [mock.patch.dict(os.environ, {"CONDOOS_CONDOMINIOS": str(self.raiz / "condominios"),
                                                      "CONDOOS_DATA": str(self.raiz / "data")}),
                        mock.patch.object(aplicar, "CONDOMINIOS", self.raiz / "condominios")]
        for p in self.patches:
            p.start()
        return self

    def __exit__(self, *a):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def privado_real(self, valor_id="A1b2C3d4" + "E5f6G7h8I9j0K1l2"):
        """privado.yaml com valores 'reais' (nenhum parece exemplo)."""
        import yaml
        ex = yaml.safe_load((self.pasta / "privado.exemplo.yaml").read_text())

        def troca(d, caminho=""):
            for k, v in d.items():
                if isinstance(v, dict):
                    troca(v, f"{caminho}{k}.")
                elif k.endswith("email"):
                    d[k] = "pessoa@" + "teste-condominio.org"
                elif k.endswith("_id"):
                    d[k] = valor_id
                else:
                    d[k] = "valor-real-sintetico"
        troca(ex)
        arq = self.pasta / "privado.yaml"
        arq.write_text(yaml.safe_dump(ex, allow_unicode=True))
        arq.chmod(0o600)
        return arq


class Estados(unittest.TestCase):
    def test_estado_invalido_e_recusado(self):
        with AmbienteFalso() as amb:
            arq = amb.pasta / "config.yaml"
            arq.write_text(arq.read_text().replace('situacao: "rascunho"', 'situacao: "exemplo sintético"'))
            with self.assertRaises(ValueError):
                config.carregar("teste-p0")
            self.assertTrue(any("situacao" in e for e in aplicar.validar_condominio("teste-p0")))

    def test_exigir_producao(self):
        with self.assertRaisesRegex(seguranca.ErroEstado, "producao"):
            seguranca.exigir_producao("sombra", "enviar e-mail")
        seguranca.exigir_producao("producao", "enviar e-mail")

    def test_job_que_envia_falha_em_sombra_com_mensagem_clara(self):
        with AmbienteFalso() as amb:
            amb.privado_real()
            cfg = config.carregar("teste-p0")
            cfg.aplicacao.situacao = "sombra"

            @jobs.job("teste-envio")
            def _envio(ctx):
                ctx.exigir_producao("enviar e-mail real")
                return {"enviado": True}
            try:
                from condoos import db
                db.migrar(cfg.id)
                repo = Repositorio(cfg.id)
                from datetime import datetime
                agora = datetime(2026, 1, 5, 9, 0, tzinfo=cfg.fuso)
                self.assertEqual(jobs.executar(repo, cfg, jobs.REGISTRO["teste-envio"], agora, agora), "erro")
                with repo.leitura() as s:
                    from condoos.modelos import JobRun
                    erro = s.query(JobRun).filter_by(job="teste-envio").one().erro
                self.assertIn("só é permitido em instância em 'producao'", erro)
                cfg.aplicacao.situacao = "producao"
                self.assertEqual(jobs.executar(repo, cfg, jobs.REGISTRO["teste-envio"], agora, agora, forcar=True), "ok")
                repo.fechar()
            finally:
                jobs.REGISTRO.pop("teste-envio", None)

    def test_promover_exige_prontidao_e_grava_estado(self):
        with AmbienteFalso() as amb:
            cfg = config.carregar("teste-p0")
            args = cli.argparse.Namespace(cmd="promover", condominio="teste-p0", para=None)
            with mock.patch("builtins.print"):
                self.assertEqual(cli._comando_seguranca(args, cfg), 1)  # sem privado.yaml
            self.assertIn('situacao: "rascunho"', (amb.pasta / "config.yaml").read_text())
            amb.privado_real()
            with mock.patch("builtins.print"):
                self.assertEqual(cli._comando_seguranca(args, config.carregar("teste-p0")), 0)
            self.assertIn('situacao: "sombra"', (amb.pasta / "config.yaml").read_text())
            self.assertEqual(config.carregar("teste-p0").estado, "sombra")


class Prontidao(unittest.TestCase):
    def test_exemplo_aprova(self):
        self.assertEqual(aplicar.prontidao("_exemplo"), [])

    def test_sem_privado_reprova(self):
        with AmbienteFalso():
            self.assertTrue(any("privado.yaml não existe" in p for p in aplicar.prontidao("teste-p0")))

    def test_valor_de_exemplo_reprova(self):
        with AmbienteFalso() as amb:
            shutil.copy(amb.pasta / "privado.exemplo.yaml", amb.pasta / "privado.yaml")
            (amb.pasta / "privado.yaml").chmod(0o600)
            self.assertTrue(any("valor de exemplo" in p for p in aplicar.prontidao("teste-p0")))

    def test_valor_em_branco_reprova(self):
        with AmbienteFalso() as amb:
            arq = amb.privado_real()
            import yaml
            d = yaml.safe_load(arq.read_text())
            d["gestor"]["nome"] = ""
            arq.write_text(yaml.safe_dump(d, allow_unicode=True))
            arq.chmod(0o600)
            self.assertTrue(any("'gestor.nome' está em branco" in p for p in aplicar.prontidao("teste-p0")))

    def test_formato_de_id_e_email(self):
        with AmbienteFalso() as amb:
            amb.privado_real(valor_id="curto")
            probs = aplicar.prontidao("teste-p0")
            self.assertTrue(any("não parece um id do Google" in p for p in probs))

    def test_condominio_completo_aprova(self):
        with AmbienteFalso() as amb:
            amb.privado_real()
            self.assertEqual(aplicar.prontidao("teste-p0"), [])

    @unittest.skipUnless(os.name == "posix", "permissões POSIX")
    def test_permissao_frouxa_reprova_e_corrige(self):
        with AmbienteFalso() as amb:
            arq = amb.privado_real()
            arq.chmod(0o644)
            self.assertTrue(any("permissão 644" in p for p in aplicar.prontidao("teste-p0")))
            self.assertTrue(any("permissão 644" in e for e in aplicar.validar_condominio("teste-p0")))
            corrigidos = seguranca.corrigir_permissoes(amb.pasta, config.pasta_dados("teste-p0"))
            self.assertIn(arq, corrigidos)
            self.assertEqual(stat.S_IMODE(arq.stat().st_mode), 0o600)
            self.assertEqual(aplicar.prontidao("teste-p0"), [])

    @unittest.skipUnless(os.name == "posix", "permissões POSIX")
    def test_pasta_de_dados_frouxa(self):
        with AmbienteFalso() as amb:
            amb.privado_real()
            dados = config.pasta_dados("teste-p0")
            dados.mkdir()
            dados.chmod(0o755)
            (dados / "condo.db").write_text("x")
            (dados / "condo.db").chmod(0o644)
            self.assertEqual(len(seguranca.verificar_permissoes(amb.pasta, dados)), 2)
            seguranca.corrigir_permissoes(amb.pasta, dados)
            self.assertEqual(seguranca.verificar_permissoes(amb.pasta, dados), [])


class PastaSincronizada(unittest.TestCase):
    def test_caminhos_sincronizados_sao_detectados(self):
        for caminho in ("/Users/a/Library/Mobile Documents/com~apple~CloudDocs/condoos",
                        "/Users/a/Library/CloudStorage/OneDrive-Pessoal/condoos",
                        "/home/a/Dropbox/condoos", "C:/Users/a/OneDrive/condoos", "/Users/a/Google Drive/condoos"):
            self.assertIsNotNone(seguranca.caminho_sincronizado(Path(caminho)), caminho)

    def test_caminhos_normais_passam(self):
        for caminho in ("/Users/a/condo_os/data", "/home/a/.local/share/condoos", "/var/lib/condoos"):
            self.assertIsNone(seguranca.caminho_sincronizado(Path(caminho)), caminho)

    def test_prontidao_reprova_dados_em_pasta_sincronizada(self):
        with AmbienteFalso() as amb:
            amb.privado_real()
            sincronizada = amb.raiz / "Dropbox" / "data"
            with mock.patch.dict(os.environ, {"CONDOOS_DATA": str(sincronizada)}):
                self.assertTrue(any("pasta sincronizada" in p for p in aplicar.prontidao("teste-p0")))

    def test_producao_recusa_e_outros_estados_so_avisam(self):
        with AmbienteFalso() as amb:
            amb.privado_real()
            sincronizada = amb.raiz / "OneDrive" / "data"
            with mock.patch.dict(os.environ, {"CONDOOS_DATA": str(sincronizada)}):
                cfg = config.carregar("teste-p0")
                with mock.patch("sys.stderr"):
                    cli._alertar_pasta_sincronizada(cfg)  # rascunho: só avisa
                cfg.aplicacao.situacao = "producao"
                with self.assertRaisesRegex(ValueError, "recusado em produção"):
                    cli._alertar_pasta_sincronizada(cfg)


class FalsoCofre:
    def __init__(self):
        self.itens = {}

    def ler(self, servico, conta):
        return self.itens.get((servico, conta))

    def gravar(self, servico, conta, valor):
        self.itens[(servico, conta)] = valor


class Cofre(unittest.TestCase):
    def test_variavel_de_ambiente_tem_prioridade(self):
        b = FalsoCofre()
        b.gravar("condoos:green", "gmail", "do-cofre")
        self.assertEqual(cofre.obter("green", "gmail", {"CONDOOS_GREEN_GMAIL": "do-ambiente"}, b), "do-ambiente")
        self.assertEqual(cofre.obter("green", "gmail", {}, b), "do-cofre")
        self.assertIsNone(cofre.obter("green", "outro", {}, b))

    def test_guardar_e_ler(self):
        b = FalsoCofre()
        cofre.guardar("yellow-village", "telegram_bot", "valor-sintetico", b)
        self.assertEqual(cofre.obter("yellow-village", "telegram_bot", {}, b), "valor-sintetico")
        self.assertEqual(cofre.nome_variavel("yellow-village", "telegram_bot"), "CONDOOS_YELLOW_VILLAGE_TELEGRAM_BOT")

    def test_valor_vazio_e_recusado(self):
        with self.assertRaises(ValueError):
            cofre.guardar("x", "y", "", FalsoCofre())

    def test_keychain_nao_poe_o_valor_na_linha_de_comando(self):
        chamadas = []

        def falso(cmd, **kw):
            chamadas.append((cmd, kw.get("input")))
            return subprocess.CompletedProcess(cmd, 0, "", "")
        with mock.patch("subprocess.run", falso):
            cofre.Keychain().gravar("condoos:x", "tok", "segredo-sintetico")
        cmd, entrada = chamadas[0]
        self.assertNotIn("segredo-sintetico", " ".join(cmd))
        self.assertIn("segredo-sintetico", entrada)
        with self.assertRaises(ValueError):
            cofre.Keychain().gravar("condoos:x", "tok", 'com"aspas')


class VarreduraDeSegredos(unittest.TestCase):
    def varrer_arquivo(self, nome: str, conteudo: str):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "core").mkdir()
            alvo = raiz / nome
            alvo.parent.mkdir(parents=True, exist_ok=True)
            alvo.write_text(conteudo)
            with mock.patch.object(aplicar, "RAIZ", raiz), mock.patch.object(aplicar, "arquivos_versionados", lambda: [alvo]), \
                    mock.patch.object(aplicar, "termos_exclusivos", lambda: []):
                return aplicar.varrer()

    def test_tokens_falsos_sao_recusados(self):
        casos = {
            "bot do Telegram": "bot = 1234567890:AAH" + "a" * 32,
            "token OAuth do Google": "ya29." + "a" * 40,
            "token do GitHub": "ghp_" + "a" * 36,
            "chave privada": "-----BEGIN RSA " + "PRIVATE KEY-----",
            "chave de API": "chave = sk-" + "a" * 40,
        }
        for nome, linha in casos.items():
            probs = self.varrer_arquivo("core/x.md", linha + "\n")
            self.assertTrue(any(nome in p for p in probs), (nome, probs))

    def test_arquivos_proibidos_sao_recusados(self):
        for nome in (".env", "condominios/x/privado.yaml", "data/x/condo.db", "audio/relato.ogg", "token.json", "chave.pem"):
            probs = self.varrer_arquivo(nome, "nada")
            self.assertTrue(any("não pode entrar no Git" in p for p in probs), (nome, probs))

    def test_exemplos_de_env_sao_permitidos(self):
        self.assertEqual(self.varrer_arquivo(".env.example", "CONDOOS_X=\n"), [])

    def test_texto_comum_passa(self):
        self.assertEqual(self.varrer_arquivo("core/x.md", "A reunião é às 19:00 no salão.\n"), [])


if __name__ == "__main__":
    unittest.main()
