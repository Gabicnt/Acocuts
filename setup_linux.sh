#!/usr/bin/env bash
# Setup Linux (Debian/Ubuntu e derivados). No Termux, use setup_termux.sh.
set -e
cd "$(dirname "$0")"
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update
  sudo apt-get install -y ffmpeg python3 python3-venv
elif command -v pacman >/dev/null 2>&1; then
  sudo pacman -Sy --noconfirm ffmpeg python
elif command -v dnf >/dev/null 2>&1; then
  sudo dnf install -y ffmpeg python3
else
  echo "Instale o ffmpeg e o Python 3.10+ manualmente (ver README)."
fi
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements-lite.txt
echo "Pronto. Rode: python3 run.py   (ou: .venv/bin/python run.py)"
echo "Opcional (Whisper + librosa): .venv/bin/pip install -r requirements.txt"
