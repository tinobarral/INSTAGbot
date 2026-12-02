#!/usr/bin/env bash
# Installe les 4 outils de production vidéo du bot :
#   FFmpeg (montage, encodage), yt-dlp (téléchargement), Whisper (transcription), Hyperframes (vidéo en HTML).
# Sans risque à relancer : ne réinstalle que ce qui manque ou a changé.
# Usage : bash outils/installer.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
export HYPERFRAMES_NO_TELEMETRY=1 HYPERFRAMES_NO_UPDATE_CHECK=1 HYPERFRAMES_SKIP_SKILLS=1

# 1. FFmpeg (paquet système)
if ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null; then
  SUDO=""
  if [ "$(id -u)" -ne 0 ]; then SUDO="sudo"; fi
  $SUDO apt-get update -qq
  $SUDO apt-get install -y -qq ffmpeg
fi

# 2. yt-dlp et Whisper (Python)
"$PY" -m pip install -q -r requirements-outils.txt

# 3. Hyperframes (Node.js 22.19 ou plus)
if ! node -e 'const [a,b]=process.versions.node.split(".").map(Number); process.exit(a>22||(a===22&&b>=19)?0:1)'; then
  echo "Hyperframes demande Node.js 22.19 ou plus (installé : $(node --version 2>/dev/null || echo aucun))" >&2
  exit 1
fi
npm ci --no-audit --no-fund --loglevel=error

"$PY" -m bot.outils verifier
