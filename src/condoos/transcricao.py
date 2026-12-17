"""Áudio -> texto, 100% local (nada de áudio sai da máquina; LGPD).

`faster-whisper` roda em CPU no macOS (modelo `small` por padrão; `medium` é mais fiel e mais lento).
É dependência opcional (`pip install -e .[voz]`); o resto do sistema funciona sem ela.
"""
from __future__ import annotations

from pathlib import Path
from typing import Protocol


class Transcritor(Protocol):
    def transcrever(self, arquivo: Path) -> str: ...


class SemTranscritor(Exception):
    pass


class FasterWhisper:
    def __init__(self, modelo: str = "small", idioma: str = "pt"):
        self.modelo_nome, self.idioma, self._modelo = modelo, idioma, None

    def transcrever(self, arquivo: Path) -> str:
        if self._modelo is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError:
                raise SemTranscritor("faster-whisper não instalado: pip install -e '.[voz]'") from None
            self._modelo = WhisperModel(self.modelo_nome, device="cpu", compute_type="int8")
        trechos, _ = self._modelo.transcribe(str(arquivo), language=self.idioma, vad_filter=True)
        return " ".join(t.text.strip() for t in trechos).strip()


def padrao(cfg) -> Transcritor:
    extra = (cfg.model_extra or {}).get("telegram", {}) or {}
    return FasterWhisper(extra.get("whisper_modelo", "small"))
