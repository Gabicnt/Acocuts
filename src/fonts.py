"""Gerenciamento de fontes (upload .ttf/.otf + presets de estilo).

- Fonte padrão: estilo condensado alto (Bebas/Oswald/Impact). NÃO
  embutimos fonte proprietária: o projeto procura, nesta ordem,
  uma fonte enviada pelo usuário em assets/fonts/, uma fonte
  condensada do sistema (ex.: Oswald / DejaVu Sans Condensed) e,
  por último, a DejaVu Sans do sistema. O README explica como baixar
  a Bebas Neue / Oswald (licença livre, OFL) e colocar em assets/fonts/.
- Presets de estilo ficam em presets/*.json e são editáveis na GUI.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from .utils import FONTS_DIR, PRESETS_DIR

# Candidatos de fonte condensada no sistema (Linux/Termux/Windows).
SYSTEM_CANDIDATES = [
    "Oswald-Regular.ttf", "Oswald-Bold.ttf", "BebasNeue-Regular.ttf",
    "DejaVuSansCondensed-Bold.ttf", "DejaVuSansCondensed.ttf",
    "LiberationSansNarrow-Bold.ttf", "ArialNarrowBold.ttf",
    "DejaVuSans-Bold.ttf", "DejaVuSans.ttf",
]

DEFAULT_STYLE = {
    "font_name": "Oswald",
    "font_size": 64,
    "color": "#FFFFFF",
    "outline_color": "#000000",
    "shadow_color": "#000000",
    "outline": 3,
    "shadow": 2,
    "position": "bottom",      # bottom | middle | top
    "margin_v": 60,
    "alignment": "center",
    "max_chars_per_line": 32,
}


def list_fonts() -> list[dict]:
    """Fontes disponíveis: enviadas + do sistema (se encontradas)."""
    out = []
    for p in sorted(FONTS_DIR.glob("*.ttf")) + sorted(FONTS_DIR.glob("*.otf")):
        out.append({"name": p.stem, "path": str(p), "source": "upload"})
    for name in SYSTEM_CANDIDATES:
        for base in (Path("/usr/share/fonts"), Path("/usr/share/fonts/truetype"),
                     Path.home() / ".fonts",
                     Path("C:/Windows/Fonts")):
            hit = next(base.rglob(name), None) if base.exists() else None
            if hit:
                out.append({"name": hit.stem, "path": str(hit), "source": "system"})
                break
    seen, uniq = set(), []
    for f in out:
        if f["name"] not in seen:
            seen.add(f["name"])
            uniq.append(f)
    return uniq


def resolve_font_path(font_name: str | None) -> str | None:
    """Resolve o caminho de uma fonte pelo nome (upload primeiro)."""
    if not font_name:
        return None
    for f in list_fonts():
        if f["name"].lower() == font_name.lower():
            return f["path"]
    return None


def load_preset(name: str) -> dict:
    p = PRESETS_DIR / f"{name}.json"
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
        style = {**DEFAULT_STYLE, **data.get("subtitle_style", {})}
        return {**data, "subtitle_style": style}
    return {"subtitle_style": dict(DEFAULT_STYLE)}


def save_preset(name: str, data: dict) -> Path:
    p = PRESETS_DIR / f"{name}.json"
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def save_uploaded_font(src_path: str | Path, filename: str) -> Path:
    dst = FONTS_DIR / filename
    shutil.copyfile(src_path, dst)
    return dst
