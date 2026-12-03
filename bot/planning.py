"""Publications programmées par GitHub (choix de l'utilisateur le 03/12 : plus aucune action de Claude au moment de publier).

planning/<dossier>.json = {"type": "reel" | "carrousel" | "post", "heure": "2026-12-04T08:47:00+01:00"}
Le workflow « Publications programmées » tourne toutes les 5 minutes : chaque contenu dont l'heure est passée est publié,
le résultat va dans publish/<dossier>[.reel].done.txt (identifiant Instagram) ou .error.txt, puis le fichier de planning est retiré.
Jamais deux fois le même contenu. En cas d'échec (ex. accès Instagram bloqué), nouvel essai toutes les 5 minutes ;
au-delà de 3 h de retard, rien n'est publié (le créneau du test serait faussé).
"""
import json
import os
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import main

ROOT = Path(__file__).resolve().parent.parent
RETARD_MAX = timedelta(hours=3)


def run():
    now = datetime.now(timezone.utc)
    (ROOT / "publish").mkdir(exist_ok=True)
    for f in sorted((ROOT / "planning").glob("*.json")):
        try:
            plan = json.loads(f.read_text(encoding="utf-8"))
            heure = datetime.fromisoformat(plan["heure"])
        except Exception as e:
            print(f"[planning] {f.name} illisible : {e}")
            continue
        if now < heure:
            print(f"[planning] {f.stem} : prévu {heure.isoformat()}")
            continue
        reel = plan.get("type") == "reel"
        d = f.stem + (".reel" if reel else "")
        done, err = ROOT / "publish" / f"{d}.done.txt", ROOT / "publish" / f"{d}.error.txt"
        if done.exists():
            print(f"[planning] {f.stem} : déjà publié")
            f.unlink()
            continue
        if now - heure > RETARD_MAX:
            err.write_text(f"non publié : plus de 3 h de retard sur {plan['heure']}\n", encoding="utf-8")
            f.unlink()
            continue
        dossier = ROOT / "posts" / f.stem
        manque = (not (dossier / "reel.mp4").exists()) if reel else (not (dossier / "slide_1.jpg").exists())
        if manque or not (dossier / "post.json").exists():
            err.write_text("en attente : vidéo ou visuel absent du dossier (nouvel essai toutes les 5 minutes)\n", encoding="utf-8")
            continue
        try:
            media = main.publish(f"posts/{f.stem}", reel=reel)
        except Exception as e:      # ex. accès Instagram bloqué : on réessaie toutes les 5 minutes, jusqu'à 3 h de retard
            err.write_text(f"en attente, nouvel essai toutes les 5 minutes : {e}\n{traceback.format_exc()[-600:]}", encoding="utf-8")
            continue
        done.write_text(f"{media}\n", encoding="utf-8")
        if err.exists():
            err.unlink()
        print(f"[planning] {f.stem} publié : {media}")
        f.unlink()


def prochain():
    """Secondes avant la prochaine publication à tenter (0 = maintenant, 300 = nouvel essai), rien s'il n'y a plus rien."""
    now = datetime.now(timezone.utc)
    attentes = []
    for f in (ROOT / "planning").glob("*.json"):
        try:
            heure = datetime.fromisoformat(json.loads(f.read_text(encoding="utf-8"))["heure"])
        except Exception:
            continue
        attentes.append(300 if heure <= now else (heure - now).total_seconds())
    return int(min(attentes)) if attentes else None


if __name__ == "__main__":
    import sys
    if "--prochain" in sys.argv:
        s = prochain()
        print("" if s is None else s)
    else:
        run()
