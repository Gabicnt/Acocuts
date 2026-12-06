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
   9:16 / 16:9 / 1:1 / 4:5 / personalizada. E ainda: **YOLO**
   centralizando a pessoa no corte 9:16 (ou posição manual do
   corte), **nitidez + ruído/grão**, **flash na batida** e **cortes
   de salto na batida** (ver abaixo).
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
│                               # subtitles, render, effects, fonts, utils, yolo_center
├── requirements-optional.txt   # opcionais: Whisper, YOLO, separação de vocal
├── static/                     # index.html, app.js, style.css (GUI)
├── presets/                    # default.json, rosario.json, acoguibo.json
├── assets/fonts/               # suas fontes .ttf/.otf (ver abaixo)
├── assets/models/              # yolov8n.onnx (YOLO, 12,8 MB)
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

### Python recomendado: 3.12 ou 3.13

O app precisa de Python 3.10+. Mas **recomendado: 3.12 ou 3.13**.
No **Python 3.15** o `onnxruntime` ainda não tem wheel (dez/2026):
o `pip install` dos opcionais falha com `ResolutionImpossible`
(`onnxruntime: no matching distributions available for your
environment`) — e, na versão antiga, isso travava a instalação
inteira, porque o Whisper estava no `requirements.txt`. Agora o
núcleo instala separado e o app abre mesmo sem os opcionais:
**Whisper, separação de vocal e YOLO ficam indisponíveis** (a GUI
avisa o que falta) e a batida usa o motor numpy. Para ter tudo,
instale o Python 3.13 e rode o setup de novo.

## Pacotes Python

```bash
pip install -r requirements.txt          # núcleo (GUI + batida com librosa)
pip install -r requirements-optional.txt # opcionais (Whisper + YOLO + separação de vocal)
pip install -r requirements-lite.txt     # leve (só a GUI; sem librosa)
```

Os setups já fazem isso nessa ordem: instalam o núcleo primeiro
(se falhar, abortam com erro claro) e depois tentam os opcionais
com tolerância a falha — se o opcional não instalar, o app abre
mesmo assim.

- **Sem faster-whisper**: a GUI avisa e você pode importar legendas
  `.srt`/`.json` manualmente na aba Legendas.
- **Sem librosa**: a análise de batida usa o fallback numpy/scipy
  (a GUI mostra qual motor foi usado).

## Fontes

O estilo padrão é uma fonte **condensada alta** (estilo Bebas/Oswald),
branca com contorno e sombra escuros, centralizada embaixo.

Fontes já embutidas em `assets/fonts/` (todas gratuitas, licença OFL):
Oswald, **Rubik Glitch, Nosifer, Creepster, Pirata One, Rubik Spray Paint,
New Rocker, Eater, Sedgwick Ave Display** (underground) e **Liberation Sans**
— que é a equivalente livre da **Arial** (mesmas medidas, mesmo visual).
A Arial de verdade é da Microsoft e não pode ser redistribuída; se quiser
ela mesma, suba o próprio `.ttf` pela aba Legendas & Fontes.

Como a Bebas Neue / Oswald são gratuitas (licença OFL) mas não vão
embutidas no projeto, baixe uma e coloque em `assets/fonts/`:

- Bebas Neue: https://fonts.google.com/specimen/Bebas+Neue
- Oswald: https://fonts.google.com/specimen/Oswald

Ou faça upload de qualquer `.ttf`/`.otf` pela aba Legendas & Fontes.
Sem fonte instalada, o projeto usa a melhor fonte condensada do
sistema (ou DejaVu Sans como último recurso).

**Esticar a letra:** na aba Legendas & Fontes há "Esticar letra —
largura %" e "altura %" (ScaleX/ScaleY do ASS, 100 = normal). O preset
**Açoguibo** usa 90 × 135: letra alta e estreita, como no print do
TikTok do açoguibo.

## Centralizar na pessoa (YOLO) + efeitos estilo Juliano

Na aba **Mídia & Efeitos**, tudo desligado por padrão:

- **Centralizar na pessoa (YOLO)** — o corte 9:16 acompanha a
  pessoa no vídeo, em vez de ficar travado no centro (o corte
  centralizado descarta 68% da largura e corta quem não está no
  meio). Usa YOLOv8n via **onnxruntime** (sem torch/ultralytics):
  `pip install -r requirements-optional.txt`. O modelo
  `yolov8n.onnx` (12,8 MB) já vai no repo em `assets/models/` —
  se faltar, baixa sozinho na primeira ativação.
  Amostragem de 1 fps, maior caixa, confiança ≥ 0,5, mediana móvel
  + EMA contra tremor; sem detecção, mantém o último corte; sem
  onnxruntime/modelo, cai silenciosamente para o corte centralizado.
  Pesos YOLOv8: licença **AGPL-3.0** (Ultralytics).
  **Limitação real:** no vídeo noturno a detecção é ruidosa (caixas
  largas, quadros sem detecção) — por isso a suavização e o fallback
  existem. O wheel onnxruntime aarch64 no Termux **não foi testado**:
  até testar no celular, trate como recurso opcional de PC.
- **Posição manual do corte** — slider 0–100% (0 = esquerda,
  50 = meio, 100 = direita). Vale quando o YOLO está desligado.
- **Nitidez + ruído/grão** — filtros ffmpeg `unsharp` e `noise`,
  sempre **nessa ordem** (primeiro a nitidez, depois o ruído),
  com intensidade ajustável (0 = desligado). É o efeito do vídeo
  do Juliano (27 s, grão pesado + nitidez). Aplicado no vídeo todo
  **antes** das legendas, para a letra continuar limpa por cima.
- **Flash na batida** — o brilho dispara brevemente a cada beat
  (decai em ~0,12 s), com intensidade ajustável.
- **Cortes de salto na batida** — a cada beat o vídeo de fundo
  salta pra frente no tempo (mostra 1 trecho, pula N), então a
  imagem vai mudando sem parar; ao chegar no fim do vídeo, ele
  recomeça do início. O fator de salto (1–4×) controla quanto pula.

Com o YOLO ou o salto ligados, o vídeo de fundo passa a avançar no
tempo junto com a música (antes, cada segmento recomeçava do início
do vídeo). Com tudo desligado, o comportamento é exatamente o de
antes.

## Isolar o vocal com IA (opcional)

Na aba Áudio & Batida, o checkbox **"Isolar vocal com IA antes do
Whisper"** separa o vocal do mix com MDX-Net (`audio-separator`,
modelo UVR-MDX-NET-Voc_FT) e o Whisper transcreve só o vocal limpo.
Vocal enviado manualmente continua tendo prioridade; sem o checkbox,
o Whisper usa o mix como antes.

Custo real medido (música de 100 s, nesta VM, CPU): separação
**3m41s no total (3m27s só a inferência), pico de ~3,2 GB de RAM**,
modelo de 64 MB baixado uma vez. Não é barato: no celular, só vale
a pena com bastante RAM livre — se falhar, o app avisa e usa o mix.
O pacote `audio-separator` importa torch (só p/ importar; a inferência
MDX é convertida p/ torch CPU), então o torch CPU precisa estar
instalado (`pip install torch --index-url https://download.pytorch.org/whl/cpu`).
Por isso ele vai **só no `requirements-optional.txt`**, nunca no
`requirements.txt` nem no `requirements-lite.txt`. No Termux pode não haver wheel de torch p/
ARM — nesse caso a separação fica indisponível e o app segue no mix.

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

- **"ResolutionImpossible ... onnxruntime: no matching distributions" (Python 3.15)**: o onnxruntime ainda não tem wheel para o Python 3.15 (dez/2026). Na versão antiga o `requirements.txt` incluía o Whisper (que depende de onnxruntime) e a instalação inteira travava. Corrigido: o núcleo não inclui mais os opcionais — baixe o projeto de novo (ou `git pull`) e rode o setup. Para ter Whisper/YOLO/separação de vocal, use o Python 3.13.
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
