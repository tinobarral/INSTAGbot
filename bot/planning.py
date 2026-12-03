"""Publications programmées par GitHub (choix de l'utilisateur le 03/12 : plus aucune action de Claude au moment de publier).

planning/<dossier>.json = {"type": "reel" | "carrousel" | "post", "heure": "2026-12-04T08:47:00+01:00"}
Le workflow « Publications programmées » tourne toutes les 5 minutes : chaque contenu dont l'heure est passée est publié,
le résultat va dans publish/<dossier>[.reel].done.txt (identifiant Instagram) ou .error.txt, puis le fichier de planning est retiré.
Jamais deux fois le même contenu ; au-delà de 3 h de retard, rien n'est publié (le créneau du test serait faussé).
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
        elif now - heure > RETARD_MAX:
            err.write_text(f"non publié : plus de 3 h de retard sur {plan['heure']}\n", encoding="utf-8")
        else:
            dossier = ROOT / "posts" / f.stem
            manque = (not (dossier / "reel.mp4").exists()) if reel else (not (dossier / "slide_1.jpg").exists())
            if manque or not (dossier / "post.json").exists():
                err.write_text("non publié : vidéo ou visuel absent du dossier\n", encoding="utf-8")
            else:
                try:
                    media = main.publish(f"posts/{f.stem}", reel=reel)
                    done.write_text(f"{media}\n", encoding="utf-8")
                    print(f"[planning] {f.stem} publié : {media}")
                except Exception as e:
                    err.write_text(f"{e}\n{traceback.format_exc()[-600:]}", encoding="utf-8")
        f.unlink()


if __name__ == "__main__":
    run()
