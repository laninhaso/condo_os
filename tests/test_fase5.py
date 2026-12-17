"""Fase 5: conciliação ao centavo (OFX e CSV) e download do balancete com portal simulado. Nada toca a rede."""
import os
import tempfile
import unittest
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from condoos import administradora, conciliacao, db, jobs, tarefas
from condoos import config as cfgmod
from condoos.conciliacao import Lancamento, ler_csv, ler_ofx
from condoos.repositorio import Repositorio

D = Decimal
OFX = """OFXHEADER:100
<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>
<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20261203120000<TRNAMT>1.250,00<FITID>A1<MEMO>pagamento
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20261205<TRNAMT>-320.50<FITID>A2<MEMO>conta de luz
<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20261207<TRNAMT>980.00<FITID>A3<MEMO>outro
</BANKTRANLIST><LEDGERBAL><BALAMT>1909.50<DTASOF>20261231</LEDGERBAL></STMTRS></OFX>"""


class Conta(unittest.TestCase):
    def test_ofx_sgml_valores_e_saldo(self):
        banco, saldo = ler_ofx(OFX)
        self.assertEqual([(b.data, b.valor, b.id) for b in banco],
                         [(date(2026, 12, 3), D("1250.00"), "A1"), (date(2026, 12, 5), D("-320.50"), "A2"), (date(2026, 12, 7), D("980.00"), "A3")])
        self.assertEqual(saldo, D("1909.50"))

    def test_csv_com_ponto_e_virgula_e_descricao_ignorada(self):
        itens = ler_csv("Data;Histórico;Valor\n03/12/2026;PIX de alguem;1.250,00\n05/12/2026;Luz;(320,50)\n")
        self.assertEqual([(i.data, i.valor) for i in itens], [(date(2026, 12, 3), D("1250.00")), (date(2026, 12, 5), D("-320.50"))])
        self.assertFalse(any(hasattr(i, "descricao") for i in itens))

    def test_csv_sem_colunas_e_recusado(self):
        with self.assertRaises(conciliacao.ErroExtrato):
            ler_csv("a;b\n1;2\n")

    def test_valor_ilegivel_e_recusado(self):
        with self.assertRaises(conciliacao.ErroExtrato):
            conciliacao.valor("abc")

    def test_tudo_confere_com_tolerancia_de_datas(self):
        banco, _ = ler_ofx(OFX)
        razao = ler_csv("data;valor\n04/12/2026;1250,00\n05/12/2026;-320,50\n07/12/2026;980,00\n")
        r = conciliacao.conciliar(banco, razao)
        self.assertTrue(r.fecha)
        self.assertEqual(r.conciliados, 3)

    def test_diferenca_de_um_centavo_e_apontada(self):
        banco = [Lancamento(date(2026, 12, 3), D("100.00"))]
        razao = [Lancamento(date(2026, 12, 3), D("100.01"))]
        r = conciliacao.conciliar(banco, razao)
        self.assertFalse(r.fecha)
        self.assertEqual((len(r.so_banco), len(r.so_razao), r.diferenca), (1, 1, D("-0.01")))

    def test_fora_da_tolerancia_nao_casa(self):
        r = conciliacao.conciliar([Lancamento(date(2026, 12, 1), D("50"))], [Lancamento(date(2026, 12, 20), D("50"))], 3)
        self.assertEqual(r.conciliados, 0)

    def test_cada_lancamento_casa_uma_vez(self):
        banco = [Lancamento(date(2026, 12, 1), D("50"))]
        razao = [Lancamento(date(2026, 12, 1), D("50")), Lancamento(date(2026, 12, 2), D("50"))]
        r = conciliacao.conciliar(banco, razao)
        self.assertEqual((r.conciliados, len(r.so_razao)), (1, 1))

    def test_id_repetido_no_extrato_e_sinalizado(self):
        b = [Lancamento(date(2026, 12, 1), D("10"), "X"), Lancamento(date(2026, 12, 1), D("10"), "X")]
        self.assertEqual(conciliacao.conciliar(b, b).duplicados_banco, ["X"])

    def test_relatorio_nao_tem_descricao(self):
        banco, saldo = ler_ofx(OFX)
        txt = conciliacao.relatorio(conciliacao.conciliar(banco, [], 3, saldo))
        self.assertIn("NÃO FECHA", txt)
        self.assertNotIn("pagamento", txt)
        self.assertNotIn("conta de luz", txt)


class PaginaFalsa:
    def __init__(self, entrega=True):
        self.passos, self.entrega, self.fechada = [], entrega, False

    def goto(self, url):
        self.passos.append(("goto", url))

    def fill(self, seletor, valor):
        self.passos.append(("fill", seletor))  # o valor digitado não é registrado

    def click(self, seletor):
        self.passos.append(("click", seletor))

    def baixar(self, seletor, destino):
        self.passos.append(("baixar", seletor))
        if self.entrega:
            Path(destino).write_bytes(b"%PDF-sintetico")

    def fechar(self):
        self.fechada = True


PORTAL = {"url": "https://portal.exemplo.org/login", "sel_usuario": "#u", "sel_senha": "#s", "sel_entrar": "#ok",
          "url_balancete": "https://portal.exemplo.org/balancete/{competencia}", "sel_baixar": "#pdf", "cron": "0 7 5 * *"}
COFRE = {"CONDOOS__EXEMPLO_PORTAL_USUARIO": "usuario-sintetico", "CONDOOS__EXEMPLO_PORTAL_SENHA": "senha-sintetica"}


class Portal(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        os.environ["CONDOOS_DATA"] = self.tmp.name
        self.addCleanup(os.environ.pop, "CONDOOS_DATA", None)
        self.cfg = cfgmod.carregar("_exemplo")
        self.cfg.model_extra["administradora"] = {**(self.cfg.model_extra.get("administradora") or {}), "portal": dict(PORTAL)}
        self.cfg.modulos["balancete"] = True

    def test_baixa_com_credencial_do_cofre_e_nao_vaza(self):
        pg = PaginaFalsa()
        arq = administradora.baixar_balancete(self.cfg, "2026-11", pg, ambiente=COFRE, backend=None)
        self.assertTrue(arq.exists())
        self.assertEqual(oct(arq.stat().st_mode & 0o777), "0o600")
        self.assertEqual(pg.passos[4], ("goto", "https://portal.exemplo.org/balancete/2026-11"))
        self.assertNotIn("senha-sintetica", str(pg.passos))

    def test_sem_credencial_ou_config_incompleta_recusa_sem_abrir_o_portal(self):
        pg = PaginaFalsa()
        with self.assertRaises(administradora.ErroPortal):
            administradora.baixar_balancete(self.cfg, "2026-11", pg, ambiente={}, backend=None)
        del self.cfg.model_extra["administradora"]["portal"]["sel_baixar"]
        with self.assertRaises(administradora.ErroPortal):
            administradora.baixar_balancete(self.cfg, "2026-11", pg, ambiente=COFRE, backend=None)
        self.assertEqual(pg.passos, [])

    def test_erro_do_navegador_nao_carrega_dados(self):
        class Quebra(PaginaFalsa):
            def fill(self, seletor, valor):
                raise RuntimeError("campo com senha-sintetica nao achado")
        with self.assertRaises(administradora.ErroPortal) as e:
            administradora.baixar_balancete(self.cfg, "2026-11", Quebra(), ambiente=COFRE, backend=None)
        self.assertNotIn("senha-sintetica", str(e.exception))

    def test_portal_que_nao_entrega_arquivo_falha(self):
        with self.assertRaises(administradora.ErroPortal):
            administradora.baixar_balancete(self.cfg, "2026-11", PaginaFalsa(entrega=False), ambiente=COFRE, backend=None)


class JobBalancete(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        os.environ["CONDOOS_DATA"] = self.tmp.name
        self.addCleanup(os.environ.pop, "CONDOOS_DATA", None)
        for k, v in COFRE.items():
            os.environ[k] = v
            self.addCleanup(os.environ.pop, k, None)
        self.cfg = cfgmod.carregar("_exemplo")
        self.cfg.model_extra["administradora"] = {**(self.cfg.model_extra.get("administradora") or {}), "portal": dict(PORTAL)}
        self.cfg.modulos["balancete"] = True
        self.cfg.aplicacao.situacao = "sombra"
        db.migrar(self.cfg.id)
        self.repo = Repositorio(self.cfg.id)
        self.addCleanup(self.repo.fechar)
        self.pagina = PaginaFalsa()
        original = tarefas.criar_pagina
        tarefas.criar_pagina = lambda ctx: self.pagina
        self.addCleanup(setattr, tarefas, "criar_pagina", original)

    def rodar(self):
        j = jobs.REGISTRO["balancete"]
        agora = datetime(2026, 12, 5, 7, 0, tzinfo=self.cfg.fuso)
        return jobs.executar(self.repo, self.cfg, j, agora, agora)

    def test_baixa_o_mes_anterior_e_nao_repete(self):
        self.assertEqual(self.rodar(), "ok")
        self.assertTrue((cfgmod.pasta_dados(self.cfg.id) / "administradora" / "balancete-2026-11.pdf").exists())
        self.assertTrue(self.pagina.fechada)
        n = len(self.pagina.passos)
        self.assertEqual(self.rodar(), "pulado")
        self.assertEqual(len(self.pagina.passos), n)

    def test_plano_b_arquivo_manual_evita_o_portal(self):
        administradora.arquivo_do_mes(self.cfg.id, "2026-11").write_bytes(b"%PDF-manual")
        self.assertEqual(self.rodar(), "ok")
        self.assertEqual(self.pagina.passos, [])

    def test_rascunho_nunca_abre_o_portal(self):
        self.cfg.aplicacao.situacao = "rascunho"
        self.assertEqual(self.rodar(), "ok")
        self.assertEqual(self.pagina.passos, [])

    def test_modulo_desligado_nao_agenda(self):
        self.cfg.modulos["balancete"] = False
        self.assertIsNone(jobs.REGISTRO["balancete"].agenda(self.cfg))

    def test_falha_do_portal_deixa_erro_para_tentar_de_novo(self):
        self.pagina = PaginaFalsa(entrega=False)
        self.assertEqual(self.rodar(), "erro")


if __name__ == "__main__":
    unittest.main()
