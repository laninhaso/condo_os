"""Fase 1: vencimentos, inadimplência por PDF (sem nomes), e-mail semanal (mesmo caminho em teste e produção) e Gmail."""
import base64
import json
import sys
import unittest
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "tests"))

from test_seguranca import AmbienteFalso  # noqa: E402

from condoos import cofre, config, db, email_semanal, gmail, inadimplencia, jobs, modelos, tarefas, vencimentos  # noqa: E402
from condoos.repositorio import Repositorio  # noqa: E402

PDF = RAIZ / "tests" / "fixtures" / "unidades_em_debito_sintetico.pdf"
HOJE = date(2026, 12, 11)


class Datas(unittest.TestCase):
    def test_somar_meses_nunca_estoura(self):
        self.assertEqual(vencimentos.somar_meses(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(vencimentos.somar_meses(date(2027, 1, 31), 1), date(2027, 2, 28))
        self.assertEqual(vencimentos.somar_meses(date(2028, 1, 31), 1), date(2028, 2, 29))  # bissexto
        self.assertEqual(vencimentos.somar_meses(date(2026, 11, 30), 3), date(2027, 2, 28))  # virada de ano
        self.assertEqual(vencimentos.somar_meses(date(2026, 12, 31), 12), date(2027, 12, 31))
        self.assertEqual(vencimentos.somar_meses(date(2026, 3, 15), -3), date(2025, 12, 15))

    def test_data_limite_do_aviso(self):
        self.assertEqual(vencimentos.data_limite_aviso(date(2027, 3, 1), 90), date(2026, 12, 1))
        self.assertEqual(vencimentos.data_limite_aviso(date(2028, 3, 1), 1), date(2028, 2, 29))
        self.assertIsNone(vencimentos.data_limite_aviso(None, 30))
        self.assertIsNone(vencimentos.data_limite_aviso(date(2027, 1, 1), None))

    def test_situacao_de_manutencao(self):
        s = vencimentos.situacao_manutencao
        self.assertEqual(s(None, HOJE, 30), "Sem registro")
        self.assertEqual(s(date(2026, 12, 10), HOJE, 30), "Vencido")
        self.assertEqual(s(HOJE, HOJE, 30), "Vence em breve")  # vence hoje ainda não venceu
        self.assertEqual(s(date(2027, 1, 10), HOJE, 30), "Vence em breve")
        self.assertEqual(s(date(2027, 1, 11), HOJE, 30), "Em dia")
        self.assertEqual(s(date(2027, 1, 11), HOJE, 30, avisar_dias=60), "Vence em breve")  # o item manda no seu aviso

    def test_situacao_de_contrato(self):
        s = vencimentos.situacao_contrato
        self.assertEqual(s(date(2026, 12, 1), None, HOJE, 60), "Vencido")
        self.assertEqual(s(date(2027, 3, 1), date(2026, 12, 1), HOJE, 60), "Prazo de aviso perdido")
        self.assertEqual(s(date(2027, 3, 1), date(2026, 12, 20), HOJE, 60), "Vence em breve")
        self.assertEqual(s(date(2027, 12, 1), date(2027, 9, 1), HOJE, 60), "Em dia")


def abrir(amb):
    amb.privado_real()
    cfg = config.carregar("teste-p0")
    db.migrar(cfg.id)
    return cfg, Repositorio(cfg.id, relogio=lambda: datetime(2026, 12, 11, 8, 0))


def popular(repo):
    with repo.escrita("teste") as w:
        w.upsert(modelos.ManutencaoItem, {"grupo": "Elevadores", "item": "Manutenção do elevador"},
                 {"ultima_execucao": date(2026, 10, 1), "periodicidade_meses": 1, "prestador": "Prestador Sintético",
                  "telefone": "(11) 9" + "1234-5678", "email_prestador": "prestador@exemplo.com"})
        w.upsert(modelos.ManutencaoItem, {"grupo": "Hidráulica", "item": "Limpeza da caixa d'água"},
                 {"proxima_data": date(2027, 6, 1)})
        w.upsert(modelos.Contrato, {"o_que": "Portaria", "prestador": "Empresa Sintética"},
                 {"vencimento": date(2027, 3, 1), "aviso_previo_dias": 90, "valor": Decimal("12000.00")})
        w.upsert(modelos.ManutencaoHistorico, {"data": date(2026, 6, 1), "grupo": "Elevadores", "item": "Cabo", "servico": "Troca do cabo"},
                 {"garantia_ate": date(2027, 1, 15), "prestador": "Prestador Sintético"})
        w.upsert(modelos.Pendencia, {"codigo": "M1"}, {"processo": "Manutenção", "assunto": "Portão da garagem", "status": "Aberto",
                                                        "situacao_atual": "Aguardando orçamento", "proxima_acao": "Cobrar proposta"})


class Vencimentos(unittest.TestCase):
    def test_atualizar_calcula_e_e_idempotente(self):
        with AmbienteFalso() as amb:
            cfg, repo = abrir(amb)
            popular(repo)
            r1 = vencimentos.atualizar(repo, cfg, HOJE)
            self.assertGreater(r1["alterados"], 0)
            with repo.leitura() as s:
                elev = s.query(modelos.ManutencaoItem).filter_by(grupo="Elevadores").one()
                self.assertEqual((elev.proxima_data, elev.situacao), (date(2026, 11, 1), "Vencido"))
                caixa = s.query(modelos.ManutencaoItem).filter_by(grupo="Hidráulica").one()
                self.assertEqual(caixa.situacao, "Em dia")
                c = s.query(modelos.Contrato).one()
                self.assertEqual((c.data_limite_aviso, c.situacao), (date(2026, 12, 1), "Prazo de aviso perdido"))
            self.assertEqual(vencimentos.atualizar(repo, cfg, HOJE)["alterados"], 0)  # segunda passada não muda nada
            self.assertEqual(len(vencimentos.garantias_a_vencer(repo, cfg, HOJE)), 1)
            repo.fechar()


class Inadimplencia(unittest.TestCase):
    def test_le_o_pdf_de_exemplo(self):
        rel = inadimplencia.analisar_pdf(PDF)
        self.assertEqual(rel.ref_data, date(2026, 12, 11))
        self.assertEqual([x.unidade for x in rel.linhas], ["101", "203", "305", "402", "506", "608"])
        self.assertEqual([(x.ano, x.mes, x.valor) for x in rel.linhas[3].parcelas], [(2026, 8, Decimal("510.00")), (2026, 9, Decimal("510.00")), (2026, 10, Decimal("510.00"))])
        self.assertEqual(rel.linhas[3].total, Decimal("1530.00"))

    def test_layout_desconhecido_e_recusado(self):
        with self.assertRaisesRegex(inadimplencia.ErroRelatorio, "nenhuma unidade|data de referência"):
            inadimplencia.analisar("Relatório qualquer sem a tabela esperada")

    def test_total_que_nao_fecha_e_recusado(self):
        with self.assertRaisesRegex(inadimplencia.ErroRelatorio, "não fecham a conta"):
            inadimplencia.analisar("Referência: 11/12/2026\n101 11/12/2026 Set/2026 e Out/2026 R$ 100,00 R$ 150,00 R$ 90,00")

    def test_so_grava_acima_do_limite_e_sem_nomes(self):
        with AmbienteFalso() as amb:
            cfg, repo = abrir(amb)
            rel = inadimplencia.analisar_pdf(PDF)
            r = inadimplencia.registrar(repo, cfg, rel)
            # venc. dia 10; 45 dias: Set, Out passam (91, 62 dias); Nov (31 dias) não
            self.assertEqual(r["parcelas_novas"], 1 + 2 + 3 + 1)  # 101; 305; 402; 608 (só Out)
            self.assertEqual(r["parcelas_abaixo_do_limite"], 3)   # Nov de 203, 506 e 608
            self.assertEqual(inadimplencia.registrar(repo, cfg, rel)["parcelas_novas"], 0)  # idempotente
            ref, unidades = inadimplencia.ultimo_relatorio(repo)
            self.assertEqual(ref, date(2026, 12, 11))
            self.assertEqual([u["unidade"] for u in unidades], ["402", "305", "101", "608"])
            self.assertEqual(unidades[0]["total"], Decimal("1530.00"))
            colunas = {c.name for c in modelos.Inadimplencia.__table__.columns}  # nenhuma coluna de texto livre
            self.assertEqual(colunas, {"id", "unidade", "competencia", "valor", "ref_data", "vencimento", "dias_atraso"})
            repo.fechar()


class FalsoHttp:
    def __init__(self, respostas):
        self.respostas, self.chamadas = respostas, []

    def __call__(self, metodo, url, corpo=None, cab=None):
        self.chamadas.append((metodo, url, corpo, cab))
        for trecho, resp in self.respostas.items():
            if trecho in url:
                return resp
        raise AssertionError(f"chamada inesperada: {url}")


SEGREDOS = {cofre.nome_variavel("teste-p0", n): v for n, v in (("gmail_client_id", "id"), ("gmail_client_secret", "seg"), ("gmail_refresh_token", "ref"))}


class ClienteGmail(unittest.TestCase):
    def test_sem_credencial_nao_esta_configurado(self):
        self.assertFalse(gmail.Gmail("teste-p0", ambiente={}, backend=mock.Mock(ler=lambda *a: None)).configurado)

    def test_envio_usa_token_renovado_e_mime_correto(self):
        http = FalsoHttp({"oauth2": {"access_token": "AT"}, "messages/send": {"id": "m1"}})
        g = gmail.Gmail("teste-p0", http, ambiente=SEGREDOS)
        msg = gmail.Mensagem("Assunto", "<b>oi</b>", "oi", ["a@exemplo.com"], de="b@exemplo.com")
        self.assertEqual(g.enviar(msg), "m1")
        _, _, corpo, cab = http.chamadas[-1]
        self.assertEqual(cab["Authorization"], "Bearer AT")
        raw = base64.urlsafe_b64decode(json.loads(corpo)["raw"])
        self.assertIn(b"Subject: Assunto", raw)
        self.assertIn(b"text/html", raw)

    def test_refresh_recusado_da_erro_claro(self):
        g = gmail.Gmail("teste-p0", FalsoHttp({"oauth2": {"error": "invalid_grant"}}), ambiente=SEGREDOS)
        with self.assertRaisesRegex(gmail.ErroGmail, "refresh token"):
            g.buscar("x")

    def test_anexos_e_download(self):
        dados = base64.urlsafe_b64encode(b"%PDF-conteudo").decode().rstrip("=")
        http = FalsoHttp({"oauth2": {"access_token": "AT"}, "attachments/A1": {"data": dados},
                          "messages/m1?format=full": {"payload": {"parts": [{"filename": "", "body": {}},
                                                                            {"filename": "Unidades em débito.pdf", "body": {"attachmentId": "A1"}}]}}})
        g = gmail.Gmail("teste-p0", http, ambiente=SEGREDOS)
        self.assertEqual(g.anexos("m1"), [{"nome": "Unidades em débito.pdf", "id_anexo": "A1"}])
        self.assertEqual(g.baixar_anexo("m1", "A1"), b"%PDF-conteudo")


class FalsoGmail:
    configurado = True

    def __init__(self):
        self.enviadas = []

    def enviar(self, msg):
        self.enviadas.append(msg)
        return "id-falso"

    def buscar(self, consulta, maximo=10):
        return ["m1"]

    def anexos(self, id_msg):
        return [{"nome": "Outro.pdf", "id_anexo": "X"}, {"nome": "Unidades em débito.pdf", "id_anexo": "A1"}]

    def baixar_anexo(self, id_msg, id_anexo):
        return PDF.read_bytes()

    def data_recebida(self, id_msg):
        return HOJE

    def mensagem(self, id_msg):
        return {"assunto": "Relatório", "de": "adm@exemplo.com", "data": HOJE,
                "anexos": [{"nome": "Outro.pdf", "id_anexo": "X", "mime": "application/pdf", "tamanho": 100},
                           {"nome": "Unidades em débito.pdf", "id_anexo": "A1", "mime": "application/pdf", "tamanho": 100}]}


class EmailSemanal(unittest.TestCase):
    def preparar(self, amb, estado):
        cfg, repo = abrir(amb)
        popular(repo)
        cfg.aplicacao.situacao = estado
        agora = datetime(2026, 12, 11, 8, 20, tzinfo=cfg.fuso)
        return cfg, repo, agora

    def test_conteudo_sem_nomes_e_com_acoes(self):
        with AmbienteFalso() as amb:
            cfg, repo, agora = self.preparar(amb, "sombra")
            vencimentos.atualizar(repo, cfg, HOJE)
            inadimplencia.registrar(repo, cfg, inadimplencia.analisar_pdf(PDF))
            msg = email_semanal.montar(repo, cfg, HOJE, ["quem@exemplo.com"])
            self.assertEqual(msg.assunto, "Exemplo – semana de 07/12 a 13/12")
            for trecho in ("Unidade <b>402</b>", "R$ 1.530,00", "Manutenção do elevador", "Portaria", "M1", "wa.me/5511912345678"):
                self.assertIn(trecho, msg.html)
            self.assertIn("1. Manutenção: pedir data para Manutenção do elevador", msg.texto)
            self.assertNotIn("{{", msg.html)  # nenhuma variável sem preencher
            repo.fechar()

    def test_snapshot_do_texto(self):
        with AmbienteFalso() as amb:
            cfg, repo, _ = self.preparar(amb, "sombra")
            vencimentos.atualizar(repo, cfg, HOJE)
            inadimplencia.registrar(repo, cfg, inadimplencia.analisar_pdf(PDF))
            texto = email_semanal.montar(repo, cfg, HOJE, ["quem@exemplo.com"]).texto
            esperado = RAIZ / "tests" / "fixtures" / "email_semanal_esperado.txt"
            if not esperado.exists():
                esperado.write_text(texto, encoding="utf-8")
            self.assertEqual(texto, esperado.read_text(encoding="utf-8"))
            repo.fechar()

    def test_lacuna_quando_nao_ha_relatorio(self):
        with AmbienteFalso() as amb:
            cfg, repo, _ = self.preparar(amb, "sombra")
            msg = email_semanal.montar(repo, cfg, HOJE, ["quem@exemplo.com"])
            self.assertIn("aguardando o envio da administradora", msg.html)
            repo.fechar()

    def test_sombra_grava_arquivo_e_producao_envia_o_mesmo_corpo(self):
        with AmbienteFalso() as amb:
            cfg, repo, agora = self.preparar(amb, "sombra")
            falso = FalsoGmail()
            with mock.patch.object(tarefas, "criar_gmail", lambda ctx: falso):
                r1 = jobs.executar(repo, cfg, jobs.REGISTRO["email-semanal"], agora, agora)
                self.assertEqual(r1, "ok")
                self.assertEqual(falso.enviadas, [])  # em sombra nada sai
                arq = next((config.pasta_dados(cfg.id) / "saida").glob("email-semanal-*.html"))
                corpo_sombra = arq.read_text(encoding="utf-8")
                cfg.aplicacao.situacao = "producao"
                self.assertEqual(jobs.executar(repo, cfg, jobs.REGISTRO["email-semanal"], agora, agora, forcar=True), "ok")
            self.assertEqual(len(falso.enviadas), 1)
            self.assertEqual(falso.enviadas[0].html, corpo_sombra)  # mesmo caminho de montagem
            self.assertEqual(falso.enviadas[0].para, [amb_destino(cfg)])
            self.assertEqual(jobs.executar(repo, cfg, jobs.REGISTRO["email-semanal"], agora, agora), "pulado")  # não reenvia
            repo.fechar()

    def test_job_da_inadimplencia_le_o_anexo_certo(self):
        with AmbienteFalso() as amb:
            cfg, repo, agora = self.preparar(amb, "sombra")
            with mock.patch.object(tarefas, "criar_gmail", lambda ctx: FalsoGmail()):
                self.assertEqual(jobs.executar(repo, cfg, jobs.REGISTRO["inadimplencia"], agora, agora), "ok")
            ref, unidades = inadimplencia.ultimo_relatorio(repo)
            self.assertEqual(ref, HOJE)
            self.assertEqual(len(unidades), 4)
            repo.fechar()

    def test_job_da_inadimplencia_sem_credencial_so_avisa(self):
        with AmbienteFalso() as amb:
            cfg, repo, agora = self.preparar(amb, "sombra")
            sem = FalsoGmail()
            sem.configurado = False
            with mock.patch.object(tarefas, "criar_gmail", lambda ctx: sem):
                self.assertEqual(jobs.executar(repo, cfg, jobs.REGISTRO["inadimplencia"], agora, agora), "ok")
            repo.fechar()

    def test_recuperacao_roda_na_ordem_certa(self):
        with AmbienteFalso() as amb:
            cfg, repo, agora = self.preparar(amb, "sombra")
            with mock.patch.object(tarefas, "criar_gmail", lambda ctx: FalsoGmail()):
                feitos = [(n, r) for n, _, r in jobs.rodar_devidos(repo, cfg, agora)]
            nomes = [n for n, _ in feitos]
            self.assertLess(nomes.index("vencimentos"), nomes.index("email-semanal"))
            self.assertTrue(all(r == "ok" for _, r in feitos), feitos)
            repo.fechar()


def amb_destino(cfg):
    return tarefas.destinatario(cfg)


if __name__ == "__main__":
    unittest.main()
