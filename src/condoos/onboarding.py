"""Convite de autorização do Gmail: a síndica clica num link, o operador conclui. Nada é instalado no computador dela.

Fluxo (ver docs/onboarding-cliente.md):
  1. operador: `condoos gmail-convite <id>`  -> link + mensagem pronta para mandar à síndica (PKCE: o verifier fica só aqui);
  2. síndica abre o link, entra com a conta do condomínio, autoriza; a última página "não carrega" e ela devolve o endereço;
  3. operador: `condoos gmail-concluir <id> "<endereço>"` -> troca o código, confere que a conta é a esperada, guarda no cofre.
"""
from __future__ import annotations

import json
import secrets
import time
from pathlib import Path

from . import cofre, gmail
from .config import Config, pasta_dados

VALIDADE_CONVITE_S = 24 * 3600


def _arquivo(cid: str) -> Path:
    return pasta_dados(cid) / "convite-gmail.json"


def conta_esperada(cfg: Config) -> str:
    return (cfg.privado.get("conta") or {}).get("email_condominio", "")


def guardar_app_operador(client_id: str, client_secret: str, backend=None) -> None:
    cofre.guardar(gmail.OPERADOR, "gmail_client_id", client_id, backend)
    cofre.guardar(gmail.OPERADOR, "gmail_client_secret", client_secret, backend)


def criar_convite(cfg: Config, ambiente=None, backend=None, agora=time.time) -> tuple[str, str]:
    client_id = cofre.obter(gmail.OPERADOR, "gmail_client_id", ambiente, backend)
    if not client_id:
        raise gmail.ErroGmail("o app OAuth do operador não está no cofre (rode 'condoos gmail-operador' uma vez)")
    verifier, challenge = gmail.gerar_pkce()
    state = secrets.token_urlsafe(16)
    arq = _arquivo(cfg.id)
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(json.dumps({"verifier": verifier, "state": state, "criado_em": agora()}))
    arq.chmod(0o600)
    conta = conta_esperada(cfg)
    link = gmail.url_autorizacao(client_id, gmail.REDIRECT_PADRAO, state, challenge, login_hint=conta)
    gestao = (cfg.model_extra or {}).get("gestao", {})
    return link, gmail.mensagem_convite(cfg.condominio.nome, gestao.get("assinatura_cargo", "Equipe do condomínio"), conta or "a conta do condomínio", link)


def concluir_convite(cfg: Config, colado: str, http=gmail._http_padrao, ambiente=None, backend=None, agora=time.time) -> str:
    arq = _arquivo(cfg.id)
    if not arq.exists():
        raise gmail.ErroGmail("não há convite pendente (rode 'condoos gmail-convite <id>')")
    convite = json.loads(arq.read_text())
    if agora() - convite["criado_em"] > VALIDADE_CONVITE_S:
        raise gmail.ErroGmail("o convite tem mais de 24 horas; gere um novo")
    codigo = gmail.extrair_codigo(colado, convite["state"])
    client_id = cofre.obter(gmail.OPERADOR, "gmail_client_id", ambiente, backend)
    client_secret = cofre.obter(gmail.OPERADOR, "gmail_client_secret", ambiente, backend)
    if not (client_id and client_secret):
        raise gmail.ErroGmail("o app OAuth do operador não está no cofre")
    refresh = gmail.trocar_codigo(cfg.id, client_id, client_secret, codigo, http=http, verifier=convite["verifier"])
    # confere a conta ANTES de guardar: autorizar a conta errada não pode ficar valendo
    teste = gmail.Gmail(cfg.id, http, ambiente={**(ambiente or {}), cofre.nome_variavel(cfg.id, "gmail_refresh_token"): refresh,
                                                cofre.nome_variavel(gmail.OPERADOR, "gmail_client_id"): client_id,
                                                cofre.nome_variavel(gmail.OPERADOR, "gmail_client_secret"): client_secret})
    conta = teste.perfil()
    esperada = conta_esperada(cfg)
    if esperada and conta.lower() != esperada.lower():
        raise gmail.ErroGmail(f"a conta autorizada foi {conta}, mas o condomínio usa {esperada}; nada foi guardado")
    cofre.guardar(cfg.id, "gmail_refresh_token", refresh, backend)
    arq.unlink()
    return conta
