@echo off
REM Setup Windows. Antes: instale Python 3.10+ (python.org, marque "Add to PATH")
REM e o ffmpeg (https://www.gyan.dev/ffmpeg/builds/) com a pasta bin no PATH.
python -m venv .venv
.venv\Scripts\pip install --upgrade pip
.venv\Scripts\pip install -r requirements-lite.txt
echo Pronto. Rode: python run.py
echo Opcional (Whisper + librosa): .venv\Scripts\pip install -r requirements.txt
pause
