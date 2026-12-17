import multiprocessing as mp
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from sqlalchemy import func, select, text  # noqa: E402

from condoos import config as cfgmod  # noqa: E402
from condoos import db, importador, jobs  # noqa: E402
from condoos.modelos import Auditoria, Contrato, JobRun, ManutencaoItem, Pendencia  # noqa: E402
from condoos.repositorio import Repositorio  # noqa: E402

SP = ZoneInfo("America/Sao_Paulo")
CID = "_exemplo"


def _escrever(dados_dir, inicio, n):  # roda em outro processo
    os.environ["CONDOOS_DATA"] = dados_dir
    repo = Repositorio(CID)
    for i in range(inicio, inicio + n):
        with repo.escrita(f"proc{inicio}") as w:
            w.upsert(Pendencia, {"codigo": f"O{i}"}, {"processo": "Outros", "assunto": f"item {i}"})
    repo.fechar()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self._env = dict(os.environ)
        os.environ["CONDOOS_DATA"] = self.tmp
        db.migrar(CID)
        self.repo = Repositorio(CID)
        self.cfg = cfgmod.carregar(CID)

    def tearDown(self):
        self.repo.fechar()
        os.environ.clear()
        os.environ.update(self._env)
        shutil.rmtree(self.tmp, ignore_errors=True)


class Fundacao(Base):
    def test_config_valida_e_rejeita_id_perigoso(self):
        self.assertEqual(self.cfg.id, CID)
        with self.assertRaises(Exception):
            cfgmod.Condominio(id="../fora", nome="x", nome_curto="x")

    def test_banco_em_wal_e_pasta_privada(self):
        with self.repo.leitura() as s:
            self.assertEqual(s.execute(text("PRAGMA journal_mode")).scalar(), "wal")
        self.assertEqual(oct(Path(self.tmp, CID).stat().st_mode & 0o777), "0o700")

    def test_migracoes_e_modelos_nao_divergem(self):
        from alembic.autogenerate import compare_metadata
        from alembic.migration import MigrationContext
        from condoos.modelos import Base as B
        with self.repo.engine.connect() as c:
            diff = compare_metadata(MigrationContext.configure(c), B.metadata)
        self.assertEqual(diff, [])

    def test_migrar_duas_vezes_e_inofensivo(self):
        db.migrar(CID)
        db.migrar(CID)


class EscritaUnica(Base):
    def test_upsert_nao_duplica_e_audita_so_o_que_mudou(self):
        with self.repo.escrita("teste") as w:
            _, criada = w.upsert(Pendencia, {"codigo": "O1"}, {"processo": "Outros", "assunto": "a"})
            self.assertTrue(criada)
        with self.repo.escrita("teste") as w:
            _, criada = w.upsert(Pendencia, {"codigo": "O1"}, {"processo": "Outros", "assunto": "a"})
            self.assertFalse(criada)  # nada mudou
        with self.repo.escrita("teste") as w:
            w.upsert(Pendencia, {"codigo": "O1"}, {"assunto": "b"})
        with self.repo.leitura() as s:
            self.assertEqual(s.scalar(select(func.count()).select_from(Pendencia)), 1)
            acoes = [a.acao for a in s.execute(select(Auditoria).order_by(Auditoria.id)).scalars()]
        self.assertEqual(acoes, ["criou", "alterou"])

    def test_erro_desfaz_tudo_do_bloco(self):
        with self.assertRaises(RuntimeError):
            with self.repo.escrita("teste") as w:
                w.upsert(Pendencia, {"codigo": "O1"}, {"processo": "Outros", "assunto": "a"})
                raise RuntimeError("falhou no meio")
        with self.repo.leitura() as s:
            self.assertEqual(s.scalar(select(func.count()).select_from(Pendencia)), 0)
            self.assertEqual(s.scalar(select(func.count()).select_from(Auditoria)), 0)

    def test_nao_existe_exclusao(self):
        from condoos.repositorio import Escritor
        self.assertFalse([n for n in dir(Escritor) if n.startswith(("apagar", "excluir", "delete", "remover"))])

    def test_historico_so_acrescenta(self):
        agora = datetime(2026, 12, 11, 9, 0)
        repo = Repositorio(CID, relogio=lambda: agora)
        with repo.escrita("teste") as w:
            p, _ = w.upsert(Pendencia, {"codigo": "O1"}, {"processo": "Outros", "assunto": "a", "historico": "; 01/12/2026: aberta"})
            w.anexar_historico(p, "cobrada", fonte="e-mail")
        with repo.leitura() as s:
            h = s.execute(select(Pendencia.historico)).scalar_one()
        self.assertEqual(h, "; 01/12/2026: aberta; 11/12/2026: cobrada (fonte: e-mail)")
        repo.fechar()

    def test_varios_processos_escrevendo_ao_mesmo_tempo(self):
        ctx = mp.get_context("spawn")
        procs = [ctx.Process(target=_escrever, args=(self.tmp, k * 100, 15)) for k in range(4)]
        for p in procs:
            p.start()
        for p in procs:
            p.join(120)
            self.assertEqual(p.exitcode, 0)
        with self.repo.leitura() as s:
            self.assertEqual(s.scalar(select(func.count()).select_from(Pendencia)), 60)
            self.assertEqual(s.scalar(select(func.count()).select_from(Auditoria)), 60)


class Importacao(Base):
    def csvs(self):
        pasta = Path(self.tmp, "csv")
        pasta.mkdir()
        (pasta / "pendencias.csv").write_text(
            "Código;Processo;Assunto;Situação atual;Próxima ação;Contato;Status;Aberto em;Última atualização;Histórico\n"
            "O1;Financeiro;Buscar balancete;;Cobrar;;Aberto;01/12/2026;2026-12-05;; aberta\n"
            ";Outros;sem código;;;;;;;\n", encoding="utf-8")
        (pasta / "contratos.csv").write_text(
            "O que;Prestador;Valor;Data de vencimento;Data de início;Renova sozinho?;Aviso prévio\n"
            "Elevadores;Empresa A;R$ 1.234,56;31/03/2027;01/04/2024;Sim;60 dias\n"
            "Piscina;Empresa B;385,00;;;Não;2 meses\n", encoding="utf-8")
        (pasta / "manutencao-controle.csv").write_text(
            "Grupo;Item / equipamento;Próxima data;Situação;Última execução;Periodicidade (meses);Avisar com (dias)\n"
            "Caixa d'água;Limpeza;15/01/2027;Em dia;15/07/2026;6;30\n", encoding="utf-8")
        return pasta

    def test_importa_converte_e_e_idempotente(self):
        pasta = self.csvs()
        r1 = importador.importar(self.repo, pasta)
        self.assertEqual(r1["arquivos"]["pendencias.csv"], {"criadas": 1, "alteradas": 0})
        self.assertEqual(len(r1["avisos"]), 1)  # a linha sem código
        r2 = importador.importar(self.repo, pasta)
        self.assertEqual(r2["arquivos"]["contratos.csv"], {"criadas": 0, "alteradas": 0})
        with self.repo.leitura() as s:
            c = s.execute(select(Contrato).filter_by(o_que="Elevadores")).scalar_one()
            self.assertEqual((str(c.valor), str(c.vencimento), c.aviso_previo_dias), ("1234.56", "2027-03-31", 60))
            self.assertEqual(s.execute(select(Contrato.aviso_previo_dias).filter_by(o_que="Piscina")).scalar_one(), 60)
            m = s.execute(select(ManutencaoItem)).scalar_one()
            self.assertEqual((str(m.proxima_data), m.periodicidade_meses, m.avisar_dias), ("2027-01-15", 6, 30))


@jobs.job("teste-semanal", agenda=lambda cfg: "CRON_TZ=America/Sao_Paulo 43 7 * * 1", chave=jobs.chave_semana)
def _semanal(ctx):
    ctx.repo  # noqa: B018
    with ctx.repo.escrita(ctx.origem) as w:
        w.upsert(Pendencia, {"codigo": f"T-{ctx.chave}"}, {"processo": "Outros", "assunto": "rodou"})
    return {"feito": ctx.chave}


class Jobs(Base):
    def setUp(self):
        super().setUp()
        jobs.REGISTRO.pop("quebra", None)

    def test_disparos_respeitam_fuso_e_janela(self):
        agora = datetime(2026, 12, 11, 10, 0, tzinfo=SP)  # sexta
        d = jobs.disparos("CRON_TZ=America/Sao_Paulo 43 7 * * 1", SP, agora, 7)
        self.assertEqual([x.isoformat() for x in d], ["2026-12-07T07:43:00-03:00"])

    def test_roda_uma_vez_por_periodo(self):
        agora = datetime(2026, 12, 11, 10, 0, tzinfo=SP)
        self.assertEqual(jobs.rodar_devidos(self.repo, self.cfg, agora, so="teste-semanal"),
                         [("teste-semanal", "2026-S50", "ok")])
        self.assertEqual(jobs.rodar_devidos(self.repo, self.cfg, agora, so="teste-semanal"), [])  # nada vencido
        j = jobs.REGISTRO["teste-semanal"]
        self.assertEqual(jobs.executar(self.repo, self.cfg, j, agora, agora), "pulado")  # idempotente
        with self.repo.leitura() as s:
            self.assertEqual(s.scalar(select(func.count()).select_from(Pendencia)), 1)

    def test_recupera_execucao_perdida_com_notebook_desligado(self):
        # o notebook ficou desligado na segunda 07:43 e só ligou na quinta
        quinta = datetime(2026, 12, 10, 18, 0, tzinfo=SP)
        res = jobs.rodar_devidos(self.repo, self.cfg, quinta, so="teste-semanal")
        self.assertEqual(res, [("teste-semanal", "2026-S50", "ok")])
        with self.repo.leitura() as s:
            run = s.execute(select(JobRun)).scalar_one()
            self.assertIn("2026-S50", run.resumo)

    def test_falha_fica_registrada_e_a_proxima_passada_tenta_de_novo(self):
        estado = {"falhar": True}

        def quebra(ctx):
            if estado["falhar"]:
                raise RuntimeError("sem rede")
            return {"ok": True}

        jobs.job("quebra", agenda=lambda cfg: "0 8 * * *")(quebra)
        agora = datetime(2026, 12, 11, 9, 0, tzinfo=SP)
        res1 = jobs.rodar_devidos(self.repo, self.cfg, agora, so="quebra")
        self.assertEqual({r[2] for r in res1}, {"erro"})
        estado["falhar"] = False
        res2 = jobs.rodar_devidos(self.repo, self.cfg, agora, so="quebra")
        self.assertEqual({r[2] for r in res2}, {"ok"})
        with self.repo.leitura() as s:
            runs = s.execute(select(JobRun).filter_by(job="quebra")).scalars().all()
        self.assertTrue(all(r.status == "ok" and r.tentativas == 2 for r in runs))
        jobs.REGISTRO.pop("quebra")

    def test_execucao_em_andamento_nao_e_repetida(self):
        agora = datetime(2026, 12, 11, 10, 0, tzinfo=SP)
        j = jobs.REGISTRO["teste-semanal"]
        with self.repo.escrita("x") as w:
            w.upsert(JobRun, {"job": j.nome, "chave": j.chave(agora)},
                     {"status": "executando", "iniciado_em": agora.replace(tzinfo=None)})
        self.assertEqual(jobs.executar(self.repo, self.cfg, j, agora, agora), "em-execucao")
        depois = datetime(2026, 12, 11, 11, 0, tzinfo=SP)  # travou há mais de 30 min: assume e roda
        self.assertEqual(jobs.executar(self.repo, self.cfg, j, agora, depois), "ok")


class Cli(Base):
    def test_cli_migrar_importar_status(self):
        from condoos import cli
        self.assertEqual(cli.main(["migrar", CID]), 0)
        pasta = Importacao.csvs(self)
        self.assertEqual(cli.main(["importar", CID, str(pasta)]), 0)
        self.assertEqual(cli.main(["status", CID]), 0)
        self.assertEqual(cli.main(["jobs", "nao-existe"]), 2)


if __name__ == "__main__":
    unittest.main()
