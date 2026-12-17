"""Camada única de escrita.

Todo código que grava no banco passa por `Repositorio.escrita()`:
  - um lock de arquivo (`escrita.lock`) serializa os processos (síndica no Telegram, job semanal, importação…);
  - a transação começa com BEGIN IMMEDIATE, então nenhum outro escritor entra no meio;
  - cada alteração deixa linha em `auditoria`;
  - não existe método de exclusão: linha nunca é apagada (regra herdada das planilhas).
Leituras usam `leitura()` e não pedem lock (o WAL deixa ler enquanto alguém escreve).
"""
from __future__ import annotations

import fcntl
import json
import threading
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Iterator, TypeVar

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from .config import pasta_dados
from .db import criar_engine

T = TypeVar("T")
_TRAVA_THREADS = threading.Lock()


def _texto(v: Any) -> Any:
    return v.isoformat() if isinstance(v, (date, datetime)) else str(v) if isinstance(v, Decimal) else v


class Escritor:
    """Entregue por `Repositorio.escrita()`; vale só dentro do bloco."""

    def __init__(self, sessao: Session, origem: str, agora):
        self.sessao, self.origem, self._agora = sessao, origem, agora
        self.mudou = False  # o último upsert criou ou alterou algo?

    def _auditar(self, obj, acao: str, detalhes: dict | None = None) -> None:
        from .modelos import Auditoria
        ident = ",".join(str(getattr(obj, c.key, "")) for c in inspect(type(obj)).mapper.column_attrs
                         if c.key != "id" and c.columns[0].unique) or str(getattr(obj, "id", ""))
        self.sessao.add(Auditoria(quando=self._agora(), origem=self.origem, tabela=obj.__tablename__,
                                  registro=ident[:160], acao=acao,
                                  detalhes=json.dumps(detalhes, ensure_ascii=False, default=_texto) if detalhes else None))

    def upsert(self, modelo: type[T], chave: dict[str, Any], valores: dict[str, Any] | None = None) -> tuple[T, bool]:
        """Cria ou altera a linha identificada por `chave`. Devolve (linha, criada). Só grava o que mudou."""
        valores = valores or {}
        self.mudou = False
        obj = self.sessao.execute(select(modelo).filter_by(**chave)).scalar_one_or_none()
        if obj is None:
            obj = modelo(**chave, **valores)
            self.sessao.add(obj)
            self.sessao.flush()
            self._auditar(obj, "criou", {k: [None, v] for k, v in valores.items()})
            self.mudou = True
            return obj, True
        mudou = {}
        for campo, novo in valores.items():
            antigo = getattr(obj, campo)
            if antigo != novo:
                mudou[campo] = [antigo, novo]
                setattr(obj, campo, novo)
        if mudou:
            self.sessao.flush()
            self._auditar(obj, "alterou", mudou)
            self.mudou = True
        return obj, False

    def adicionar(self, obj: T) -> T:
        """Insere uma linha nova (sem chave natural, ex.: relato)."""
        self.sessao.add(obj)
        self.sessao.flush()
        self._auditar(obj, "criou")
        return obj

    def anexar_historico(self, pendencia, texto: str, fonte: str | None = None) -> None:
        """Acrescenta ao histórico da pendência no formato das planilhas; nunca reescreve o que já estava."""
        dia = self._agora().strftime("%d/%m/%Y")
        trecho = f"; {dia}: {texto}" + (f" (fonte: {fonte})" if fonte else "")
        pendencia.historico = (pendencia.historico or "") + trecho
        pendencia.atualizado_em = self._agora().date()
        self.sessao.flush()
        self._auditar(pendencia, "alterou", {"historico": ["…", trecho]})


class Repositorio:
    def __init__(self, cid: str, relogio=None, engine=None):
        self.cid = cid
        self.engine = engine or criar_engine(cid)
        self._agora = relogio or datetime.now
        self._arq_trava = pasta_dados(cid) / "escrita.lock"

    def fechar(self) -> None:
        self.engine.dispose()

    @contextmanager
    def leitura(self) -> Iterator[Session]:
        with Session(self.engine) as s:
            yield s

    @contextmanager
    def escrita(self, origem: str) -> Iterator[Escritor]:
        with _TRAVA_THREADS, open(self._arq_trava, "a") as trava:
            fcntl.flock(trava, fcntl.LOCK_EX)  # outros processos esperam aqui
            try:
                with self.engine.connect() as conn:
                    conn.exec_driver_sql("BEGIN IMMEDIATE")
                    sessao = Session(bind=conn, expire_on_commit=False)
                    try:
                        yield Escritor(sessao, origem, self._agora)
                        sessao.flush()
                        conn.commit()
                    except BaseException:
                        conn.rollback()
                        raise
                    finally:
                        sessao.close()
            finally:
                fcntl.flock(trava, fcntl.LOCK_UN)
