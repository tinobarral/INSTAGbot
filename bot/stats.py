"""Statistiques Instagram de chaque contenu publié (pour l'audit du test de 2 semaines).

python -m bot.stats [AAAA-MM-JJ début] → stats/stats_<date>.json
Lit publish/*.done.txt (id Instagram de chaque publication), puis demande à l'API les compteurs publics
(j'aime, commentaires) et les statistiques détaillées (vues, couverture, partages, enregistrements…).
Les statistiques détaillées exigent la permission instagram_manage_insights sur le jeton : sans elle,
le fichier l'indique et seuls les compteurs publics sont remplis.
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

import requests

from .main import ROOT, load_cfg

METRIQUES = {
    "REELS": ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions", "ig_reels_avg_watch_time"],
    "FEED": ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions", "follows", "profile_visits"],
}
SECOURS = ["reach", "likes", "comments", "shares", "saved"]


def _get(url, params):
    r = requests.get(url, params=params, timeout=60)
    js = r.json() if r.headers.get("content-type", "").startswith(("application/json", "text/javascript")) else {}
    if r.status_code != 200:
        raise RuntimeError((js.get("error") or {}).get("message") or r.text[:200])
    return js


def main(debut="2026-12-04"):
    cfg = load_cfg()
    base, token = cfg["instagram_api_base"], os.environ["IG_ACCESS_TOKEN"]
    out, pdir = [], os.path.join(ROOT, "publish")
    for name in sorted(os.listdir(pdir)):
        if not name.endswith(".done.txt") or name[:10] < debut:
            continue
        m = re.search(r"(\d{8,})", open(os.path.join(pdir, name), encoding="utf-8").read())
        if not m:
            continue
        mid, dossier = m.group(1), name[:-len(".done.txt")]
        ligne = {"dossier": dossier.replace(".reel", ""), "reel": dossier.endswith(".reel"), "media_id": mid}
        try:
            info = _get(f"{base}/{mid}", {"fields": "media_type,media_product_type,timestamp,permalink,like_count,comments_count",
                                          "access_token": token})
            ligne.update({k: info.get(k) for k in ("media_type", "media_product_type", "timestamp", "permalink",
                                                    "like_count", "comments_count")})
            kind = "REELS" if info.get("media_product_type") == "REELS" else "FEED"
            for metr in (METRIQUES[kind], SECOURS):
                try:
                    ins = _get(f"{base}/{mid}/insights", {"metric": ",".join(metr), "access_token": token})
                    ligne["insights"] = {d["name"]: (d.get("values") or [{}])[0].get("value", d.get("total_value", {}).get("value"))
                                         for d in ins.get("data", [])}
                    break
                except Exception as e:
                    ligne["insights_erreur"] = str(e)[:200]
        except Exception as e:
            ligne["erreur"] = str(e)[:200]
        out.append(ligne)
        print(f"[stats] {ligne['dossier']} : {ligne.get('insights') or ligne.get('insights_erreur') or ligne.get('erreur')}")
    os.makedirs(os.path.join(ROOT, "stats"), exist_ok=True)
    jour = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M")
    path = os.path.join(ROOT, "stats", f"stats_{jour}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"releve": jour, "depuis": debut, "contenus": out}, f, ensure_ascii=False, indent=1)
    print(f"[stats] {len(out)} contenus → {path}")


if __name__ == "__main__":
    main(*(sys.argv[1:2] or []))
