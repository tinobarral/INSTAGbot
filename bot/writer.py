"""Choisit l'actu du jour et rédige le carrousel avec l'API Claude."""
import json
import re

import requests

API = "https://api.anthropic.com/v1/messages"


def ask_claude(api_key, model, system, prompt, max_tokens=4000):
    r = requests.post(
        API,
        headers={"x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
        json={"model": model, "max_tokens": max_tokens, "system": system,
              "messages": [{"role": "user", "content": prompt}]},
        timeout=180,
    )
    if r.status_code >= 400:
        raise RuntimeError(f"API Claude {r.status_code} : {r.text[:500]}")
    text = "".join(b.get("text", "") for b in r.json()["content"] if b.get("type") == "text")
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise RuntimeError("Réponse Claude sans JSON : " + text[:300])
    return json.loads(m.group(0))


SYSTEM = (
    "Tu es le rédacteur en chef d'un compte Instagram français d'actualité ({theme}). "
    "Ton public : grand public, 18-35 ans, sur mobile. Tu écris en français, avec tes propres mots, "
    "de façon percutante mais jamais trompeuse. Tu n'inventes aucun fait ni aucun chiffre : tu n'utilises "
    "que ce qui figure dans les textes fournis. Pas de conseil d'investissement, pas de prise de position "
    "politique, présomption d'innocence respectée, aucun nom de victime ni de mineur. "
    "Tu réponds UNIQUEMENT avec un objet JSON valide."
)


def pick_story(cfg, api_key, news):
    listing = "\n".join(
        f"[{i}] ({n['source']}) {n['title']} — {n['summary'][:220]}" for i, n in enumerate(news[:80])
    )
    prompt = f"""Voici les articles récents. Thème du compte : {cfg['theme_description']}.

{listing}

Choisis LE sujet qui ferait le meilleur post Instagram aujourd'hui (fort intérêt grand public, fait confirmé,
pas une rumeur, pas une promo/bon plan, pas un test produit). Puis liste TOUS les articles de la liste qui
parlent de ce même sujet (pour recouper les faits), le plus complet en premier, 3 maximum.

JSON attendu : {{"sujet": "résumé en une phrase", "articles": [indices], "pourquoi": "une phrase"}}"""
    res = ask_claude(api_key, cfg["claude_model"], SYSTEM.format(theme=cfg["theme"]), prompt, 800)
    idx = [i for i in res.get("articles", []) if isinstance(i, int) and 0 <= i < len(news)][:3]
    if not idx:
        raise RuntimeError("Aucun article choisi")
    print(f"[writer] sujet : {res.get('sujet')} ({res.get('pourquoi')})")
    return [news[i] for i in idx]


def write_post(cfg, api_key, articles):
    blocks = "\n\n".join(
        f"=== SOURCE {k + 1} : {a['source']} — {a['title']}\nURL : {a['link']}\n{a.get('text') or a['summary']}"
        for k, a in enumerate(articles)
    )
    prompt = f"""Rédige un carrousel Instagram sur ce sujet, uniquement à partir de ces sources :

{blocks}

Règles :
- Couverture : un tag court (ex. "Cybersécurité", "IA", "Smartphone"), un titre de 3 à 5 lignes très courtes
  (16 caractères max par ligne), UNE seule ligne en surbrillance (true) avec le chiffre ou le mot choc, un emoji.
- 2 ou 3 slides de contenu. Chaque slide : titre en 2 lignes courtes (la 2e en surbrillance), 3 ou 4 items.
  Chaque item : un emoji simple + une phrase de 70 caractères max, tutoiement.
- Dernière slide : un "footer" (conseil pratique ou conclusion, 110 caractères max, sans emoji).
- Si un fait n'apparaît que dans une source ou si les sources divergent, formule prudemment ou omets-le.
- Légende Instagram : accroche + 2 ou 3 phrases + une question pour faire commenter + 6 à 10 hashtags FR.
- Photo : "entite" = nom précis à chercher sur Wikimedia Commons s'il y a une personne publique, un produit,
  un lieu ou une organisation identifiable (sinon ""). "ambiance" = 2 à 4 mots-clés ANGLAIS pour une photo
  d'illustration générique sur Unsplash/Pexels (ex. "smartphone dark hacker"). Jamais de logo.

JSON attendu :
{{"slug": "mot_cle_court",
 "cover": {{"tag": "...", "title": [["ligne", false], ["chiffre choc", true]], "emoji": "🔥"}},
 "slides": [{{"title": [["...", false], ["...", true]], "items": [["📱", "..."]]}},
            {{"title": [["...", false], ["...", true]], "items": [["⚡", "..."]], "footer": "..."}}],
 "caption": "...",
 "photo": {{"entite": "...", "ambiance": "..."}}}}"""
    post = ask_claude(api_key, cfg["claude_model"], SYSTEM.format(theme=cfg["theme"]), prompt, 3000)
    post["sources"] = [a["link"] for a in articles]
    return post
