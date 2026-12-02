"""Reel vertical immersif (1080x1920) dans la DA Savoir Paraître, avec bande-son originale.

Montage (calé sur une musique à 120 BPM) :
  accroche 3,5 s : photo en mouvement, titre qui « claque » ligne par ligne, mot-clé qui s'allume
  1 scène de 3 s par info : décor animé différent (photo, orbites, grille, particules),
                            pictogramme qui se dessine ou chiffre qui défile, texte mot à mot
  fin 2,5 s : logo qui se trace, « Tous les détails en légende », abonne-toi
Transitions : volet bleu Signal + whoosh. Barre de progression en haut, façon story.

Données : post["reel"]["scenes"] = [{"texte", "icone"?, "chiffre"?, "unite"?}, …]
(compatible avec l'ancien post["reel"]["points"]).
"""
import os
import re
import subprocess
import tempfile
from pathlib import Path

import sys
import wave

from . import audio, render

ROOT = Path(__file__).resolve().parent.parent
# Voix disponibles (Piper) : nom -> (modèle, locuteur, crédit à mettre en description)
VOIX = {
    "siwis": ("fr_FR-siwis-medium", None, "Voix de synthèse : SIWIS (CC BY 4.0)"),
    "pierre": ("fr_FR-upmc-medium", "pierre", "Voix de synthèse : UPMC Pierre (CC BY-SA 4.0)"),
    "gilles": ("fr_FR-gilles-low", None, "Voix de synthèse"),  # jeu de données CC0
}
# Prononciation : quelques noms que la synthèse vocale lit mal
PRONONCIATION = {"Nvidia": "Ènvidia", "SpaceX": "Spéïce X", "IA": "I.A.", "iPhone": "aïe-faune", "AWS": "A.W.S.",
                 "Google": "Gougueule", "Apple": "Apeul", "Amazon": "Amazone", "Meta": "Méta", "Siri": "Siri"}

W, H, FPS = 1080, 1920, 30
HOOK, SCENE, END = 3.5, 3.0, 2.5

# Pictogrammes au trait (24x24), tracés à l'écran
ICONS = {
    "satellite": '<path d="M13 7L9 3 5 7l4 4"/><path d="M17 11l4 4-4 4-4-4"/><path d="M8 12l4 4 6-6-4-4z"/><path d="M16 8l3-3"/><path d="M9 21a6 6 0 0 0-6-6"/>',
    "fusee": '<path d="M5 15c-1.5 1.3-2 5-2 5s3.7-.5 5-2c.7-.8.7-2-.1-2.8a2.1 2.1 0 0 0-2.9-.2z"/><path d="M12 15l-3-3a22 22 0 0 1 2-4A12.9 12.9 0 0 1 22 2c0 2.7-.8 7.5-6 11a22 22 0 0 1-4 2z"/><path d="M9 12H4s.6-3 2-4c1.6-1.1 5 0 5 0M12 15v5s3-.6 4-2c1.1-1.6 0-5 0-5"/>',
    "soleil": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "puce": '<rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>',
    "calendrier": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    "bouclier": '<path d="M12 2l8 3v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5z"/><path d="M9 12l2 2 4-4"/>',
    "cadenas": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "smartphone": '<rect x="5" y="2" width="14" height="20" rx="2"/><path d="M12 18h.01"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "robot": '<rect x="3" y="8" width="18" height="12" rx="2"/><path d="M12 8V4M8 4h8"/><circle cx="9" cy="14" r="1.5"/><circle cx="15" cy="14" r="1.5"/>',
    "graphique": '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 6-6"/><path d="M16 8h4v4"/>',
    "euro": '<path d="M18 7a7 7 0 1 0 0 10"/><path d="M4 10h9M4 14h9"/>',
    "oeil": '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "alerte": '<path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
    "journal": '<path d="M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16a2 2 0 0 1-2 2zm0 0a2 2 0 0 1-2-2v-9c0-1.1.9-2 2-2h2"/><path d="M18 14h-8M15 18h-5M10 6h8v4h-8z"/>',
    "manette": '<path d="M6 12h4M8 10v4"/><path d="M15 13h.01M18 11h.01"/><rect x="2" y="6" width="20" height="12" rx="6"/>',
    "serveur": '<rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><path d="M6 6h.01M6 18h.01"/>',
    "batterie": '<rect x="1" y="6" width="18" height="12" rx="2"/><path d="M23 13v-2M5 10v4M9 10v4"/>',
    "eclair": '<path d="M13 2L3 14h9l-1 8 10-12h-9z"/>',
    "horloge": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "telechargement": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="M7 10l5 5 5-5M12 15V3"/>',
    "code": '<path d="M16 18l6-6-6-6M8 6l-6 6 6 6"/>',
    "message": '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.7A8 8 0 1 1 21 12z"/>',
}
ICON_NAMES = sorted(ICONS)

CSS = """
.reel{position:relative;width:1080px;height:1920px;overflow:hidden;background:#0D2239;color:#fff;font-family:'Inter',sans-serif}
.scene{position:absolute;inset:0;opacity:0}
.fill{position:absolute;inset:0}
.bgimg{position:absolute;inset:-6%;background-size:cover;background-position:center 35%}
.w{display:inline-block;opacity:0}
.tl{display:block;opacity:0}
.kw{display:inline-block}
.prog{position:absolute;top:84px;left:64px;right:64px;display:flex;gap:10px;z-index:20}
.prog div{flex:1;height:6px;background:rgba(255,255,255,.22);border-radius:3px;overflow:hidden}
.prog i{display:block;height:100%;width:0;background:#fff}
.wipe{position:absolute;top:0;bottom:0;width:140%;left:-260%;background:var(--a);z-index:30;transform:skewX(-12deg)}
.dot{position:absolute;width:8px;height:8px;border-radius:50%;background:#9FB3C8}
"""

JS = r"""
const ease = x => 1 - Math.pow(1 - Math.min(Math.max(x, 0), 1), 3);
const back = x => { x = Math.min(Math.max(x, 0), 1); const c = 1.7; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
const fr = n => Math.round(n).toLocaleString('fr-FR').replace(/[  ]/g, ' ');
window.setT = (t) => {
  const B = window.BOUNDS, n = B.length - 1, A = window.ACCENT;
  let s = 0; while (s < n - 1 && t >= B[s + 1]) s++;
  const lt = t - B[s], dur = B[s + 1] - B[s];
  document.querySelectorAll('.scene').forEach((el, i) => el.style.opacity = i === s ? 1 : 0);
  document.querySelectorAll('.prog i').forEach((el, i) => {
    el.style.width = (i < s ? 100 : i > s ? 0 : 100 * Math.min(lt / dur, 1)) + '%';
  });
  let wp = -2;
  for (let k = 1; k < n; k++) { const d = t - B[k]; if (d > -0.25 && d < 0.25) wp = d / 0.25; }
  document.querySelector('.wipe').style.left = (wp < -1.5 ? -260 : -170 + (wp + 1) * 140) + '%';
  const sc = document.querySelectorAll('.scene')[s];
  sc.querySelectorAll('[data-bg=zoom]').forEach(el => el.style.transform = `scale(${1.05 + 0.10 * lt / dur}) translateX(${-20 * lt / dur}px)`);
  sc.querySelectorAll('[data-bg=pan]').forEach(el => el.style.transform = `scale(1.25) translateX(${60 - 120 * lt / dur}px)`);
  sc.querySelectorAll('[data-bg=kb]').forEach(el => el.style.transform = `scale(${1.18 - 0.10 * lt / dur}) translate(${-30 + 50 * lt / dur}px, ${20 - 30 * lt / dur}px)`);
  sc.querySelectorAll('[data-bg=orbit]').forEach((el, i) => el.style.transform = `rotate(${(i % 2 ? -1 : 1) * (14 + i * 6) * lt}deg)`);
  sc.querySelectorAll('[data-bg=grid]').forEach(el => el.style.backgroundPosition = `0 ${lt * 140}px`);
  sc.querySelectorAll('.dot').forEach(el => {
    el.style.transform = `translate(${el.dataset.vx * lt}px, ${el.dataset.vy * lt}px)`;
    el.style.opacity = 0.25 + 0.5 * Math.abs(Math.sin(lt * 2 + +el.dataset.ph));
  });
  sc.querySelectorAll('.tl').forEach((el, i) => {
    const k = ease((lt - 0.15 - i * 0.22) / 0.28);
    el.style.opacity = k; el.style.transform = `scale(${1.25 - 0.25 * k})`; el.style.filter = `blur(${8 * (1 - k)}px)`;
  });
  sc.querySelectorAll('.kw').forEach(el => {
    const on = lt >= 1.6;
    el.style.color = on ? A : '#fff';
    el.style.transform = `scale(${on ? 1 + 0.12 * (1 - Math.min((lt - 1.6) / 0.35, 1)) : 1})`;
  });
  sc.querySelectorAll('[data-in]').forEach(el => {
    const x = (lt - +el.dataset.in) / (+el.dataset.d || 0.4), k = ease(x);
    const kind = el.dataset.k || 'up';
    if (kind === 'up') { el.style.opacity = k; el.style.transform = `translateY(${50 * (1 - k)}px)`; }
    if (kind === 'pop') { el.style.opacity = k; el.style.transform = `scale(${0.4 + 0.6 * back(x)})`; }
    if (kind === 'draw') el.querySelectorAll('path,rect,circle').forEach(p => { p.style.strokeDashoffset = 1 - k; });
    if (kind === 'drawself') el.style.strokeDashoffset = 1 - k;
    if (kind === 'grow') el.style.height = (k * (el.parentElement.offsetHeight - 40)) + 'px';
    if (kind === 'count') { el.textContent = (el.dataset.pre || '') + fr(+el.dataset.to * k) + (el.dataset.suf || ''); el.style.opacity = Math.min(1, k * 3); }
  });
  sc.querySelectorAll('.words').forEach(box => box.querySelectorAll('.w').forEach((el, i) => {
    const k = ease((lt - +box.dataset.start - i * 0.06) / 0.25);
    el.style.opacity = k; el.style.transform = `translateY(${18 * (1 - k)}px)`;
  }));
};
"""


def _fit_size(lines, base, width=952, ratio=0.66):
    """Taille de police pour que le plus long MOT tienne dans la largeur.

    Les lignes trop longues passent à la ligne toutes seules ; un mot ne peut pas être coupé
    (ex. « TÉLÉCHARGEMENT »). Caractères étroits (I, ponctuation) comptés à moitié ; marge pour le zoom.
    """
    import re as _re

    def eff(w):
        return sum(0.45 if ch.upper() in "I'’:.,;!-|1" else 1 for ch in w)
    mots = [w for l in lines for w in render.html.unescape(_re.sub(r"<[^>]+>", " ", l)).split()]
    longest = max((eff(w) for w in mots), default=1)
    return min(base, int(width / (max(longest, 1) * ratio)))


def _fit_num(text, base, width=800, ratio=0.78):
    """Taille d'un nombre affiché sur UNE ligne (« 100 000 $ ») : on mesure toute la chaîne, espaces compris."""
    eff = sum(0.3 if ch in " \u00a0\u202f" else 0.5 if ch in ",.1" else 1 for ch in text)
    return min(base, int(width / (max(eff, 1) * ratio)))


def _title_lines(titre, kw, maxc=15):
    # Typo française : espace insécable avant « : ; ! ? » pour ne jamais laisser la ponctuation seule sur une ligne
    titre = re.sub(r" ([:;!?»])", "\u00a0\\1", titre)
    k0 = titre.lower().find(kw.lower()) if kw else -1
    k1 = k0 + len(kw) if k0 >= 0 else -1
    words, pos = [], 0
    for w in titre.split(" "):
        i = titre.index(w, pos)
        pos = i + len(w)
        hl = k0 >= 0 and i < k1 and pos > k0
        words.append((f'<span class="kw">{render.esc(w)}</span>' if hl else render.esc(w), len(w)))
    lines, cur, n = [], [], 0
    for html_w, ln in words:
        if cur and n + 1 + ln > maxc:
            lines.append(" ".join(cur))
            cur, n = [], 0
        cur.append(html_w)
        n += ln + (1 if n else 0)
    lines.append(" ".join(cur))
    return lines


def _words(text, start):
    ws = "".join(f'<span class="w">{render.esc(w)}</span> ' for w in text.split())
    return f'<div class="words" data-start="{start}" style="font-size:58px;line-height:1.22;font-weight:600">{ws}</div>'


def _parse_number(chiffre):
    """« 1 100 milliards » -> (1100, '', ' milliards') ; « 2027 » -> None (une année ne défile pas)."""
    m = re.match(r"^\s*([^\d]*)([\d][\d\s  ]*)(.*)$", chiffre or "")
    if not m:
        return None
    raw = re.sub(r"[\s  ]", "", m.group(2))
    if not raw.isdigit():
        return None
    val = int(raw)
    if 1900 <= val <= 2100 and not m.group(3).strip():
        return None
    suf = m.group(3)
    return val, m.group(1), (" " + suf.strip()) if suf.strip() and not suf.startswith((",", ".")) else suf


def _background(kind, photo_uri, a, seed):
    import random
    rnd = random.Random(seed)
    if kind == "kb" and photo_uri:
        # Image de la banque en plein écran, nette, assombrie là où se trouve le texte
        veil = ("linear-gradient(180deg,rgba(7,20,35,.45) 0%,rgba(7,20,35,.72) 20%,rgba(7,20,35,.8) 60%,"
                "rgba(7,20,35,.35) 86%,rgba(7,20,35,.6) 100%)")
        return (f'<div class="bgimg" data-bg="kb" style="background-image:url(\'{photo_uri}\');filter:saturate(0.9) brightness(0.8)"></div>'
                f'<div class="fill" style="background:{veil}"></div>')
    if kind in ("zoom", "pan") and photo_uri:
        extra = "filter:saturate(0.8) brightness(0.55) blur(2px);" if kind == "pan" else ""
        veil = ("linear-gradient(180deg,rgba(7,20,35,.6) 0%,rgba(13,34,57,.25) 28%,rgba(13,34,57,.9) 58%,#0D2239 82%)"
                if kind == "zoom" else "linear-gradient(180deg,rgba(13,34,57,.55),rgba(13,34,57,.85))")
        return (f'<div class="bgimg" data-bg="{kind}" style="background-image:url(\'{photo_uri}\');{extra}"></div>'
                f'<div class="fill" style="background:{veil}"></div>')
    if kind == "orbit":
        rings = ""
        for i, r in enumerate([300, 460, 620, 800]):
            stroke = "#24405F" if i % 2 else "#1A3350"
            cx = 50 + 40 * (1 if i % 2 else -0.75)
            rings += (f'<svg data-bg="orbit" style="position:absolute;left:540px;top:820px;margin:-{r}px 0 0 -{r}px" '
                      f'width="{2 * r}" height="{2 * r}" viewBox="0 0 100 100">'
                      f'<circle cx="50" cy="50" r="40" fill="none" stroke="{stroke}" stroke-width="{0.6 - i * 0.1:.2f}" '
                      f'stroke-dasharray="190 61" stroke-linecap="round"/>'
                      f'<circle cx="{cx:.1f}" cy="50" r="{1.6 - i * 0.25:.2f}" fill="{a}"/></svg>')
        return f'<div class="fill" style="background:radial-gradient(circle at 50% 43%,#1A3350,#0D2239 55%,#071423)"></div>{rings}'
    if kind == "grid":
        dots = "".join(
            f'<div class="dot" data-vx="{rnd.uniform(-30, 30):.1f}" data-vy="{rnd.uniform(-60, -20):.1f}" data-ph="{rnd.uniform(0, 6):.2f}" '
            f'style="left:{rnd.uniform(0, 1080):.0f}px;top:{rnd.uniform(200, 1800):.0f}px"></div>' for _ in range(40))
        return ('<div class="fill" style="background:radial-gradient(ellipse at 70% 15%,rgba(61,139,255,.25),transparent 55%),#0D2239"></div>'
                '<div class="fill" data-bg="grid" style="opacity:.55;background-image:linear-gradient(#1A3350 2px,transparent 2px),'
                'linear-gradient(90deg,#1A3350 2px,transparent 2px);background-size:90px 90px;'
                f'-webkit-mask-image:linear-gradient(180deg,transparent 0%,#000 40%,#000 70%,transparent)"></div>{dots}')
    return '<div class="fill" style="background:radial-gradient(circle at 80% 20%,#1A3350,#0D2239 60%)"></div>'


def voice_lines(post, scenes, cfg):
    """Texte lu par la voix off : accroche, une phrase par scène, fin."""
    c = post["cover"]
    if post.get("format") == "focus":
        fz = post.get("focus") or {}
        hook = f'{fz.get("nom", "")}. {fz.get("sous_titre", "")}'
    else:
        hook = (post.get("reel") or {}).get("voix_accroche") or c["titre"]
    lines = [hook]
    for sc in scenes:
        if sc.get("voix"):
            lines.append(sc["voix"])
        elif sc.get("timeline"):
            lines.append(" ".join(f'En {it.get("annee")}, {it.get("texte", "").rstrip(".")}.' for it in sc["timeline"]))
        elif sc.get("chiffre"):
            lines.append(f'{sc["chiffre"]} {sc.get("unite", "")}. {sc["texte"]}')
        else:
            lines.append(sc["texte"])
    lines.append("Tous les détails sont en légende. Abonne-toi pour l'actu tech, sans le bruit.")
    return lines


def _say(text):
    for mot, dit in PRONONCIATION.items():
        text = re.sub(rf"\b{re.escape(mot)}\b", dit, text)
    return text.replace("%", " pour cent").replace("→", "")


def synth(text, path, voix="siwis"):
    import json as _json
    modele, locuteur, _ = VOIX.get(voix, VOIX["siwis"])
    onnx = ROOT / "models" / f"{modele}.onnx"
    cmd = [sys.executable, "-m", "piper", "-m", str(onnx), "-f", path]
    if locuteur:
        ids = _json.load(open(f"{onnx}.json", encoding="utf-8")).get("speaker_id_map", {})
        cmd += ["--speaker", str(ids.get(locuteur, 0))]
    r = subprocess.run(cmd, input=_say(text).encode("utf-8"), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"piper : {r.stderr.decode(errors='ignore')[-400:]}")
    with wave.open(path) as w:
        return w.getnframes() / w.getframerate()


TOP_SCENE = 2.7   # durée d'un élément du Top (le n°1 et le teaser ont leur propre durée)
TOP_TEASER = 1.7
TOP_FIRST = 4.4


def _scenes(post):
    if post.get("format") == "top":
        items = (post.get("top") or {}).get("items", [])[:12]  # 10 rangs + teaser
        return [it for it in items if it.get("texte")]
    r = post.get("reel") or {}
    scenes = r.get("scenes") or [{"texte": p} for p in r.get("points", [])]
    maxi = 4 if post.get("format") == "focus" else 3
    return [s for s in scenes if s.get("texte") or s.get("timeline")][:maxi]


def _timeline(items, a):
    items = items[:4]
    longest = max((len(str(it.get("annee", ""))) for it in items), default=4)
    size = 96 if longest <= 4 else 72          # « 2008 » ou « 12 NOV »
    col = max(250, int(longest * 0.62 * size) + 10)
    rows = "".join(
        f'<div data-in="{0.3 + i * 0.75}" data-d="0.45" style="opacity:0;display:flex;gap:36px;align-items:baseline">'
        f'<div class="display" style="flex-shrink:0;width:{col}px;font-size:{size}px;line-height:1;color:{a}">{render.esc(it.get("annee", ""))}</div>'
        f'<div style="font-size:46px;line-height:1.25;font-weight:600">{render.esc(it.get("texte", ""))}</div></div>'
        for i, it in enumerate(items))
    return (f'<div style="position:relative;display:flex;flex-direction:column;gap:56px;padding-left:44px">'
            f'<div data-in="0.1" data-d="2.4" data-k="grow" style="position:absolute;left:0;top:20px;width:6px;height:0;background:rgba(61,139,255,.55)"></div>{rows}</div>')


def build(post, cfg, photo_uri, vd=None):
    a = cfg["accent"]
    c = post["cover"]
    scenes = _scenes(post)
    focus = post.get("format") == "focus"
    top = post.get("format") == "top"
    sobre = post.get("ton") == "sobre"
    bounds = [0, max(HOOK, vd[0] + 0.9) if vd else HOOK]
    for i, sc in enumerate(scenes):
        if top:
            base = sc.get("duree") or (TOP_TEASER if sc.get("teaser") else TOP_FIRST if sc.get("rang") == 1 else TOP_SCENE)
        else:
            base = 4.0 if sc.get("timeline") else SCENE
        bounds.append(bounds[-1] + (max(base, vd[i + 1] + 0.8) if vd else base))
    bounds.append(bounds[-1] + (max(END, vd[-1] + 0.9) if vd else END))

    tag = render.esc(post.get("categorie", "").upper())
    hud = (f'<div style="position:absolute;top:120px;left:64px;right:64px;display:flex;align-items:center;justify-content:space-between;z-index:20">'
           f'<div style="display:flex;align-items:center;gap:18px">{render.logo(72)}<div class="mono" style="font-weight:700;font-size:30px;text-shadow:0 2px 10px rgba(0,0,0,.5)">{render.esc(cfg["handle"])}</div></div>'
           f'<div class="mono" style="font-weight:700;font-size:28px;letter-spacing:2px;padding:10px 18px;background:#071423;border:2px solid {a};color:{a}">{tag}</div></div>')
    prog = '<div class="prog">' + "".join("<div><i></i></div>" for _ in range(len(bounds) - 1)) + "</div>"

    # 1) accroche
    if focus:
        fz = post.get("focus") or {}
        lines = [render.esc(w) for w in fz.get("nom", c["titre"]).split(" ")]
        if lines:
            lines[-1] = f'<span class="kw">{lines[-1]}</span>'
        tl = "".join(f'<span class="tl" style="transform-origin:left center">{ln}</span>' for ln in lines)
        out = [f'<div class="scene">{_background("zoom" if photo_uri else "orbit", photo_uri, a, 1)}'
               f'<div style="position:absolute;left:64px;right:64px;top:{1120 - 90 * len(lines)}px">'
               f'<div class="mono" data-in="0.1" data-d="0.4" style="opacity:0;margin-bottom:30px;font-weight:700;font-size:34px;letter-spacing:3px;color:#9FB3C8">'
               f'{render.esc(fz.get("surtitre", "FOCUS").upper())}</div>'
               f'<div class="display" style="font-size:{_fit_size(lines, 190)}px;line-height:0.9">{tl}</div>'
               f'<div data-in="1.9" data-d="0.5" style="opacity:0;margin-top:44px;font-size:46px;font-weight:600;color:#D5DEE8">{render.esc(fz.get("sous_titre", ""))}</div>'
               f'</div></div>']
    else:
        lines = _title_lines(c["titre"], c.get("mot_cle", ""))
        tl = "".join(f'<span class="tl" style="transform-origin:left center">{ln}</span>' for ln in lines)
        out = [f'<div class="scene">{_background("zoom" if photo_uri else "grid", photo_uri, a, 1)}'
               f'<div style="position:absolute;left:64px;right:64px;top:{1180 - 70 * len(lines)}px">'
               f'<div class="display" style="font-size:{_fit_size(lines, 136)}px;line-height:0.95">{tl}</div>'
               f'<div class="mono" data-in="2.1" data-d="0.4" style="opacity:0;margin-top:40px;font-weight:700;font-size:30px;letter-spacing:2px;color:#9FB3C8">'
               f'{(render.esc(post.get("source_media", "").upper()) + " · ") if post.get("source_media") else ""}'
               f'{render.esc((post.get("top") or {}).get("sous_accroche", "TOP " + str(len(scenes))).upper()) if top else (str(len(scenes)) + " INFOS")} ↓</div></div></div>']

    # 2) une scène par info, décor différent à chaque fois
    kinds = ["pan", "orbit", "grid"] if photo_uri else ["orbit", "grid", "orbit"]

    def decor(i, sc):
        """Fond de la scène : image de la banque si la scène en désigne une, sinon le décor par défaut."""
        ref = sc.get("photo")
        if ref:
            f = Path("banque") / ref
            if f.exists():
                return _background("kb", f.resolve().as_uri(), a, i + 2)
        return _background(kinds[i % 3], photo_uri, a, i + 2)

    rangs = [sc["rang"] for sc in scenes if sc.get("rang")]
    n_top = max(rangs) if rangs else len(scenes)
    revealed = False

    def ladder(cur):
        rows = ""
        for r in range(n_top, 0, -1):
            label = "?" if (r == 1 and not revealed) else str(r)
            on = (r == cur) or (cur is None and r == 1)
            rows += (f'<div class="mono" style="font-weight:700;font-size:{44 if on else 30}px;'
                     f'color:{a if on else "rgba(255,255,255,.28)"};text-align:right">{label}</div>')
        return f'<div style="position:absolute;right:56px;top:470px;display:flex;flex-direction:column;gap:14px">{rows}</div>'

    for i, sc in enumerate(scenes):
        if top and sc.get("teaser"):
            # Suspense avant le n°1 : écran presque vide, « ? » géant, roulement de tambour
            out.append(
                f'<div class="scene">{_background("orbit", None, a, i + 2)}{ladder(None)}'
                f'<div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:40px;text-align:center;padding:0 140px 0 80px">'
                f'<div class="display" data-in="0.05" data-d="0.5" data-k="pop" style="opacity:0;font-size:420px;line-height:0.8;color:transparent;-webkit-text-stroke:6px {a}">?</div>'
                f'<div class="display" data-in="0.25" data-d="0.4" style="opacity:0;font-size:96px;line-height:0.95">{render.esc(sc["texte"])}</div>'
                f'</div></div>')
            continue
        if top:
            rang = sc.get("rang", n_top - i)
            first = rang == 1
            if first:
                revealed = True
            size_max = 230 if first else 190
            num = _parse_number(sc.get("chiffre", "")) if sc.get("chiffre") else None
            color = a if first else "#fff"
            if num:
                val, pre, suf = num
                big = (f'<div class="display" data-in="0.3" data-d="{1.5 if first else 0.8}" data-k="count" data-to="{val}" data-pre="{render.esc(pre)}" '
                       f'data-suf="{render.esc(suf)}" style="opacity:0;white-space:nowrap;font-size:{_fit_num(sc["chiffre"], size_max)}px;line-height:0.9;color:{color}">0</div>')
            elif sc.get("chiffre"):
                big = (f'<div class="display" data-in="0.3" data-d="0.45" data-k="pop" style="opacity:0;white-space:nowrap;font-size:{_fit_num(sc["chiffre"], size_max)}px;'
                       f'line-height:0.9;color:{color};transform-origin:left bottom">{render.esc(sc["chiffre"])}</div>')
            else:
                ic = re.sub(r"<(path|rect|circle)", r'<\1 pathLength="1"', ICONS.get(sc.get("icone", ""), ICONS["eclair"]))
                big = (f'<div data-in="0.3" data-d="0.4" data-k="pop" style="opacity:0;width:200px;height:200px;border-radius:50%;background:#071423;'
                       f'border:3px solid #24405F;display:flex;align-items:center;justify-content:center">'
                       f'<svg data-in="0.4" data-d="0.7" data-k="draw" width="110" height="110" viewBox="0 0 24 24" fill="none" stroke="{a}" '
                       f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" style="stroke-dasharray:1;stroke-dashoffset:1">{ic}</svg></div>')
            unit = (f'<div class="mono" data-in="{0.9 if first else 0.5}" data-d="0.35" style="opacity:0;margin-top:-6px;font-weight:700;font-size:{44 if first else 38}px;'
                    f'letter-spacing:2px;color:{"#fff" if first else "#9FB3C8"}">{render.esc(sc.get("unite", "").upper())}</div>') if sc.get("unite") else ""
            glow = (f'<div class="fill" data-in="0.25" data-d="0.6" style="opacity:0;background:radial-gradient(circle at 30% 45%,{a}55,transparent 60%)"></div>'
                    if first else "")
            vis = sc.get("visuel")
            vis_path = (Path("banque") / vis) if vis else None
            if vis_path and vis_path.exists():
                # « Vitrine » : le véhicule en grand dans une carte, avec sa légende (photo réelle, pas le jeu)
                uri = vis_path.resolve().as_uri()
                bg = (f'<div class="bgimg" data-bg="pan" style="background-image:url(\'{uri}\');filter:saturate(0.7) brightness(0.35) blur(14px)"></div>'
                      f'<div class="fill" style="background:linear-gradient(180deg,rgba(7,20,35,.75),rgba(7,20,35,.55) 50%,rgba(7,20,35,.85))"></div>')
                card = (f'<div data-in="0.15" data-d="0.45" data-k="pop" style="opacity:0;position:absolute;left:64px;right:64px;top:1040px;height:660px;'
                        f'border-radius:28px;overflow:hidden;border:3px solid {a if first else "#24405F"};box-shadow:0 30px 80px rgba(0,0,0,.55);transform-origin:center bottom">'
                        f'<div class="bgimg" data-bg="kb" style="inset:-4%;background-image:url(\'{uri}\');background-position:center 55%"></div></div>'
                        f'<div class="mono" data-in="0.5" data-d="0.4" style="opacity:0;position:absolute;left:64px;right:64px;top:1724px;font-weight:700;'
                        f'font-size:26px;letter-spacing:1px;color:#9FB3C8">{render.esc(sc.get("legende", "").upper())}</div>')
                ttl = render.esc((post.get("top") or {}).get("titre", "TOP").upper())
                out.append(
                    f'<div class="scene">{bg}{glow}{ladder(rang)}'
                    f'<div style="position:absolute;left:64px;right:170px;top:290px;display:flex;flex-direction:column;gap:22px">'
                    f'<div class="mono" data-in="0.02" data-d="0.25" style="opacity:0;font-weight:700;font-size:32px;letter-spacing:3px;color:#9FB3C8">{ttl}</div>'
                    f'<div style="display:flex;align-items:flex-end;gap:30px">'
                    f'<div class="display" data-in="0.08" data-d="0.35" data-k="pop" style="opacity:0;font-size:{230 if first else 180}px;line-height:0.8;'
                    f'color:{a if first else "transparent"};-webkit-text-stroke:5px {a};transform-origin:left bottom">#{rang}</div></div>'
                    f'{big}{unit}{_words(sc["texte"], 1.3 if first else 0.6)}</div>{card}</div>')
                continue
            out.append(
                f'<div class="scene">{decor(i, sc)}{glow}{ladder(rang)}'
                f'<div style="position:absolute;left:64px;right:170px;top:430px;display:flex;flex-direction:column;gap:34px">'
                f'<div class="mono" data-in="0.02" data-d="0.25" style="opacity:0;font-weight:700;font-size:34px;letter-spacing:3px;color:#9FB3C8">'
                f'{render.esc((post.get("top") or {}).get("titre", "TOP").upper())}</div>'
                f'<div class="display" data-in="0.08" data-d="0.35" data-k="pop" style="opacity:0;font-size:{300 if first else 230}px;line-height:0.8;'
                f'color:{a if first else "transparent"};-webkit-text-stroke:5px {a};transform-origin:left bottom">#{rang}</div>'
                f'{big}{unit}{_words(sc["texte"], 1.3 if first else 0.6)}</div></div>')
            continue
        if sc.get("timeline"):
            head = (f'<div class="mono" data-in="0.05" data-d="0.3" style="opacity:0;font-weight:700;font-size:40px;letter-spacing:2px;color:#9FB3C8">'
                    f'{render.esc((sc.get("texte") or "").upper())}</div>')
            out.append(f'<div class="scene">{decor(i, sc)}'
                       f'<div style="position:absolute;left:64px;right:64px;top:460px;display:flex;flex-direction:column;gap:60px">'
                       f'{head}{_timeline(sc["timeline"], a)}</div></div>')
            continue
        if sc.get("chiffre"):
            num = _parse_number(sc["chiffre"])
            if num:
                val, pre, suf = num
                big = (f'<div class="display" data-in="0.25" data-d="0.9" data-k="count" data-to="{val}" data-pre="{render.esc(pre)}" '
                       f'data-suf="{render.esc(suf)}" style="opacity:0;font-size:200px;line-height:0.9;color:{a}">0</div>')
            else:
                big = (f'<div class="display" data-in="0.25" data-d="0.45" data-k="pop" style="opacity:0;font-size:200px;line-height:0.9;'
                       f'color:{a};transform-origin:left bottom">{render.esc(sc["chiffre"])}</div>')
            unit = (f'<div class="mono" data-in="0.7" data-d="0.4" style="opacity:0;margin-top:-20px;font-weight:700;font-size:40px;'
                    f'letter-spacing:2px;color:#9FB3C8">{render.esc(sc.get("unite", "").upper())}</div>') if sc.get("unite") else ""
            visual = big + unit
        else:
            ic = re.sub(r"<(path|rect|circle)", r'<\1 pathLength="1"', ICONS.get(sc.get("icone", ""), ICONS["eclair"]))
            visual = (f'<div data-in="0.1" data-d="0.4" data-k="pop" style="opacity:0;width:230px;height:230px;border-radius:50%;background:#071423;'
                      f'border:3px solid #24405F;display:flex;align-items:center;justify-content:center">'
                      f'<svg data-in="0.25" data-d="0.8" data-k="draw" width="130" height="130" viewBox="0 0 24 24" fill="none" stroke="{a}" '
                      f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" style="stroke-dasharray:1;stroke-dashoffset:1">{ic}</svg></div>')
        out.append(f'<div class="scene">{decor(i, sc)}'
                   f'<div style="position:absolute;left:64px;right:64px;top:520px;display:flex;flex-direction:column;gap:44px">'
                   f'<div class="mono" data-in="0.05" data-d="0.3" style="opacity:0;font-weight:700;font-size:44px;align-self:flex-start;'
                   f'padding:12px 20px;background:#071423;color:{a}">{i + 1:02d}</div>'
                   f'{visual}{_words(sc["texte"], 0.55)}</div></div>')

    # 3) fin
    arc = ('<svg width="260" height="260" viewBox="0 0 100 100"><circle cx="50" cy="50" r="49.5" fill="#071423" stroke="#24405F" stroke-width="1.5"/>'
           '<path data-in="0.1" data-d="0.7" data-k="drawself" pathLength="1" style="stroke-dasharray:1;stroke-dashoffset:1" '
           'd="M55.2 69.3A20 20 0 1 1 69.3 55.2" fill="none" stroke="#fff" stroke-width="4.6" stroke-linecap="round"/>'
           f'<circle data-in="0.75" data-d="0.35" data-k="pop" style="opacity:0;transform-box:fill-box;transform-origin:center" cx="64.1" cy="64.1" r="6.5" fill="{a}"/></svg>')
    out.append(f'<div class="scene">{_background("orbit", None, a, 9)}'
               f'<div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:56px;text-align:center;padding:0 80px">'
               f'{arc}<div class="display" data-in="0.5" style="opacity:0;font-size:104px;line-height:0.95">TOUS LES DÉTAILS<br><span style="color:{a}">EN LÉGENDE</span></div>'
               + (f'<div data-in="0.65" style="opacity:0;font-size:50px;font-weight:700;line-height:1.2">{render.esc(post["question_fin"])}</div>' if post.get("question_fin") else '') +
               f'<div class="mono" data-in="0.8" style="opacity:0;font-weight:700;font-size:40px">{render.esc(cfg["handle"])}</div>'
               f'<div data-in="1.0" style="opacity:0;font-size:36px;font-weight:600;padding:22px 40px;background:{a};color:#071423">'
               f'Abonne-toi pour l\'actu tech, sans le bruit</div></div></div>')

    html = (f'<div class="reel" style="--a:{a}">{"".join(out)}{hud}{prog}<div class="wipe"></div></div>'
            f'<script>window.BOUNDS={bounds};window.ACCENT="{a}";</script>')

    if sobre:
        events = [(0.2, "chime")] + [(b + 0.1, "softpop") for b in bounds[1:-1]] + [(bounds[-2] + 0.85, "chime")]
    else:
        events = [(0.0, "impact")] + [(0.15 + i * 0.22, "tick") for i in range(len(lines))] + [(1.6, "impact")]
        for k, b in enumerate(bounds[1:-1]):
            sc = scenes[k] if k < len(scenes) else {}
            if top and sc.get("teaser"):
                events += [(b, "riser")]
            elif top and sc.get("rang") == 1:
                events += [(b + 0.05, "reveal")]
            else:
                events += [(b, "whoosh"), (b + 0.12, "pop")]
        events += [(bounds[-2] + 0.85, "chime")]
    return html, bounds, events, ("sobre" if sobre else "tech")


def make_reel(post, out_path, cfg, photo=None, voix=False):
    from playwright.sync_api import sync_playwright

    link, fonts = render.font_css()
    photo_uri = Path(photo).resolve().as_uri() if photo else None
    vtmp = tempfile.mkdtemp()
    voices, vd = [], None
    if voix:
        lines = voice_lines(post, _scenes(post), cfg)
        nom_voix = voix if isinstance(voix, str) else cfg.get("voix", "pierre")
        vd = [synth(t, f"{vtmp}/v{i}.wav", nom_voix) for i, t in enumerate(lines)]
    body, bounds, events, mood = build(post, cfg, photo_uri, vd)
    duree = bounds[-1]
    if voix:  # la voix démarre juste après chaque transition
        starts = [0.35] + [b + 0.3 for b in bounds[1:-1]]
        voices = [(t, f"{vtmp}/v{i}.wav") for i, t in enumerate(starts)]
    html = (f'<!doctype html><html lang="fr"><head><meta charset="utf-8">{link}<style>{fonts}{render.BASE_CSS}{CSS}</style>'
            f'</head><body>{body}<script>{JS}</script></body></html>')
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        f = Path(tmp) / "reel.html"
        f.write_text(html, encoding="utf-8")
        browser = render._launch(p)
        pg = browser.new_page(viewport={"width": W, "height": H})
        pg.goto(f.as_uri(), wait_until="load")
        pg.evaluate("async () => { await document.fonts.ready; await Promise.all([...document.images].map(i => i.complete || new Promise(r => i.onload = i.onerror = r))); }")
        for i in range(int(duree * FPS)):
            pg.evaluate(f"setT({i / FPS})")
            pg.locator(".reel").screenshot(path=f"{tmp}/f_{i:04d}.jpg", type="jpeg", quality=90)
        browser.close()
        wav = audio.make_audio(f"{tmp}/son.wav", duree, events, mood=mood, voices=voices)
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f_%04d.jpg", "-i", wav,
            "-shortest", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out_path,
        ], check=True)
    return out_path
