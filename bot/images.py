"""Trouve et télécharge une photo de fond libre de droits, avec son crédit.

Sources : Wikimedia Commons (personnes, produits, lieux précis), Unsplash et Pexels (ambiances).
"""
import html
import os
import re

import requests

FREE_LICENSES = ("cc0", "public domain", "domaine public", "pd", "cc by", "cc-by", "cc by-sa", "cc-by-sa")


def _strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def _download(url, dest, headers=None):
    r = requests.get(url, timeout=60, headers=headers or {})
    r.raise_for_status()
    with open(dest, "wb") as f:
        f.write(r.content)
    return dest


def wikimedia(query, dest, user_agent):
    """Cherche une photo sous licence libre sur Wikimedia Commons."""
    if not query:
        return None
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"{query} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 15,
        "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 1600,
    }
    headers = {"User-Agent": user_agent}
    r = requests.get("https://commons.wikimedia.org/w/api.php", params=params, headers=headers, timeout=30)
    r.raise_for_status()
    pages = sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    for p in pages:
        info = (p.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        lic = _strip(meta.get("LicenseShortName", {}).get("value", ""))
        if info.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            continue
        if not any(lic.lower().startswith(k) for k in FREE_LICENSES):
            continue
        if info.get("width", 0) < 1000 or info.get("height", 0) < 700:
            continue
        if "logo" in p.get("title", "").lower():
            continue
        artist = _strip(meta.get("Artist", {}).get("value", "")) or "Wikimedia Commons"
        artist = re.sub(r"\s+", " ", artist)[:60]
        _download(info.get("thumburl") or info["url"], dest, headers)
        return {"path": dest, "credit": f"Photo : {artist} / {lic} (Wikimedia Commons)",
                "page": info.get("descriptionurl", "")}
    return None


def unsplash(query, dest, key):
    if not (query and key):
        return None
    h = {"Authorization": f"Client-ID {key}", "Accept-Version": "v1"}
    r = requests.get("https://api.unsplash.com/search/photos", headers=h, timeout=30,
                     params={"query": query, "orientation": "portrait", "per_page": 10, "content_filter": "high"})
    if r.status_code >= 400:
        raise RuntimeError(f"HTTP {r.status_code} {r.text[:150]}")
    results = r.json().get("results", [])
    if not results:
        return None
    ph = results[0]
    _download(ph["urls"]["raw"] + "&w=1600&fm=jpg&q=85", dest)
    # Obligatoire selon les règles Unsplash : signaler l'utilisation de la photo
    try:
        requests.get(ph["links"]["download_location"], headers=h, timeout=15)
    except Exception:
        pass
    return {"path": dest, "credit": f"Photo : {ph['user']['name']} / Unsplash", "page": ph["links"]["html"]}


def pexels(query, dest, key):
    if not (query and key):
        return None
    r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key}, timeout=30,
                     params={"query": query, "orientation": "portrait", "per_page": 10})
    if r.status_code >= 400:
        raise RuntimeError(f"HTTP {r.status_code} {r.text[:150]}")
    photos = r.json().get("photos", [])
    if not photos:
        return None
    ph = photos[0]
    _download(ph["src"]["large2x"], dest)
    return {"path": dest, "credit": f"Photo : {ph['photographer']} / Pexels", "page": ph["url"]}


BANQUE = "banque"


def _index_banque():
    import json
    try:
        with open(os.path.join(BANQUE, "index.json"), encoding="utf-8") as f:
            return [p for p in json.load(f) if p.get("images")]
    except Exception:
        return []


def _contient(texte, mot):
    """Mot entier, sensible à la casse (« Mistral » l'entreprise ≠ « le mistral » le vent).
    Accepte aussi la variante avec majuscule initiale (« Euro numérique » en début de titre)."""
    for m in {mot, mot[:1].upper() + mot[1:]}:
        if re.search(rf"(?<![\w-]){re.escape(m)}(?![\w-])", texte or ""):
            return True
    return False


def _scores_banque(post):
    """Score de chaque entrée de la banque selon sa place dans le titre, le focus, l'accroche..."""
    accroche = (post.get("caption") or "").strip().split("\n")[0]
    focus = (post.get("focus") or {}).get("nom", "")
    cover = post.get("cover") or {}

    def champ(k):
        v = post.get(k) or cover.get(k) or ""
        return " ".join(v) if isinstance(v, list) else v
    zones = [(champ("titre"), 3), (focus, 3), (champ("mot_cle"), 2), (champ("mots_cles"), 2),
             (champ("sous_titre"), 2), (accroche, 1)]
    scores = {}
    for p in _index_banque():
        sc = 0
        for texte, poids in zones:
            if any(_contient(texte, n) for n in p.get("noms", [])):
                sc += poids + 1
            elif any(_contient(texte, a) for a in p.get("alias", [])):
                sc += poids
        if sc:
            scores[p["slug"]] = (sc, p)
    return scores


def incrustation_auto(post, principal=None):
    """Pastille ronde (nouvelle DA) : un 2e acteur nommé dans le titre (ex. « Nvidia et SpaceX »).
    Renvoie "slug/n.jpg" (image la moins récemment utilisée) ou None."""
    scores = _scores_banque(post)
    pslug = (principal or "").split("/")[0]
    palias = set((scores.get(pslug, (0, {}))[1] or {}).get("alias", []))
    cands = sorted(((sc, sl, p) for sl, (sc, p) in scores.items()
                    if sl != pslug and sc >= 3 and not (palias & set(p.get("alias", [])))), key=lambda x: -x[0])
    if not cands:
        return None
    _, slug, p = cands[0]
    recentes = _deja_utilisees()
    imgs = [f"{slug}/{n}" for n in p.get("images", [])]
    imgs.sort(key=lambda k: (k in recentes, max([i for i, v in enumerate(recentes) if v == k], default=-1)))
    return imgs[0] if imgs else None


def banque_auto(post):
    """Choisit la ou les entrées de la banque qui correspondent au SUJET PRINCIPAL du post.

    On ne regarde que le titre, le sous-titre, le mot clé, l'accroche et le nom du Focus :
    une simple mention en bas de description ne suffit pas (règle « si pertinent »).
    Renvoie une liste de slugs (plusieurs si une même entreprise a deux entrées, ex. Apple), ou [].
    """
    accroche = (post.get("caption") or "").strip().split("\n")[0]
    focus = (post.get("focus") or {}).get("nom", "")
    cover = post.get("cover") or {}   # format des posts « file d'attente » : cover{titre, mot_cle, sous_titre}

    def champ(k):
        return post.get(k) or cover.get(k) or ""
    zones = [(champ("titre"), 3), (focus, 3), (champ("mot_cle"), 2),
             (champ("sous_titre"), 2), (accroche, 1)]
    scores = {}
    for p in _index_banque():
        sc = 0
        for texte, poids in zones:
            if any(_contient(texte, n) for n in p.get("noms", [])):
                sc += poids + 1          # la personne elle-même : prioritaire
            elif any(_contient(texte, a) for a in p.get("alias", [])):
                sc += poids
        if sc:
            scores[p["slug"]] = sc
    if not scores:
        return []
    best = max(scores.values())
    if best < 2:  # seulement évoqué dans l'accroche via une marque : pas assez central
        return []
    return [s for s, v in scores.items() if v == best]


def _deja_utilisees(limite=12):
    """Images de la banque utilisées par les derniers posts (posts/history.json)."""
    import json
    try:
        with open(os.path.join("posts", "history.json"), encoding="utf-8") as f:
            hist = json.load(f)
    except Exception:
        return []
    return [h["banque"] for h in hist[-limite:] if h.get("banque")]


def from_banque(photo_req, dest, post=None):
    """Image de la banque banque/<slug>/ (univers d'une personnalité, jamais de portrait).

    photo = {"banque": "sam-altman" | ["tim-cook", "john-ternus"], "image": "2.jpg"?}.
    "banque": false désactive la banque pour ce post. Sans "banque", détection automatique
    sur le sujet du post. L'image choisie est la moins récemment utilisée.
    """
    import json
    import shutil
    req = photo_req or {}
    if req.get("banque") is False or req.get("banque") == "non":
        LAST_LOG.append("banque : désactivée pour ce post")
        return None
    slugs = req.get("banque") or []
    if isinstance(slugs, str):
        slugs = [slugs]
    auto = False
    if not slugs and post:
        slugs = banque_auto(post)
        auto = bool(slugs)
    pool = []
    for slug in slugs:
        d = os.path.join(BANQUE, slug)
        cpath = os.path.join(d, "credits.json")
        if not os.path.exists(cpath):
            LAST_LOG.append(f"banque : {slug} introuvable")
            continue
        credits = json.load(open(cpath, encoding="utf-8"))
        pool += [(slug, n, credits[n]) for n in sorted(credits) if os.path.exists(os.path.join(d, n))]
    if not pool:
        return None
    voulu = req.get("image")
    choix = next((x for x in pool if voulu and f"{x[0]}/{x[1]}" in (voulu, f"{x[0]}/{voulu}")), None)
    if not choix:
        recentes = _deja_utilisees()  # de la plus ancienne à la plus récente

        def anciennete(x):
            k = f"{x[0]}/{x[1]}"
            if k not in recentes:
                return (0, 0)  # jamais utilisée récemment : en premier
            return (1, max(i for i, v in enumerate(recentes) if v == k))
        choix = min(pool, key=anciennete)
    slug, nom, c = choix
    shutil.copyfile(os.path.join(BANQUE, slug, nom), dest)
    LAST_LOG.append(f"banque{' (auto)' if auto else ''} : {slug}/{nom}")
    print(f"[images] photo de la banque : {slug}/{nom}")
    return {"path": dest, "credit": c["credit"], "page": c.get("page", ""), "banque": f"{slug}/{nom}"}


LAST_LOG = []  # diagnostic de la dernière recherche (copié dans post.json)


def find_photo(photo_req, out_dir, cfg, post=None):
    """Banque d'abord (si le sujet s'y prête), puis les sources de la config. None = fond graphique."""
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "background.jpg")
    entite = (photo_req or {}).get("entite", "").strip()
    ambiance = (photo_req or {}).get("ambiance", "").strip()
    LAST_LOG.clear()
    res = from_banque(photo_req, dest, post)
    if res:
        return res
    for src in cfg.get("image_sources_order", ["wikimedia", "unsplash", "pexels"]):
        if src == "unsplash" and not os.environ.get("UNSPLASH_ACCESS_KEY"):
            LAST_LOG.append("unsplash : secret UNSPLASH_ACCESS_KEY absent")
        if src == "pexels" and not os.environ.get("PEXELS_API_KEY"):
            LAST_LOG.append("pexels : secret PEXELS_API_KEY absent")
        try:
            if src == "wikimedia":
                res = wikimedia(entite, dest, cfg["user_agent"])
            elif src == "unsplash":
                res = unsplash(ambiance, dest, os.environ.get("UNSPLASH_ACCESS_KEY"))
            elif src == "pexels":
                res = pexels(ambiance, dest, os.environ.get("PEXELS_API_KEY"))
            else:
                res = None
        except Exception as e:
            print(f"[images] {src} a échoué : {e}")
            LAST_LOG.append(f"{src} : erreur {str(e)[:200]}")
            res = None
        if not res:
            LAST_LOG.append(f"{src} : aucun résultat")
        if res:
            print(f"[images] photo trouvée via {src} : {res['credit']}")
            return res
    print("[images] aucune photo, fond graphique")
    return None
