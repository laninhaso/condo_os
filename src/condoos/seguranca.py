"""Segurança da instância: estados, permissões de arquivo e pasta de dados fora de nuvem sincronizada.

Funções puras (sem banco, sem rede) para que o `prontidao`, o `promover` e os jobs usem a mesma regra.
"""
from __future__ import annotations

import importlib.util
import os
import stat
from pathlib import Path

from .config import RAIZ

ESTADOS = ("rascunho", "sombra", "producao")
ARQUIVO_PRIVADO = 0o600
PASTA_PRIVADA = 0o700

# Pedaços de caminho típicos de pastas que o sistema sincroniza com a nuvem (macOS, Windows e Linux).
PASTAS_SINCRONIZADAS = ("mobile documents", "icloud", "onedrive", "dropbox", "google drive", "googledrive",
                        "my drive", "meu drive", "cloudstorage", "nextcloud", "pcloud", "box sync")


class ErroEstado(ValueError):
    """A ação exige um estado de instância que a instância não tem."""


def exigir_producao(estado: str, acao: str) -> None:
    if estado != "producao":
        raise ErroEstado(f"'{acao}' só é permitido em instância em 'producao' (estado atual: '{estado}'). "
                         f"Use 'condoos promover <id>' depois que 'prontidao' passar.")


def _posix() -> bool:
    return os.name == "posix"


def modo(caminho: Path) -> int:
    return stat.S_IMODE(caminho.stat().st_mode)


def permissao_frouxa(caminho: Path) -> bool:
    """True se grupo/outros têm qualquer acesso ao arquivo ou pasta (só vale em sistemas POSIX)."""
    return _posix() and caminho.exists() and bool(modo(caminho) & 0o077)


def arquivos_privados(pasta_condominio: Path, pasta_dados: Path) -> list[tuple[Path, int]]:
    """(caminho, modo desejado) de tudo que guarda dado sensível e já existe."""
    alvos: list[tuple[Path, int]] = [(pasta_condominio / "privado.yaml", ARQUIVO_PRIVADO),
                                     (pasta_condominio / ".env", ARQUIVO_PRIVADO),
                                     (RAIZ / ".env", ARQUIVO_PRIVADO)]
    if pasta_dados.exists():
        alvos.append((pasta_dados, PASTA_PRIVADA))
        for p in pasta_dados.rglob("*"):
            alvos.append((p, PASTA_PRIVADA if p.is_dir() else ARQUIVO_PRIVADO))
    return [(p, m) for p, m in alvos if p.exists()]


def verificar_permissoes(pasta_condominio: Path, pasta_dados: Path) -> list[str]:
    if not _posix():
        return []
    return [f"{p}: permissão {modo(p):o}; precisa ser {m:o} (rode 'condoos corrigir-permissoes')"
            for p, m in arquivos_privados(pasta_condominio, pasta_dados) if modo(p) & 0o077]


def corrigir_permissoes(pasta_condominio: Path, pasta_dados: Path) -> list[Path]:
    corrigidos = []
    if not _posix():
        return corrigidos
    for p, m in arquivos_privados(pasta_condominio, pasta_dados):
        if modo(p) & 0o077:
            p.chmod(m)
            corrigidos.append(p)
    return corrigidos


def caminho_sincronizado(caminho: Path) -> str | None:
    """Devolve o pedaço do caminho que indica pasta sincronizada com a nuvem, ou None."""
    for parte in Path(os.path.realpath(caminho)).parts + tuple(caminho.parts):
        baixa = parte.lower()
        if any(baixa == s or baixa.startswith(s + " ") or baixa.startswith(s + "-") for s in PASTAS_SINCRONIZADAS):
            return parte
    return None


def carregar_aplicar():
    """Carrega ferramentas/aplicar.py (o motor de templates), que não é um pacote instalado."""
    arq = RAIZ / "ferramentas" / "aplicar.py"
    if not arq.exists():
        raise FileNotFoundError("ferramentas/aplicar.py não encontrado: este comando precisa do repositório completo")
    spec = importlib.util.spec_from_file_location("condoos_aplicar", arq)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
