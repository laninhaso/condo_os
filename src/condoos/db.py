"""Banco do condomínio: SQLite em WAL agora, Postgres depois (a camada de escrita não depende do SQLite)."""
from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine, create_engine, event

from .config import pasta_dados


def caminho_banco(cid: str) -> Path:
    return pasta_dados(cid) / "condo.db"


def criar_engine(cid: str) -> Engine:
    pasta_dados(cid).mkdir(parents=True, exist_ok=True)
    (pasta_dados(cid)).chmod(0o700)
    engine = create_engine(f"sqlite:///{caminho_banco(cid)}")

    @event.listens_for(engine, "connect")
    def _config(dbapi, _):
        dbapi.isolation_level = None  # quem decide quando começa a transação somos nós (BEGIN IMMEDIATE nas escritas)
        cur = dbapi.cursor()
        cur.execute("PRAGMA journal_mode=WAL")  # leitores não bloqueiam o escritor
        cur.execute("PRAGMA synchronous=NORMAL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA busy_timeout=30000")
        cur.close()

    return engine


def migrar(cid: str, destino: str = "head") -> None:
    """Aplica as migrações (Alembic) ao banco do condomínio."""
    from alembic import command
    from alembic.config import Config as AlembicConfig

    cfg = AlembicConfig()
    cfg.set_main_option("script_location", str(Path(__file__).parent / "migracoes"))
    engine = criar_engine(cid)
    cfg.attributes["engine"] = engine
    try:
        command.upgrade(cfg, destino)
    finally:
        engine.dispose()
