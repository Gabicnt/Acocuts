"""Utilitários compartilhados do lyric-video-maker.

Tudo aqui é portável (Linux / Termux / Windows): nada de caminhos
absolutos fixos, nada de comando exclusivo de um SO.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import uuid
from pathlib import Path

# Raiz do projeto: src/.. (um nível acima de src/)
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
TEMP_DIR = BASE_DIR / "temp"
ASSETS_DIR = BASE_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
PRESETS_DIR = BASE_DIR / "presets"

for _d in (OUTPUT_DIR, TEMP_DIR, FONTS_DIR, PRESETS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def find_tool(name: str) -> str | None:
    """Localiza ffmpeg/ffprobe no PATH (ou em variável de ambiente).

    No Termux: instale com `pkg install ffmpeg`.
    No Windows: coloque o ffmpeg no PATH ou defina FFMPEG_BIN.
    """
    env_var = {"ffmpeg": "FFMPEG_BIN", "ffprobe": "FFPROBE_BIN"}.get(name)
    if env_var and os.environ.get(env_var):
        candidate = os.environ[env_var]
        if Path(candidate).exists():
            return candidate
    return shutil.which(name)


def ffmpeg_available() -> bool:
    return find_tool("ffmpeg") is not None and find_tool("ffprobe") is not None


def tools_status() -> dict:
    """Status das ferramentas externas, para a GUI mostrar o erro certo."""
    ffmpeg = find_tool("ffmpeg")
    ffprobe = find_tool("ffprobe")
    try:
        import faster_whisper  # noqa: F401
        whisper = "faster-whisper"
    except Exception:
        try:
            import whisper  # noqa: F401
            whisper = "openai-whisper"
        except Exception:
            whisper = None
    try:
        import librosa  # noqa: F401
        beat_engine = "librosa"
    except Exception:
        beat_engine = "numpy-fallback"
    try:
        import onnxruntime  # noqa: F401
        yolo = "onnxruntime"
    except Exception:
        yolo = None
    return {
        "ffmpeg": ffmpeg,
        "ffprobe": ffprobe,
        "ffmpeg_ok": bool(ffmpeg and ffprobe),
        "whisper": whisper,
        "beat_engine": beat_engine,
        "yolo": yolo,
    }


def safe_filename(name: str) -> str:
    """Remove caracteres perigosos de um nome de arquivo enviado pelo usuário."""
    name = Path(name).name
    name = re.sub(r"[^A-Za-z0-9._\- ]+", "_", name).strip()
    return name or f"arquivo-{uuid.uuid4().hex[:8]}"


def new_job_id() -> str:
    return uuid.uuid4().hex[:12]


def probe_duration(path: str | Path) -> float | None:
    """Duração em segundos via ffprobe (None se falhar / sem ffprobe)."""
    ffprobe = find_tool("ffprobe")
    if not ffprobe:
        return None
    try:
        out = subprocess.run(
            [ffprobe, "-v", "quiet", "-show_entries", "format=duration",
             "-of", "json", str(path)],
            capture_output=True, text=True, timeout=30,
        )
        return float(json.loads(out.stdout)["format"]["duration"])
    except Exception:
        return None


def probe_size(path: str | Path) -> tuple[int, int] | None:
    """(largura, altura) do primeiro stream de vídeo, ou None."""
    ffprobe = find_tool("ffprobe")
    if not ffprobe:
        return None
    try:
        out = subprocess.run(
            [ffprobe, "-v", "quiet", "-select_streams", "v:0",
             "-show_entries", "stream=width,height", "-of", "json", str(path)],
            capture_output=True, text=True, timeout=30,
        )
        s = json.loads(out.stdout)["streams"][0]
        return int(s["width"]), int(s["height"])
    except Exception:
        return None
