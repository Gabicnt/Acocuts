"""Legendas: modelo interno, SRT / JSON / ASS.

Modelo interno (o que a GUI edita): lista de dicts
    {"start": float, "end": float, "text": str}
Funções de edição (dividir / mesclar / adicionar / remover) são puras,
para a GUI poder chamá-las via API sem tocar em arquivo.
"""
from __future__ import annotations

import json
import re
from pathlib import Path


def _fmt_srt(t: float) -> str:
    h, r = divmod(max(0.0, t), 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"


def _parse_srt_time(s: str) -> float:
    m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)", s.strip())
    if not m:
        raise ValueError(f"Tempo SRT inválido: {s!r}")
    h, mi, sec, ms = map(int, m.groups())
    return h * 3600 + mi * 60 + sec + ms / 1000.0


def to_srt(subs: list[dict]) -> str:
    out = []
    for i, s in enumerate(subs, 1):
        out.append(f"{i}\n{_fmt_srt(s['start'])} --> {_fmt_srt(s['end'])}\n{s['text'].strip()}\n")
    return "\n".join(out)


def from_srt(text: str) -> list[dict]:
    subs, blocks = [], re.split(r"\n\s*\n", text.strip())
    for b in blocks:
        lines = [l for l in b.strip().splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        # linha 0 pode ser o índice; a linha de tempo tem "-->"
        time_line = next((l for l in lines if "-->" in l), None)
        if not time_line:
            continue
        a, b_ = time_line.split("-->")
        txt = "\n".join(lines[lines.index(time_line) + 1:])
        subs.append({"start": _parse_srt_time(a), "end": _parse_srt_time(b_),
                     "text": txt.strip()})
    return sorted(subs, key=lambda s: s["start"])


def to_json(subs: list[dict]) -> str:
    return json.dumps(subs, ensure_ascii=False, indent=2)


def from_json(text: str) -> list[dict]:
    data = json.loads(text)
    if isinstance(data, dict):
        data = data.get("segments", data.get("subtitles", []))
    return [{"start": float(s["start"]), "end": float(s["end"]),
             "text": str(s["text"])} for s in data]


def _ass_time(t: float) -> str:
    h, r = divmod(max(0.0, t), 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{int(s):02d}.{int((s % 1) * 100):02d}"


def _ass_color(hexcolor: str) -> str:
    """#RRGGBB -> &HBBGGRR& (formato ASS, com alfa 00 = opaco)."""
    h = hexcolor.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H00{b}{g}{r}".upper()


def to_ass(subs: list[dict], style: dict, font_path: str | None = None) -> str:
    """Gera .ass com o estilo configurado na GUI (fonte, tamanho, contorno...)."""
    from .fonts import font_family_name
    font = style.get("font_name", "Oswald")
    if font_path:
        font = font_family_name(font_path)
    size = style.get("font_size", 64)
    # Esticar a letra: ScaleX/ScaleY do ASS, em % (100 = normal).
    try:
        scale_x = max(50, min(200, int(style.get("scale_x", 100))))
    except (TypeError, ValueError):
        scale_x = 100
    try:
        scale_y = max(50, min(200, int(style.get("scale_y", 100))))
    except (TypeError, ValueError):
        scale_y = 100
    primary = _ass_color(style.get("color", "#FFFFFF"))
    outline_c = _ass_color(style.get("outline_color", "#000000"))
    shadow_c = _ass_color(style.get("shadow_color", "#000000"))
    outline = style.get("outline", 3)
    shadow = style.get("shadow", 2)
    # Posição vertical (Alignment ASS): 2=baixo-centro, 5=meio-centro, 8=topo-centro.
    align = { "bottom": 2, "middle": 5, "top": 8 }.get(style.get("position", "bottom"), 2)
    margin_v = style.get("margin_v", 60)
    header = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n"
        "WrapStyle: 0\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, "
        "SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
        "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{font},{size},{primary},&H000000FF,{outline_c},{shadow_c},"
        f"1,0,0,0,{scale_x},{scale_y},0,0,1,{outline},{shadow},{align},20,20,{margin_v},1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, "
        "MarginV, Effect, Text\n"
    )
    events = "".join(
        f"Dialogue: 0,{_ass_time(s['start'])},{_ass_time(s['end'])},Default,,0,0,0,,"
        f"{s['text'].strip().replace(chr(10), chr(92) + 'N')}\n" for s in subs)
    return header + events


def clip_subtitles(subs: list[dict], start: float, end: float) -> list[dict]:
    """Recorta as legendas para o trecho [start, end) e desloca p/ 0.

    Mantém só as linhas que cruzam o trecho, aparando início/fim
    nas bordas do trecho. Linhas fora do trecho somem.
    """
    out = []
    for s in subs:
        if s["end"] <= start or s["start"] >= end:
            continue
        out.append({
            "start": round(max(s["start"], start) - start, 3),
            "end": round(min(s["end"], end) - start, 3),
            "text": s["text"],
        })
    return [s for s in out if s["end"] > s["start"]]


# --- Edição manual (usada pela aba Legendas) ---
def split_line(subs: list[dict], index: int, at: float) -> list[dict]:
    s = subs[index]
    if not (s["start"] < at < s["end"]):
        raise ValueError("O ponto de divisão deve estar dentro da linha.")
    words = s["text"].split()
    half = max(1, len(words) // 2)
    a = {"start": s["start"], "end": round(at, 3), "text": " ".join(words[:half])}
    b = {"start": round(at, 3), "end": s["end"], "text": " ".join(words[half:]) or s["text"]}
    return subs[:index] + [a, b] + subs[index + 1:]


def merge_lines(subs: list[dict], index: int) -> list[dict]:
    if index < 0 or index + 1 >= len(subs):
        raise ValueError("Não há próxima linha para mesclar.")
    a, b = subs[index], subs[index + 1]
    merged = {"start": a["start"], "end": b["end"],
              "text": f"{a['text'].strip()} {b['text'].strip()}".strip()}
    return subs[:index] + [merged] + subs[index + 2:]


def add_line(subs: list[dict], start: float, end: float, text: str) -> list[dict]:
    out = sorted(subs + [{"start": float(start), "end": float(end), "text": text}],
                 key=lambda s: s["start"])
    return out


def remove_line(subs: list[dict], index: int) -> list[dict]:
    return subs[:index] + subs[index + 1:]
