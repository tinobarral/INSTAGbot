#!/usr/bin/env bash
# Installe les 4 outils de production vidéo du bot :
#   FFmpeg (montage, encodage), yt-dlp (téléchargement), Whisper (transcription), Hyperframes (vidéo en HTML).
# Sans risque à relancer : ne réinstalle que ce qui manque ou a changé.
# Usage : bash outils/installer.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
export HYPERFRAMES_NO_TELEMETRY=1 HYPERFRAMES_NO_UPDATE_CHECK=1 HYPERFRAMES_SKIP_SKILLS=1

# 1. FFmpeg 7 ou plus (le skill Lemo-Opuscar en a besoin : en 6.x, la normalisation du son
#    sous-estime la durée et l'étape finale rejette le film). Ubuntu 24.04 ne fournit que la 6.1 :
#    on installe la version statique officielle (liée depuis ffmpeg.org), vérifiée par somme de contrôle.
FFV=8.1
SUDO=""
if [ "$(id -u)" -ne 0 ]; then SUDO="sudo"; fi
ff_majeure() { ffmpeg -version 2>/dev/null | sed -n '1s/^ffmpeg version n\{0,1\}\([0-9][0-9]*\)\..*/\1/p'; }
if [ "$(ff_majeure)" = "" ] || [ "$(ff_majeure)" -lt 7 ] || ! command -v ffprobe >/dev/null; then
  URL=https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/latest
  F=ffmpeg-n$FFV-latest-linux64-gpl-$FFV.tar.xz
  TMP=$(mktemp -d)
  if curl -fsSL -o "$TMP/$F" "$URL/$F" && curl -fsSL -o "$TMP/sommes" "$URL/checksums.sha256" \
     && (cd "$TMP" && grep -E "[ *]$F\$" sommes | sha256sum -c --quiet -); then
    tar -xJf "$TMP/$F" -C "$TMP"
    $SUDO install -m 755 "$TMP/${F%.tar.xz}/bin/ffmpeg" "$TMP/${F%.tar.xz}/bin/ffprobe" /usr/local/bin/
    hash -r
  else
    echo "FFmpeg $FFV : téléchargement ou vérification impossible, FFmpeg du système conservé" >&2
    if ! command -v ffmpeg >/dev/null; then $SUDO apt-get update -qq && $SUDO apt-get install -y -qq ffmpeg; fi
  fi
  rm -rf "$TMP"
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
