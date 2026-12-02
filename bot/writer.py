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


def _banque_slugs():
    import json
    import os
    try:
        with open(os.path.join("banque", "index.json"), encoding="utf-8") as f:
            return [p["slug"] for p in json.load(f) if p["images"]]
    except Exception:
        return []


_BANQUE = _banque_slugs() or ["(banque vide)"]

COMMON_RULES = """- "categorie" : 1 ou 2 mots en majuscules (ex. "IA", "CYBERSÉCU", "SMARTPHONE", "JEUX VIDÉO", "RÉSEAUX").
- "source_media" : le nom du média principal (ex. "Numerama"), ou deux noms séparés par " / ".
- Visuel : "titre" = le fait clé en 60 caractères max (deux ou trois lignes), "mot_cle" = UN mot ou groupe de mots
  COPIÉ EXACTEMENT du titre, mis en couleur (le chiffre ou le mot choc) ; "mots_cles" = liste de 1 à 3 groupes de
  mots COPIÉS EXACTEMENT du titre, mis en bleu (le chiffre, le mot choc ; les noms d'entreprises de la banque sont
  colorés automatiquement), jamais plus de la moitié du titre ; "sous_titre" = ce que ça change pour
  le lecteur, 55 caractères max.
- Si un fait n'apparaît que dans une source ou si les sources divergent, formule prudemment ou omets-le.
- Photo : "entite" = nom précis à chercher sur Wikimedia Commons s'il y a un produit, un lieu ou un objet
  identifiable en lien direct avec le sujet (jamais une personne, jamais un logo ; sinon ""). "ambiance" = 2 à 4 mots-clés ANGLAIS pour une photo
  d'illustration générique sur Unsplash/Pexels (ex. "smartphone dark hacker"). Jamais de logo.
- PRIORITÉ À LA BANQUE D'IMAGES : si le sujet principal est une de ces personnalités ou son entreprise/institution,
  mets dans "photo" la clé "banque" avec son identifiant (images d'univers déjà vérifiées, jamais de portrait).
  Si une photo du produit précis est plus pertinente (nouveau téléphone, console...), mets "banque": false.
  Identifiants : """ + ", ".join(_BANQUE) + "."

POST_CAPTION_RULES = """- "caption" : la description contient TOUTE l'info (le visuel n'a que le titre). Structure, avec des lignes vides
  entre les blocs :
    1. une accroche d'une ligne (peut commencer par un emoji) ;
    2. « Ce qu'il faut savoir » puis 3 à 5 lignes courtes commençant chacune par "→ " (les faits clés, chiffres, qui, quoi, quand) ;
    3. « Ce que ça change pour toi » puis 1 ou 2 phrases concrètes (conseil pratique si pertinent) ;
    4. une question pour faire réagir en commentaire ;
    5. « Source : <média(s)> » ;
    6. 3 à 5 hashtags FR sur une seule ligne (Instagram en autorise 5 maximum).
  1 800 caractères maximum au total, emojis avec parcimonie (3 maximum)."""


def write_post(cfg, api_key, articles):
    blocks = "\n\n".join(
        f"=== SOURCE {k + 1} : {a['source']} — {a['title']}\nURL : {a['link']}\n{a.get('text') or a['summary']}"
        for k, a in enumerate(articles)
    )
    carrousel = cfg.get("format", "post") == "carrousel"
    intro = f"""Rédige un {'carrousel' if carrousel else 'post Instagram (une seule image)'} sur ce sujet, uniquement à partir de ces sources :

{blocks}

Ligne éditoriale « {cfg['brand']} » : « {cfg['tagline']} ». Ton clair, sobre, factuel, tutoiement,
des mots simples, une idée par phrase. Aucun emoji sur les visuels.

Règles :
{COMMON_RULES}
"""
    if carrousel:
        prompt = intro + """- "points" : 3 ou 4 points, un par slide. Chaque point : "titre" (45 caractères max), "texte" (2 ou 3 phrases
  courtes, 200 caractères max). Optionnel : "chiffre" = {"valeur": "6 mois", "legende": "en ligne sur l'App Store"}
  SEULEMENT si un chiffre marquant est confirmé par les sources (valeur 10 caractères max, légende 45 max).
  Au plus 2 points avec un chiffre.
- "caption" : accroche + 2 ou 3 phrases + une question pour faire commenter + 3 à 5 hashtags FR (5 maximum)
  (emojis avec parcimonie).

JSON attendu :
{"slug": "mot_cle_court", "categorie": "CYBERSÉCU", "source_media": "Numerama",
 "cover": {"titre": "...", "mot_cle": "...", "sous_titre": "..."},
 "points": [{"titre": "...", "texte": "...", "chiffre": {"valeur": "...", "legende": "..."}}, {"titre": "...", "texte": "..."}],
 "caption": "...", "photo": {"entite": "...", "ambiance": "..."}}"""
    else:
        prompt = intro + POST_CAPTION_RULES + """

JSON attendu :
{"slug": "mot_cle_court", "categorie": "CYBERSÉCU", "source_media": "Numerama",
 "cover": {"titre": "Une appli espion est restée 6 mois sur l'App Store", "mot_cle": "6 mois",
           "sous_titre": "Tous les détails en description"},
 "caption": "...", "photo": {"entite": "...", "ambiance": "..."}}"""
    post = ask_claude(api_key, cfg["claude_model"], SYSTEM.format(theme=cfg["theme"]), prompt, 3000)
    post["sources"] = [a["link"] for a in articles]
    return normalize(post, articles, carrousel)


def limit_hashtags(caption, maximum=5):
    """Instagram n'accepte plus que 5 hashtags par post : on garde les 5 premiers."""
    seen = 0

    def keep(m):
        nonlocal seen
        seen += 1
        return m.group(0) if seen <= maximum else ""
    out = re.sub(r"(?<!\w)#[\wÀ-ÿ]+", keep, caption)
    return "\n".join(re.sub(r"[ \t]{2,}", " ", line).rstrip() for line in out.split("\n"))


def normalize(post, articles=(), carrousel=False):
    """Vérifie la forme de la réponse et corrige ce qui peut l'être."""
    cover = post.get("cover") or {}
    if not cover.get("titre"):
        raise RuntimeError("Réponse sans titre de couverture")
    if cover.get("mot_cle") and cover["mot_cle"].lower() not in cover["titre"].lower():
        cover["mot_cle"] = ""  # mot-clé absent du titre : pas de surbrillance plutôt qu'une erreur
    if isinstance(cover.get("mots_cles"), list):
        cover["mots_cles"] = [k for k in cover["mots_cles"] if k and k.lower() in cover["titre"].lower()][:3]
    if carrousel:
        points = [p for p in post.get("points", []) if p.get("titre") and p.get("texte")]
        if len(points) < 2:
            raise RuntimeError("Moins de 2 points rédigés")
        post["points"] = points[:5]
    if not post.get("caption"):
        raise RuntimeError("Réponse sans description")
    post["caption"] = limit_hashtags(post["caption"].strip())[:2100]  # limites Instagram
    post["categorie"] = (post.get("categorie") or "TECH").upper()[:18]
    if not post.get("source_media"):
        post["source_media"] = " / ".join(dict.fromkeys(a["source"] for a in articles)) or "presse tech"
    return post
