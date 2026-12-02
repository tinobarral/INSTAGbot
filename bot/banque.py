"""Banque d'images « univers » des personnalités (sièges, produits, lieux), jamais de portrait.

Lit banque/personnalites.json et remplit banque/<slug>/<n>.jpg + banque/<slug>/credits.json.
Incrémental : une image déjà présente n'est pas retéléchargée.
Utilisation : python -m bot.banque
"""
import json
import os
import re

import requests

from .images import FREE_LICENSES, _download, _strip, unsplash

ROOT = "banque"
EXCLUS = ("logo", "portrait", "headshot", "selfie", "interview", "keynote", "speaking", "speech",
          "press conference", "signature", "icon", "screenshot", "map", "diagram", "chart")


def _interdit(title, nom):
    t = title.lower()
    if any(w in t for w in EXCLUS):
        return True
    # Pas de photo de la personne : on rejette tout fichier qui la nomme
    for part in re.split(r"\s+", nom.lower()):
        if len(part) > 2 and re.search(rf"(?<![a-z]){re.escape(part)}(?![a-z])", t):
            return True
    return False


def _wikimedia(query, nom, deja, dest, ua):
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"{query} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 20,
        "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 1600,
    }
    h = {"User-Agent": ua}
    r = requests.get("https://commons.wikimedia.org/w/api.php", params=params, headers=h, timeout=30)
    r.raise_for_status()
    pages = sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    for p in pages:
        title = p.get("title", "")
        if title in deja or _interdit(title, nom):
            continue
        info = (p.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        lic = _strip(meta.get("LicenseShortName", {}).get("value", ""))
        if info.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            continue
        if not any(lic.lower().startswith(k) for k in FREE_LICENSES):
            continue
        if info.get("width", 0) < 1200 or info.get("height", 0) < 800:
            continue
        artist = re.sub(r"\s+", " ", _strip(meta.get("Artist", {}).get("value", "")) or "Wikimedia Commons")[:60]
        _download(info.get("thumburl") or info["url"], dest, h)
        return {"source": "wikimedia", "titre": title, "licence": lic,
                "credit": f"Photo : {artist} / {lic} (Wikimedia Commons)",
                "page": info.get("descriptionurl", "")}
    return None


def build(cfg):
    with open(os.path.join(ROOT, "personnalites.json"), encoding="utf-8") as f:
        personnes = json.load(f)
    index = []
    for p in personnes:
        d = os.path.join(ROOT, p["slug"])
        os.makedirs(d, exist_ok=True)
        cpath = os.path.join(d, "credits.json")
        credits = json.load(open(cpath, encoding="utf-8")) if os.path.exists(cpath) else {}
        deja = {c.get("titre") for c in credits.values()}
        for i, q in enumerate(p["requetes"], 1):
            name = f"{i}.jpg"
            if name in credits and os.path.exists(os.path.join(d, name)):
                continue
            dest = os.path.join(d, name)
            res = None
            try:
                res = _wikimedia(q, p["nom"], deja, dest, cfg["user_agent"])
            except Exception as e:
                print(f"[banque] wikimedia {q!r} : {e}")
            if not res and os.environ.get("UNSPLASH_ACCESS_KEY"):
                try:
                    res = unsplash(q, dest, os.environ["UNSPLASH_ACCESS_KEY"])
                    if res:
                        res = {"source": "unsplash", "titre": res["page"], "licence": "Licence Unsplash",
                               "credit": res["credit"], "page": res["page"]}
                except Exception as e:
                    print(f"[banque] unsplash {q!r} : {e}")
            if res:
                res["requete"] = q
                credits[name] = res
                deja.add(res["titre"])
                print(f"[banque] {p['slug']}/{name} ← {res['credit']}")
            else:
                print(f"[banque] {p['slug']}/{name} : rien pour {q!r}")
        with open(cpath, "w", encoding="utf-8") as f:
            json.dump(credits, f, ensure_ascii=False, indent=1)
        index.append({"slug": p["slug"], "nom": p["nom"], "role": p["role"], "images": sorted(credits)})
    with open(os.path.join(ROOT, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    print(f"[banque] {sum(len(x['images']) for x in index)} images pour {len(index)} personnalités")


if __name__ == "__main__":
    from .main import load_cfg
    build(load_cfg())
