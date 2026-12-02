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
from .publish import publish_carousel, publish_single

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = os.path.join(ROOT, "posts", "history.json")


def load_cfg():
    with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as f:
        return json.load(f)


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
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    slug = "".join(c for c in post.get("slug", "post").lower() if c.isalnum() or c == "_")[:30] or "post"
    out = os.path.join(ROOT, "posts", f"{day}_{slug}")
    photo = images.find_photo(post.get("photo"), out, cfg)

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

    history.append({"date": day, "dir": os.path.basename(out), "sources": post["sources"]})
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


def publish(post_dir):
    cfg = load_cfg()
    post_dir = os.path.join(ROOT, post_dir) if not os.path.isabs(post_dir) else post_dir
    with open(os.path.join(post_dir, "post.json"), encoding="utf-8") as f:
        post = json.load(f)
    repo = os.environ["GITHUB_REPOSITORY"]
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    rel = os.path.relpath(post_dir, ROOT).replace(os.sep, "/")
    urls = [f"https://raw.githubusercontent.com/{repo}/{branch}/{rel}/{name}" for name in post["slides_files"]]
    args = (post["caption_final"], os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"], cfg["instagram_api_base"])
    media_id = publish_single(urls[0], *args) if len(urls) == 1 else publish_carousel(urls, *args)
    print(f"[main] publié sur Instagram : {media_id}")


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


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "generate"
    if cmd == "test":
        free_test()
    elif cmd == "queue":
        from_queue()
    elif cmd == "generate":
        generate()
    elif cmd == "publish":
        publish(sys.argv[2])
    else:
        raise SystemExit(__doc__)
