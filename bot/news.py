"""Récupère les actus récentes depuis des flux RSS/Atom."""
import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import requests

ATOM = "{http://www.w3.org/2005/Atom}"


def _clean(text, limit=400):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(re.sub(r"\s+", " ", text)).strip()
    return text[:limit]


def _date(s):
    if not s:
        return None
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def parse_feed(xml_bytes, source):
    root = ET.fromstring(xml_bytes)
    items = []
    for it in root.iter("item"):  # RSS
        items.append({
            "title": _clean(it.findtext("title"), 200),
            "link": (it.findtext("link") or "").strip(),
            "summary": _clean(it.findtext("description")),
            "date": _date(it.findtext("pubDate")),
            "source": source,
        })
    for it in root.iter(ATOM + "entry"):  # Atom
        link = it.find(ATOM + "link")
        items.append({
            "title": _clean(it.findtext(ATOM + "title"), 200),
            "link": link.get("href") if link is not None else "",
            "summary": _clean(it.findtext(ATOM + "summary") or it.findtext(ATOM + "content")),
            "date": _date(it.findtext(ATOM + "published") or it.findtext(ATOM + "updated")),
            "source": source,
        })
    return items


def fetch_news(feeds, max_age_hours, user_agent, exclude_links=()):
    cutoff = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
    out, seen = [], set(exclude_links)
    for url in feeds:
        try:
            r = requests.get(url, timeout=20, headers={"User-Agent": user_agent})
            r.raise_for_status()
            items = parse_feed(r.content, re.sub(r"^https?://(www\.)?", "", url).split("/")[0])
        except Exception as e:  # un flux en panne ne bloque pas le reste
            print(f"[news] flux ignoré {url} : {e}")
            continue
        for it in items:
            if not it["link"] or it["link"] in seen or not it["title"]:
                continue
            if it["date"] and it["date"] < cutoff:
                continue
            seen.add(it["link"])
            out.append(it)
    out.sort(key=lambda x: x["date"] or cutoff, reverse=True)
    print(f"[news] {len(out)} articles récents")
    return out


def fetch_article_text(url, user_agent, limit=6000):
    """Texte brut d'un article (paragraphes <p>), pour vérifier les faits."""
    try:
        r = requests.get(url, timeout=20, headers={"User-Agent": user_agent})
        r.raise_for_status()
    except Exception as e:
        print(f"[news] article inaccessible {url} : {e}")
        return ""
    page = re.sub(r"(?is)<(script|style|nav|footer|header|aside)[^>]*>.*?</\1>", " ", r.text)
    paras = [_clean(p, 2000) for p in re.findall(r"(?is)<p[^>]*>(.*?)</p>", page)]
    text = "\n".join(p for p in paras if len(p) > 60)
    return text[:limit]
