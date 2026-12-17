"""Cliente mínimo da Gmail API (só biblioteca padrão): enviar, buscar e baixar anexo.

Credenciais ficam no cofre (`cofre.py`): gmail_client_id, gmail_client_secret, gmail_refresh_token.
O refresh token vem de `condoos gmail-autorizar <id>`. Em modo "Testing" do Google Cloud o token expira em 7 dias:
publique o app em "In production" (ver plano.md).
Toda chamada de rede passa por `http` (injetável), então os testes não tocam a internet.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import secrets
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from email.message import EmailMessage
from typing import Callable

from . import cofre

ESCOPO = "https://www.googleapis.com/auth/gmail.modify"  # ler, enviar e organizar; sem apagar para sempre
URL_TOKEN = "https://oauth2.googleapis.com/token"
URL_AUTORIZAR = "https://accounts.google.com/o/oauth2/v2/auth"
API = "https://gmail.googleapis.com/gmail/v1/users/me"
OPERADOR = "_operador"  # "condomínio" do cofre que guarda o app OAuth compartilhado
REDIRECT_PADRAO = "http://127.0.0.1:8765/"


class ErroGmail(RuntimeError):
    pass


@dataclass
class Mensagem:
    assunto: str
    html: str
    texto: str
    para: list[str]
    de: str = ""
    cc: list[str] = field(default_factory=list)

    def mime(self) -> EmailMessage:
        m = EmailMessage()
        m["Subject"] = self.assunto
        m["To"] = ", ".join(self.para)
        if self.de:
            m["From"] = self.de
        if self.cc:
            m["Cc"] = ", ".join(self.cc)
        m.set_content(self.texto)
        m.add_alternative(self.html, subtype="html")
        return m


def _http_padrao(metodo: str, url: str, corpo: bytes | None = None, cabecalhos: dict | None = None) -> dict:
    req = urllib.request.Request(url, data=corpo, method=metodo, headers=cabecalhos or {})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 (hosts fixos do Google)
            dados = r.read()
    except urllib.error.HTTPError as e:
        raise ErroGmail(f"{metodo} {url.split('?')[0]} -> HTTP {e.code}") from None
    return json.loads(dados) if dados else {}


class Gmail:
    def __init__(self, cid: str, http: Callable[..., dict] = _http_padrao, ambiente=None, backend=None):
        self.cid, self.http = cid, http
        # o app OAuth (client_id/secret) é do operador e serve a todos os condomínios; o refresh token é de cada condomínio
        self._seg = {n: cofre.obter(cid, n, ambiente, backend) or cofre.obter(OPERADOR, n, ambiente, backend)
                     for n in ("gmail_client_id", "gmail_client_secret")}
        self._seg["gmail_refresh_token"] = cofre.obter(cid, "gmail_refresh_token", ambiente, backend)
        self._token: str | None = None

    @property
    def configurado(self) -> bool:
        return all(self._seg.values())

    def _acesso(self) -> str:
        if not self.configurado:
            raise ErroGmail("credenciais do Gmail ausentes no cofre (rode 'condoos gmail-autorizar <id>')")
        if self._token is None:
            corpo = urllib.parse.urlencode({"client_id": self._seg["gmail_client_id"], "client_secret": self._seg["gmail_client_secret"],
                                            "refresh_token": self._seg["gmail_refresh_token"], "grant_type": "refresh_token"}).encode()
            r = self.http("POST", URL_TOKEN, corpo, {"Content-Type": "application/x-www-form-urlencoded"})
            if "access_token" not in r:
                raise ErroGmail("o Google recusou o refresh token (expirou? veja 'In production' no plano.md)")
            self._token = r["access_token"]
        return self._token

    def _chamar(self, metodo: str, caminho: str, corpo: dict | None = None) -> dict:
        cab = {"Authorization": f"Bearer {self._acesso()}"}
        dados = None
        if corpo is not None:
            dados, cab["Content-Type"] = json.dumps(corpo).encode(), "application/json"
        return self.http(metodo, API + caminho, dados, cab)

    def perfil(self) -> str:
        """Endereço da conta autorizada (para conferir que é a conta certa do condomínio)."""
        return self._chamar("GET", "/profile").get("emailAddress", "")

    def enviar(self, msg: Mensagem) -> str:
        raw = base64.urlsafe_b64encode(msg.mime().as_bytes()).decode()
        return self._chamar("POST", "/messages/send", {"raw": raw}).get("id", "")

    def buscar(self, consulta: str, maximo: int = 10) -> list[str]:
        r = self._chamar("GET", f"/messages?{urllib.parse.urlencode({'q': consulta, 'maxResults': maximo})}")
        return [m["id"] for m in r.get("messages", [])]

    def anexos(self, id_msg: str) -> list[dict]:
        """[{nome, id_anexo}] dos anexos da mensagem (só metadados)."""
        r = self._chamar("GET", f"/messages/{id_msg}?format=full")
        achados, pilha = [], [r.get("payload", {})]
        while pilha:
            parte = pilha.pop()
            pilha.extend(parte.get("parts", []))
            if parte.get("filename") and parte.get("body", {}).get("attachmentId"):
                achados.append({"nome": parte["filename"], "id_anexo": parte["body"]["attachmentId"]})
        return achados

    def mensagem(self, id_msg: str) -> dict:
        """Cabeçalho e anexos numa chamada: {assunto, de, data, anexos:[{nome, id_anexo, mime, tamanho}]}."""
        from datetime import datetime, timezone
        r = self._chamar("GET", f"/messages/{id_msg}?format=full")
        cab = {h["name"].lower(): h["value"] for h in r.get("payload", {}).get("headers", [])}
        anexos, pilha = [], [r.get("payload", {})]
        while pilha:
            parte = pilha.pop()
            pilha.extend(parte.get("parts", []))
            if parte.get("filename") and parte.get("body", {}).get("attachmentId"):
                anexos.append({"nome": parte["filename"], "id_anexo": parte["body"]["attachmentId"],
                               "mime": parte.get("mimeType", ""), "tamanho": parte["body"].get("size", 0)})
        data = datetime.fromtimestamp(int(r.get("internalDate", 0)) / 1000, timezone.utc).date()
        return {"assunto": cab.get("subject", ""), "de": cab.get("from", ""), "data": data, "anexos": anexos}

    def data_recebida(self, id_msg: str):
        """Data (AAAA-MM-DD, UTC) em que a mensagem chegou: serve de data de referência quando o PDF não traz uma."""
        from datetime import datetime, timezone
        r = self._chamar("GET", f"/messages/{id_msg}?format=minimal")
        return datetime.fromtimestamp(int(r["internalDate"]) / 1000, timezone.utc).date()

    def baixar_anexo(self, id_msg: str, id_anexo: str) -> bytes:
        r = self._chamar("GET", f"/messages/{id_msg}/attachments/{id_anexo}")
        return base64.urlsafe_b64decode(r["data"] + "=" * (-len(r["data"]) % 4))


def gerar_pkce() -> tuple[str, str]:
    """(verifier, challenge S256). O verifier fica só com o operador: a URL que a síndica devolve sozinha não vale nada."""
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    return verifier, challenge


def url_autorizacao(client_id: str, redirect_uri: str = REDIRECT_PADRAO, state: str = "", challenge: str = "", login_hint: str = "") -> str:
    q = {"client_id": client_id, "redirect_uri": redirect_uri, "response_type": "code", "scope": ESCOPO,
         "access_type": "offline", "prompt": "consent"}
    if state:
        q["state"] = state
    if challenge:
        q.update(code_challenge=challenge, code_challenge_method="S256")
    if login_hint:
        q["login_hint"] = login_hint
    return URL_AUTORIZAR + "?" + urllib.parse.urlencode(q)


def extrair_codigo(colado: str, state_esperado: str = "") -> str:
    """Aceita o endereço inteiro da barra do navegador (a página "não carrega", e está tudo bem) ou só o código."""
    colado = colado.strip().strip("<>\"'")
    if "code=" not in colado and "error=" not in colado:
        if re.fullmatch(r"[A-Za-z0-9_\-/.]{20,}", colado):
            return colado
        raise ErroGmail("não achei o código no que foi colado (cole o endereço completo da barra do navegador)")
    q = urllib.parse.parse_qs(urllib.parse.urlparse(colado).query)
    if "error" in q:
        raise ErroGmail(f"a autorização foi negada ou cancelada ({q['error'][0]})")
    if state_esperado and q.get("state", [""])[0] != state_esperado:
        raise ErroGmail("o endereço colado não é deste convite (confira se é o último link enviado)")
    return q["code"][0]


def trocar_codigo(cid: str, client_id: str, client_secret: str, codigo: str, redirect_uri: str = REDIRECT_PADRAO,
                  http=_http_padrao, verifier: str = "") -> str:
    """Passo final da autorização: troca o código pelo refresh token."""
    campos = {"code": codigo, "client_id": client_id, "client_secret": client_secret,
              "redirect_uri": redirect_uri, "grant_type": "authorization_code"}
    if verifier:
        campos["code_verifier"] = verifier
    r = http("POST", URL_TOKEN, urllib.parse.urlencode(campos).encode(), {"Content-Type": "application/x-www-form-urlencoded"})
    if not r.get("refresh_token"):
        raise ErroGmail("o Google não devolveu refresh token (o código expirou? gere um convite novo)")
    return r["refresh_token"]


def mensagem_convite(condominio: str, cargo: str, conta: str, link: str) -> str:
    return (f"Olá! Para eu conectar o e-mail do {condominio} ao sistema, preciso da sua autorização uma única vez (leva 2 minutos).\n\n"
            f"1. Abra este link no navegador do computador ou do celular e entre com a conta do condomínio ({conta}):\n{link}\n\n"
            "2. O Google vai avisar que o app não foi verificado: clique em \"Avançado\" e depois em \"Acessar\" (é normal nesta fase). "
            "Marque as permissões de e-mail e clique em \"Continuar\".\n\n"
            "3. No fim a página vai mostrar \"Não foi possível acessar o site\" ou ficar em branco. É esperado! "
            "Copie o endereço completo da barra do navegador (começa com http://127.0.0.1) e me envie por aqui.\n\n"
            f"Importante: faça isso logo depois de receber, o código vale poucos minutos. Você pode remover meu acesso quando quiser em myaccount.google.com/permissions. "
            f"Nunca peço a sua senha. ({cargo})")
