"""Configuração do condomínio (condominios/<id>/config.yaml), validada com pydantic.

Valida só o que o motor usa; o restante da config (textos dos prompts) passa como está (`extra="allow"`).
Dado sensível (nome, e-mail, id) NÃO vem daqui: vem de privado.yaml (fora do Git) ou do cofre/variável de ambiente.
"""
from __future__ import annotations

import os
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

RAIZ = Path(__file__).resolve().parents[2]


class _Livre(BaseModel):
    model_config = ConfigDict(extra="allow")


class Condominio(_Livre):
    id: str
    nome: str
    nome_curto: str

    @field_validator("id")
    @classmethod
    def _id_seguro(cls, v: str) -> str:
        if not v or "/" in v or "\\" in v or v.startswith(".") or v in {"..", "."}:
            raise ValueError("id de condomínio inválido (vira nome de pasta)")
        return v


class FeriadoLocal(_Livre):
    data: str  # "DD/MM" (todo ano) ou "AAAA-MM-DD" (só aquele ano)
    nome: str = ""

    @field_validator("data")
    @classmethod
    def _data_valida(cls, v: str) -> str:
        import re
        if not (re.fullmatch(r"\d{2}/\d{2}", v) or re.fullmatch(r"\d{4}-\d{2}-\d{2}", v)):
            raise ValueError("feriado local precisa ser 'DD/MM' ou 'AAAA-MM-DD'")
        return v


class Calendario(_Livre):
    fuso: str = "America/Sao_Paulo"
    feriados_locais: list[FeriadoLocal] = []  # estaduais e municipais: quem opera confere na fonte oficial
    pontos_facultativos_nao_uteis: bool = True  # Carnaval e Corpus Christi: por segurança, não contam como dia útil

    @field_validator("fuso")
    @classmethod
    def _fuso_existe(cls, v: str) -> str:
        ZoneInfo(v)
        return v


class EmailSemanal(_Livre):
    cron: str
    dia: str = ""


class Financeiro(_Livre):
    inadimplencia_dias: int = Field(default=45, ge=1)
    dia_vencimento: int = Field(default=10, ge=1, le=28)  # dia do mês em que a taxa vence (conta os dias de atraso)


class Vencimentos(_Livre):
    janela_manutencao_dias: int = Field(default=30, ge=0)
    janela_contrato_dias: int = Field(default=60, ge=0)
    janela_garantia_dias: int = Field(default=60, ge=0)


class Aplicacao(_Livre):
    versao_core: str = ""
    situacao: str = "rascunho"

    @field_validator("situacao")
    @classmethod
    def _estado_valido(cls, v: str) -> str:
        if v not in ("rascunho", "sombra", "producao"):
            raise ValueError(f"aplicacao.situacao precisa ser rascunho, sombra ou producao (veio '{v}')")
        return v


class Config(_Livre):
    aplicacao: Aplicacao = Aplicacao()
    condominio: Condominio
    calendario: Calendario = Calendario()
    email_semanal: EmailSemanal
    financeiro: Financeiro = Financeiro()
    vencimentos: Vencimentos = Vencimentos()
    modulos: dict[str, bool] = {}
    privado: dict = {}

    @property
    def id(self) -> str:
        return self.condominio.id

    @property
    def estado(self) -> str:
        return self.aplicacao.situacao

    @property
    def fuso(self) -> ZoneInfo:
        return ZoneInfo(self.calendario.fuso)


def pasta_condominios() -> Path:
    return Path(os.environ.get("CONDOOS_CONDOMINIOS", RAIZ / "condominios"))


def pasta_dados(cid: str) -> Path:
    """Onde ficam banco, trava e áudios do condomínio. Fora do Git e de pastas sincronizadas (ver .gitignore e seguranca.md)."""
    base = Path(os.environ.get("CONDOOS_DATA", RAIZ / "data"))
    return base / cid


def carregar(cid: str) -> Config:
    pasta = pasta_condominios() / cid
    arq = pasta / "config.yaml"
    if not arq.exists():
        raise FileNotFoundError(f"condomínio '{cid}' não encontrado em {pasta}")
    dados = yaml.safe_load(arq.read_text(encoding="utf-8")) or {}
    priv = pasta / "privado.yaml"
    dados["privado"] = (yaml.safe_load(priv.read_text(encoding="utf-8")) or {}) if priv.exists() else {}
    cfg = Config.model_validate(dados)
    if cfg.condominio.id != cid:
        raise ValueError(f"{arq}: condominio.id '{cfg.condominio.id}' difere da pasta '{cid}'")
    return cfg
