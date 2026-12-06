// Lyric Video Maker — frontend (sem framework, só fetch).
const $ = (id) => document.getElementById(id);
let subs = [];
let statusTimer = null;

// Abas
document.querySelectorAll(".tabs button").forEach((b) => {
  b.addEventListener("click", () => {
    document.querySelectorAll(".tabs button").forEach((x) => x.classList.remove("active"));
    document.querySelectorAll("section.tab").forEach((x) => x.classList.remove("active"));
    b.classList.add("active");
    $("tab-" + b.dataset.tab).classList.add("active");
  });
});

async function refreshTools() {
  const r = await fetch("/api/status").then((x) => x.json());
  const t = r;
  $("tools").textContent =
    `ffmpeg: ${t.ffmpeg ? "ok" : "FALTANDO — instale o ffmpeg"} · ` +
    `Whisper: ${t.whisper || "não instalado"} · Batida: ${t.beat_engine}`;
  if (!t.ffmpeg_ok) $("tools").style.color = "#ff6b6b";
}
refreshTools();

async function upload(kind, file) {
  const fd = new FormData();
  fd.append("kind", kind);
  fd.append("file", file);
  const r = await fetch("/api/upload", { method: "POST", body: fd }).then((x) => x.json());
  return r;
}
$("mix").addEventListener("change", async (e) => { await upload("mix", e.target.files[0]); refreshTools(); });
$("vocal").addEventListener("change", async (e) => { await upload("vocal", e.target.files[0]); });
$("overlay").addEventListener("change", async (e) => { await upload("overlay", e.target.files[0]); });
$("fontUpload").addEventListener("change", async (e) => { await upload("font", e.target.files[0]); loadSubs(); });
$("media").addEventListener("change", async (e) => {
  for (const f of e.target.files) await upload("media", f);
  $("mediaList").textContent = [...e.target.files].map((f) => "• " + f.name).join("\n");
});
$("sensitivity").addEventListener("input", (e) => { $("sensVal").textContent = (+e.target.value).toFixed(2); });

let audioDuration = 0;
function updateSnippetSummary() {
  const s = +$("snippetStart").value || 0;
  const e = $("snippetEnd").value ? +$("snippetEnd").value : audioDuration;
  const el = $("snippetSummary");
  if (el) el.textContent = audioDuration
    ? `Trecho a renderizar: ${s.toFixed(1)}s – ${e.toFixed(1)}s (${Math.max(0, e - s).toFixed(1)}s de ${audioDuration.toFixed(1)}s)`
    : "Trecho a renderizar: música inteira (analise o áudio para recortar).";
}
function setSnippetFields(start, end, duration) {
  audioDuration = duration || audioDuration;
  $("snippetStart").value = start;
  $("snippetEnd").value = end;
  $("audioDuration").textContent = audioDuration
    ? `Duração do áudio: ${audioDuration.toFixed(1)}s — trecho atual: ${start.toFixed(1)}s – ${end.toFixed(1)}s`
    : "Analise o áudio primeiro para ver a duração.";
  updateSnippetSummary();
}

// Trecho: presets 15/30/60s a partir do início atual, ou música inteira.
document.querySelectorAll("[data-snippet]").forEach((b) => {
  b.addEventListener("click", async () => {
    if (!audioDuration) { $("snippetMsg").textContent = "Analise o áudio primeiro."; return; }
    const start = +$("snippetStart").value || 0;
    if (b.dataset.snippet === "full") {
      $("snippetStart").value = 0; $("snippetEnd").value = audioDuration;
    } else {
      const d = +b.dataset.snippet;
      const s = Math.min(start, Math.max(0, audioDuration - d));
      $("snippetStart").value = s; $("snippetEnd").value = Math.min(audioDuration, s + d);
    }
    await saveSnippet();
  });
});
async function saveSnippet() {
  const r = await fetch("/api/snippet", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ start: +$("snippetStart").value || 0,
      end: $("snippetEnd").value ? +$("snippetEnd").value : audioDuration }) }).then((x) => x.json());
  if (!r.ok) { $("snippetMsg").textContent = "Erro: " + (r.error || "falha"); return false; }
  setSnippetFields(r.snippet_start, r.snippet_end, audioDuration);
  $("snippetMsg").textContent =
    `Trecho salvo: ${r.snippet_start.toFixed(1)}s – ${r.snippet_end.toFixed(1)}s ` +
    `(${r.duration.toFixed(1)}s, ${r.beats_in_snippet} beats, ${r.subtitles_in_snippet} linhas de legenda)`;
  return true;
}
$("saveSnippet").addEventListener("click", saveSnippet);
$("snippetStart").addEventListener("change", updateSnippetSummary);
$("snippetEnd").addEventListener("change", updateSnippetSummary);

$("analyze").addEventListener("click", async () => {
  const fd = new FormData();
  fd.append("sensitivity", $("sensitivity").value);
  fd.append("model", $("model").value);
  fd.append("separate_vocal", $("separateVocal").checked ? "true" : "false");
  $("beatResult").textContent = "Analisando batida e transcrevendo… (pode demorar no 1º uso, o modelo baixa uma vez)";
  const r = await fetch("/api/analyze", { method: "POST", body: fd }).then((x) => x.json());
  if (!r.ok) { $("beatResult").textContent = "Erro: " + (r.error || "falha"); return; }
  subs = r.subtitles || [];
  $("beatResult").textContent =
    `BPM: ${r.beats.bpm} · beats: ${r.beats.beats.length} · motor: ${r.beats.engine}\n` +
    `Duração: ${(r.duration || 0).toFixed(1)}s · ` +
    `Transcrição: ${r.transcription_source === "vocal" ? "vocal isolado ✓" : r.transcription_source === "vocal-ia" ? "vocal isolado por IA ✓" : "mix (sem vocal)"} · ${subs.length} segmentos` +
    (r.warning ? "\n⚠ " + r.warning : "");
  if (r.duration) setSnippetFields(r.snippet_start || 0, r.snippet_end || r.duration, r.duration);
  renderSubsTable();
});

function renderSubsTable() {
  const tb = document.querySelector("#subsTable tbody");
  tb.innerHTML = "";
  subs.forEach((s, i) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td><input type="number" step="0.01" value="${s.start}"></td>
      <td><input type="number" step="0.01" value="${s.end}"></td>
      <td><input type="text" value="${s.text.replace(/"/g, "&quot;")}"></td>
      <td><button data-act="split">÷ Dividir</button><button data-act="merge">⤨ Mesclar</button><button data-act="del">✕</button></td>`;
    const [st, en, tx] = tr.querySelectorAll("input");
    st.onchange = () => { subs[i].start = +st.value; };
    en.onchange = () => { subs[i].end = +en.value; };
    tx.onchange = () => { subs[i].text = tx.value; };
    tr.querySelector("[data-act=split]").onclick = async () => {
      const mid = (subs[i].start + subs[i].end) / 2;
      const fd = new FormData(); fd.append("index", i); fd.append("at", mid);
      subs = (await fetch("/api/subtitles/split", { method: "POST", body: fd }).then((x) => x.json())).subtitles;
      renderSubsTable();
    };
    tr.querySelector("[data-act=merge]").onclick = async () => {
      const fd = new FormData(); fd.append("index", i);
      const r = await fetch("/api/subtitles/merge", { method: "POST", body: fd }).then((x) => x.json());
      if (r.subtitles) { subs = r.subtitles; renderSubsTable(); }
    };
    tr.querySelector("[data-act=del]").onclick = async () => {
      const fd = new FormData(); fd.append("index", i);
      subs = (await fetch("/api/subtitles/remove", { method: "POST", body: fd }).then((x) => x.json())).subtitles;
      renderSubsTable();
    };
    tb.appendChild(tr);
  });
}

async function loadSubs() {
  const r = await fetch("/api/subtitles").then((x) => x.json());
  subs = r.subtitles || [];
  const sel = $("fontName");
  sel.innerHTML = "";
  (r.fonts || []).forEach((f) => { const o = document.createElement("option"); o.value = f.name; o.textContent = `${f.name} (${f.source})`; sel.appendChild(o); });
  if (r.style) {
    $("fontSize").value = r.style.font_size; $("fontColor").value = r.style.color;
    $("outline").value = r.style.outline; $("shadow").value = r.style.shadow;
    $("position").value = r.style.position; $("marginV").value = r.style.margin_v;
    $("scaleX").value = r.style.scale_x ?? 100; $("scaleY").value = r.style.scale_y ?? 100;
    if (r.style.font_name) sel.value = r.style.font_name;
  }
  renderSubsTable();
}
$("loadSubs").addEventListener("click", loadSubs);
$("addLine").addEventListener("click", async () => {
  const fd = new FormData(); fd.append("start", 0); fd.append("end", 2); fd.append("text", "Nova legenda");
  subs = (await fetch("/api/subtitles/add", { method: "POST", body: fd }).then((x) => x.json())).subtitles;
  renderSubsTable();
});
$("importSubs").addEventListener("change", async (e) => {
  const fd = new FormData(); fd.append("file", e.target.files[0]);
  const r = await fetch("/api/subtitles/import", { method: "POST", body: fd }).then((x) => x.json());
  subs = r.subtitles || []; renderSubsTable();
  $("subsMsg").textContent = `Importadas ${r.count} linhas.`;
});
$("exportSrt").addEventListener("click", () => { window.open("/api/subtitles/export?fmt=srt"); });
$("exportJson").addEventListener("click", () => { window.open("/api/subtitles/export?fmt=json"); });
$("saveSubs").addEventListener("click", async () => {
  const style = { font_name: $("fontName").value, font_size: +$("fontSize").value,
    color: $("fontColor").value, outline: +$("outline").value, shadow: +$("shadow").value,
    position: $("position").value, margin_v: +$("marginV").value,
    scale_x: +$("scaleX").value || 100, scale_y: +$("scaleY").value || 100 };
  await fetch("/api/subtitles", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ subtitles: subs, style }) });
  $("subsMsg").textContent = `Salvo: ${subs.length} linhas, fonte ${style.font_name}.`;
});

async function loadPreset(name) {
  const p = await fetch(`/api/presets/${name}`).then((x) => x.json());
  if (p.resolution) $("resolution").value = p.resolution;
  if (p.cut_mode) $("cutMode").value = p.cut_mode;
  if (p.min_cut != null) $("minCut").value = p.min_cut;
  if (p.squash) $("squash").value = p.squash;
  if (p.squash_intensity != null) $("squashInt").value = p.squash_intensity;
  if (p.overlay) { $("ovTitle").value = p.overlay.title || ""; $("ovArtist").value = p.overlay.artist || ""; }
  await loadSubs();
  // Aplica o estilo de legenda DEPOIS do loadSubs, senão o estilo
  // salvo no servidor sobrescreve os campos do preset.
  const s = p.subtitle_style || {};
  if (s.font_name) $("fontName").value = s.font_name;
  if (s.font_size != null) $("fontSize").value = s.font_size;
  if (s.color) $("fontColor").value = s.color;
  if (s.outline != null) $("outline").value = s.outline;
  if (s.shadow != null) $("shadow").value = s.shadow;
  if (s.position) $("position").value = s.position;
  if (s.margin_v != null) $("marginV").value = s.margin_v;
  if (s.scale_x != null) $("scaleX").value = s.scale_x;
  if (s.scale_y != null) $("scaleY").value = s.scale_y;
}
$("loadRosario").addEventListener("click", () => loadPreset("rosario"));
$("loadDefault").addEventListener("click", () => loadPreset("default"));
$("loadAcoguibo").addEventListener("click", () => loadPreset("acoguibo"));

function buildPayload() {
  return {
    cut_mode: $("cutMode").value, min_cut: +$("minCut").value,
    squash: $("squash").value, squash_intensity: +$("squashInt").value,
    zoom: $("zoom").checked, shake: $("shake").checked,
    yolo_center: $("yoloCenter").checked,
    manual_crop: (+$("manualCrop").value || 50) / 100,
    sharpness: +$("sharpness").value || 0, noise: +$("noise").value || 0,
    flash_beat: $("flashBeat").checked, flash_intensity: +$("flashInt").value || 0.25,
    jump_cut: $("jumpCut").checked, jump_factor: +$("jumpFactor").value || 2,
    resolution: $("resolution").value,
    custom_w: +$("customW").value || null, custom_h: +$("customH").value || null,
    overlay_title: $("ovTitle").value, overlay_artist: $("ovArtist").value,
    overlay_start: $("ovStart").value ? +$("ovStart").value : null,
    overlay_end: $("ovEnd").value ? +$("ovEnd").value : null,
    font_name: $("fontName").value,
    snippet_start: +$("snippetStart").value || 0,
    snippet_end: $("snippetEnd").value ? +$("snippetEnd").value : null,
  };
}

// Rótulos dos sliders de efeitos.
$("manualCrop").addEventListener("input", (e) => {
  const v = +e.target.value;
  $("manualCropVal").textContent = `${v}% (${v < 25 ? "esquerda" : v > 75 ? "direita" : "meio"})`;
});
$("sharpness").addEventListener("input", (e) => {
  $("sharpVal").textContent = (+e.target.value) ? (+e.target.value).toFixed(1) : "0 (desligado)";
});
$("noise").addEventListener("input", (e) => {
  $("noiseVal").textContent = (+e.target.value) ? (+e.target.value) : "0 (desligado)";
});
$("flashInt").addEventListener("input", (e) => { $("flashVal").textContent = (+e.target.value).toFixed(2); });
$("jumpFactor").addEventListener("input", (e) => {
  const v = +e.target.value;
  $("jumpVal").textContent = `${v}× (mostra 1 trecho, pula ${v - 1})`;
});

$("renderBtn").addEventListener("click", async () => {
  // Salva legendas/estilo antes de renderizar.
  await $("saveSubs").click();
  if (!(await saveSnippet())) return;
  const payload = buildPayload();
  const r = await fetch("/api/render", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload) }).then((x) => x.json());
  if (!r.ok) { $("renderMsg").textContent = "Erro: " + (r.error || "falha"); return; }
  $("renderMsg").textContent = "Renderizando… acompanhe a barra e os logs.";
  $("download").classList.add("hidden");
  if (statusTimer) clearInterval(statusTimer);
  statusTimer = setInterval(async () => {
    const s = await fetch("/api/status").then((x) => x.json());
    const st = s.state;
    $("bar").style.width = st.progress + "%";
    $("pct").textContent = st.progress + "% — " + st.status;
    $("logs").textContent = (st.logs || []).join("\n");
    if (st.status === "done") { clearInterval(statusTimer); $("download").classList.remove("hidden"); $("renderMsg").textContent = "Pronto! Baixe o vídeo abaixo."; }
    if (st.status === "error") { clearInterval(statusTimer); $("renderMsg").textContent = "Erro: " + (st.error || "verifique os logs"); }
  }, 2000);
});

let batchTimer = null;
function renderBatchList(batch) {
  const el = $("batchList");
  if (!batch || !batch.length) { el.innerHTML = ""; return; }
  el.innerHTML = batch.map((b) => {
    const dl = b.status === "done" && b.file
      ? ` <a href="/api/download/batch/${encodeURIComponent(b.file)}" download>⬇ Baixar</a>`
      : "";
    const err = b.status === "error" ? ` — erro: ${b.error || "verifique os logs"}` : "";
    const desc = b.label ? ` — ${b.label}` : "";
    return `<div>• <b>${b.name}</b> — ${b.status}${b.progress ? ` ${b.progress}%` : ""}${desc}${dl}${err}</div>`;
  }).join("");
}
async function startBatch() {
  await $("saveSubs").click();
  if (!(await saveSnippet())) return;
  const payload = buildPayload();
  payload.batch_count = +$("batchCount").value || 3;
  $("batchMsg").textContent = "Gerando lote… (um vídeo por vez, acompanhe abaixo)";
  const r = await fetch("/api/render/batch", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload) }).then((x) => x.json());
  if (!r.ok) { $("batchMsg").textContent = "Erro: " + (r.error || "falha"); return; }
  if (batchTimer) clearInterval(batchTimer);
  batchTimer = setInterval(async () => {
    const b = await fetch("/api/batch").then((x) => x.json());
    renderBatchList(b.batch);
    if (b.batch_status === "done") {
      clearInterval(batchTimer);
      const ok = b.batch.filter((x) => x.status === "done").length;
      $("batchMsg").textContent = `Lote pronto: ${ok}/${b.batch.length} variações. Baixe cada uma abaixo.`;
    }
    if (b.batch_status === "error") {
      clearInterval(batchTimer);
      $("batchMsg").textContent = "Erro no lote: " + (b.error || "verifique os logs");
    }
  }, 2000);
}
$("batchBtn").addEventListener("click", startBatch);
$("regenBtn").addEventListener("click", startBatch);
loadSubs();
updateSnippetSummary();
