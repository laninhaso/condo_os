"""Fase 3: Telegram (fila, autorizados, idempotência) e áudio com transcritor falso. Nada toca a rede."""
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from condoos import config as cfgmod
from condoos import db, relatos
from condoos.modelos import Pendencia, Relato
from condoos.repositorio import Repositorio
from condoos.telegram import ErroTelegram, Telegram
from condoos.transcricao import SemTranscritor

AGORA = datetime(2026, 12, 11, 10, 0)
SINTETICO = "999111"


def atualizacao(uid, de, texto=None, voz=None, tipo="private"):
    m = {"from": {"id": int(de)}, "chat": {"id": int(de), "type": tipo}}
    if texto:
        m["text"] = texto
    if voz:
        m["voice"] = {"file_id": voz}
    return {"update_id": uid, "message": m}


class TelegramFalso:
    """Faz o papel da Bot API: guarda o que a síndica 'enviou' e o que o bot respondeu."""
    def __init__(self, fila):
        self.fila, self.enviadas, self.pedidos = fila, [], []

    def atualizacoes(self, offset=None, espera=0):
        self.pedidos.append(offset)
        return [u for u in self.fila if offset is None or u["update_id"] >= offset]

    def baixar(self, file_id):
        return b"audio-sintetico"

    def enviar(self, chat_id, texto):
        self.enviadas.append((str(chat_id), texto))


class TranscritorFalso:
    def __init__(self, texto="M1 - confirmado para sexta"):
        self.texto, self.chamadas = texto, 0

    def transcrever(self, arquivo):
        self.chamadas += 1
        assert Path(arquivo).exists()
        return self.texto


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
            w.upsert(Pendencia, {"codigo": "M1"}, {"processo": "manutencao", "assunto": "portão"})

    def relatos(self):
        with self.repo.leitura() as s:
            return list(s.execute(select(Relato)).scalars())


class Coleta(Base):
    def test_nao_autorizado_e_grupo_sao_ignorados_e_nada_e_gravado(self):
        api = TelegramFalso([atualizacao(1, "12345", "oi"), atualizacao(2, SINTETICO, "oi", tipo="group")])
        r = relatos.coletar(self.repo, self.cfg, api, AGORA)
        self.assertEqual((r.novos, r.ignorados), (0, 2))
        self.assertEqual(self.relatos(), [])

    def test_mensagem_autorizada_entra_na_fila(self):
        r = relatos.coletar(self.repo, self.cfg, TelegramFalso([atualizacao(1, SINTETICO, "bom dia")]), AGORA)
        self.assertEqual(r.novos, 1)
        (rel,) = self.relatos()
        self.assertEqual((rel.canal, rel.autor_ref, rel.texto, rel.update_id), ("telegram", SINTETICO, "bom dia", 1))

    def test_reiniciar_nao_duplica_e_continua_do_ultimo(self):
        api = TelegramFalso([atualizacao(1, SINTETICO, "a"), atualizacao(2, SINTETICO, "b")])
        relatos.coletar(self.repo, self.cfg, api, AGORA)
        repo2 = Repositorio(self.cfg.id)  # "reinício": novo processo, mesmo banco
        self.addCleanup(repo2.fechar)
        r = relatos.coletar(repo2, self.cfg, api, AGORA)
        self.assertEqual(r.novos, 0)
        self.assertEqual(api.pedidos[-1], 3)
        self.assertEqual(len(self.relatos()), 2)

    def test_reentrega_do_mesmo_update_nao_duplica(self):
        api = TelegramFalso([atualizacao(5, SINTETICO, "a")])
        relatos.coletar(self.repo, self.cfg, api, AGORA)
        api.atualizacoes = lambda offset=None, espera=0: [atualizacao(5, SINTETICO, "a")]
        r = relatos.coletar(self.repo, self.cfg, api, AGORA)
        self.assertEqual((r.novos, len(self.relatos())), (0, 1))


class Aplicacao(Base):
    def test_codigo_na_frente_acrescenta_ao_historico_com_fonte(self):
        api = TelegramFalso([atualizacao(1, SINTETICO, "M1: fornecedor confirmou para sexta")])
        r = relatos.passar(self.repo, self.cfg, api, None, AGORA)
        self.assertEqual(r.aplicados, 1)
        with self.repo.leitura() as s:
            p = s.execute(select(Pendencia).filter_by(codigo="M1")).scalar_one()
            self.assertIn("fornecedor confirmou para sexta (fonte: Telegram)", p.historico)
        self.assertTrue(self.relatos()[0].processado)

    def test_texto_livre_fica_para_depois(self):
        relatos.passar(self.repo, self.cfg, TelegramFalso([atualizacao(1, SINTETICO, "o portão foi consertado")]), None, AGORA)
        self.assertFalse(self.relatos()[0].processado)

    def test_codigo_inexistente_nao_inventa_pendencia(self):
        r = relatos.passar(self.repo, self.cfg, TelegramFalso([atualizacao(1, SINTETICO, "M99: algo")]), None, AGORA)
        self.assertEqual(r.aplicados, 0)

    def test_so_responde_a_sindica_em_producao(self):
        for estado, esperado in (("rascunho", 0), ("producao", 1)):
            cfg = self.cfg.model_copy(deep=True)
            cfg.aplicacao.situacao = estado
            api = TelegramFalso([atualizacao(10 if estado == "rascunho" else 11, SINTETICO, "M1: ok")])
            relatos.passar(self.repo, cfg, api, None, AGORA)
            self.assertEqual(len(api.enviadas), esperado, estado)


class Audio(Base):
    def test_audio_vira_texto_guarda_original_e_aplica(self):
        api, tr = TelegramFalso([atualizacao(1, SINTETICO, voz="ARQ1")]), TranscritorFalso()
        r = relatos.passar(self.repo, self.cfg, api, tr, AGORA)
        self.assertEqual((r.transcritos, r.aplicados), (1, 1))
        rel = self.relatos()[0]
        self.assertEqual((rel.audio_ref, rel.texto), ("ARQ1", "M1 - confirmado para sexta"))
        arq = cfgmod.pasta_dados(self.cfg.id) / "audio" / "telegram-1.ogg"
        self.assertTrue(arq.exists())
        self.assertEqual(oct(arq.stat().st_mode & 0o777), "0o600")

    def test_transcrito_uma_vez_so(self):
        api, tr = TelegramFalso([atualizacao(1, SINTETICO, voz="ARQ1")]), TranscritorFalso()
        relatos.passar(self.repo, self.cfg, api, tr, AGORA)
        relatos.passar(self.repo, self.cfg, api, tr, AGORA)
        self.assertEqual(tr.chamadas, 1)

    def test_sem_motor_o_audio_espera_na_fila(self):
        class Sem:
            def transcrever(self, arquivo):
                raise SemTranscritor("faster-whisper não instalado")
        api = TelegramFalso([atualizacao(1, SINTETICO, voz="ARQ1")])
        r = relatos.passar(self.repo, self.cfg, api, Sem(), AGORA)
        self.assertEqual(r.transcritos, 0)
        self.assertIn("não instalado", r.avisos[0])
        rel = self.relatos()[0]
        self.assertIsNone(rel.erro)
        r2 = relatos.passar(self.repo, self.cfg, api, TranscritorFalso("bom dia"), AGORA)
        self.assertEqual(r2.transcritos, 1)

    def test_audio_sem_fala_registra_erro_sem_travar(self):
        api = TelegramFalso([atualizacao(1, SINTETICO, voz="ARQ1")])
        r = relatos.passar(self.repo, self.cfg, api, TranscritorFalso(""), AGORA)
        self.assertEqual(r.transcritos, 0)
        self.assertIn("sem fala", self.relatos()[0].erro)


class Cliente(unittest.TestCase):
    def test_sem_token_nao_chama_rede(self):
        t = Telegram("_exemplo", http=lambda *a, **k: self.fail("rede"), ambiente={}, backend=None)
        self.assertFalse(t.configurado)
        with self.assertRaises(ErroTelegram):
            t.atualizacoes()

    def test_url_com_token_e_erro_nao_vaza_o_token(self):
        chamadas = []

        def http(metodo, url, corpo=None, cab=None, bruto=False):
            chamadas.append(url)
            return {"ok": True, "result": []}
        t = Telegram("_exemplo", http=http, ambiente={"CONDOOS__EXEMPLO_TELEGRAM_TOKEN": "tok-sintetico"}, backend=None)
        if t.configurado:
            t.atualizacoes(7, 0)
            self.assertIn("offset=7", chamadas[0])
        self.assertNotIn("tok-sintetico", str(ErroTelegram("Telegram respondeu HTTP 401")))


if __name__ == "__main__":
    unittest.main()
