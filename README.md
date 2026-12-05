# Açocuts — Lyric Video Maker, 100% local

Gerador de **lyric videos** com batida, legendas do Whisper e efeitos,
com interface web em `localhost`. Roda no PC (Linux/Windows) e no
celular — com o backend rodando no **Termux** (Android) ou no PC.
Estilo "Ready": escolha um trecho da música e gere um lote de
variações para postar no Reels/TikTok/Shorts.

Nada vai para a nuvem: áudio, vídeo e legendas ficam na sua máquina.
Sem GPU: o modelo Whisper padrão é o `tiny`, e o processamento é em
stream/chunks pelo ffmpeg.

## O que ele faz

1. **Áudio & Batida** — upload da mixagem final + vocal isolado
   (opcional, prioritário para o Whisper). Detecta BPM, beats e picos
   de energia (librosa, com fallback numpy — funciona sem librosa).
2. **Trecho** — recorte o trecho da música (15 s / 30 s / 60 s ou
   início/fim livre). O render usa só esse trecho: áudio, batidas,
   legendas e card de encerramento são recortados juntos.
3. **Mídia & Efeitos** — vídeos/imagens de base cortados na batida,
   squash & stretch (comprimir/esticar), zoom progressivo, shake na
   batida, card de encerramento com imagem + título/artista, saída
   9:16 / 16:9 / 1:1 / 4:5 / personalizada.
4. **Legendas & Fontes** — transcrição do Whisper editável linha a
   linha (texto, tempos, dividir/mesclar, adicionar/remover),
   importar/exportar `.srt` / `.json`, fonte condensada padrão
   (estilo Bebas/Oswald) branca com contorno/sombra, upload de
   `.ttf`/`.otf` e presets de estilo.
5. **Renderizar & Baixar** — renderização real com ffmpeg
   (`filter_complex`, ASS queimado nas legendas), barra de progresso
   e logs, `.mp4` final em `output/` com botão de download.
6. **Lote** — gera 2–4 variações do mesmo trecho de uma vez
   (uma por vez, para não pesar no Termux). A variação 1 é sempre a
   sua configuração; as outras mudam corte, squash, shake, zoom,
   intervalo mínimo e a ordem das mídias. **Regenerar** sorteia
   outras alternativas, cada uma com seu botão de download.

## Estrutura

```
acocuts/
├── run.py / run.sh / run.bat   # entrar: python run.py
├── src/                        # app.py (FastAPI), audio, beat, whisper_client,
│                               # subtitles, render, effects, fonts, utils
├── static/                     # index.html, app.js, style.css (GUI)
├── presets/                    # default.json, rosario.json
├── assets/fonts/               # suas fontes .ttf/.otf (ver abaixo)
├── output/                     # vídeos finais
└── temp/                       # uploads e intermediários
```

## Instalação

### Pré-requisito em todos os sistemas: ffmpeg + ffprobe

| Sistema | Comando |
|---|---|
| Linux (Debian/Ubuntu) | `sudo apt install ffmpeg python3 python3-venv` |
| Termux (Android) | `pkg install python ffmpeg` |
| Windows | Baixe o ffmpeg em https://www.gyan.dev/ffmpeg/builds/ e coloque a pasta `bin` no PATH (ou defina `FFMPEG_BIN`) |

### Linux / Termux

```bash
bash setup_linux.sh        # ou: bash setup_termux.sh   (no Termux)
python3 run.py             # abre http://127.0.0.1:8000
```

### Windows

```bat
setup_windows.bat
python run.py
```

Depois abra **http://127.0.0.1:8000** no navegador.
No celular, com o backend no Termux: abra o mesmo endereço no
navegador do celular. Se quiser acessar do PC na mesma rede, rode
com `python run.py --host 0.0.0.0` (só em rede confiável).

## Pacotes Python

```bash
pip install -r requirements.txt          # completo (Whisper + librosa)
pip install -r requirements-lite.txt     # leve (só a GUI; Whisper/librosa opcionais)
```

- **Sem faster-whisper**: a GUI avisa e você pode importar legendas
  `.srt`/`.json` manualmente na aba Legendas.
- **Sem librosa**: a análise de batida usa o fallback numpy/scipy
  (a GUI mostra qual motor foi usado).

## Fontes

O estilo padrão é uma fonte **condensada alta** (estilo Bebas/Oswald),
branca com contorno e sombra escuros, centralizada embaixo.

Como a Bebas Neue / Oswald são gratuitas (licença OFL) mas não vão
embutidas no projeto, baixe uma e coloque em `assets/fonts/`:

- Bebas Neue: https://fonts.google.com/specimen/Bebas+Neue
- Oswald: https://fonts.google.com/specimen/Oswald

Ou faça upload de qualquer `.ttf`/`.otf` pela aba Legendas & Fontes.
Sem fonte instalada, o projeto usa a melhor fonte condensada do
sistema (ou DejaVu Sans como último recurso).

## Fluxo de uso (resumo)

1. Aba 1: envie a mixagem (+ vocal isolado, se tiver) → **Analisar
   batida + transcrever** → escolha o **trecho** (15/30/60 s ou livre).
2. Aba 2: envie vídeos/imagens, ajuste efeitos, resolução e o card
   de encerramento (o preset **Rosário** já traz o exemplo
   “Rosário — Acoguibo” com squash + shake).
3. Aba 3: revise as legendas, edite texto/tempos, escolha a fonte.
4. Aba 4: **Renderizar** → acompanhe a barra/logs → **Baixar .mp4** —
   ou **Gerar lote** (2–4 variações) e baixar cada uma; **Regenerar lote**
   para outras alternativas do mesmo trecho.

## Solução de problemas

- **“Installing pip is forbidden, this will break the python-pip package” (Termux)**: era o `setup_termux.sh` tentando `pip install --upgrade pip` — o pip do Termux é gerenciado pelo `pkg` e não pode ser atualizado por ele mesmo. Corrigido: o script novo não atualiza o pip. Se você já baixou o zip antigo, não precisa baixar de novo — rode só isto na pasta do projeto:
  ```bash
  pip install -r requirements-lite.txt
  python run.py
  ```
  Se o pip reclamar de ambiente gerenciado, use `pip install --break-system-packages -r requirements-lite.txt`.
- **“ffmpeg não encontrado”**: instale o ffmpeg (tabela acima) e
  reabra o terminal. A GUI mostra o erro e não finge que renderizou.
- **Whisper lento no Termux**: use o modelo `tiny` (padrão). O
  primeiro uso baixa o modelo uma vez (~40 MB).
- **Vídeo sem legendas**: confira se há linhas na aba Legendas antes
  de renderizar; legendas vazias = vídeo sem ASS.
- **Sem som no final**: confira se a mixagem enviada é o áudio final
  (é ela que vira a trilha do `.mp4`).
