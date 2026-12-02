"""Sous-titres animés mot à mot sur une vidéo : Whisper (transcription) + Hyperframes (rendu).

  python -m bot.outils sous-titrer posts/<dossier>/reel.mp4
        -> posts/<dossier>/reel.sous-titres.mp4 (format Reel 1080×1920)

Options : --transcription <fichier.mots.json> (transcription corrigée à la main, Whisper n'est pas relancé),
--mots 3 (mots par groupe), --projet <dossier> (garde le projet Hyperframes pour le retoucher
ou le prévisualiser avec « npx hyperframes preview »), --modele / --langue / --contexte (Whisper).

L'aspect (police, couleurs, taille, position, effet sur le mot prononcé) vient de outils/hyperframes/theme.css
et de l'accent de config.json : ce module ne gère que le minutage et la mise en scène.
"""
import html
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import outils

ROOT = outils.ROOT
THEME = ROOT / "outils" / "hyperframes" / "theme.css"
LARGEUR, HAUTEUR = 1080, 1920

# Mécanique de mise en page (l'aspect est dans theme.css)
CSS_STRUCTURE = """
html, body { margin: 0; width: 1080px; height: 1920px; overflow: hidden; }
video.clip { position: absolute; inset: 0; width: 100%; height: 100%; }
.video-principale.plein { object-fit: cover; }
.video-principale.contenu { object-fit: contain; }
.video-fond { object-fit: cover; }
.sous-titre { position: absolute; z-index: 10; opacity: 0; visibility: hidden; overflow: visible; }
.mot { display: inline-block; }
"""

GABARIT = """<!doctype html>
<html lang="fr"><head><meta charset="UTF-8">
<meta name="viewport" content="width=1080, height=1920">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>:root {{ --accent: {accent}; }}</style>
<link rel="stylesheet" href="assets/theme.css">
<style>{structure}</style>
</head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{duree}" data-width="1080" data-height="1920">
{videos}
{groupes}
</div>
<script>
const GROUPES = {donnees};
const racine = getComputedStyle(document.documentElement);
const pop = parseFloat(racine.getPropertyValue("--st-pop")) || 1;
const entree = parseFloat(racine.getPropertyValue("--st-entree")) || 0;
const tl = gsap.timeline({{ paused: true }});
GROUPES.forEach((g, i) => {{
  const el = document.getElementById("g" + i);
  tl.set(el, {{ visibility: "visible" }}, g.debut);
  tl.fromTo(el, {{ opacity: 0, y: entree }}, {{ opacity: 1, y: 0, duration: 0.12, ease: "power2.out", immediateRender: false }}, g.debut);
  g.mots.forEach((m, j) => {{
    const mot = document.getElementById("g" + i + "m" + j);
    tl.set(mot, {{ attr: {{ class: "mot actif" }} }}, m.debut);
    if (pop !== 1) tl.fromTo(mot, {{ scale: 1 }}, {{ scale: pop, duration: 0.08, ease: "power2.out", immediateRender: false }}, m.debut);
    tl.set(mot, {{ attr: {{ class: "mot" }}, scale: 1 }}, m.fin);
  }});
  tl.to(el, {{ opacity: 0, duration: 0.1, ease: "power2.in" }}, g.fin - 0.1);
  tl.set(el, {{ opacity: 0, visibility: "hidden" }}, g.fin);
}});
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body></html>
"""


def grouper(mots, max_mots=3, max_car=22, duree=None):
    """Groupes de quelques mots, un seul à l'écran à la fois. Coupure : nombre de mots ou de caractères,
    fin de phrase, ou silence. Chaque mot reste en surbrillance jusqu'au mot suivant."""
    blocs, cur = [], []
    for w in (w for w in mots if w.get("text", "").strip()):
        if cur:
            texte = " ".join(x["text"] for x in cur + [w])
            if (len(cur) >= max_mots or len(texte) > max_car or cur[-1]["text"][-1] in ".?!…"
                    or w["start"] - cur[-1]["end"] >= 0.3):
                blocs.append(cur)
                cur = []
        cur.append(w)
    if cur:
        blocs.append(cur)
    fin_video = duree if duree else (blocs[-1][-1]["end"] + 0.6 if blocs else 0)
    groupes = []
    for i, b in enumerate(blocs):
        debut = max(0.1, b[0]["start"] - 0.05)
        suivant = max(0.1, blocs[i + 1][0]["start"] - 0.05) if i + 1 < len(blocs) else fin_video
        fin = max(min(suivant, b[-1]["end"] + 0.5, fin_video), debut + 0.25)
        mots_g = []
        for j, w in enumerate(b):
            d = max(debut, w["start"])
            f = b[j + 1]["start"] if j + 1 < len(b) else fin
            mots_g.append({"texte": w["text"], "debut": d, "fin": max(f, d + 0.05)})
        groupes.append({"debut": round(debut, 3), "fin": round(fin, 3),
                        "mots": [{**m, "debut": round(m["debut"], 3), "fin": round(m["fin"], 3)} for m in mots_g]})
    return groupes


def _infos_video(fichier):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                        "-of", "json", str(fichier)], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    video = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    if not video:
        raise ValueError(f"{fichier} : aucune piste vidéo")
    son = any(s["codec_type"] == "audio" for s in d["streams"])
    return video["width"], video["height"], float(d["format"]["duration"]), son


def projet_hyperframes(video, mots, dossier, max_mots=3):
    """Écrit le projet Hyperframes (index.html + assets/) dans `dossier`. Renvoie la durée de la vidéo."""
    video, dossier = Path(video), Path(dossier)
    larg, haut, duree, son = _infos_video(video)
    assets = dossier / "assets"
    (assets / "fonts").mkdir(parents=True, exist_ok=True)
    src = f"assets/video{video.suffix.lower()}"
    shutil.copy(video, dossier / src)
    shutil.copy(THEME, assets / "theme.css")
    for f in (ROOT / "fonts").iterdir():
        if f.suffix.lower() in (".ttf", ".otf", ".woff", ".woff2"):
            shutil.copy(f, assets / "fonts" / f.name)

    # Vidéo déjà verticale (9:16 à 5 % près) : plein cadre ; sinon entière, sur un fond flou d'elle-même
    vertical = abs(larg / haut - LARGEUR / HAUTEUR) < 0.05
    attrs = f'src="{src}" data-start="0" data-duration="{duree:.3f}" playsinline'
    principale = (f'<video id="video" class="clip video-principale {"plein" if vertical else "contenu"}" {attrs} '
                  + ('data-has-audio="true"' if son else "muted") + "></video>")
    fond = ""
    if not vertical:
        # Copie légère et muette pour le fond (le flou est appliqué par theme.css)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-an", "-vf", "scale=540:-2",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", str(assets / "fond.mp4")], check=True)
        fond = (f'<video id="video-fond" class="clip video-fond" src="assets/fond.mp4" data-start="0" '
                f'data-duration="{duree:.3f}" playsinline muted></video>\n')

    groupes = grouper([w for w in mots if w["start"] < duree - 0.1], max_mots, duree=duree)
    html_groupes = "\n".join(
        f'<div class="sous-titre" id="g{i}">'
        + " ".join(f'<span class="mot" id="g{i}m{j}">{html.escape(m["texte"])}</span>' for j, m in enumerate(g["mots"]))
        + "</div>" for i, g in enumerate(groupes))
    donnees = json.dumps([{"debut": g["debut"], "fin": g["fin"],
                           "mots": [{"debut": m["debut"], "fin": m["fin"]} for m in g["mots"]]} for g in groupes])
    accent = json.loads((ROOT / "config.json").read_text(encoding="utf-8")).get("accent", "#3D8BFF")
    (dossier / "index.html").write_text(GABARIT.format(
        accent=html.escape(accent), structure=CSS_STRUCTURE, duree=f"{duree:.3f}",
        videos=fond + principale, groupes=html_groupes, donnees=donnees.replace("</", "<\\/")), encoding="utf-8")
    return duree


def sous_titrer(video, sortie=None, transcription=None, max_mots=3, projet=None,
                modele="small", langue="fr", contexte=None):
    video = Path(video).resolve()
    sortie = Path(sortie).resolve() if sortie else video.with_name(f"{video.stem}.sous-titres.mp4")
    if transcription:
        mots_json = Path(transcription)
    else:
        _, mots_json = outils.transcrire(video, modele, langue, contexte)
    mots = json.loads(mots_json.read_text(encoding="utf-8"))
    if not mots:
        raise ValueError("aucune parole détectée : rien à sous-titrer")
    with tempfile.TemporaryDirectory() as tmp:
        dossier = Path(projet).resolve() if projet else Path(tmp) / "sous-titres"
        dossier.mkdir(parents=True, exist_ok=True)
        projet_hyperframes(video, mots, dossier, max_mots)
        outils.hyperframes(dossier, sortie)
    if projet:
        print(f"[sous-titres] projet Hyperframes gardé dans {dossier}")
    return sortie
