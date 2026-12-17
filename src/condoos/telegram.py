"""Cliente mínimo da Bot API do Telegram (só biblioteca padrão). O token vem do cofre (`telegram_token`).

O token faz parte da URL da API: por isso nenhuma mensagem de erro daqui repete a URL.
Toda chamada de rede passa por `http` (injetável), então os testes não tocam a internet.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable

from . import cofre

API = "https://api.telegram.org"


class ErroTelegram(ValueError):
    pass


def _http_padrao(metodo: str, url: str, corpo: bytes | None = None, cabecalhos: dict | None = None, bruto: bool = False):
    req = urllib.request.Request(url, data=corpo, method=metodo, headers=cabecalhos or {})
    try:
        with urllib.request.urlopen(req, timeout=70) as r:  # noqa: S310 (host fixo do Telegram)
            dados = r.read()
    except urllib.error.HTTPError as e:
        raise ErroTelegram(f"Telegram respondeu HTTP {e.code}") from None
    except urllib.error.URLError as e:
        raise ErroTelegram(f"sem conexão com o Telegram ({type(e.reason).__name__})") from None
    return dados if bruto else (json.loads(dados) if dados else {})


class Telegram:
    def __init__(self, cid: str, http: Callable = _http_padrao, ambiente=None, backend=None):
        self.http = http
        self._token = cofre.obter(cid, "telegram_token", ambiente, backend)

    @property
    def configurado(self) -> bool:
        return bool(self._token)

    def _url(self, metodo: str, **q) -> str:
        if not self._token:
            raise ErroTelegram("telegram_token não está no cofre (condoos cofre <id> telegram_token)")
        return f"{API}/bot{self._token}/{metodo}" + ("?" + urllib.parse.urlencode(q) if q else "")

    def atualizacoes(self, offset: int | None = None, espera: int = 0) -> list[dict]:
        q = {"timeout": espera, "allowed_updates": json.dumps(["message"])}
        if offset is not None:
            q["offset"] = offset
        r = self.http("GET", self._url("getUpdates", **q))
        if not r.get("ok"):
            raise ErroTelegram("getUpdates recusado")
        return r.get("result", [])

    def baixar(self, file_id: str) -> bytes:
        r = self.http("GET", self._url("getFile", file_id=file_id))
        caminho = (r.get("result") or {}).get("file_path")
        if not caminho:
            raise ErroTelegram("arquivo não encontrado no Telegram")
        return self.http("GET", f"{API}/file/bot{self._token}/{caminho}", bruto=True)

    def enviar(self, chat_id: int | str, texto: str) -> None:
        corpo = urllib.parse.urlencode({"chat_id": chat_id, "text": texto}).encode()
        self.http("POST", self._url("sendMessage"), corpo, {"Content-Type": "application/x-www-form-urlencoded"})
