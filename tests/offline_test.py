"""Test de bout en bout sans réseau : toutes les API sont simulées."""
import io
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from email.utils import format_datetime
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image  # noqa: E402

from bot import main  # noqa: E402

NOW = format_datetime(datetime.now(timezone.utc))
RSS = f"""<?xml version="1.0"?><rss><channel>
<item><title>Un spyware a infiltré l'App Store pendant six mois</title><link>https://ex.fr/a1</link>
<description>&lt;p&gt;UltraMob, déguisé en appli MySupport...&lt;/p&gt;</description><pubDate>{NOW}</pubDate></item>
<item><title>Vieux sujet</title><link>https://ex.fr/old</link><description>x</description>
<pubDate>Mon, 01 Jan 2024 10:00:00 GMT</pubDate></item>
</channel></rss>""".encode()

ATOM = f"""<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">
<entry><title>Spyware hid in App Store for six months</title><link href="https://ex.com/b1"/>
<summary>MySupport app hid UltraMob spyware</summary><published>{datetime.now(timezone.utc).isoformat()}</published></entry>
</feed>""".encode()

ARTICLE = "<html><body><nav>menu</nav><p>" + "L'application MySupport a été retirée de l'App Store après six mois. " * 3 + "</p></body></html>"

PICK = {"sujet": "Spyware App Store", "articles": [0, 1], "pourquoi": "grand public"}
POST = {
    "slug": "spyware_appstore",
    "cover": {"tag": "Cybersécurité", "title": [["Une appli espion", False], ["est restée", False], ["6 mois", True], ["sur l'App Store", False]], "emoji": "🕵️"},
    "slides": [
        {"title": [["Ce qu'elle", False], ["pouvait faire", True]], "items": [["🎙️", "Allumer le micro pour enregistrer autour de toi"], ["📍", "Suivre ta position"], ["🖼️", "Accéder à tes contacts, photos et vidéos"]]},
        {"title": [["Comment elle a", False], ["piégé Apple", True]], "items": [["📶", "Déguisée en appli de test réseau : « MySupport »"], ["🔑", "Le mode espion ne s'activait qu'avec un code envoyé aux cibles"], ["🚫", "Retirée après l'alerte de chercheurs italiens"]], "footer": "Réflexe : vérifie quelles applis ont accès à ton micro."},
    ],
    "caption": "🕵️ Une appli espion cachée 6 mois sur l'App Store…\nTu vérifies tes accès micro ?\n#tech #cybersécurité #iphone",
    "photo": {"entite": "iPhone 16", "ambiance": "smartphone dark"},
}


def fake_photo():
    im = Image.new("RGB", (1600, 2000))
    px = im.load()
    for y in range(0, 2000, 4):
        for x in range(0, 1600, 4):
            c = (x // 8 % 255, y // 10 % 255, 140)
            for dy in range(4):
                for dx in range(4):
                    px[x + dx, y + dy] = c
    b = io.BytesIO()
    im.save(b, "JPEG")
    return b.getvalue()


PHOTO = fake_photo()
calls = []


class R:
    def __init__(self, status=200, js=None, content=b"", text=""):
        self.status_code, self._js = status, js
        self.content = content or (json.dumps(js).encode() if js is not None else text.encode())
        self.text = text or self.content.decode("utf-8", "ignore")

    def json(self):
        return self._js

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


def fake_get(url, params=None, headers=None, timeout=None):
    calls.append(("GET", url))
    if "numerama" in url:
        return R(content=RSS)
    if "theverge" in url:
        return R(content=ATOM)
    if url.startswith("https://ex."):
        return R(text=ARTICLE)
    if "commons.wikimedia.org/w/api.php" in url:
        return R(js={"query": {"pages": {
            "1": {"index": 1, "title": "File:Apple logo.png", "imageinfo": [{"mime": "image/png", "width": 2000, "height": 2000, "url": "https://up/logo.png", "extmetadata": {"LicenseShortName": {"value": "Public domain"}}}]},
            "2": {"index": 2, "title": "File:iPhone 16 Pro.jpg", "imageinfo": [{"mime": "image/jpeg", "width": 3000, "height": 4000, "url": "https://up/full.jpg", "thumburl": "https://up/thumb.jpg", "descriptionurl": "https://commons/x", "extmetadata": {"LicenseShortName": {"value": "CC BY-SA 4.0"}, "Artist": {"value": "<a href='x'>Jean Dupont</a>"}}}]},
        }}})
    if url == "https://up/thumb.jpg":
        return R(content=PHOTO)
    if "graph.facebook.com" in url:
        return R(js={"status_code": "FINISHED"})
    return R(status=404, text="not found")


pick_turn = {"n": 0}


def fake_post(url, headers=None, json=None, data=None, timeout=None):
    import json as _j
    calls.append(("POST", url, data))
    if "anthropic" in url:
        pick_turn["n"] += 1
        payload = PICK if pick_turn["n"] == 1 else POST
        return R(js={"content": [{"type": "text", "text": "Voici :\n" + _j.dumps(payload, ensure_ascii=False)}]})
    if url.endswith("/media"):
        return R(js={"id": f"c{len(calls)}"})
    if url.endswith("/media_publish"):
        return R(js={"id": "PUBLISHED_123"})
    return R(status=404, js={"error": "?"})


if __name__ == "__main__":
    os.environ.update({"ANTHROPIC_API_KEY": "x", "GITHUB_REPOSITORY": "moi/techflash-bot",
                       "IG_USER_ID": "1784", "IG_ACCESS_TOKEN": "tok"})
    hist = main.HISTORY
    backup = open(hist, encoding="utf-8").read() if os.path.exists(hist) else None
    if backup is not None:
        os.remove(hist)
    with mock.patch("requests.get", fake_get), mock.patch("requests.post", fake_post):
        out = main.generate()
        main.publish(os.path.relpath(out, main.ROOT))
    files = sorted(os.listdir(out))
    print("FICHIERS :", files)
    assert files == ["caption.txt", "post.json", "slide_1.jpg", "slide_2.jpg", "slide_3.jpg"], files
    post = json.load(open(os.path.join(out, "post.json"), encoding="utf-8"))
    assert "Jean Dupont / CC BY-SA 4.0" in post["caption_final"], post["caption_final"]
    assert "https://ex.fr/old" not in post["sources"]
    assert not any("logo" in c[1] for c in calls if c[0] == "GET"), "logo téléchargé !"
    pub = [c for c in calls if c[0] == "POST" and "graph.facebook" in c[1]]
    assert len(pub) == 5, pub  # 3 slides + carrousel + publish
    assert pub[0][2]["image_url"] == f"https://raw.githubusercontent.com/moi/techflash-bot/main/posts/{os.path.basename(out)}/slide_1.jpg"
    print(open(os.path.join(out, "caption.txt"), encoding="utf-8").read())
    shutil.copytree(out, "/tmp/test_post", dirs_exist_ok=True)
    shutil.rmtree(out)
    os.remove(hist)
    if backup is not None:  # on remet l'historique réel
        with open(hist, "w", encoding="utf-8") as f:
            f.write(backup)
    print("OK : test de bout en bout réussi")
