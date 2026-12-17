"""Fase 2: dias úteis e pedido mensal de material de limpeza (primeiro dia útil a partir do dia configurado)."""
import sys
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "tests"))

from test_seguranca import AmbienteFalso  # noqa: E402

from condoos import calendario, config, db, jobs, limpeza, modelos, tarefas  # noqa: E402
from condoos.config import Calendario, FeriadoLocal  # noqa: E402
from condoos.repositorio import Repositorio  # noqa: E402

BH = Calendario(feriados_locais=[FeriadoLocal(data="15/08", nome="Assunção (BH)"), FeriadoLocal(data="08/12", nome="Imaculada (BH)")])


class Calendarios(unittest.TestCase):
    def test_pascoa_conhecida(self):
        self.assertEqual(calendario.pascoa(2024), date(2024, 3, 31))
        self.assertEqual(calendario.pascoa(2026), date(2026, 4, 5))
        self.assertEqual(calendario.pascoa(2027), date(2027, 3, 28))

    def test_feriados_moveis(self):
        self.assertEqual(calendario.motivo_nao_util(date(2026, 4, 3)), "Sexta-feira Santa")
        self.assertEqual(calendario.motivo_nao_util(date(2026, 2, 16)), "Carnaval (segunda)")
        self.assertEqual(calendario.motivo_nao_util(date(2026, 6, 4)), "Corpus Christi")
        self.assertIsNone(calendario.motivo_nao_util(date(2026, 2, 16), Calendario(pontos_facultativos_nao_uteis=False)))

    def test_fixos_e_fim_de_semana(self):
        self.assertEqual(calendario.motivo_nao_util(date(2026, 11, 20)), "Consciência Negra")
        self.assertEqual(calendario.motivo_nao_util(date(2026, 12, 19)), "sábado")
        self.assertEqual(calendario.motivo_nao_util(date(2026, 12, 20)), "domingo")
        self.assertTrue(calendario.eh_dia_util(date(2026, 12, 21)))

    def test_feriados_locais(self):
        self.assertTrue(calendario.eh_dia_util(date(2026, 12, 8)))  # terça, sem a lista local
        self.assertEqual(calendario.motivo_nao_util(date(2026, 12, 8), BH), "Imaculada (BH)")
        self.assertEqual(calendario.motivo_nao_util(date(2030, 8, 15), BH), "Assunção (BH)")

    def test_feriado_local_de_um_ano_so(self):
        cal = Calendario(feriados_locais=[FeriadoLocal(data="2026-07-16", nome="Pontual")])
        self.assertEqual(calendario.motivo_nao_util(date(2026, 7, 16), cal), "Pontual")
        self.assertTrue(calendario.eh_dia_util(date(2027, 7, 16), cal))

    def test_data_local_invalida_e_recusada(self):
        with self.assertRaises(ValueError):
            FeriadoLocal(data="8 de dezembro")

    def test_primeiro_dia_util_do_dia_20(self):
        casos = {(2026, 12): date(2026, 12, 21),   # 20/12 é domingo
                 (2025, 12): date(2025, 12, 22),   # 20/12 é sábado
                 (2026, 11): date(2026, 11, 23),   # 20/11 é feriado (sexta); depois, fim de semana
                 (2027, 1): date(2027, 1, 20),     # quarta: o próprio dia
                 (2026, 6): date(2026, 6, 22)}     # segunda
        for (ano, mes), esperado in casos.items():
            self.assertEqual(calendario.primeiro_dia_util(ano, mes, 20, BH), esperado, (ano, mes))

    def test_virada_de_ano(self):
        self.assertEqual(calendario.primeiro_dia_util(2027, 1, 1), date(2027, 1, 4))  # 01/01 feriado (sexta) + fim de semana
        self.assertEqual(calendario.primeiro_dia_util(2026, 12, 25, BH), date(2026, 12, 28))


class FalsoGmail:
    configurado = True

    def __init__(self):
        self.enviadas = []

    def buscar(self, consulta, maximo=10):
        for m in self.enviadas:
            if m.assunto in consulta and m.para[0] in consulta:
                return ["ja"]
        return []

    def enviar(self, msg):
        self.enviadas.append(msg)
        return "id"


def preparar(amb, estado="sombra"):
    amb.privado_real()
    cfg = config.carregar("teste-p0")
    cfg.modulos["limpeza"] = True
    cfg.calendario.feriados_locais = BH.feriados_locais
    cfg.aplicacao.situacao = estado
    cfg.model_extra["compras"]["limpeza"].update(dia_inicio=20, dia_fim=24, cron="CRON_TZ=America/Sao_Paulo 37 8 20-24 * *")
    db.migrar(cfg.id)
    repo = Repositorio(cfg.id, relogio=lambda: datetime(2026, 12, 21, 9, 0))
    with repo.escrita("teste") as w:
        for item in ("2 galões de desinfetante", "10 rolos de papel higiênico"):
            w.upsert(modelos.ItemLimpeza, {"descricao": item})
        w.upsert(modelos.Fornecedor, {"nome": "Distribuidora Alfa"}, {"categoria": "limpeza", "telefone": "(11) 9" + "1234-5678",
                                                                      "preferencia": "Preferencial", "email": "vendas@exemplo.com"})
        w.upsert(modelos.Fornecedor, {"nome": "Distribuidora Beta"}, {"categoria": "limpeza", "telefone": "(11) 9" + "8765-4321"})
    return cfg, repo


def quando(texto, cfg):
    return datetime.fromisoformat(texto).replace(tzinfo=cfg.fuso)


class PedidoDeLimpeza(unittest.TestCase):
    def test_nao_age_antes_do_dia_e_age_no_primeiro_dia_util(self):
        with AmbienteFalso() as amb:
            cfg, repo = preparar(amb)
            domingo = jobs.devidos(repo, cfg, quando("2026-12-20T10:00", cfg), so="limpeza-pedido")
            self.assertEqual(domingo, [])  # 20/12 é domingo: o pedido é 21/12
            feitos = jobs.rodar_devidos(repo, cfg, quando("2026-12-21T09:00", cfg), so="limpeza-pedido")
            self.assertEqual([(n, c, r) for n, c, r in feitos], [("limpeza-pedido", "2026-12", "ok")])
            self.assertEqual(jobs.rodar_devidos(repo, cfg, quando("2026-12-22T09:00", cfg), so="limpeza-pedido"), [])  # só uma vez no mês
            repo.fechar()

    def test_recuperacao_depois_de_o_notebook_ficar_desligado(self):
        with AmbienteFalso() as amb:
            cfg, repo = preparar(amb)
            feitos = jobs.rodar_devidos(repo, cfg, quando("2026-12-23T09:00", cfg), so="limpeza-pedido")
            self.assertEqual([r for *_, r in feitos], ["ok"])
            with repo.leitura() as s:
                run = s.query(modelos.JobRun).filter_by(job="limpeza-pedido").one()
                self.assertIn("arquivo", run.resumo)
            repo.fechar()

    def test_modulo_desligado_nao_agenda(self):
        with AmbienteFalso() as amb:
            cfg, repo = preparar(amb)
            cfg.modulos["limpeza"] = False
            self.assertEqual(jobs.devidos(repo, cfg, quando("2026-12-22T09:00", cfg), so="limpeza-pedido"), [])
            repo.fechar()

    def test_mensagem_aprovada_e_links(self):
        with AmbienteFalso() as amb:
            cfg, repo = preparar(amb)
            pedido = limpeza.montar(repo, cfg, date(2026, 12, 21))
            self.assertEqual(pedido.mes_ref, "12/2026")
            self.assertIn("- 2 galões de desinfetante", pedido.mensagem)
            self.assertIn("1. Valor de cada item e o total 2. Prazo de entrega", pedido.mensagem)
            alfa = pedido.fornecedores[0]
            self.assertTrue(alfa["preferencial"])
            self.assertTrue(alfa["whatsapp"].startswith("https://wa.me/5511912345678?text="))
            repo.fechar()

    def test_sombra_grava_arquivo_e_nao_envia(self):
        with AmbienteFalso() as amb:
            cfg, repo = preparar(amb, "sombra")
            falso = FalsoGmail()
            with mock.patch.object(tarefas, "criar_gmail", lambda ctx: falso):
                jobs.rodar_devidos(repo, cfg, quando("2026-12-21T09:00", cfg), so="limpeza-pedido")
            self.assertEqual(falso.enviadas, [])
            self.assertTrue(any((config.pasta_dados(cfg.id) / "saida").glob("limpeza-2026-12.html")))
            repo.fechar()

    def test_producao_envia_aos_fornecedores_com_email_e_resume_ao_condominio(self):
        with AmbienteFalso() as amb:
            cfg, repo = preparar(amb, "producao")
            falso = FalsoGmail()
            with mock.patch.object(tarefas, "criar_gmail", lambda ctx: falso):
                jobs.rodar_devidos(repo, cfg, quando("2026-12-21T09:00", cfg), so="limpeza-pedido")
                self.assertEqual([m.para[0] for m in falso.enviadas], ["vendas@exemplo.com", tarefas.destinatario(cfg)])
                self.assertIn("Material de limpeza – pedido de orçamento (12/2026)", falso.enviadas[1].assunto)
                self.assertIn("wa.me/5511987654321", falso.enviadas[1].html)  # fornecedor só com telefone vai por link
                # execução forçada de novo: não reenvia o que já saiu
                jobs.executar(repo, cfg, jobs.REGISTRO["limpeza-pedido"], quando("2026-12-21T08:37", cfg), quando("2026-12-21T10:00", cfg), forcar=True)
            self.assertEqual(len(falso.enviadas), 2)
            repo.fechar()

    def test_lista_vazia_falha_com_mensagem_clara(self):
        with AmbienteFalso() as amb:
            cfg, repo = preparar(amb)
            with repo.escrita("teste") as w:
                w.sessao.query(modelos.ItemLimpeza).delete()
            jobs.rodar_devidos(repo, cfg, quando("2026-12-21T09:00", cfg), so="limpeza-pedido")
            with repo.leitura() as s:
                run = s.query(modelos.JobRun).filter_by(job="limpeza-pedido").one()
                self.assertEqual(run.status, "erro")
                self.assertIn("lista de itens de limpeza está vazia", run.erro)
            repo.fechar()


if __name__ == "__main__":
    unittest.main()
