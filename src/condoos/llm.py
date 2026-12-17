"""Camada LLM pontual e plugável: `completar(backend, prompt, Modelo)`.

Regras (LGPD e confiança):
- O LLM nunca decide nem escreve no banco: devolve dados validados por pydantic, e quem usa transforma em *proposta*.
- Saída fora do esquema é rejeitada (uma nova tentativa, depois erro). Nada de "consertar" resposta.
- O prompt passa por `anonimizar` (CPF, CNPJ, telefone, e-mail) antes de sair do processo.
- O padrão é um servidor LOCAL (Ollama/vLLM, API compatível com OpenAI). Servidor fora da máquina exige
  `llm.permitir_nuvem: true` na config, escolha explícita do dono.
- Sem `llm.backend` na config, o módulo está desligado.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)

_SENSIVEL = [
    (re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"), "[cpf]"),
    (re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"), "[cnpj]"),
    (re.compile(r"\(?\b\d{2}\)?[\s.-]?9?\d{4}-\d{4}\b"), "[telefone]"),
    (re.compile(r"[\w.%+-]+@[\w.-]+\.[a-z]{2,}", re.I), "[email]"),
]
LOCAIS = {"localhost", "127.0.0.1", "::1"}


class ErroLLM(ValueError):
    pass


class SaidaInvalida(ErroLLM):
    pass


class Backend(Protocol):
    def gerar(self, sistema: str, prompt: str, esquema: dict) -> str: ...


def anonimizar(texto: str) -> str:
    for padrao, troca in _SENSIVEL:
        texto = padrao.sub(troca, texto)
    return texto


def _http_padrao(url: str, corpo: bytes, cabecalhos: dict) -> dict:
    req = urllib.request.Request(url, data=corpo, method="POST", headers=cabecalhos)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:  # noqa: S310 (url vem da config do dono)
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise ErroLLM(f"servidor de LLM respondeu HTTP {e.code}") from None
    except urllib.error.URLError as e:
        raise ErroLLM(f"sem conexão com o servidor de LLM ({type(e.reason).__name__})") from None


class Compativel:
    """Qualquer servidor com a API /v1/chat/completions (Ollama, vLLM, LM Studio, nuvem)."""

    def __init__(self, url: str, modelo: str, chave: str | None = None, http: Callable = _http_padrao):
        self.url, self.modelo, self.chave, self.http = url.rstrip("/"), modelo, chave, http

    def gerar(self, sistema: str, prompt: str, esquema: dict) -> str:
        corpo = {"model": self.modelo, "temperature": 0,
                 "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": prompt}],
                 "response_format": {"type": "json_schema", "json_schema": {"name": "saida", "schema": esquema}}}
        cab = {"Content-Type": "application/json"}
        if self.chave:
            cab["Authorization"] = f"Bearer {self.chave}"
        r = self.http(f"{self.url}/chat/completions", json.dumps(corpo).encode(), cab)
        try:
            return r["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise ErroLLM("resposta do servidor de LLM em formato inesperado") from None


def criar_backend(cfg, ambiente=None, backend_cofre=None, http: Callable = _http_padrao) -> Backend | None:
    """Lê `llm:` da config. Devolve None se o módulo está desligado."""
    from . import cofre
    c = (cfg.model_extra or {}).get("llm") or {}
    if not c.get("backend"):
        return None
    if c["backend"] != "compativel":
        raise ErroLLM(f"llm.backend desconhecido: {c['backend']} (use 'compativel')")
    url = c.get("url", "http://127.0.0.1:11434/v1")
    host = urllib.parse.urlparse(url).hostname or ""
    if host not in LOCAIS and not c.get("permitir_nuvem"):
        raise ErroLLM(f"llm.url aponta para fora da máquina ({host}); só com llm.permitir_nuvem: true")
    if not c.get("modelo"):
        raise ErroLLM("llm.modelo não definido")
    return Compativel(url, c["modelo"], cofre.obter(cfg.id, "llm_chave", ambiente, backend_cofre), http)


def completar(backend: Backend, prompt: str, modelo: type[T], sistema: str = "", tentativas: int = 2) -> T:
    """Pergunta, valida e devolve. Prompt anonimizado; saída inválida não é aproveitada."""
    esquema = modelo.model_json_schema()
    ultimo = ""
    for _ in range(tentativas):
        bruto = backend.gerar(sistema, anonimizar(prompt), esquema)
        try:
            return modelo.model_validate_json(bruto)
        except ValidationError as e:
            ultimo = f"{e.error_count()} erro(s) de esquema"
    raise SaidaInvalida(f"saída do LLM fora do esquema ({ultimo})")
