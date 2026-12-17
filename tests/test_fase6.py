"""Fase 6 (0.10.0): vitrine da gestão e JSON v4 do painel, montados do banco sem LLM."""
import json
import os
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from condoos import config as cfgmod
from condoos import db, painel, vitrine
from condoos.modelos import Contrato, Inadimplencia, ManutencaoHistorico, ManutencaoItem, Pendencia
from condoos.repositorio import Repositorio

HOJE = date(2026, 12, 14)
TEL = "(11) 9" + "8888-7777"  # montado em partes para a varredura não confundir com dado real
FIX = Path(__file__).parent / "fixtures" / "semana_v4_sintetica.json"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        os.environ["CONDOOS_DATA"] = self.tmp.name
        self.addCleanup(os.environ.pop, "CONDOOS_DATA", None)
        self.cfg = cfgmod.carregar("_exemplo")
        db.migrar(self.cfg.id)
        self.repo = Repositorio(self.cfg.id)
        self.addCleanup(self.repo.fechar)
        with self.repo.escrita("teste") as w:
            w.upsert(Pendencia, {"codigo": "M1"}, {"processo": "Manutenção", "assunto": "Portão", "status": "Aberto",
                                                  "proxima_acao": "Marcar a visita do técnico do portão", "aberto_em": date(2026, 12, 8),
                                                  "historico": "10/12/2026: M1: pedido de data enviado ao técnico (fonte: e-mail 10/12); 01/11/2026: antigo"})
            w.upsert(Pendencia, {"codigo": "C1"}, {"processo": "Contratos", "assunto": "Seguro", "status": "Resolvido",
                                                  "atualizado_em": date(2026, 12, 12), "aberto_em": date(2026, 12, 8),
                                                  "historico": "12/12/2026: seguro renovado, contato " + TEL})
            w.upsert(Pendencia, {"codigo": "M2"}, {"processo": "Manutenção", "assunto": "Bomba", "status": "Aberto",
                                                  "situacao_atual": "Orçamentos pedidos a 3 empresas", "aberto_em": date(2026, 12, 9)})
            w.upsert(Pendencia, {"codigo": "O1"}, {"processo": "Atenção", "assunto": "Multa", "status": "Em espera", "aberto_em": date(2026, 12, 9)})
            w.upsert(ManutencaoItem, {"grupo": "Portões", "item": "a manutenção do portão"},
                     {"situacao": "Vencido", "proxima_data": date(2026, 12, 3), "telefone": "98888-7777"})
            w.upsert(Contrato, {"o_que": "seguro", "prestador": "Seguradora"}, {"situacao": "Vence em breve", "data_limite_aviso": date(2026, 12, 20)})
            for d, g, s, v in ((date(2026, 12, 11), "Elevadores", "troca de cabo", "500.00"), (date(2026, 3, 1), "Seguro", "apólice", "9000"),
                               (date(2026, 5, 1), "Elevadores", "mensalidade", "800"), (date(2025, 5, 1), "Bombas", "reparo", "300")):
                w.upsert(ManutencaoHistorico, {"data": d, "grupo": g, "servico": s}, {"item": g, "valor": Decimal(v)})
            w.upsert(Inadimplencia, {"unidade": "101", "competencia": "2026-09"},
                     {"valor": Decimal("400.00"), "ref_data": date(2026, 12, 10), "vencimento": date(2026, 9, 10), "dias_atraso": 91})


class TestVitrine(Base):
    def dados(self, **kw):
        fin = vitrine.Financeiro(mes="novembro de 2026", receitas=Decimal("50000"), despesas=Decimal("47500.50"),
                                 fundo_valor=Decimal("10000"), fundo_data="30/11/2026")
        return vitrine.montar_dados(self.repo, self.cfg, HOJE, fin, painel_url="https://painel.exemplo.com", desde=date(2026, 12, 8), **kw)

    def test_numeros(self):
        d = self.dados()
        valores = {k.rotulo: k.valor for k in d.kpis}
        self.assertEqual(valores["Concluídos no mês"], "1")
        self.assertEqual(valores["Em andamento"], "2")
        self.assertEqual(valores["Resultado de novembro de 2026"], "Superávit de R$ 2.499,50")
        self.assertEqual(d.barra[:2], (1, 4))
        self.assertIn("1 em espera", d.barra[2])

    def test_feitos_da_semana_sem_codigo_nem_telefone(self):
        itens = [i.t for g in self.dados().feitos for i in g.itens]
        self.assertIn("Pedido de data enviado ao técnico", itens)
        self.assertTrue(any("troca de cabo" in t for t in itens))
        self.assertFalse(any("antigo" in t for t in itens))
        self.assertFalse(any("98888" in t for t in itens))

    def test_manutencao_do_ano_sem_seguro_nem_mensalidade(self):
        tab = self.dados().tabelas[0]
        self.assertIn("1 serviço", tab.sub)
        self.assertEqual(tab.linhas[-1][1], "R$ 500,00")

    def test_inadimplencia_anonima(self):
        fin = self.dados().tabelas[1]
        linhas = {linha[0]: linha[1] for linha in fin.linhas}
        self.assertEqual(linhas["Dívidas antigas (mais de 45 dias)"], "R$ 400,00")
        self.assertNotIn("101", json.dumps(self.dados().model_dump(), ensure_ascii=False))

    def test_html_e_texto(self):
        d = self.dados(voce_sabia=vitrine.VoceSabia(texto="A garantia do cabo vale até 2027.", fonte="Histórico da manutenção"))
        h = vitrine.html(d, self.cfg)
        self.assertIn("#1f3a5f", h)  # paleta da config
        self.assertIn("Você sabia?", h)
        self.assertIn("https://painel.exemplo.com", h)
        self.assertNotIn("<script", h)
        self.assertIn("FEITO NESTA SEMANA", vitrine.texto(d))

    def test_sem_financeiro_mostra_lacuna(self):
        d = vitrine.montar_dados(self.repo, self.cfg, HOJE)
        self.assertEqual({k.rotulo: k.valor for k in d.kpis}["Fundo de reserva"], "—")


class TestPainel(Base):
    def test_fixture_valida(self):
        sem = painel.validar(FIX.read_text(encoding="utf-8"))
        self.assertEqual(len(sem.acoes), 2)

    def test_recusa_selo_seccao_e_mensagem_inexistentes(self):
        dados = json.loads(FIX.read_text(encoding="utf-8"))
        dados["itens"]["M1"]["status"] = ["urgente"]
        dados["mostrar"]["financas"] = ["X"]
        dados["acoes"][0]["msgs"] = ["NAO_EXISTE"]
        with self.assertRaises(ValueError) as e:
            painel.validar(dados)
        for trecho in ("urgente", "financas", "NAO_EXISTE"):
            self.assertIn(trecho, str(e.exception))

    def test_recusa_excesso_e_whatsapp_invalido(self):
        dados = json.loads(FIX.read_text(encoding="utf-8"))
        dados["acoes"] *= 2
        with self.assertRaises(ValueError):
            painel.validar(dados)
        dados = json.loads(FIX.read_text(encoding="utf-8"))
        dados["itens"]["Elevadores"]["msgs"][0]["para"] = "+55 11 9000"
        with self.assertRaises(ValueError):
            painel.validar(dados)

    def test_montar_semana_por_regras(self):
        sem = painel.montar_semana(self.repo, self.cfg, HOJE, "condominio@exemplo.com")
        self.assertEqual(sem.semana, "14/12 a 20/12")
        self.assertLessEqual(len(sem.acoes), 3)
        self.assertEqual(sem.acoes[0].cod, "Portões")  # vencido vem antes do contrato
        self.assertIn("Portões", sem.mostrar["manutencao"])
        self.assertIn("M2", sem.mostrar["orcamentos"])  # orçamentos pedidos
        whats = [m for m in sem.msgs.values() if m.canal == "whatsapp"]
        self.assertEqual(whats[0].para, "11988887777")  # DDD padrão da config
        painel.validar(painel.para_json(sem))

    def test_csv_ida_e_volta(self):
        texto = "x" * 95_000 + "çã\"," + "y"
        csv_txt = painel.para_csv(texto)
        self.assertEqual(len(csv_txt.splitlines()), 3)
        self.assertEqual(painel.de_csv(csv_txt), texto)


if __name__ == "__main__":
    unittest.main()
