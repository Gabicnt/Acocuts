"""Renderização real com ffmpeg (filter_complex), em chunks, com logs.

Pipeline (tudo local, sem GPU):
1. Cada mídia base (vídeo ou imagem) vira um segmento cobrindo um
   trecho entre batidas (corte seco) ou um trecho fixo (troca de cena).
2. Aplica-se scale/crop/pad p/ a resolução de saída, squash & stretch
   (setdar + scale), zoom progressivo (zoompan p/ imagens; scale
   animado p/ vídeo), shake leve na batida e fade de entrada/saída.
3. Concatena-se tudo, sobrepõe-se o card de encerramento (overlay +
   drawtext) no intervalo configurado e queimam-se as legendas via
   filtro `ass` (arquivo .ass gerado por subtitles.py).
4. O áudio da mixagem final entra como trilha, com `-shortest`.

Se o ffmpeg não existir, render_job() levanta RuntimeError ANTES de
qualquer coisa — a GUI mostra o erro e NÃO finge que renderizou.
Progresso: a função aceita um callback on_log/on_progress e o app.py
expõe isso em /api/status.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from .effects import squash_stretch_params
from .subtitles import clip_subtitles, to_ass
from .utils import TEMP_DIR, find_tool, probe_duration, probe_size

RESOLUTIONS = {
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
}


def resolve_resolution(name: str, custom: tuple[int, int] | None = None) -> tuple[int, int]:
    if name == "custom" and custom:
        w, h = custom
        return (int(w) // 2 * 2, int(h) // 2 * 2)  # H.264 exige pares
    return RESOLUTIONS.get(name, RESOLUTIONS["9:16"])


def _is_image(path: str | Path) -> bool:
    return Path(path).suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def _segment_filter(idx: int, path: str | Path, seg_dur: float,
                    w: int, h: int, squash: str, intensity: float,
                    zoom: bool, shake: bool) -> str:
    """Filtro de um segmento: [i:v] -> [v{i}] já no tamanho de saída."""
    sx, sy = squash_stretch_params(squash, intensity)
    # scale p/ cobrir a tela, crop central, depois squash (setdar+scale).
    tw, th = int(w * sx), int(h * sy)
    parts = []
    if _is_image(path):
        # zoompan: zoom progressivo 1.0 -> 1.12 ao longo do segmento.
        frames = max(1, int(seg_dur * 30))
        parts.append(
            f"scale={tw * 2}:{th * 2},zoompan=z='min(zoom+0.0012,1.12)':"
            f"d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={tw}x{th},"
            f"trim=0:{seg_dur},setpts=PTS-STARTPTS")
    else:
        # Cada segmento reutiliza o clipe do início, cortado na duração
        # do trecho entre batidas (o vídeo final é cortado pelo áudio).
        parts.append(
            f"trim=0:{seg_dur},setpts=PTS-STARTPTS,"
            f"scale={tw}:{th}:force_original_aspect_ratio=increase,"
            f"crop={tw}:{th},setsar=1")
        if zoom:
            parts.append(f"scale={int(tw * 1.12)}:{int(th * 1.12)},crop={tw}:{th}")
    if shake:
        # Tremor leve via crop deslocado senoidal (eq. simples, sem depender de tempo absoluto).
        parts.append("crop=w='iw-8':h='ih-8':x='4+4*sin(t*40)':y='4+4*cos(t*33)'")
        parts.append(f"pad={tw}:{th}:4:4:black")
    # O squash comprime/estica o CONTEÚDO, mas a saída continua w x h:
    # se o conteúdo deformado for maior que o canvas, corta o centro;
    # se for menor, completa com bordas pretas.
    pw, ph = max(w, tw), max(h, th)
    parts.append(f"pad={pw}:{ph}:({pw}-iw)/2:({ph}-ih)/2:black")
    if pw != w or ph != h:
        parts.append(f"crop={w}:{h}:({pw}-{w})/2:({ph}-{h})/2")
    parts.append(f"fps=30,format=yuv420p")
    return ",".join(parts)


def render_job(job: dict, on_log=None, on_progress=None) -> Path:
    """Executa a renderização. `job` vem do app.py (ver presets/default.json).

    Campos usados: mix, media[], beats, cut_mode, min_cut, squash,
    squash_intensity, zoom, shake, resolution, custom_w/h, subtitles,
    style, font_path, overlay {image, title, artist, start, end},
    output, snippet_start, snippet_duration.

    Trecho (snippet): quando snippet_start/snippet_duration estão
    presentes, só esse trecho do áudio é renderizado: o áudio é
    cortado com -ss/-t, os beats são filtrados e deslocados p/ 0,
    as legendas são recortadas (clip_subtitles) e o card de
    encerramento é deslocado junto. Sem eles, renderiza a música
    inteira, como antes.
    """
    ffmpeg = find_tool("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg não encontrado. Instale o ffmpeg (ver README) e tente de novo.")
    log = on_log or (lambda m: None)
    progress = on_progress or (lambda p: None)

    mix = Path(job["mix"])
    full_duration = probe_duration(mix) or 0.0
    if full_duration <= 0:
        raise RuntimeError("Não consegui ler a duração do áudio da mixagem.")
    snippet_start = float(job.get("snippet_start") or 0.0)
    if snippet_start < 0 or snippet_start >= full_duration:
        raise RuntimeError(f"Início do trecho inválido: {snippet_start}s (áudio tem {full_duration:.1f}s).")
    snippet_duration = job.get("snippet_duration")
    duration = float(snippet_duration) if snippet_duration else full_duration - snippet_start
    if duration <= 0 or snippet_start + duration > full_duration + 0.01:
        raise RuntimeError(f"Trecho inválido: {snippet_start}s + {duration}s passa do fim do áudio ({full_duration:.1f}s).")
    snippet_end = snippet_start + duration
    if snippet_start or snippet_duration:
        log(f"Trecho: {snippet_start:.1f}s – {snippet_end:.1f}s ({duration:.1f}s de {full_duration:.1f}s)")
    w, h = resolve_resolution(job.get("resolution", "9:16"),
                              (job.get("custom_w"), job.get("custom_h"))
                              if job.get("resolution") == "custom" else None)
    log(f"Saída {w}x{h}, duração {duration:.1f}s")

    media = [Path(m) for m in job.get("media", [])]
    if not media:
        raise RuntimeError("Envie ao menos um vídeo ou imagem de base.")
    # Beats do trecho, deslocados p/ 0; legendas recortadas p/ o trecho.
    beats = [round(float(b) - snippet_start, 3) for b in job.get("beats", [])
             if snippet_start <= float(b) < snippet_end]
    subs = clip_subtitles(job.get("subtitles") or [], snippet_start, snippet_end)
    from .beat import cut_points
    cuts = cut_points(beats, min_interval=float(job.get("min_cut", 0.5)), duration=duration)
    # Segmentos: cada mídia cobre um trecho entre cortes, em rodízio.
    bounds = [0.0] + cuts
    segments = []
    for i in range(len(bounds) - 1):
        a, b = bounds[i], bounds[i + 1]
        if b - a < 0.05:
            continue
        segments.append((media[i % len(media)], a, b - a))
    if not segments:
        segments = [(media[0], 0.0, duration)]
    log(f"{len(segments)} segmentos, modo de corte: {job.get('cut_mode', 'beat')}")

    # Legendas -> .ass (se houver; `subs` já está recortada p/ o trecho)
    ass_path = None
    if subs:
        ass_path = TEMP_DIR / f"{job['id']}.ass"
        ass_path.write_text(
            to_ass(subs, job.get("style", {}), job.get("font_path")),
            encoding="utf-8")
        log(f"Legendas: {len(subs)} linhas -> {ass_path.name}")

    # Monta o filter_complex.
    inputs, filters = [], []
    for i, (m, _a, seg_dur) in enumerate(segments):
        inputs += ["-i", str(m)]
        # Imagens precisam de -loop 1; vídeos usam -ss/-t via trim no filtro.
        f = _segment_filter(i, m, seg_dur, w, h,
                            job.get("squash", "none"),
                            float(job.get("squash_intensity", 0.25)),
                            bool(job.get("zoom", True)),
                            bool(job.get("shake", False)) and job.get("cut_mode") in ("shake", "beat"))
        filters.append(f"[v{i}]")
        # O filtro acima já foi escrito como cadeia completa? Reescreve com rótulo:
        filters[-1] = f"[{i}:v]{f}[v{i}]"
    # Imagens: garantir duração via -loop 1 no input (adicionado no comando).
    n = len(segments)
    concat_inputs = "".join(f"[v{i}]" for i in range(n))
    filters.append(f"{concat_inputs}concat=n={n}:v=1:a=0,fps=30,format=yuv420p[vcat]")
    last = "[vcat]"
    # Overlay / card de encerramento.
    overlay = job.get("overlay") or {}
    if overlay.get("image") and Path(overlay["image"]).exists():
        inputs += ["-i", str(overlay["image"])]
        ov_idx = len(segments)
        # Tempos do card chegam em tempo absoluto da música; desloca p/ o trecho.
        # (O padrão, sem start/end, é os últimos 8 s do trecho.)
        o_start = max(0.0, min(duration - 0.5,
                                float(overlay.get("start", max(0.0, snippet_end - 8))) - snippet_start))
        o_end = max(o_start + 0.5, min(duration,
                                        float(overlay.get("end", snippet_end)) - snippet_start))
        filters.append(
            f"[{ov_idx}:v]scale={w}:{h}:force_original_aspect_ratio=increase,"
            f"crop={w}:{h},format=yuva420p,fade=t=in:st={o_start}:d=0.5:"
            f"alpha=1,fade=t=out:st={o_end - 0.5}:d=0.5:alpha=1[ov]")
        filters.append(f"{last}[ov]overlay=0:0:enable='between(t,{o_start},{o_end})'[vov]")
        last = "[vov]"
        title = (overlay.get("title") or "").replace("'", "")
        artist = (overlay.get("artist") or "").replace("'", "")
        if title:
            font = job.get("font_path") or ""
            font_opt = f":fontfile='{font}'" if font else ""
            filters.append(
                f"{last}drawtext=text='{title}':fontsize=72:fontcolor=white:"
                f"borderw=2:bordercolor=black:x=(w-text_w)/2:"
                f"y=h-260:enable='between(t,{o_start},{o_end})'[vtxt]")
            last = "[vtxt]"
        if artist:
            font = job.get("font_path") or ""
            font_opt = f":fontfile='{font}'" if font else ""
            filters.append(
                f"{last}drawtext=text='{artist}':fontsize=44:fontcolor=white:"
                f"borderw=2:bordercolor=black:x=(w-text_w)/2:"
                f"y=h-180:enable='between(t,{o_start},{o_end})'[vfin]")
            last = "[vfin]"
    # Legendas ASS por cima de tudo.
    if ass_path:
        ass_esc = str(ass_path).replace("'", "'\\''")
        filters.append(f"{last}ass='{ass_esc}'[vsub]")
        last = "[vsub]"
    # Fade de abertura/fechamento do vídeo.
    filters.append(f"{last}fade=t=in:st=0:d=0.5,fade=t=out:st={duration - 0.5}:d=0.5[vout]")

    out = Path(job["output"])
    out.parent.mkdir(parents=True, exist_ok=True)
    # Inputs de imagem precisam de -loop 1 antes do -i; reconstruímos o comando:
    cmd_inputs: list[str] = []
    for i, (m, _a, seg_dur) in enumerate(segments):
        if _is_image(m):
            cmd_inputs += ["-loop", "1", "-t", str(seg_dur), "-i", str(m)]
        else:
            cmd_inputs += ["-i", str(m)]
    if overlay.get("image") and Path(overlay["image"]).exists():
        cmd_inputs += ["-i", str(overlay["image"])]
    # Áudio: corta só o trecho (-ss/-t antes do -i, buscando no input).
    audio_inputs: list[str] = []
    if snippet_start or snippet_duration:
        audio_inputs = ["-ss", str(round(snippet_start, 3)),
                        "-t", str(round(duration, 3))]
    cmd = [ffmpeg, "-y", "-v", "info"] + cmd_inputs + audio_inputs + [
        "-i", str(mix),
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", f"{len(segments) + (1 if overlay.get('image') else 0)}:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        str(out),
    ]
    log("Renderizando com ffmpeg… (isso pode demorar alguns minutos)")
    progress(5)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, bufsize=1)
    for line in proc.stdout or []:
        if "time=" in line:
            # Extrai time=HH:MM:SS para estimar o progresso.
            try:
                t = line.split("time=")[1].split()[0]
                hh, mm, ss = t.split(":")
                done = int(hh) * 3600 + int(mm) * 60 + float(ss)
                progress(min(95, 5 + int(90 * done / max(duration, 1))))
            except Exception:
                pass
        if "error" in line.lower() or "invalid" in line.lower():
            log(line.strip()[:300])
    proc.wait()
    if proc.returncode != 0 or not out.exists():
        raise RuntimeError(f"ffmpeg falhou (código {proc.returncode}). Verifique os logs.")
    progress(100)
    log(f"Pronto: {out} ({out.stat().st_size // 1024} KB)")
    return out
