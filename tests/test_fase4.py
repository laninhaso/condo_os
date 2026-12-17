"""Fase 4: camada LLM (esquema, anonimização, nuvem), propostas (só a aprovada age) e inferência de pendências concluídas."""
import json
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from condoos import config as cfgmod
from condoos import db, inferencia, llm, propostas, relatos
from condoos.modelos import Pendencia, Proposta, Relato
from condoos.repositorio import Repositorio

AGORA = datetime(2026, 12, 11, 10, 0)
SINTETICO = "999111"
CASOS = json.loads((Path(__file__).parent / "fixtures" / "avaliacao_pendencias.json").read_text(encoding="utf-8"))


class LLMFalso:
    """Responde por palavra-chave (determinístico), registra o que recebeu."""
    def __init__(self, respostas=None):
        self.prompts, self.respostas = [], respostas

    def gerar(self, sistema, prompt, esquema):
        self.prompts.append(prompt)
        if self.respostas is not None:
            return self.respostas.pop(0) if len(self.respostas) > 1 else self.respostas[0]
        achou = []
        relato = prompt.split("Relato:\n", 1)[1].lower()
        for linha in prompt.split("Relato:")[0].splitlines():
            if linha.startswith("- "):
                cod, assunto = linha[2:].split(": ", 1)
                chave = assunto.lower().split()[0] if cod != "M2" else "lâmpada"
                if "portão" in assunto.lower():
                    chave = "portão"
                if "interfone" in assunto.lower():
                    chave = "interfone"
                if chave in relato and any(v in relato for v in ("consertad", "trocaram", "voltou")):
                    achou.append({"codigo": cod, "confianca": 0.9, "motivo": "relato diz que foi feito"})
        return json.dumps({"concluidas": achou})


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        os.environ["CONDOOS_DATA"] = self.tmp.name
        self.addCleanup(os.environ.pop, "CONDOOS_DATA", None)
        self.cfg = cfgmod.carregar("_exemplo")
        self.cfg.privado = {"telegram": {"autorizados": [SINTETICO]}}
        db.migrar(self.cfg.id)
        self.repo = Repositorio(self.cfg.id)
        self.addCleanup(self.repo.fechar)
        with self.repo.escrita("teste") as w:
            for cod, ass in (("M1", "Portão da garagem com defeito"), ("M2", "Lâmpada queimada no hall")):
                w.upsert(Pendencia, {"codigo": cod}, {"processo": "manutencao", "assunto": ass})

    def pendencia(self, cod):
        with self.repo.leitura() as s:
            return s.execute(select(Pendencia).filter_by(codigo=cod)).scalar_one()

    def propostas(self):
        with self.repo.leitura() as s:
            return list(s.execute(select(Proposta)).scalars())


class Camada(unittest.TestCase):
    def test_saida_valida_e_aceita(self):
        r = inferencia.Saida
        out = llm.completar(LLMFalso(['{"concluidas": []}']), "x", r)
        self.assertEqual(out.concluidas, [])

    def test_saida_fora_do_esquema_e_rejeitada(self):
        for ruim in ("não é json", '{"concluidas": [{"codigo": "M1", "confianca": 7, "motivo": "x"}]}'):
            with self.assertRaises(llm.SaidaInvalida):
                llm.completar(LLMFalso([ruim]), "x", inferencia.Saida)

    def test_segunda_tentativa_aproveita_resposta_boa(self):
        b = LLMFalso(["lixo", '{"concluidas": []}'])
        llm.completar(b, "x", inferencia.Saida)
        self.assertEqual(len(b.prompts), 2)

    def test_prompt_sai_anonimizado(self):
        b = LLMFalso(['{"concluidas": []}'])
        txt = "CPF 123." + "456.789-09, tel (31) 99999-" + "1234, a@b" + ".com.br"
        llm.completar(b, txt, inferencia.Saida)
        for sensivel in ("123.", "99999", "a@b"):
            self.assertNotIn(sensivel, b.prompts[0])
        self.assertIn("[cpf]", b.prompts[0])

    def test_servidor_fora_da_maquina_exige_permissao(self):
        class C:  # só o que criar_backend lê
            id = "_exemplo"
            model_extra = {"llm": {"backend": "compativel", "modelo": "m", "url": "https://api.exemplo.org/v1"}}
        with self.assertRaises(llm.ErroLLM):
            llm.criar_backend(C, ambiente={}, backend_cofre=None)
        C.model_extra["llm"]["permitir_nuvem"] = True
        self.assertIsNotNone(llm.criar_backend(C, ambiente={}, backend_cofre=None))

    def test_sem_config_o_modulo_esta_desligado(self):
        class C:
            id = "_exemplo"
            model_extra = {}
        self.assertIsNone(llm.criar_backend(C))

    def test_backend_compativel_monta_a_chamada(self):
        vistos = {}

        def http(url, corpo, cab):
            vistos.update(url=url, corpo=json.loads(corpo), cab=cab)
            return {"choices": [{"message": {"content": '{"concluidas": []}'}}]}
        b = llm.Compativel("http://127.0.0.1:11434/v1/", "modelo-x", None, http)
        llm.completar(b, "oi", inferencia.Saida)
        self.assertTrue(vistos["url"].endswith("/v1/chat/completions"))
        self.assertEqual(vistos["corpo"]["temperature"], 0)
        self.assertNotIn("Authorization", vistos["cab"])


class Propostas(Base):
    def test_proposta_aberta_ou_rejeitada_nao_altera_nada(self):
        n = propostas.criar(self.repo, "teste", "pendencia-concluida", "M1", AGORA, alvo="M1")
        self.assertEqual(propostas.aplicar(self.repo, n, AGORA), "não aprovada: nada foi alterado")
        propostas.decidir(self.repo, n, False, "sindica", AGORA)
        self.assertEqual(self.pendencia("M1").status, "Aberto")
        self.assertEqual(self.propostas()[0].estado, "rejeitada")

    def test_aprovada_resolve_e_registra_no_historico(self):
        n = propostas.criar(self.repo, "teste", "pendencia-concluida", "M1", AGORA, alvo="M1")
        propostas.decidir(self.repo, n, True, "sindica", AGORA)
        p = self.pendencia("M1")
        self.assertEqual(p.status, "Resolvido")
        self.assertIn(f"proposta {n}", p.historico)
        self.assertEqual(self.propostas()[0].estado, "aplicada")

    def test_mudanca_estrutural_aprovada_nunca_e_aplicada_por_codigo(self):
        n = propostas.criar(self.repo, "teste", "regra", "nova regra de multa", AGORA, risco="alto")
        msg = propostas.decidir(self.repo, n, True, "dev", AGORA)
        self.assertIn("desenvolvedor", msg)
        self.assertEqual(self.propostas()[0].estado, "aprovada")

    def test_decidir_duas_vezes_e_recusado(self):
        n = propostas.criar(self.repo, "teste", "regra", "x", AGORA)
        propostas.decidir(self.repo, n, False, "dev", AGORA)
        with self.assertRaises(ValueError):
            propostas.decidir(self.repo, n, True, "dev", AGORA)


class Inferencia(Base):
    def relato(self, texto, n=1):
        with self.repo.escrita("teste") as w:
            w.adicionar(Relato(recebido_em=AGORA, canal="telegram", autor_ref=SINTETICO, texto=texto, update_id=n))

    def test_relato_vira_proposta_e_nao_altera_a_pendencia(self):
        self.relato("O portão da garagem foi consertado hoje.")
        r = inferencia.sugerir_concluidas(self.repo, self.cfg, LLMFalso(), AGORA)
        self.assertEqual([p["alvo"] for p in r["propostas"]], ["M1"])
        self.assertEqual(self.pendencia("M1").status, "Aberto")
        with self.repo.leitura() as s:
            self.assertTrue(s.execute(select(Relato)).scalar_one().processado)

    def test_codigo_inventado_e_confianca_baixa_sao_descartados(self):
        self.relato("qualquer coisa")
        ruim = json.dumps({"concluidas": [{"codigo": "M99", "confianca": 0.99, "motivo": "x"},
                                          {"codigo": "M1", "confianca": 0.3, "motivo": "talvez"}]})
        r = inferencia.sugerir_concluidas(self.repo, self.cfg, LLMFalso([ruim]), AGORA)
        self.assertEqual(r["propostas"], [])

    def test_saida_invalida_deixa_o_relato_para_depois(self):
        self.relato("portão consertado")
        r = inferencia.sugerir_concluidas(self.repo, self.cfg, LLMFalso(["lixo"]), AGORA)
        self.assertTrue(r["erros"])
        with self.repo.leitura() as s:
            self.assertFalse(s.execute(select(Relato)).scalar_one().processado)

    def test_nao_repete_proposta_do_mesmo_relato(self):
        self.relato("portão consertado")
        inferencia.sugerir_concluidas(self.repo, self.cfg, LLMFalso(), AGORA)
        with self.repo.escrita("t") as w:
            w.upsert(Relato, {"id": 1}, {"processado": False})
        inferencia.sugerir_concluidas(self.repo, self.cfg, LLMFalso(), AGORA)
        self.assertEqual(len(self.propostas()), 1)

    def test_conjunto_de_avaliacao(self):
        r = inferencia.avaliar(LLMFalso(), CASOS)
        self.assertEqual(r["casos"], 4)
        self.assertGreaterEqual(r["acerto"], 0.75, r["erros"])


class PeloTelegram(Base):
    class Api:
        def __init__(self, fila):
            self.fila, self.enviadas = fila, []

        def atualizacoes(self, offset=None, espera=0):
            return [u for u in self.fila if offset is None or u["update_id"] >= offset]

        def enviar(self, chat, texto):
            self.enviadas.append((str(chat), texto))

    def msg(self, uid, texto):
        return {"update_id": uid, "message": {"from": {"id": int(SINTETICO)}, "chat": {"id": 1, "type": "private"}, "text": texto}}

    def test_sugestao_confirmada_pela_sindica_resolve_a_pendencia(self):
        cfg = self.cfg.model_copy(deep=True)
        cfg.aplicacao.situacao = "producao"
        api = self.Api([self.msg(1, "O portão da garagem foi consertado hoje.")])
        relatos.passar(self.repo, cfg, api, None, AGORA, llm=LLMFalso())
        self.assertIn("ok P1", api.enviadas[0][1])
        self.assertEqual(self.pendencia("M1").status, "Aberto")
        api.fila.append(self.msg(2, "ok P1"))
        relatos.passar(self.repo, cfg, api, None, AGORA, llm=LLMFalso())
        self.assertEqual(self.pendencia("M1").status, "Resolvido")

    def test_nao_rejeita_e_a_pendencia_segue_aberta(self):
        api = self.Api([self.msg(1, "O portão da garagem foi consertado hoje.")])
        relatos.passar(self.repo, self.cfg, api, None, AGORA, llm=LLMFalso())
        api.fila.append(self.msg(2, "não P1"))
        relatos.passar(self.repo, self.cfg, api, None, AGORA, llm=LLMFalso())
        self.assertEqual(self.pendencia("M1").status, "Aberto")
        self.assertEqual(self.propostas()[0].estado, "rejeitada")


if __name__ == "__main__":
    unittest.main()
