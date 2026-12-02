"""Outils de production vidéo : FFmpeg, yt-dlp, Whisper (faster-whisper) et Hyperframes.

Installation : bash outils/installer.sh

  python -m bot.outils verifier                         -> versions des 4 outils (échec si l'un manque)
  python -m bot.outils essai                            -> essai réel : transcription d'une voix off + rendu Hyperframes
  python -m bot.outils transcrire <audio|vidéo> [--modele small] [--langue fr] [--contexte "Nvidia, SpaceX"]
        -> <nom>.srt (sous-titres) + <nom>.mots.json (mot à mot, format des sous-titres Hyperframes)
  python -m bot.outils telecharger <url> [--dossier medias] [--audio]
        -> vidéo MP4 (1080p max) ou audio M4A + <nom>.info.json (auteur, licence, source pour le crédit)
  python -m bot.outils hyperframes <projet> [--sortie fichier.mp4]
        -> rendu MP4 d'une composition Hyperframes (par défaut <projet>/rendu.mp4)
  python -m bot.outils sous-titrer <vidéo> [--transcription x.mots.json] [--mots 3] [--projet dossier]
        -> <nom>.sous-titres.mp4 : sous-titres animés mot à mot (aspect : outils/hyperframes/theme.css)
  python -m bot.outils lot medias/demandes              -> exécute chaque demande <nom>.txt (workflow « Outils vidéo »)

yt-dlp : ne télécharger que des contenus qu'on a le droit de réutiliser (les nôtres, licence libre, domaine public).
"""
import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEDIAS = ROOT / "medias"
# Téléchargement des modèles Whisper en HTTP classique (le protocole « Xet » de Hugging Face
# passe par des hôtes que les réseaux filtrés, dont les sessions Claude, bloquent souvent).
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
# Hyperframes : pas de statistiques d'usage, pas de vérification de mise à jour, pas d'ajout de skills.
ENV_HF = {"HYPERFRAMES_NO_TELEMETRY": "1", "HYPERFRAMES_NO_UPDATE_CHECK": "1", "HYPERFRAMES_SKIP_SKILLS": "1"}


# ---------- Hyperframes ----------

def _hyperframes():
    """Commande Hyperframes : installation du dépôt (npm ci), sinon globale, sinon npx (version figée)."""
    local = ROOT / "node_modules" / ".bin" / "hyperframes"
    if local.exists():
        return [str(local)]
    if shutil.which("hyperframes"):
        return ["hyperframes"]
    version = json.loads((ROOT / "package.json").read_text())["dependencies"]["hyperframes"]
    return ["npx", "--yes", f"hyperframes@{version}"]


def hyperframes(projet, sortie=None):
    projet = Path(projet).resolve()
    sortie = Path(sortie).resolve() if sortie else projet / "rendu.mp4"
    subprocess.run(_hyperframes() + ["render", "-o", str(sortie)], cwd=projet, check=True,
                   env={**os.environ, **ENV_HF})
    print(f"[hyperframes] {sortie} ({_duree(sortie):.1f} s)")
    return sortie


# ---------- Whisper ----------

def _audio_16k(fichier):
    """Piste audio en mono 16 kHz, décodée par FFmpeg (n'importe quel format audio ou vidéo)."""
    import numpy as np
    brut = subprocess.run(["ffmpeg", "-v", "error", "-i", str(fichier), "-vn", "-ac", "1", "-ar", "16000",
                           "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(brut, np.float32)


def _horodatage(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def _sous_titres(mots, max_car=42):
    """Regroupe les mots en sous-titres d'une ligne (format Reel) : coupure à 42 caractères,
    après une fin de phrase, après une virgule si la ligne est déjà longue, ou sur un silence."""
    groupes, cur = [], []
    for w in mots:
        if cur:
            texte = " ".join(x["text"] for x in cur)
            fin = cur[-1]["text"][-1]
            if (len(texte) + 1 + len(w["text"]) > max_car or fin in ".?!…"
                    or (fin in ",;:" and len(texte) >= 20) or w["start"] - cur[-1]["end"] > 0.8):
                groupes.append(cur)
                cur = []
        cur.append(w)
    if cur:
        groupes.append(cur)
    return [(g[0]["start"], g[-1]["end"], " ".join(x["text"] for x in g)) for g in groupes]


def transcrire(fichier, modele="small", langue="fr", contexte=None, dossier=None):
    """Transcrit un audio ou une vidéo. Renvoie (chemin .srt, chemin .mots.json)."""
    from faster_whisper import WhisperModel

    fichier = Path(fichier)
    dossier = Path(dossier) if dossier else fichier.parent
    dossier.mkdir(parents=True, exist_ok=True)
    m = WhisperModel(modele, device="cpu", compute_type="int8")
    segments, info = m.transcribe(_audio_16k(fichier), language=langue or None, initial_prompt=contexte,
                                  word_timestamps=True, vad_filter=True)
    mots = []
    for w in (w for s in segments for w in s.words or [] if w.word.strip()):
        if mots and not w.word[0].isspace():
            # Suite du mot précédent (élision « m' » + « envoyer », nombre coupé…) : on les recolle
            mots[-1]["text"] += w.word.strip()
            mots[-1]["end"] = round(w.end, 3)
        else:
            mots.append({"id": f"w{len(mots)}", "text": w.word.strip(),
                         "start": round(w.start, 3), "end": round(w.end, 3)})
    srt = [f"{i}\n{_horodatage(a)} --> {_horodatage(b)}\n{texte}\n"
           for i, (a, b, texte) in enumerate(_sous_titres(mots), 1)]
    p_srt = dossier / f"{fichier.stem}.srt"
    p_mots = dossier / f"{fichier.stem}.mots.json"
    p_srt.write_text("\n".join(srt), encoding="utf-8")
    p_mots.write_text(json.dumps(mots, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[whisper] {fichier.name} : {len(srt)} sous-titres, {len(mots)} mots, "
          f"langue {info.language}, {info.duration:.1f} s -> {p_srt.name}, {p_mots.name}")
    return p_srt, p_mots


# ---------- yt-dlp ----------

def telecharger(url, dossier=MEDIAS, audio=False):
    """Télécharge une vidéo (MP4, 1080p max) ou seulement l'audio (M4A). Renvoie le chemin du fichier."""
    import yt_dlp

    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    opts = {
        # Nom distinct pour l'audio : l'extraction ne doit pas effacer la vidéo déjà téléchargée
        "outtmpl": str(dossier / f"%(title).60B_%(id)s{'.audio' if audio else ''}.%(ext)s"),
        "restrictfilenames": True,
        "noprogress": True,
        "noplaylist": True,
        "writeinfojson": True,
        "max_filesize": 95 * 1024 * 1024,  # GitHub refuse les fichiers de plus de 100 Mo
        "quiet": True,
        "no_warnings": True,
    }
    if audio:
        opts |= {"format": "ba/b", "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "m4a"}]}
    else:
        opts |= {"format_sort": ["res:1080", "ext:mp4:m4a"], "merge_output_format": "mp4"}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        chemin = Path(info["requested_downloads"][0]["filepath"])
    credit = ", ".join(str(x) for x in (info.get("uploader"), info.get("license")) if x)
    print(f"[yt-dlp] {chemin} ({credit or 'auteur et licence inconnus : vérifier les droits'})")
    return chemin


# ---------- Vérifications ----------

def _duree(fichier):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                        str(fichier)], capture_output=True, text=True, check=True)
    return float(r.stdout)


def _version(nom):
    try:
        if nom == "FFmpeg":
            return subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True,
                                  check=True).stdout.split()[2]
        if nom == "yt-dlp":
            from yt_dlp.version import __version__
            return __version__
        if nom == "Whisper":
            from faster_whisper import __version__
            return f"faster-whisper {__version__}"
        if nom == "Hyperframes":
            return subprocess.run(_hyperframes() + ["--version"], capture_output=True, text=True, check=True,
                                  env={**os.environ, **ENV_HF}).stdout.strip().splitlines()[-1]
    except Exception:  # noqa: BLE001 : tout échec = outil absent
        return None


def verifier():
    manquants = []
    for nom in ("FFmpeg", "yt-dlp", "Whisper", "Hyperframes"):
        v = _version(nom)
        print(f"  {'✓' if v else '✗'} {nom:<12} {v or 'absent : lancer bash outils/installer.sh'}")
        if not v:
            manquants.append(nom)
    return not manquants


COMPO_ESSAI = """<!doctype html>
<html><head><meta charset="UTF-8">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>html,body{margin:0;width:1080px;height:1920px;background:#0B1A2E;overflow:hidden}
#t{position:absolute;top:880px;width:100%;text-align:center;color:#F2EDE4;font:700 96px sans-serif}</style>
</head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="2" data-width="1080" data-height="1920">
  <h1 id="t" class="clip" data-start="0" data-duration="2" data-track-index="0">Savoir <span style="color:#3D8BFF">Paraître</span></h1>
</div>
<script>const tl = gsap.timeline({paused: true});
tl.fromTo("#t", {opacity: 0, y: 60}, {opacity: 1, y: 0, duration: 0.6, ease: "power3.out"}, 0.2);
window.__timelines["main"] = tl; tl.seek(0);</script>
</body></html>
"""


def essai():
    """Essai réel des outils : Whisper sur une voix off du dépôt, rendu Hyperframes de 2 s."""
    if not verifier():
        return False
    with tempfile.TemporaryDirectory() as tmp:
        srt, _ = transcrire(ROOT / "voix" / "voix_clonee" / "l1.wav", dossier=tmp)
        print("  texte :", " ".join(srt.read_text(encoding="utf-8").split("\n")[2::4]).strip())
        projet = Path(tmp) / "essai_hyperframes"
        projet.mkdir()
        (projet / "index.html").write_text(COMPO_ESSAI, encoding="utf-8")
        sortie = hyperframes(projet)
        assert abs(_duree(sortie) - 2) < 0.2, "durée de rendu inattendue"
    print("Essai réussi.")
    return True


# ---------- Ligne de commande et demandes en lot ----------

def main(argv):
    p = argparse.ArgumentParser(prog="python -m bot.outils", description="Outils de production vidéo")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verifier")
    sub.add_parser("essai")
    t = sub.add_parser("transcrire")
    t.add_argument("fichier")
    t.add_argument("--modele", default="small", help="tiny, base, small, medium, large-v3")
    t.add_argument("--langue", default="fr")
    t.add_argument("--contexte", help="noms propres ou vocabulaire attendus (aide Whisper)")
    t.add_argument("--dossier", help="dossier de sortie (par défaut : celui du fichier)")
    d = sub.add_parser("telecharger")
    d.add_argument("url")
    d.add_argument("--dossier", default=str(MEDIAS))
    d.add_argument("--audio", action="store_true", help="audio seul (M4A)")
    h = sub.add_parser("hyperframes")
    h.add_argument("projet")
    h.add_argument("--sortie")
    st = sub.add_parser("sous-titrer", help="sous-titres animés mot à mot (Whisper + Hyperframes)")
    st.add_argument("video")
    st.add_argument("--sortie", help="par défaut : <nom>.sous-titres.mp4 à côté de la vidéo")
    st.add_argument("--transcription", help="fichier .mots.json déjà corrigé (Whisper n'est pas relancé)")
    st.add_argument("--mots", type=int, default=3, help="mots par groupe à l'écran")
    st.add_argument("--projet", help="dossier où garder le projet Hyperframes (retouches, aperçu)")
    st.add_argument("--modele", default="small")
    st.add_argument("--langue", default="fr")
    st.add_argument("--contexte")
    lot_p = sub.add_parser("lot")
    lot_p.add_argument("dossier")
    a = p.parse_args(argv)

    if a.cmd == "verifier":
        return 0 if verifier() else 1
    if a.cmd == "essai":
        return 0 if essai() else 1
    if a.cmd == "transcrire":
        transcrire(a.fichier, a.modele, a.langue, a.contexte, a.dossier)
    elif a.cmd == "telecharger":
        telecharger(a.url, a.dossier, a.audio)
    elif a.cmd == "hyperframes":
        hyperframes(a.projet, a.sortie)
    elif a.cmd == "sous-titrer":
        from .sous_titres import sous_titrer
        sous_titrer(a.video, a.sortie, a.transcription, a.mots, a.projet, a.modele, a.langue, a.contexte)
    elif a.cmd == "lot":
        return lot(a.dossier)
    return 0


COMMANDES_LOT = ("transcrire", "telecharger", "hyperframes", "sous-titrer")


def lot(dossier):
    """Chaque <nom>.txt contient une commande (ex. « transcrire posts/x/reel.mp4 »).
    La demande est retirée ; en cas d'échec, <nom>.error.txt garde la fin de l'erreur.
    Renvoie toujours 0 pour que le workflow enregistre aussi les erreurs."""
    for f in sorted(Path(dossier).glob("*.txt")):
        if f.name.endswith(".error.txt"):
            continue
        lignes = [x.strip() for x in f.read_text(encoding="utf-8").splitlines()]
        commande = next((x for x in lignes if x and not x.startswith("#")), "")
        argv = shlex.split(commande)
        print(f"[lot] {f.name} : {commande}")
        erreur = f.with_name(f.stem + ".error.txt")
        try:
            if not argv or argv[0] not in COMMANDES_LOT:
                raise ValueError(f"commande inconnue : {commande!r} ({', '.join(COMMANDES_LOT)})")
            os.chdir(ROOT)
            main(argv)
            erreur.unlink(missing_ok=True)
        except (Exception, SystemExit):  # noqa: BLE001 : on note l'erreur et on passe à la demande suivante
            erreur.write_text("".join(traceback.format_exc().splitlines(True)[-25:]), encoding="utf-8")
            print(erreur.read_text(encoding="utf-8"), file=sys.stderr)
        f.unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
