"""Publie un carrousel sur Instagram via l'API officielle de Meta (compte professionnel)."""
import time

import requests


def _post(url, data):
    r = requests.post(url, data=data, timeout=60)
    js = r.json() if r.content else {}
    if r.status_code >= 400 or "error" in js:
        raise RuntimeError(f"Instagram API : {js.get('error', r.text)}")
    return js


def _wait_ready(base, container_id, token, tries=30):
    for _ in range(tries):
        r = requests.get(f"{base}/{container_id}", params={"fields": "status_code", "access_token": token}, timeout=30)
        status = r.json().get("status_code")
        if status == "FINISHED":
            return
        if status == "ERROR":
            raise RuntimeError(f"Conteneur {container_id} en erreur")
        time.sleep(5)
    raise RuntimeError(f"Conteneur {container_id} pas prêt à temps")


def publish_carousel(image_urls, caption, ig_user_id, token, base):
    """image_urls : URLs PUBLIQUES de JPEG (2 à 10). Renvoie l'id du post publié."""
    children = []
    for url in image_urls:
        js = _post(f"{base}/{ig_user_id}/media",
                   {"image_url": url, "is_carousel_item": "true", "access_token": token})
        children.append(js["id"])
    for c in children:
        _wait_ready(base, c, token)
    js = _post(f"{base}/{ig_user_id}/media",
               {"media_type": "CAROUSEL", "children": ",".join(children), "caption": caption, "access_token": token})
    _wait_ready(base, js["id"], token)
    res = _post(f"{base}/{ig_user_id}/media_publish", {"creation_id": js["id"], "access_token": token})
    return res["id"]


def publish_single(image_url, caption, ig_user_id, token, base):
    """Publie une seule image (URL publique JPEG) avec sa description. Renvoie l'id du post."""
    js = _post(f"{base}/{ig_user_id}/media", {"image_url": image_url, "caption": caption, "access_token": token})
    _wait_ready(base, js["id"], token)
    res = _post(f"{base}/{ig_user_id}/media_publish", {"creation_id": js["id"], "access_token": token})
    return res["id"]
