"""Point d'entrée du bot.

  python -m bot.main generate          -> (API Claude) choisit l'actu, rédige, trouve la photo, crée le visuel
  python -m bot.main queue             -> (mode gratuit) crée les visuels des posts déjà rédigés dans queue/
  python -m bot.main test              -> test gratuit avec le post d'exemple
  python -m bot.main publish <dossier> -> publie le dossier sur Instagram (URLs publiques GitHub)
"""
import json
import os
import sys
from datetime import datetime, timezone

from . import images, news, render, writer
from .publish import publish_carousel, publish_reel, publish_single

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = os.path.join(ROOT, "posts", "history.json")


def load_cfg():
    with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    # Jeton Instagram (IG…) -> graph.instagram.com ; jeton Facebook (EA…) -> graph.facebook.com
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if token:
        host = "graph.instagram.com" if token.startswith("IG") else "graph.facebook.com"
        cfg["instagram_api_base"] = f"https://{host}/v21.0"
    return cfg


def load_history():
    if os.path.exists(HISTORY):
        with open(HISTORY, encoding="utf-8") as f:
            return json.load(f)
    return []


def add_credit(caption, credit):
    """Ajoute le crédit photo juste avant la ligne de hashtags (ou à la fin)."""
    if not credit:
        return caption
    lines = caption.rstrip().split("\n")
    if lines and lines[-1].lstrip().startswith("#"):
        return "\n".join(lines[:-1]).rstrip() + "\n📸 " + credit + "\n\n" + lines[-1]
    return caption + "\n\n📸 " + credit


def generate():
    cfg = load_cfg()
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        print("::warning::Secret ANTHROPIC_API_KEY absent : aucun post généré. "
              "Ajoute-le dans Settings > Secrets and variables > Actions.")
        return None
    history = load_history()
    used = {link for h in history for link in h.get("sources", [])}

    items = news.fetch_news(cfg["feeds"], cfg["max_age_hours"], cfg["user_agent"], used)
    if not items:
        raise SystemExit("Aucune actu récente trouvée")
    articles = writer.pick_story(cfg, key, items)
    for a in articles:
        a["text"] = news.fetch_article_text(a["link"], cfg["user_agent"])
    post = writer.write_post(cfg, key, articles)

    return finalize(post, cfg, history)


def finalize(post, cfg, history):
    """Photo + rendu + description + historique. Renvoie le dossier du post."""
    day = post.get("jour") or datetime.now(timezone.utc).strftime("%Y-%m-%d")  # "jour" : contenu préparé la veille
    slug = "".join(c for c in post.get("slug", "post").lower() if c.isalnum() or c == "_")[:30] or "post"
    out = os.path.join(ROOT, "posts", f"{day}_{slug}")
    photo = images.find_photo(post.get("photo"), out, cfg, post=post)
    if photo and photo.get("banque"):
        # Le Reel réutilisera exactement la même image
        slug_b, img_b = photo["banque"].split("/")
        post.setdefault("photo", {}).update({"banque": slug_b, "image": img_b})

    if cfg.get("style") == "impact" and "incrustation" not in post and photo:
        inc = images.incrustation_auto(post, photo.get("banque"))
        if inc:
            post["incrustation"] = inc
    paths = render.render(
        post, out, cfg,
        photo=photo["path"] if photo else None,
        credit=photo["credit"] if photo else None,
    )

    caption = add_credit(post["caption"].strip(), photo["credit"] if photo else None)
    post["caption_final"] = caption
    post["photo_info"] = photo
    post["photo_log"] = list(images.LAST_LOG)
    post["slides_files"] = [os.path.basename(p) for p in paths]
    post.setdefault("sources", [])
    with open(os.path.join(out, "post.json"), "w", encoding="utf-8") as f:
        json.dump(post, f, ensure_ascii=False, indent=2)
    with open(os.path.join(out, "caption.txt"), "w", encoding="utf-8") as f:
        f.write(caption + "\n\n---\nSources (à vérifier, ne pas publier) :\n" + "\n".join(post["sources"]) + "\n")
    if photo and os.path.exists(photo["path"]):
        os.remove(photo["path"])  # on ne garde que les visuels finaux

    history.append({"date": day, "dir": os.path.basename(out), "sources": post["sources"],
                    "banque": (photo or {}).get("banque")})
    with open(HISTORY, "w", encoding="utf-8") as f:
        json.dump(history[-200:], f, ensure_ascii=False, indent=2)

    gh_out = os.environ.get("GITHUB_OUTPUT")  # pour l'étape suivante du workflow GitHub
    if gh_out:
        with open(gh_out, "a") as f:
            f.write(f"post_dir=posts/{os.path.basename(out)}\n")
    print(f"[main] post prêt : {out}")
    return out


def from_queue():
    """Mode gratuit : traite les posts déjà rédigés déposés dans queue/*.json."""
    cfg = load_cfg()
    qdir = os.path.join(ROOT, "queue")
    files = sorted(f for f in os.listdir(qdir) if f.endswith(".json")) if os.path.isdir(qdir) else []
    if not files:
        print("[queue] rien à traiter")
        return []
    history = load_history()
    outs = []
    for name in files:
        path = os.path.join(qdir, name)
        with open(path, encoding="utf-8") as f:
            post = json.load(f)
        post = writer.normalize(post, carrousel=cfg.get("format", "post") == "carrousel")
        outs.append(finalize(post, cfg, history))
        os.remove(path)
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a") as f:
            f.write("post_dirs=" + " ".join("posts/" + os.path.basename(o) for o in outs) + "\n")
    return outs


def publish(post_dir, reel=False):
    cfg = load_cfg()
    post_dir = os.path.join(ROOT, post_dir) if not os.path.isabs(post_dir) else post_dir
    with open(os.path.join(post_dir, "post.json"), encoding="utf-8") as f:
        post = json.load(f)
    repo = os.environ["GITHUB_REPOSITORY"]
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    rel = os.path.relpath(post_dir, ROOT).replace(os.sep, "/")
    urls = [f"https://raw.githubusercontent.com/{repo}/{branch}/{rel}/{name}" for name in post.get("slides_files", [])]
    args = (post["caption_final"], os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"], cfg["instagram_api_base"])
    if reel:
        video = f"https://raw.githubusercontent.com/{repo}/{branch}/{rel}/reel.mp4"
        media_id = publish_reel(video, *args)
    else:
        media_id = publish_single(urls[0], *args) if len(urls) == 1 else publish_carousel(urls, *args)
    print(f"[main] publié sur Instagram : {media_id}")
    return media_id


def free_test():
    """Test gratuit : aucune clé ni API Claude. Texte d'exemple + vraie photo Wikimedia."""
    cfg = load_cfg()
    with open(os.path.join(ROOT, "tests", "spec_exemple.json"), encoding="utf-8") as f:
        post = json.load(f)
    out = os.path.join(ROOT, "test_output")
    photo = images.find_photo(post.get("photo"), out, cfg)
    paths = render.render(post, os.path.join(out, "avec_photo"), cfg,
                          photo=photo["path"] if photo else None,
                          credit=photo["credit"] if photo else None)
    # Variante « décryptage » sans photo (couverture fond Nuit)
    paths += render.render(post, os.path.join(out, "sans_photo"), cfg)
    with open(os.path.join(out, "description.txt"), "w", encoding="utf-8") as f:
        f.write(add_credit(post["caption"], photo["credit"] if photo else None) + "\n")
    print("[test] images :", paths)


def make_reel_for(post_dir, voix=False):
    """Crée posts/<dossier>/reel.mp4 à partir du post (photo recherchée à nouveau)."""
    import tempfile
    from . import reel
    cfg = load_cfg()
    post_dir = os.path.join(ROOT, post_dir) if not os.path.isabs(post_dir) else post_dir
    with open(os.path.join(post_dir, "post.json"), encoding="utf-8") as f:
        post = json.load(f)
    if post.get("scenes") and not voix:
        # Styles validés le 03/12 : illustration animée ou 3D légère, écrits en script (bot/scenes.py)
        from . import scenes
        out = scenes.make_scene_reel(post, os.path.join(post_dir, "reel.mp4"), cfg)
        print(f"[reel] {out} (scènes, style {post['scenes'].get('style')})")
        return out
    if post.get("motion") and not voix:
        # Format validé le 02/12 : motion design en plan-séquence (aucune photo)
        from . import motion
        out = motion.make_motion(post, os.path.join(post_dir, "reel.mp4"), cfg)
        print(f"[reel] {out} (motion design)")
        return out
    with tempfile.TemporaryDirectory() as tmp:
        photo = images.find_photo(post.get("photo"), tmp, cfg, post=post)
        name = (f"reel_voix_{voix}.mp4" if isinstance(voix, str) else "reel_voix.mp4") if voix else "reel.mp4"
        out = reel.make_reel(post, os.path.join(post_dir, name), cfg, photo["path"] if photo else None, voix=voix)
    print(f"[reel] {out}")
    return out


def check_instagram():
    """Test de connexion en lecture seule (aucune publication). Résultat dans checks/instagram_result.json."""
    import requests
    cfg = load_cfg()
    base = cfg["instagram_api_base"]
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    uid = os.environ.get("IG_USER_ID", "").strip()
    res = {"date": datetime.now(timezone.utc).isoformat(), "api": base,
           "secret_IG_USER_ID": bool(uid), "secret_IG_ACCESS_TOKEN": bool(token)}

    def get(path, fields):
        r = requests.get(f"{base}/{path}", params={"fields": fields, "access_token": token}, timeout=30)
        try:
            js = r.json()
        except ValueError:
            js = {"raw": r.text[:200]}
        return r.status_code, js

    raw = os.environ.get("IG_ACCESS_TOKEN", "")
    res["jeton_diagnostic"] = {
        "longueur": len(token),
        "debut": token[:3],  # IGA = jeton Instagram, EAA = jeton Facebook
        "espaces_ou_retours_a_la_ligne": raw != raw.strip() or any(c.isspace() for c in token),
        "guillemets": token[:1] in "\"'" if token else False,
    }
    if token and "graph.facebook.com" in base:
        res["me"] = get("me", "id,name")
        res["permissions"] = get("me/permissions", "permission,status")
        res["pages_et_comptes_instagram"] = get("me/accounts", "name,instagram_business_account{id,username}")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if repo:  # Instagram doit pouvoir télécharger les images : le dépôt doit être public
        url = f"https://raw.githubusercontent.com/{repo}/main/posts/history.json"
        res["depot_public"] = requests.get(url, timeout=30).status_code == 200
    elif token:
        res["me"] = get("me", "user_id,username,account_type,media_count")
    if token and "graph.facebook.com" in base:
        r = requests.get(f"{base}/debug_token", params={"input_token": token, "access_token": token}, timeout=30)
        d = (r.json() or {}).get("data", {}) if r.ok else {"erreur": r.text[:200]}
        exp = d.get("expires_at")
        res["validite_jeton"] = {
            "type": d.get("type"),
            "expire_le": (datetime.fromtimestamp(exp, timezone.utc).isoformat() if exp else "jamais") if "expires_at" in d else d,
            "acces_donnees_expire_le": datetime.fromtimestamp(d["data_access_expires_at"], timezone.utc).isoformat() if d.get("data_access_expires_at") else None,
            "valide": d.get("is_valid"),
        }
    if token and uid:
        res["compte_IG_USER_ID"] = get(uid, "username,account_type" if "graph.instagram" in base else "username,followers_count,media_count")
        res["limite_publication"] = get(f"{uid}/content_publishing_limit", "quota_usage,config")
    text = json.dumps(res, ensure_ascii=False, indent=2)
    if token:
        text = text.replace(token, "***")  # le jeton ne doit jamais apparaître
    os.makedirs(os.path.join(ROOT, "checks"), exist_ok=True)
    with open(os.path.join(ROOT, "checks", "instagram_result.json"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "generate"
    if cmd == "test":
        free_test()
    elif cmd == "reel":
        arg = sys.argv[3] if len(sys.argv) > 3 else ""
        make_reel_for(sys.argv[2], voix=(arg.split(":", 1)[1] if ":" in arg else True) if arg.startswith("voix") else False)
    elif cmd == "check":
        check_instagram()
    elif cmd == "queue":
        from_queue()
    elif cmd == "generate":
        generate()
    elif cmd == "publish":
        publish(sys.argv[2], reel=len(sys.argv) > 3 and sys.argv[3] == "reel")
    else:
        raise SystemExit(__doc__)
