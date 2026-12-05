#!/usr/bin/env bash
# Setup Termux (Android). Rode dentro do Termux.
set -e
cd "$(dirname "$0")"
pkg update -y
pkg install -y python python-pip ffmpeg
# IMPORTANTE: no Termux, NÃO rode "pip install --upgrade pip".
# O pip é gerenciado pelo pkg (pacote python-pip) e o Termux bloqueia
# a atualização dele via pip com o erro:
#   "Installing pip is forbidden, this will break the python-pip package"
# Por isso instalamos as dependências direto, sem atualizar o pip.
if ! pip install -r requirements-lite.txt; then
  echo "pip recusou instalar (ambiente gerenciado). Tentando com --break-system-packages..."
  pip install --break-system-packages -r requirements-lite.txt
fi
echo "Pronto. Rode: python run.py"
echo "Depois abra http://127.0.0.1:8000 no navegador do celular."
echo "Opcional (Whisper): pip install faster-whisper   (modelo tiny, sem GPU)"
echo "Se o pip reclamar de ambiente gerenciado, use: pip install --break-system-packages faster-whisper"
