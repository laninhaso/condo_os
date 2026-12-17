"""Download do balancete no portal da administradora (Prosind e similares), com Playwright.

- Usuário e senha SÓ do cofre (`portal_usuario`, `portal_senha`); nunca em arquivo, log, captura de tela ou erro.
- O portal é descrito na config (`administradora.portal`: url, seletores, cron); nada do site fica no código.
- Plano B preservado: sem configuração, sem Playwright ou com falha, o job só avisa e a pessoa coloca o PDF em
  `data/<id>/administradora/` (nome `balancete-AAAA-MM.pdf`); o resto do sistema não depende do portal.
- Playwright é opcional: `pip install -e '.[portal]'` e `playwright install chromium`.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol

from . import cofre
from . import config as cfgmod


class ErroPortal(Exception):
    """Mensagens daqui nunca carregam usuário, senha nem texto da página."""


class Pagina(Protocol):  # o pedaço de Playwright que usamos (e que os testes substituem)
    def goto(self, url: str) -> None: ...
    def fill(self, seletor: str, valor: str) -> None: ...
    def click(self, seletor: str) -> None: ...
    def baixar(self, seletor: str, destino: Path) -> None: ...


def pasta(cid: str) -> Path:
    p = cfgmod.pasta_dados(cid) / "administradora"
    p.mkdir(parents=True, exist_ok=True)
    os.chmod(p, 0o700)
    return p


def arquivo_do_mes(cid: str, competencia: str) -> Path:
    return pasta(cid) / f"balancete-{competencia}.pdf"


def portal_config(cfg) -> dict:
    return (((cfg.model_extra or {}).get("administradora") or {}).get("portal")) or {}


def baixar_balancete(cfg, competencia: str, pagina: Pagina, ambiente=None, backend=None) -> Path:
    """Login, abre o balancete da competência e baixa o PDF. `competencia` = AAAA-MM."""
    c = portal_config(cfg)
    faltam = [k for k in ("url", "sel_usuario", "sel_senha", "sel_entrar", "url_balancete", "sel_baixar") if not c.get(k)]
    if faltam:
        raise ErroPortal("administradora.portal incompleto na config: " + ", ".join(faltam))
    usuario, segredo = cofre.obter(cfg.id, "portal_usuario", ambiente, backend), cofre.obter(cfg.id, "portal_senha", ambiente, backend)
    if not usuario or not segredo:
        raise ErroPortal("portal_usuario/portal_senha não estão no cofre")
    destino = arquivo_do_mes(cfg.id, competencia)
    try:
        pagina.goto(c["url"])
        pagina.fill(c["sel_usuario"], usuario)
        pagina.fill(c["sel_senha"], segredo)
        pagina.click(c["sel_entrar"])
        pagina.goto(c["url_balancete"].replace("{competencia}", competencia).replace("{ano}", competencia[:4]).replace("{mes}", competencia[5:]))
        pagina.baixar(c["sel_baixar"], destino)
    except Exception as e:  # noqa: BLE001 (o texto do erro do navegador pode conter dados da página: só o tipo vai adiante)
        raise ErroPortal(f"falha no portal ({type(e).__name__})") from None
    if not destino.exists() or destino.stat().st_size == 0:
        raise ErroPortal("o portal não entregou o arquivo")
    os.chmod(destino, 0o600)
    return destino


class PaginaPlaywright:
    """Implementação real. Sem vídeo, sem trace, sem screenshot: nada que possa capturar a senha digitada."""

    def __init__(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise ErroPortal("playwright não instalado: pip install -e '.[portal]' && playwright install chromium") from None
        self._pw = sync_playwright().start()
        self._nav = self._pw.chromium.launch()
        self._pag = self._nav.new_context(accept_downloads=True).new_page()

    def goto(self, url):
        self._pag.goto(url)

    def fill(self, seletor, valor):
        self._pag.fill(seletor, valor)

    def click(self, seletor):
        self._pag.click(seletor)

    def baixar(self, seletor, destino):
        with self._pag.expect_download() as d:
            self._pag.click(seletor)
        d.value.save_as(str(destino))

    def fechar(self):
        self._nav.close()
        self._pw.stop()
