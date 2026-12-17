"""Cofre de segredos: variável de ambiente primeiro, Keychain do macOS depois. Nada em arquivo versionado.

Nome da variável: CONDOOS_<ID>_<NOME> (maiúsculas, o que não for letra/dígito vira "_").
No Keychain: serviço "condoos:<id>", conta "<nome>". O valor entra pelo stdin do `security -i`, nunca pela
linha de comando (que aparece em `ps`).
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from typing import Mapping, Protocol


class Backend(Protocol):
    def ler(self, servico: str, conta: str) -> str | None: ...
    def gravar(self, servico: str, conta: str, valor: str) -> None: ...


def nome_variavel(cid: str, nome: str) -> str:
    return "CONDOOS_" + re.sub(r"[^A-Za-z0-9]", "_", f"{cid}_{nome}").upper()


class Keychain:
    def ler(self, servico: str, conta: str) -> str | None:
        r = subprocess.run(["security", "find-generic-password", "-s", servico, "-a", conta, "-w"],
                           capture_output=True, text=True)
        return r.stdout.rstrip("\n") if r.returncode == 0 else None

    def gravar(self, servico: str, conta: str, valor: str) -> None:
        for texto in (servico, conta, valor):
            if re.search(r'["\\\n]', texto):
                raise ValueError('segredo ou nome com aspas, barra invertida ou quebra de linha não é suportado')
        comando = f'add-generic-password -U -s "{servico}" -a "{conta}" -w "{valor}"\n'
        r = subprocess.run(["security", "-i"], input=comando, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("não consegui gravar no Keychain")


def backend_padrao() -> Backend | None:
    return Keychain() if sys.platform == "darwin" else None


def obter(cid: str, nome: str, ambiente: Mapping[str, str] | None = None, backend: Backend | None = None) -> str | None:
    valor = (os.environ if ambiente is None else ambiente).get(nome_variavel(cid, nome))
    if valor:
        return valor
    backend = backend or backend_padrao()
    return backend.ler(f"condoos:{cid}", nome) if backend else None


def guardar(cid: str, nome: str, valor: str, backend: Backend | None = None) -> None:
    backend = backend or backend_padrao()
    if backend is None:
        raise RuntimeError(f"sem Keychain neste sistema: defina a variável de ambiente {nome_variavel(cid, nome)}")
    if not valor:
        raise ValueError("valor vazio")
    backend.gravar(f"condoos:{cid}", nome, valor)
