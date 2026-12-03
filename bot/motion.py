"""Reels « motion design » en plan-séquence (validé par l'utilisateur le 02/12) : plus de diapositives.

Une caméra glisse en continu (jamais d'arrêt sec, trajectoire lissée, flou de vitesse) dans un décor
noir en profondeur (étoiles lointaines, grille, particules au premier plan). Un fil bleu, jamais coupé,
relie les étapes du récit et nourrit chaque schéma animé ; avant la fin, la caméra recule pour montrer
tout le parcours d'un coup d'œil, puis plonge sur le logo. Typo de la DA (Anton condensé, mots-clés en
bleu texturé), musique de l'utilisateur + bruitages, voix off ElevenLabs (choix du 03/12 : narrateur
Hugo, voix secondaire Niet ; config.json → elevenlabs). Sans clé ou si la synthèse échoue : Reel sans voix.

Script attendu dans post["motion"] :
{
  "accroche": {"texte": "...", "mots_cles": ["..."], "icone": "satellite", "voix": "phrase dite"},
  "etapes": [                                   # 4 à 7 étapes, une idée chacune (60 caractères max)
    {"texte": "...", "mots_cles": ["..."], "visuel": {...}, "voix": "phrase dite"},
  ],
  "fin": {"texte": "Génie ou pure folie ?", "mots_cles": ["pure folie"], "voix": "..."}
}
"voix" = ce que dit la voix off pendant le bloc (une phrase, complète le texte à l'écran) ; "role": "secondaire"
sur un bloc = réplique dite par la voix secondaire. Sans aucun champ "voix", la voix lit les textes à l'écran.
"voix_off": false dans "motion" = Reel sans voix.
Visuels possibles :
  {"type": "icone", "icone": "serveur", "label": "...", "effet": "doute"?}
  {"type": "flux", "de": {"icone": "terre", "label": "Terre"}, "vers": {"icone": "satellite", "label": "Orbite"}}
  {"type": "chiffre", "valeur": "72", "unite": "puces graphiques"}        (grille de pastilles si entier ≤ 120)
  {"type": "compare", "items": [{"label": "Au sol", "valeur": 3}, {"label": "En orbite", "valeur": 1}], "badge": "3× plus compact"}
  {"type": "orbite", "objet": "satellite", "soleil": true}
  {"type": "tendance", "sens": "hausse" | "baisse", "label": "..."}
  {"type": "etapes", "items": [{"icone": "puce", "label": "..."}, ... 3 max]}
"""
import html
import json
import math
import os
import random
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from . import audio, render, style_impact
from .reel import ICONS

W, H, FPS = 1080, 1920, 30
BLEU, BLEU_CLAIR, OR = "#3D8BFF", "#7DBBFF", "#FFD35A"
DX = 1250                     # distance entre deux étapes dans le décor
WAVE = [0, 150, -40, 170, -20, 140, 10, 160, -30]
HOOK_HOLD, MOVE, FIN_HOLD = 1.9, 0.8, 2.6
OVERVIEW_IN, OVERVIEW_HOLD, OVERVIEW_OUT = 0.9, 1.1, 0.9
TEMPO = 1.5                   # les animations de chaque étape jouent 1,5 fois plus vite (rythme Reels)
NODE_Y = 560                  # hauteur du fil sous chaque étape (repère local, 0 = centre de l'écran)

EXTRA_ICONS = {
    "nuage": '<path d="M17.5 19H9a7 7 0 1 1 6.7-9h1.8a4.5 4.5 0 1 1 0 9z"/>',
    "etincelles": '<path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2z"/><path d="M19 3v4M17 5h4"/>',
    "wifi": '<path d="M5 12.6a10 10 0 0 1 14 0"/><path d="M8.5 16.1a5 5 0 0 1 7 0"/><path d="M2 9a15 15 0 0 1 20 0"/><path d="M12 20h.01"/>',
    "voiture": '<path d="M5 17H3v-5l2-5h14l2 5v5h-2"/><path d="M3 12h18"/><circle cx="7.5" cy="17" r="2"/><circle cx="16.5" cy="17" r="2"/>',
    "terre": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "panneau": '<path d="M3 20l3-12h12l3 12z"/><path d="M4.5 14h15M9 8l-1.5 12M15 8l1.5 12"/>',
    "thermometre": '<path d="M14 14.8V4a2 2 0 0 0-4 0v10.8a4 4 0 1 0 4 0z"/>',
}
ALL_ICONS = {**ICONS, **EXTRA_ICONS}


def esc(s):
    return html.escape(s or "", quote=True)


def _icon(name, scale, cx=0, cy=0, t0=0.2, dur=0.9, cls="ico"):
    """Pictogramme 24x24 agrandi, chaque trait se dessine l'un après l'autre."""
    raw = ALL_ICONS.get(name) or ALL_ICONS["etincelles"]
    parts = re.findall(r"<(?:path|circle|rect|ellipse|line|polyline)[^>]*/>", raw)
    step = dur / max(len(parts), 1)
    out = [part.replace("/>", f' pathLength="1" data-draw="{t0 + k * step * 0.7:.2f},{step * 1.6:.2f}"/>')
           for k, part in enumerate(parts)]
    off = 12 * scale
    return (f'<g class="{cls}" transform="translate({cx - off},{cy - off}) scale({scale})" fill="none" '
            f'stroke-linecap="round" stroke-linejoin="round">{"".join(out)}</g>')


def _label(text, x, y, size=34, t0=0.6, anchor="middle", color="#FFFFFF"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="lbl" font-size="{size}" fill="{color}" '
            f'data-fade="{t0:.2f},0.4">{esc((text or "").upper())}</text>')


def _sparks(rng, n, rmin, rmax, t0=1.0, cx=0, cy=0, char=None):
    """Petites étincelles qui scintillent autour d'un schéma."""
    out = []
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(rmin, rmax)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        per, ph = rng.uniform(1.2, 2.4), rng.uniform(0, 1)
        if char:
            out.append(f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="middle" class="lbl" font-size="{rng.randint(44, 66)}" '
                       f'fill="{BLEU_CLAIR}" data-twinkle="{t0 + k * 0.2:.2f},{per:.2f},{ph:.2f}">{char}</text>')
        else:
            s = rng.uniform(7, 13)
            out.append(f'<path d="M {x:.0f} {y - s:.0f} L {x + s * 0.3:.0f} {y:.0f} L {x:.0f} {y + s:.0f} L {x - s * 0.3:.0f} {y:.0f} Z '
                       f'M {x - s:.0f} {y:.0f} L {x:.0f} {y - s * 0.3:.0f} L {x + s:.0f} {y:.0f} L {x:.0f} {y + s * 0.3:.0f} Z" '
                       f'fill="#fff" data-twinkle="{t0 + k * 0.15:.2f},{per:.2f},{ph:.2f}"/>')
    return "".join(out)


def _orbiters(r, n, speed, t0, size=11, trail=5, color=BLEU_CLAIR):
    """Points en orbite avec une traînée (copies en retard, de plus en plus pâles)."""
    out = []
    for k in range(n):
        ph = k / n
        for j in range(trail, -1, -1):
            op = 1 if j == 0 else 0.45 * (1 - j / (trail + 1))
            rr = size * (1 - j * 0.11)
            out.append(f'<g data-orbit="{r},{r},0,{speed},{ph - j * 0.012:.3f}" data-fade="{t0:.2f},0.4" '
                       f'data-maxop="{op:.2f}"><circle r="{rr:.1f}" fill="{color}"/></g>')
    return "".join(out)


# ---------- visuels (repère : centre 0,0 ; boîte 900 x 800) ----------

def v_icone(v, rng):
    doute = v.get("effet") == "doute"
    angs = [a + rng.uniform(-0.2, 0.2) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    streams = "".join(f'<line class="flux-in" data-stream="{a:.2f},{rng.uniform(0.9, 1.4):.2f},{rng.uniform(0, 1):.2f},0.9"/>'
                      for a in angs)
    icon = _icon(v.get("icone"), 17, 0, 0, 0.25, 1.0)
    icon = f'<g data-flip="1.0,3.2">{icon}</g>' if doute else f'<g data-breathe="1.2,0.035,2.6">{icon}</g>'
    return (f'<circle r="300" class="disque" data-fade="0.05,0.6"/>'
            f'<circle r="300" class="trait" pathLength="1" data-draw="0.05,0.8"/>'
            f'<g data-spin="9,0,0"><circle r="350" class="anneau" data-fade="0.4,0.6"/></g>'
            f'<g data-spin="-15,0,0"><circle r="250" class="anneau fin2" data-fade="0.6,0.6"/></g>'
            f'<circle r="300" class="onde" data-pulse="0.9,1.8,300"/>'
            + streams + _orbiters(300, 3, 0.16, 0.8) + icon
            + _sparks(rng, 3 if doute else 6, 330, 410, 1.1, char="?" if doute else None)
            + (_label(v.get("label"), 0, 395, 36, 1.0) if v.get("label") else ""))


def _parse_num(valeur):
    m = re.match(r"^(\D*?)(\d[\d\s  ]*(?:[.,]\d+)?)(.*)$", valeur or "")
    if not m:
        return None
    pre, num, suf = m.groups()
    n = float(num.replace(" ", "").replace(" ", "").replace(" ", "").replace(",", "."))
    dec = len(num.split(",")[1]) if "," in num else (len(num.split(".")[1]) if "." in num else 0)
    if dec == 0 and 1900 <= n <= 2100 and not pre and not suf.strip():
        return None   # une année ne « compte » pas
    return pre, n, dec, suf


def v_chiffre(v, rng):
    val = v.get("valeur", "")
    p = _parse_num(val)
    grille = bool(p) and p[2] == 0 and 2 <= p[1] <= 120
    size = (330 if grille else 400) if len(val) <= 4 else (280 if len(val) <= 7 else 210)
    if p:
        pre, n, dec, suf = p
        num = f'<span data-count="{n},0.15,1.5,{dec}" data-pre="{esc(pre)}" data-suf="{esc(suf)}">{esc(val)}</span>'
    else:
        num = f'<span data-pop="0.15" style="display:inline-block">{esc(val)}</span>'
    html_in = (f'<div style="position:absolute;left:0;right:0;top:110px;text-align:center">'
               f'<div class="impact kw" data-punch="1.65" style="font-size:{size}px;line-height:1;display:inline-block;'
               f'transform:scaleX(0.86);transform-origin:center">{num}</div></div>'
               f'<div class="lbl2" data-fade="0.8,0.4" style="position:absolute;left:40px;right:40px;top:{110 + size + 8}px;'
               f'text-align:center;font-size:42px">{esc(v.get("unite", "").upper())}</div>')
    svg = '<circle cx="0" cy="-90" r="260" class="halo" data-pulse="0.2,2.2,260"/>'
    if grille:
        n = int(p[1])
        cols = 18 if n > 36 else min(12, n)
        rows = math.ceil(n / cols)
        cell = 36
        x0, y0 = -(cols * cell) / 2 + 6, 395 - rows * cell
        for k in range(n):
            c, r = k % cols, k // cols
            t = 0.15 + 1.5 * eout_py(k / n)          # s'allument au rythme du compteur
            svg += (f'<rect x="{x0 + c * cell:.0f}" y="{y0 + r * cell:.0f}" width="24" height="24" rx="5" class="puce" '
                    f'data-fade="{t:.2f},0.15" data-twinkle2="{t + 0.3:.2f},{rng.uniform(1.4, 2.6):.2f},{rng.uniform(0, 1):.2f}"/>')
    else:
        svg += (f'<path d="M -330 330 L 330 330" class="trait" pathLength="1" data-draw="0.3,0.9"/>'
                f'<circle cx="-330" cy="330" r="9" fill="{BLEU_CLAIR}" data-pop="0.3"/>'
                f'<circle cx="330" cy="330" r="9" fill="{BLEU_CLAIR}" data-pop="1.15"/>'
                + _sparks(rng, 6, 300, 400, 1.4, 0, -90))
    return svg, html_in


def eout_py(x):
    """Même courbe que le compteur (ease-out cubique) : la grille suit le chiffre."""
    # inverse : pour la k-ième pastille, l'instant où le compteur atteint k
    return 1 - (1 - x) ** (1 / 3)


def v_flux(v, rng):
    a, b = v.get("de", {}), v.get("vers", {})
    path = "M -170 120 C -40 120, 40 -130, 170 -130"
    out = [f'<path d="{path}" class="lueur-trait" data-fade="0.6,0.5"/>',
           f'<path id="{{FID}}" d="{path}" class="tirets" data-dashrun="0.6,-40"/>']
    for k in range(5):
        out.append(f'<rect x="-11" y="-11" width="22" height="22" rx="5" fill="{BLEU_CLAIR}" class="paquet" '
                   f'data-flow="{{FID}},1.6,{k / 5:.2f},1.0"/>')
    for (x, y, nd, t) in ((-290, 150, a, 0.1), (290, -150, b, 0.35)):
        out.append(f'<circle cx="{x}" cy="{y}" r="122" class="noeud" pathLength="1" data-draw="{t},0.6"/>')
        out.append(f'<circle cx="{x}" cy="{y}" r="122" class="onde" data-pulse="{1.0 + (0.8 if x > 0 else 0)},1.6,122"/>')
        out.append(f'<g data-breathe="{t + 0.8:.2f},0.05,{1.6 + (0.3 if x > 0 else 0)}">{_icon(nd.get("icone"), 8.5, x, y, t + 0.2, 0.7)}</g>')
        out.append(_label(nd.get("label"), x, y + 190, 36, t + 0.5))
    out.append(_sparks(rng, 5, 250, 380, 1.2))
    return "".join(out)


def v_compare(v, rng):
    items = v.get("items", [])[:3]
    vals = [float(i.get("valeur", 1)) for i in items]
    mx = max(vals, default=1) or 1
    n = len(items)
    gap = 340 if n == 2 else 260
    xs = [(k - (n - 1) / 2) * gap for k in range(n)]
    base = 250
    hs = [max(60, 520 * vv / mx) for vv in vals]
    out = [f'<path d="M -400 {base} L 400 {base}" class="trait" pathLength="1" data-draw="0.05,0.6"/>']
    morph = n == 2 and vals[0] > vals[1]
    for k, (x, it, h) in enumerate(zip(xs, items, hs)):
        t = 0.2 + k * (1.3 if morph else 0.35)
        rack = "".join(f'<path d="M {x - 62} {base - 26 - r * 46} h 124" class="fin" data-fade="{t + 0.5:.2f},0.3"/>'
                       f'<circle cx="{x + 52}" cy="{base - 26 - r * 46}" r="5" fill="{BLEU_CLAIR}" '
                       f'data-twinkle2="{t + 0.6:.2f},{rng.uniform(0.6, 1.4):.2f},{rng.uniform(0, 1):.2f}"/>'
                       for r in range(int(h // 46)))
        if morph and k == 0:
            # le grand serveur se « compresse » vers la place du petit, en laissant son contour en pointillés
            out.append(f'<rect x="{x - 90}" y="{base - h}" width="180" height="{h}" rx="14" class="fantome" data-fade="1.3,0.4"/>')
            out.append(f'<g data-grow="{t},0.7"><g data-move="1.35,0.9,{xs[1] - x},0,1,{hs[1] / h:.3f}" data-dimto="1.35,0.9,0.0">'
                       f'<rect x="{x - 90}" y="{base - h}" width="180" height="{h}" rx="14" class="barre"/>{rack}</g></g>')
        elif morph and k == 1:
            out.append(f'<g data-fade="2.15,0.25"><rect x="{x - 90}" y="{base - h}" width="180" height="{h}" rx="14" class="barre vive"/>{rack}</g>')
            out.append(f'<rect x="{x - 90}" y="{base - h}" width="180" height="{h}" rx="14" class="onde-rect" data-pulse="2.2,1.6,0"/>')
        else:
            out.append(f'<g data-grow="{t},0.7"><rect x="{x - 90}" y="{base - h}" width="180" height="{h}" rx="14" class="barre"/>{rack}</g>')
        out.append(_label(it.get("label"), x, base + 70, 34, (2.1 if morph and k == 1 else t + 0.3)))
        if it.get("texte"):
            out.append(_label(it["texte"], x, base - h - 26, 34, t + 0.6, color=BLEU_CLAIR))
    if v.get("badge"):
        out.append(f'<g data-pop="{2.3 if morph else 1.2}"><rect x="-240" y="-380" width="480" height="86" rx="43" fill="{BLEU}"/>'
                   f'<text x="0" y="-322" text-anchor="middle" class="lbl" font-size="40" fill="#fff">{esc(v["badge"].upper())}</text></g>')
    return "".join(out)


def v_orbite(v, rng):
    stars = "".join(f'<circle cx="{rng.uniform(-430, 430):.0f}" cy="{rng.uniform(-380, 380):.0f}" r="{rng.uniform(1.5, 3.5):.1f}" fill="#fff" '
                    f'data-twinkle="{rng.uniform(0, 0.8):.2f},{rng.uniform(1, 2.5):.2f},{rng.uniform(0, 1):.2f}"/>' for _ in range(18))
    orb = "345,118,-16,0.14,0.62"
    sat = _icon(v.get("objet", "satellite"), 4.2, 0, 0, 0.9, 0.5, "ico petit")
    trail = "".join(f'<g data-orbit="345,118,-16,0.14,{0.62 - j * 0.011:.3f}" data-fade="0.9,0.3" data-maxop="{0.5 * (1 - j / 7):.2f}">'
                    f'<circle r="{9 - j}" fill="{BLEU_CLAIR}"/></g>' for j in range(1, 7))
    out = [stars, '<g transform="translate(0,40)">',
           '<circle r="215" class="atmo" data-fade="0.2,0.8"/>',
           '<circle r="175" class="planete" pathLength="1" data-draw="0.05,0.7"/>',
           '<ellipse rx="175" ry="62" class="fin" pathLength="1" data-draw="0.35,0.6"/>',
           '<ellipse rx="175" ry="130" class="fin" pathLength="1" data-draw="0.4,0.6"/>']
    for k in range(3):   # méridiens qui tournent : la planète pivote
        out.append(f'<ellipse rx="70" ry="175" class="fin" data-rxosc="0.45,175,4.5,{k / 3:.2f}"/>')
    out.append('<ellipse rx="345" ry="118" transform="rotate(-16)" class="tirets" data-dashrun="0.5,-25"/>')
    if v.get("soleil"):
        out.append(f'<line class="rayon" data-beam="{orb},300,-310,1.1"/>')
    out.append(trail + f'<g data-orbit="{orb}" data-fade="0.9,0.3"><g data-breathe="1.0,0.08,1.2">{sat}</g></g>')
    if v.get("soleil"):
        out.append(f'<g transform="translate(300,-310)" data-fade="0.6,0.4">'
                   f'<circle r="95" fill="url(#gsoleil)" data-breathe="0.6,0.1,1.8"/>'
                   f'<circle r="54" fill="{OR}"/>'
                   '<g data-spin="22,0,0">' + "".join(
                       f'<path d="M {math.cos(a) * 76:.0f} {math.sin(a) * 76:.0f} L {math.cos(a) * 110:.0f} {math.sin(a) * 110:.0f}" '
                       f'stroke="{OR}" stroke-width="10" stroke-linecap="round"/>'
                       for a in [k * math.pi / 4 for k in range(8)]) + '</g></g>')
    out.append('</g>')
    return "".join(out)


def v_tendance(v, rng):
    hausse = v.get("sens", "hausse") != "baisse"
    hs = [90, 150, 200, 280, 360, 470] if hausse else [470, 360, 280, 200, 150, 90]
    out = ['<path d="M -380 -330 L -380 290 L 400 290" class="trait" pathLength="1" data-draw="0.0,0.7"/>']
    for k in range(5):
        out.append(f'<path d="M -380 {290 - (k + 1) * 110} L 400 {290 - (k + 1) * 110}" class="grille-l" data-fade="{0.3 + k * 0.05:.2f},0.4"/>')
    for k, h in enumerate(hs):
        x = -300 + k * 125
        t = 0.15 + k * 0.13
        out.append(f'<g data-grow="{t:.2f},0.55"><g data-wobble="{t + 0.6:.2f},0.025,{1.6 + k * 0.17:.2f}">'
                   f'<rect x="{x - 42}" y="{280 - h}" width="84" height="{h}" rx="10" class="barre"/></g></g>')
        if hausse and k >= 3:
            for j in range(2):
                out.append(f'<text x="{x}" y="{270 - h}" text-anchor="middle" class="lbl" font-size="38" fill="{BLEU_CLAIR}" '
                           f'data-floatup="{1.2 + j * 0.7 + k * 0.2:.2f},1.4,90">+</text>')
    out.append('<rect x="-60" y="-330" width="120" height="620" fill="url(#gbalaye)" data-sweep="1.3,2.4,-420,420"/>')
    y0, y1 = (230, -280) if hausse else (-280, 230)
    out.append(f'<path d="M -340 {y0} L 330 {y1}" class="fleche" pathLength="1" data-draw="0.9,0.6"/>')
    ang = math.atan2(y1 - y0, 670)
    for s in (1, -1):
        a = ang + math.pi + s * 0.5
        out.append(f'<path d="M 330 {y1} l {math.cos(a) * 70:.0f} {math.sin(a) * 70:.0f}" class="fleche" pathLength="1" data-draw="1.45,0.2"/>')
    out.append(f'<circle cx="330" cy="{y1}" r="26" class="onde" data-pulse="1.6,1.2,26"/>')
    if v.get("label"):
        out.append(_label(v["label"], 0, 370, 38, 1.0))
    return "".join(out)


def v_etapes(v, rng):
    items = v.get("items", [])[:3]
    n = len(items)
    xs = [(k - (n - 1) / 2) * 300 for k in range(n)]
    out = []
    if n > 1:
        out.append(f'<path id="{{FID}}" d="M {xs[0]} 0 L {xs[-1]} 0" class="trait" pathLength="1" data-draw="0.1,1.2"/>')
        for k in range(3):
            out.append(f'<rect x="-9" y="-9" width="18" height="18" rx="4" fill="{BLEU_CLAIR}" class="paquet" '
                       f'data-flow="{{FID}},1.8,{k / 3:.2f},1.3"/>')
    for k, (x, it) in enumerate(zip(xs, items)):
        t = 0.15 + k * 0.45
        out.append(f'<circle cx="{x}" cy="0" r="112" class="noeud plein" data-pop="{t:.2f}"/>')
        out.append(f'<circle cx="{x}" cy="0" r="112" class="onde" data-pulse="{t + 0.4:.2f},1.8,112"/>')
        out.append(f'<g data-breathe="{t + 0.6:.2f},0.05,{1.8 + k * 0.2:.2f}">{_icon(it.get("icone"), 7.5, x, 0, t + 0.1, 0.5)}</g>')
        out.append(f'<text x="{x}" y="-150" text-anchor="middle" class="num-etape" font-size="56" data-fade="{t:.2f},0.3">{k + 1}</text>')
        out.append(_label(it.get("label"), x, 185, 32, t + 0.25))
    return "".join(out)


VISUELS = {"icone": v_icone, "chiffre": v_chiffre, "flux": v_flux, "compare": v_compare,
           "orbite": v_orbite, "tendance": v_tendance, "etapes": v_etapes}


def _texte(bloc, maxh, maxs, cls="txt"):
    words = style_impact.words_json(bloc.get("texte", ""), style_impact._mots_cles(bloc), auto_noms=True)
    return (f'<div class="impact {cls}" data-impact="{maxh}" data-max="{maxs}" data-lh="1.06" data-justify="0" '
            f'data-words="{words}"></div>')


def _hold(etape):
    return min(3.0, 1.35 + 0.024 * len(etape.get("texte", "")))


def _smooth(arr, sigma_s):
    """Lissage gaussien d'une trajectoire échantillonnée image par image (supprime les à-coups)."""
    sig = sigma_s * FPS
    k = np.arange(-int(3 * sig), int(3 * sig) + 1)
    g = np.exp(-0.5 * (k / sig) ** 2)
    g /= g.sum()
    pad = len(k) // 2
    a = np.concatenate([np.full(pad, arr[0]), arr, np.full(pad, arr[-1])])
    return np.convolve(a, g, mode="valid")


def _ease(u):
    u = np.clip(u, 0, 1)
    return u * u * u * (u * (u * 6 - 15) + 10)   # smootherstep


def _trajectoire(pts, arrive, holds, duree, overview):
    """Caméra (x, y, échelle, rotation) et avancée du stylo, pour chaque image, puis lissées."""
    n = int(duree * FPS) + 2
    t = np.arange(n) / FPS
    X, Y, S, R = (np.zeros(n) for _ in range(4))
    last = len(pts) - 1
    segs = []   # (t0, t1, A=(x,y,s), B=(x,y,s), type, indice)
    for i, (x, y) in enumerate(pts):
        a, d = arrive[i], arrive[i] + holds[i]
        s0, s1 = (1.32, 1.0) if i == 0 else (1.0, 1.04)
        segs.append((a, d, (x - 40, y, s0), (x + 40, y, s1), "hold", i))
        if i < last:
            nxt = (pts[i + 1][0] - 40, pts[i + 1][1], 1.0)
            if overview and i == last - 1:
                ov = overview
                t1, t2 = d + OVERVIEW_IN, d + OVERVIEW_IN + OVERVIEW_HOLD
                segs.append((d, t1, (x + 40, y, s1), (ov["x"], ov["y"], ov["s"]), "zoom", i))
                segs.append((t1, t2, (ov["x"], ov["y"], ov["s"]), (ov["x"] + 60, ov["y"], ov["s"] * 1.06), "hold", -2))
                segs.append((t2, arrive[i + 1], (ov["x"] + 60, ov["y"], ov["s"] * 1.06), nxt, "zoom", i))
            else:
                segs.append((d, arrive[i + 1], (x + 40, y, s1), nxt, "move", i))
    for (t0, t1, A, B, kind, idx) in segs:
        m = (t >= t0) & (t <= t1 + 1e-9)
        u = (t[m] - t0) / max(t1 - t0, 1e-6)
        if kind == "hold":
            e = 1 - (1 - u) ** 2 if idx == 0 else u          # l'accroche recule en douceur
            X[m] = A[0] + (B[0] - A[0]) * u
            Y[m] = A[1] + (B[1] - A[1]) * u
            S[m] = A[2] + (B[2] - A[2]) * e
            R[m] = (overview or {}).get("r", 0) if idx == -2 else 0
            continue
        e = _ease(u)
        S[m] = np.exp(np.log(A[2]) + (np.log(B[2]) - np.log(A[2])) * e)   # zoom exponentiel : vitesse perçue régulière
        if kind == "zoom":
            # la position suit l'inverse de l'échelle : le point visé glisse naturellement vers le centre
            k = (1 / S[m] - 1 / A[2]) / (1 / B[2] - 1 / A[2])
            X[m] = A[0] + (B[0] - A[0]) * k
            Y[m] = A[1] + (B[1] - A[1]) * k
            rov = (overview or {}).get("r", 0)
            R[m] = rov * e if B[2] < A[2] else rov * (1 - e)   # la caméra pivote en reculant, se redresse en plongeant
        else:
            X[m] = A[0] + (B[0] - A[0]) * e
            Y[m] = A[1] + (B[1] - A[1]) * e
            S[m] = S[m] - 0.16 * np.sin(np.pi * u)
            R[m] = (1.6 if idx % 2 == 0 else -1.6) * np.sin(np.pi * u)
    m = t > arrive[-1] + holds[-1]
    X[m], Y[m], S[m] = X[~m][-1], Y[~m][-1], S[~m][-1]
    X, Y, R = _smooth(X, 0.11), _smooth(Y, 0.11), _smooth(R, 0.14)
    S = np.exp(_smooth(np.log(np.maximum(S, 0.02)), 0.11))
    # stylo : n = indice de nœud (−1 : départ du fil), lent pendant le maintien, rapide pendant le trajet
    keys = [(0.3, -1.0), (arrive[0] + 1.0, 0.0)]
    for i in range(1, len(pts)):
        keys += [(arrive[i - 1] + holds[i - 1], i - 1 + 0.12), (arrive[i] + 0.05, float(i))]
    kt, kn = zip(*keys)
    P = _smooth(np.interp(t, kt, kn), 0.12)
    v = np.hypot(np.gradient(X), np.gradient(Y) * 0.5) * S          # vitesse à l'écran (px / image)
    return {"x": X.round(2).tolist(), "y": Y.round(2).tolist(), "s": S.round(4).tolist(), "r": R.round(3).tolist(),
            "pen": P.round(4).tolist(), "v": v.round(2).tolist()}


VOIX_DECALAGE = {"accroche": 0.25, "etape": -0.35, "fin": 0.1}  # départ de la voix par rapport à l'arrivée de la caméra


def voix_off(post, cfg, dossier):
    """Voix off ElevenLabs du Reel. Renvoie ({indice de bloc: (wav, durée, rôle, texte)}, statut).
    Bloc 0 = accroche, 1..n = étapes, n+1 = fin. Tout ou rien : si une réplique échoue, Reel sans voix."""
    from . import voix as moteur
    el = cfg.get("elevenlabs") or {}
    roles = el.get("voix") or {}
    m = post.get("motion") or {}
    if not el.get("reels") or m.get("voix_off") is False:
        return {}, "voix off désactivée"
    if not roles.get("narrateur"):
        return {}, "aucune voix de narrateur dans config.json"
    if not os.environ.get("ELEVENLABS_API_KEY"):
        return {}, "secret ELEVENLABS_API_KEY absent"
    blocs = [m.get("accroche", {})] + m.get("etapes", [])[:7] + [m.get("fin", {})]
    champ = "voix" if any((b.get("voix") or "").strip() for b in blocs) else "texte"
    lignes = [(i, b[champ].strip(), b.get("role") if roles.get(b.get("role")) else "narrateur")
              for i, b in enumerate(blocs) if (b.get(champ) or "").strip()]
    total = sum(len(t) for _, t, _ in lignes)
    if total > el.get("max_caracteres_reel", 800):
        return {}, f"texte de voix off trop long ({total} caractères)"
    vitesse = 1 / float(el.get("vitesse_reels", 1.0))
    out = {}
    for i, texte, role in lignes:
        wav = os.path.join(dossier, f"voix_{i}.wav")
        try:
            d = moteur.synth_elevenlabs(texte, wav, roles[role], el.get("modele", "eleven_multilingual_v2"),
                                        vitesse, (el.get("reglages") or {}).get(role))
        except Exception as e:
            return {}, f"ElevenLabs a échoué ({str(e)[:160]}) : Reel sans voix"
        out[i] = (wav, d, role, texte)
    return out, f"ElevenLabs, {len(out)} répliques, {total} caractères"


def build(post, cfg, vo=None):
    m = post["motion"]
    etapes = m.get("etapes", [])[:7]
    rng = random.Random(post.get("slug", "x"))
    pts = [(i * DX, WAVE[i % len(WAVE)]) for i in range(len(etapes) + 2)]
    holds = [HOOK_HOLD] + [_hold(e) for e in etapes] + [FIN_HOLD]
    vo = vo or {}
    dern = len(holds) - 1
    decal = lambda i: VOIX_DECALAGE["accroche" if i == 0 else "fin" if i == dern else "etape"]
    for i, (_, dv, _, _) in vo.items():   # chaque plan dure au moins le temps de sa phrase
        holds[i] = max(holds[i], decal(i) + dv + (1.4 if i == dern else 0.05))
    overview = None
    if len(etapes) >= 3:
        span = pts[-1][0] - pts[0][0]
        # plan large pivoté d'un quart de tour : le parcours horizontal remplit l'écran vertical
        overview = {"x": span / 2, "y": 200, "s": min(0.92 * H / (span + 1300), 0.4), "r": -90}
    moves = [MOVE] * (len(pts) - 1)
    if overview:
        moves[-1] = OVERVIEW_IN + OVERVIEW_HOLD + OVERVIEW_OUT
    arrive, t = [], 0.0
    temps = (cfg.get("musique_reels") or {}).get("temps")   # durée d'un temps de la musique : arrivées calées sur le rythme
    if temps and vo:
        temps = temps / 2     # avec voix off : calage au demi-temps, pour ne pas laisser de blancs
    for i, h in enumerate(holds):
        arrive.append(t)
        t += h + (moves[i] if i < len(moves) else 0)
        if temps:
            ph = (cfg.get("musique_reels") or {}).get("phase", 0.0)
            t = ph + math.ceil((t - ph) / temps - 0.15) * temps
    holds = [arrive[i + 1] - moves[i] - arrive[i] for i in range(len(arrive) - 1)] + [holds[-1]]
    duree = arrive[-1] + holds[-1]
    traj = _trajectoire(pts, arrive, holds, duree, overview)

    nodes = [(x, y + NODE_Y) for x, y in pts]
    d = f"M {nodes[0][0] - 380} {nodes[0][1]} L {nodes[0][0]} {nodes[0][1]}"
    for k in range(1, len(nodes)):
        (x0, y0), (x1, y1) = nodes[k - 1], nodes[k]
        bump = 190 if k % 2 else -150
        d += f" C {x0 + 470} {y0 + bump}, {x1 - 470} {y1 - bump}, {x1} {y1}"

    beats, events = [], [(0.0, "impact")]
    for i, (x, y) in enumerate(pts):
        depart = arrive[i] + holds[i]
        if i == 0:
            hook = m.get("accroche", {})
            fond = ""
            if hook.get("icone"):
                fond = (f'<svg class="vis" viewBox="-450 -400 900 800" style="left:-450px;top:-480px">'
                        f'<g data-spin="6,0,0"><g opacity="0.22">{_icon(hook["icone"], 30, 0, 0, 0.1, 1.6, "ico")}</g></g>'
                        + "".join(f'<circle r="380" class="onde" data-pulse="{0.2 + k * 0.7:.1f},2.1,380"/>' for k in range(3))
                        + '</svg>')
            inner = (fond + f'<div class="bloc" style="top:-560px;height:900px;align-items:center">'
                     f'{_texte(hook, 820, 230, "txt hook")}</div>')
            nmots = len(json.loads(html.unescape(style_impact.words_json(hook.get("texte", ""), style_impact._mots_cles(hook)))))
            events += [(0.1 + k * 0.16 / TEMPO, "tick") for k in range(nmots)]
        elif i == len(pts) - 1:
            fin = m.get("fin", {})
            k9 = 7.5
            inner = (f'<div class="bloc" style="top:-780px;height:400px">{_texte(fin, 400, 170) if fin.get("texte") else ""}</div>'
                     f'<svg class="vis" viewBox="-450 -400 900 800" style="left:-450px;top:-310px">'
                     f'<circle cx="0" cy="40" r="230" class="halo" data-pulse="1.2,2.0,230"/>'
                     f'<g transform="translate({-50 * k9},{-50 * k9 + 40}) scale({k9})">'
                     f'<path d="{render.LOGO_ARC}" class="logo" pathLength="1" data-draw="0.3,1.0"/>'
                     f'<circle cx="64.1" cy="64.1" r="6.5" fill="{BLEU}" data-pop="1.25"/></g>'
                     + _sparks(rng, 7, 220, 330, 1.4, 0, 40) +
                     '</svg>'
                     f'<div class="lbl2" data-fade="1.5,0.5" style="position:absolute;left:-460px;width:920px;top:335px;text-align:center;font-size:52px">{esc(cfg.get("handle", ""))}</div>'
                     f'<div class="lbl2" data-fade="1.8,0.5" style="position:absolute;left:-460px;width:920px;top:405px;text-align:center;font-size:30px;color:{BLEU_CLAIR};letter-spacing:4px">{esc(cfg.get("slogan_reels", "ABONNE-TOI POUR COMPRENDRE LA TECH"))}</div>')
            events += [(arrive[i] - 0.5 + 1.25 / TEMPO, "chime")]
        else:
            e = etapes[i - 1]
            v = e.get("visuel") or {"type": "icone", "icone": "etincelles"}
            res = VISUELS.get(v.get("type"), v_icone)(v, rng)
            svg_in, html_in = res if isinstance(res, tuple) else (res, "")
            svg_in = svg_in.replace("{FID}", f"flux{i}")
            inner = (f'<div class="bloc" style="top:-780px;height:400px">{_texte(e, 400, 150)}</div>'
                     f'<svg class="vis" viewBox="-450 -400 900 800" style="left:-450px;top:-310px">{svg_in}'
                     f'<path d="M 0 452 L 0 384" class="trait" pathLength="1" data-draw="0,0.3"/></svg>'
                     f'<div class="vishtml" style="left:-450px;top:-310px">{html_in}</div>')
            ta = arrive[i] - 0.5
            lt = lambda x: ta + x / TEMPO
            events += [(lt(1.0), "softpop")]
            if v.get("type") == "chiffre":
                events += [(lt(1.65), "pop")]
            if v.get("type") == "compare" and len(v.get("items", [])) == 2:
                events += [(lt(1.35), "whoosh"), (lt(2.3), "pop")]
        if i > 0:
            events.append((arrive[i] - moves[i - 1] * 0.6, "swell"))
        t_anim = arrive[i] - (0.5 if i else 0)     # le texte monte pendant l'arrivée de la caméra
        t_exit = depart + 0.05 if i < len(pts) - 1 else 1e9
        node = (f'<circle cx="{x}" cy="{y + NODE_Y}" r="16" class="nodept" data-popabs="{arrive[i] + (1.0 if i == 0 else 0.02):.2f}"/>'
                f'<circle cx="{x}" cy="{y + NODE_Y}" r="16" class="onde" data-pulseabs="{arrive[i] + 0.05:.2f},1.6,16"/>')
        beats.append((f'<div class="beat" data-t0="{t_anim:.3f}" data-t1="{t_exit:.3f}" style="left:{x}px;top:{y}px">{inner}</div>', node))
    comete = None
    if overview:
        t_ov = arrive[-2] + holds[-2]
        events += [(t_ov + 0.25, "boom")]
        comete = [t_ov + OVERVIEW_IN * 0.55, t_ov + OVERVIEW_IN + OVERVIEW_HOLD]

    minx, maxx = -1400, pts[-1][0] + 1400
    miny, maxy = -1700, 1900
    grid = (f'<svg class="grille" style="left:{minx}px;top:{miny}px" width="{maxx - minx}" height="{maxy - miny}">'
            f'<defs><pattern id="pt" width="64" height="64" patternUnits="userSpaceOnUse">'
            f'<circle cx="2" cy="2" r="2" fill="#1E4068"/></pattern></defs>'
            f'<rect width="100%" height="100%" fill="url(#pt)"/></svg>')
    fil = (f'<svg class="filsvg" style="left:{minx}px;top:{miny}px" width="{maxx - minx}" height="{maxy - miny}" '
           f'viewBox="{minx} {miny} {maxx - minx} {maxy - miny}">'
           f'<path d="{d}" class="fil-fond"/><path id="fil" d="{d}" class="fil"/>'
           + "".join(nd for _, nd in beats)
           + '<circle id="penhalo" r="40" fill="url(#halo)"/><circle id="pen" r="13" fill="#fff"/>'
           + "".join(f'<circle class="comete" r="{14 - k * 2}" fill="#fff" opacity="{1 - k * 0.18:.2f}" style="display:none"/>' for k in range(5))
           + '</svg>')
    bokeh = "".join(
        f'<div class="bokeh" data-bx="{rng.uniform(0, W + 600):.0f}" data-by="{rng.uniform(80, H - 80):.0f}" '
        f'data-bp="{rng.uniform(1.4, 2.1):.2f}" style="width:{sz:.0f}px;height:{sz:.0f}px;filter:blur({sz / 5:.0f}px);'
        f'opacity:{rng.uniform(0.15, 0.4):.2f}"></div>'
        for sz in [rng.uniform(14, 70) for _ in range(12)])
    defs = (f'<svg width="0" height="0" style="position:absolute"><defs>'
            f'<filter id="mb" x="-5%" y="0" width="110%" height="100%"><feGaussianBlur id="mbg" stdDeviation="0 0"/></filter>'
            f'<radialGradient id="halo"><stop offset="0" stop-color="{BLEU_CLAIR}" stop-opacity="0.9"/><stop offset="1" stop-color="{BLEU}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="gsoleil"><stop offset="0" stop-color="{OR}" stop-opacity="0.7"/><stop offset="1" stop-color="{OR}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="gbalaye" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset="0.5" stop-color="#fff" stop-opacity="0.22"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'</defs></svg>')
    body = (f'<div class="reel">{defs}<div class="loin" id="loin"></div><div class="nebuleuse" id="neb"></div>'
            f'<div id="vue"><div id="world">{grid}{fil}' + "".join(b for b, _ in beats) + '</div></div>'
            f'<div id="lueurstylo"></div><div id="bokeh">{bokeh}</div><div class="vignette"></div></div>')
    ovwin = [arrive[-2] + holds[-2], arrive[-1]] if overview else None
    data = {"traj": traj, "nodes": nodes, "duree": duree, "fps": FPS, "comete": comete, "ovwin": ovwin, "tempo": TEMPO}
    voices = [(max(0.0, arrive[i] + decal(i)), wav, i) for i, (wav, _, _, _) in sorted(vo.items())]
    return body, data, duree, events, voices


CSS = f"""
body{{margin:0;background:#000}}
.reel{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:#000;--sx:0}}
.loin{{position:absolute;inset:0;background-image:radial-gradient(circle at 20px 30px,rgba(160,200,255,0.55) 1.4px,transparent 2px),
  radial-gradient(circle at 140px 110px,rgba(255,255,255,0.35) 1px,transparent 1.6px),radial-gradient(circle at 75px 190px,rgba(120,170,255,0.4) 1.2px,transparent 1.8px);
  background-size:230px 230px,170px 170px,310px 310px}}
.nebuleuse{{position:absolute;inset:-400px;background:radial-gradient(30% 22% at 30% 40%,rgba(40,90,190,0.22),transparent 70%),
  radial-gradient(26% 20% at 75% 62%,rgba(70,40,170,0.16),transparent 70%),radial-gradient(40% 30% at 50% 48%,rgba(30,80,160,0.18),transparent 70%)}}
#vue{{position:absolute;inset:0}}
#world{{position:absolute;left:0;top:0;transform-origin:0 0}}
#lueurstylo{{position:absolute;width:900px;height:900px;margin:-450px 0 0 -450px;border-radius:50%;
  background:radial-gradient(circle,rgba(61,139,255,0.20),rgba(61,139,255,0) 60%);pointer-events:none}}
.bokeh{{position:absolute;left:0;top:0;border-radius:50%;background:radial-gradient(circle,{BLEU_CLAIR},rgba(61,139,255,0) 70%)}}
.vignette{{position:absolute;inset:0;background:radial-gradient(120% 80% at 50% 50%,rgba(0,0,0,0) 55%,rgba(0,0,0,0.8) 100%);pointer-events:none}}
.grille,.filsvg{{position:absolute;overflow:visible}}
.beat{{position:absolute;width:0;height:0}}
.bloc{{position:absolute;left:-460px;width:920px;display:flex;align-items:flex-end;justify-content:center}}
.bloc .txt{{width:920px}}
.vis{{position:absolute;width:900px;height:800px;overflow:visible}}
.vishtml{{position:absolute;width:900px;height:800px}}
.fil{{fill:none;stroke:{BLEU};stroke-width:7;stroke-linecap:round;filter:drop-shadow(0 0 12px rgba(61,139,255,0.9))}}
.fil-fond{{fill:none;stroke:rgba(61,139,255,0.12);stroke-width:3;stroke-dasharray:6 14}}
.nodept{{fill:#000;stroke:{BLEU_CLAIR};stroke-width:6;transform-box:fill-box;transform-origin:center}}
.trait{{fill:none;stroke:rgba(255,255,255,0.45);stroke-width:4;stroke-linecap:round}}
.lueur-trait{{fill:none;stroke:rgba(61,139,255,0.35);stroke-width:22;stroke-linecap:round;filter:blur(8px)}}
.fin{{fill:none;stroke:rgba(125,187,255,0.45);stroke-width:3}}
.grille-l{{stroke:rgba(125,187,255,0.12);stroke-width:2}}
.anneau{{fill:none;stroke:rgba(125,187,255,0.35);stroke-width:3;stroke-dasharray:4 22;stroke-linecap:round}}
.anneau.fin2{{stroke:rgba(255,255,255,0.22);stroke-dasharray:40 18}}
.disque{{fill:rgba(61,139,255,0.07)}}
.tirets{{fill:none;stroke:{BLEU_CLAIR};stroke-width:5;stroke-dasharray:18 14;stroke-linecap:round}}
.onde{{fill:none;stroke:{BLEU};stroke-width:4}}
.onde-rect{{fill:none;stroke:{BLEU_CLAIR};stroke-width:4;transform-box:fill-box;transform-origin:center}}
.halo{{fill:rgba(61,139,255,0.10);stroke:none}}
.noeud{{fill:rgba(61,139,255,0.10);stroke:{BLEU_CLAIR};stroke-width:5}}
.noeud.plein{{fill:#06101E}}
.planete{{fill:rgba(61,139,255,0.12);stroke:{BLEU_CLAIR};stroke-width:5}}
.atmo{{fill:rgba(61,139,255,0.12);filter:blur(16px)}}
.barre{{fill:rgba(61,139,255,0.25);stroke:{BLEU_CLAIR};stroke-width:5}}
.barre.vive{{fill:rgba(61,139,255,0.45);stroke:#fff}}
.fantome{{fill:none;stroke:rgba(125,187,255,0.5);stroke-width:4;stroke-dasharray:14 12}}
.puce{{fill:{BLEU};stroke:{BLEU_CLAIR};stroke-width:2}}
.paquet{{filter:drop-shadow(0 0 10px rgba(125,187,255,0.9))}}
.flux-in{{stroke:{BLEU_CLAIR};stroke-width:4;stroke-linecap:round}}
.fleche{{fill:none;stroke:#fff;stroke-width:12;stroke-linecap:round}}
.rayon{{stroke:{OR};stroke-width:5;stroke-dasharray:10 14;stroke-linecap:round}}
.logo{{fill:none;stroke:#fff;stroke-width:5;stroke-linecap:round;filter:drop-shadow(0 0 3px rgba(125,187,255,0.9))}}
.ico path,.ico circle,.ico rect,.ico ellipse,.ico line,.ico polyline{{stroke:{BLEU_CLAIR};stroke-width:1.15;fill:none}}
.ico.petit path,.ico.petit circle,.ico.petit rect{{stroke:#fff;stroke-width:1.6}}
.ico{{filter:drop-shadow(0 0 14px rgba(61,139,255,0.7))}}
.lbl{{font-family:'Montserrat',sans-serif;font-weight:900;letter-spacing:1px}}
.lbl2{{font-family:'Montserrat',sans-serif;font-weight:900;color:#fff;letter-spacing:1px}}
.num-etape{{font-family:'Anton',sans-serif;fill:{BLEU_CLAIR}}}
[data-pop],[data-popabs],[data-grow],[data-breathe],[data-flip],[data-move],[data-wobble]{{transform-box:fill-box;transform-origin:center}}
[data-grow],[data-move],[data-wobble]{{transform-origin:center bottom}}
.impact .l{{perspective:700px}}
.impact .l span span{{display:inline-block}}
.kw{{background-position:calc(var(--sx) * 1px) 0,0 0}}
"""

JS = r"""
const D = window.__DATA, T = D.traj;
const eout = x => 1 - Math.pow(1 - x, 3);
const back = x => { const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const cl = x => Math.max(0, Math.min(1, x));
let READY = false, FIL, FILLEN, NODELEN = [], ANIM = [], BEATS = [], BOKEH = [], COMETS = [];

function init() {
  FIL = document.getElementById('fil');
  FILLEN = FIL.getTotalLength();
  const N = 4000, smp = [];
  for (let k = 0; k <= N; k++) { const p = FIL.getPointAtLength(FILLEN * k / N); smp.push([p.x, p.y, FILLEN * k / N]); }
  NODELEN = D.nodes.map(([x, y]) => { let b = 0, bd = 1e18; for (const s of smp) { const d = (s[0] - x) ** 2 + (s[1] - y) ** 2; if (d < bd) { bd = d; b = s[2]; } } return b; });
  FIL.style.strokeDasharray = FILLEN + ' ' + FILLEN;
  document.querySelectorAll('.beat').forEach((b, bi) => {
    const t0 = parseFloat(b.dataset.t0);
    BEATS.push([b, t0, parseFloat(b.dataset.t1), b.querySelector('.bloc'), [...b.querySelectorAll('.vis,.vishtml')]]);
    const hook = bi === 0;
    b.querySelectorAll('.impact[data-words] .l > span > span').forEach((w, k) => {
      w.dataset.rise = (hook ? 0.15 + k * 0.16 : 0.12 + k * 0.07).toFixed(3); if (hook) w.dataset.slam = 1; });
    b.querySelectorAll('[data-draw],[data-fade],[data-pop],[data-rise],[data-spin],[data-flow],[data-count],[data-grow],[data-pulse],[data-orbit],[data-twinkle],[data-twinkle2],[data-breathe],[data-flip],[data-move],[data-dimto],[data-stream],[data-dashrun],[data-rxosc],[data-beam],[data-sweep],[data-floatup],[data-wobble],[data-punch]')
      .forEach(el => ANIM.push([el, t0]));
  });
  document.querySelectorAll('[data-popabs],[data-pulseabs]').forEach(el => ANIM.push([el, 0]));
  ANIM.forEach(([el]) => { if (el.hasAttribute('pathLength') && el.dataset.draw) el.style.strokeDasharray = '1 1'; });
  BOKEH = [...document.querySelectorAll('.bokeh')];
  COMETS = [...document.querySelectorAll('.comete')];
  READY = true;
}

function nodeLen(n) {
  if (n <= -1) return 0;
  if (n < 0) return NODELEN[0] * (1 + n);
  const i = Math.min(Math.floor(n), NODELEN.length - 1), f = n - i;
  return i >= NODELEN.length - 1 ? NODELEN[NODELEN.length - 1] : NODELEN[i] + (NODELEN[i + 1] - NODELEN[i]) * f;
}
function nums(s) { return s.split(',').map(parseFloat); }
function fmt(n, dec) { return n.toLocaleString('fr-FR', { minimumFractionDigits: dec, maximumFractionDigits: dec }).replace(/ /g, ' '); }

window.setT = (t) => {
  if (!READY) init();
  const f = Math.min(Math.round(t * D.fps), T.x.length - 1);
  const cx = T.x[f], cy = T.y[f], s = T.s[f], r = T.r[f];
  document.getElementById('world').style.transform = `translate(540px, 960px) rotate(${r}deg) scale(${s}) translate(${-cx}px, ${-cy}px)`;
  // flou de vitesse horizontal
  const v = T.v[f], vue = document.getElementById('vue');
  if (v > 6) { document.getElementById('mbg').setAttribute('stdDeviation', `${Math.min(v * 0.22, 16).toFixed(1)} 0`); vue.style.filter = 'url(#mb)'; }
  else vue.style.filter = 'none';
  // profondeur : étoiles lointaines et nébuleuse lentes, particules du premier plan rapides
  document.getElementById('loin').style.backgroundPosition = [0.18, 0.26, 0.12].map(k => `${-cx * s * k}px ${-cy * s * k}px`).join(',');
  document.getElementById('neb').style.transform = `translate(${-cx * s * 0.06 % 800}px, ${-cy * s * 0.06}px) scale(${0.9 + 0.1 * s})`;
  for (const b of BOKEH) { const p = parseFloat(b.dataset.bp), span = 1080 + 600;
    const x = ((parseFloat(b.dataset.bx) - cx * s * p) % span + span) % span - 300;
    b.style.transform = `translate(${x}px, ${parseFloat(b.dataset.by) + 30 * Math.sin(t * 0.7 + p * 3)}px)`; }
  document.querySelector('.reel').style.setProperty('--sx', (t * 70).toFixed(1));
  // fil + stylo
  const l = nodeLen(T.pen[f]);
  FIL.style.strokeDashoffset = FILLEN - l;
  FIL.style.strokeWidth = 7 / Math.min(1, s * 1.7);   // le fil reste bien visible en plan large
  const p = FIL.getPointAtLength(Math.max(l, 0.01));
  for (const id of ['pen', 'penhalo']) { const e = document.getElementById(id); e.setAttribute('cx', p.x); e.setAttribute('cy', p.y); }
  document.getElementById('penhalo').setAttribute('r', 34 + 8 * Math.sin(t * 6));
  const ra = r * Math.PI / 180;
  const sx = 540 + ((p.x - cx) * Math.cos(ra) - (p.y - cy) * Math.sin(ra)) * s;
  const sy = 960 + ((p.x - cx) * Math.sin(ra) + (p.y - cy) * Math.cos(ra)) * s;
  const lz = document.getElementById('lueurstylo'); lz.style.left = sx + 'px'; lz.style.top = sy + 'px';
  // comète qui parcourt tout le fil pendant le plan large
  if (D.comete) { const [a, b] = D.comete; const u = (t - a) / (b - a);
    COMETS.forEach((c, k) => { const uu = cl(u - k * 0.015); const on = u > 0 && u < 1.02;
      const q = FIL.getPointAtLength(eout(uu) * l); c.setAttribute('cx', q.x); c.setAttribute('cy', q.y);
      c.style.display = on ? '' : 'none'; c.setAttribute('r', (14 - k * 2) * 0.45 / Math.max(s, 0.15)); }); }
  // sortie des étapes : le texte s'envole, le schéma reste en veilleuse (visible dans le plan large)
  let ov = 0;   // plan large : les schémas se rallument
  if (D.ovwin) { const [a, b] = D.ovwin; ov = Math.min(cl((t - a) / 0.8), cl((b - t) / 0.8)); }
  for (const [b, t0, t1, bloc, vis] of BEATS) {
    const u = eout(cl((t - t1) / 0.35)) * (1 - ov);
    if (bloc) { bloc.style.opacity = 1 - u; bloc.style.transform = `translateY(${-50 * u}px)`; bloc.style.filter = u > 0.01 ? `blur(${8 * u}px)` : 'none'; }
    vis.forEach(e => { e.style.opacity = 1 - 0.4 * u; });
  }
  for (const [el, t0] of ANIM) {
    const ds = el.dataset, tau = (t - t0) * (t0 > 0 || el.closest('.beat') ? (D.tempo || 1) : 1);
    let op = null;
    if (ds.draw) { const [a, d] = nums(ds.draw); el.style.strokeDashoffset = 1 - eout(cl((tau - a) / d)); }
    if (ds.fade) { const [a, d] = nums(ds.fade); op = eout(cl((tau - a) / d)) * (ds.maxop ? parseFloat(ds.maxop) : 1); }
    if (ds.pop) { const a = parseFloat(ds.pop); const u = cl((tau - a) / 0.45); op = u > 0 ? 1 : 0; el.style.transform = `scale(${u > 0 ? back(u) : 0})`; }
    if (ds.popabs) { const a = parseFloat(ds.popabs); const u = cl((t - a) / 0.4); el.style.transform = `scale(${u > 0 ? back(u) : 0})`; }
    if (ds.rise) { const a = parseFloat(ds.rise); const u = eout(cl((tau - a) / (ds.slam ? 0.3 : 0.42)));
      op = u; el.style.filter = u < 0.99 ? `blur(${(1 - u) * 7}px)` : 'none';
      el.style.transform = ds.slam ? `scale(${1 + 0.7 * (1 - u)})` : `translateY(${(1 - u) * 0.55}em) rotateX(${(1 - u) * 75}deg)`; }
    if (ds.grow) { const [a, d] = nums(ds.grow); const u = cl((tau - a) / d); el.style.transform = `scaleY(${u > 0 ? back(u) : 0})`; op = u > 0 ? 1 : 0; }
    if (ds.spin) { const [vv, x, y] = nums(ds.spin); el.setAttribute('transform', `rotate(${tau * vv} ${x} ${y})`); }
    if (ds.pulse || ds.pulseabs) { const [a, per, r0] = nums(ds.pulse || ds.pulseabs); const tt = ds.pulseabs ? t : tau;
      const u = tt < a ? 0 : ((tt - a) % per) / per; op = tt < a ? 0 : 0.7 * (1 - u);
      if (el.tagName === 'circle') el.setAttribute('r', r0 * (1 + 0.25 * eout(u))); else el.style.transform = `scale(${1 + 0.12 * eout(u)})`; }
    if (ds.orbit) { const [rx, ry, rot, vv, ph] = nums(ds.orbit); const a = 2 * Math.PI * (ph + tau * vv); const x = rx * Math.cos(a), y = ry * Math.sin(a);
      const rr = rot * Math.PI / 180; const X = x * Math.cos(rr) - y * Math.sin(rr), Y = x * Math.sin(rr) + y * Math.cos(rr);
      el.setAttribute('transform', `translate(${X} ${Y})`);
      if (rx !== ry && op !== null && Math.sin(a) < -0.25 && Math.abs(X) < 175) op *= 0.2; }
    if (ds.twinkle || ds.twinkle2) { const [a, per, ph] = nums(ds.twinkle || ds.twinkle2);
      const w = 0.5 + 0.5 * Math.sin(2 * Math.PI * ((tau - a) / per + ph));
      if (ds.twinkle) { const u = cl((tau - a) / 0.3); op = u * (0.15 + 0.85 * Math.pow(w, 3)); el.style.transformBox = 'fill-box'; el.style.transformOrigin = 'center'; el.style.transform = `scale(${0.6 + 0.6 * w})`; }
      else if (tau > a) { op = (op === null ? 1 : op) * (0.55 + 0.45 * w); } }
    if (ds.breathe) { const [a, amp, per] = nums(ds.breathe); const w = tau > a ? Math.sin(2 * Math.PI * (tau - a) / per) : 0; el.style.transform = `scale(${1 + amp * w})`; }
    if (ds.wobble) { const [a, amp, per] = nums(ds.wobble); const w = tau > a ? Math.sin(2 * Math.PI * (tau - a) / per) : 0; el.style.transform = `scaleY(${1 + amp * w})`; }
    if (ds.flip) { const [a, per] = nums(ds.flip); const w = tau > a ? Math.cos(2 * Math.PI * (tau - a) / per) : 1; el.style.transform = `scaleX(${w}) rotate(${tau > a ? 6 * Math.sin(3 * (tau - a)) : 0}deg)`; }
    if (ds.move) { const [a, d, dx, dy, sxx, syy] = nums(ds.move); const u = eout(cl((tau - a) / d));
      el.style.transform = `translate(${dx * u}px, ${dy * u}px) scale(${1 + (sxx - 1) * u}, ${1 + (syy - 1) * u})`; }
    if (ds.dimto) { const [a, d, to] = nums(ds.dimto); const u = cl((tau - a - d * 0.6) / (d * 0.4)); op = 1 - (1 - to) * u; }
    if (ds.stream) { const [ang, per, ph, a] = nums(ds.stream); if (tau < a) op = 0; else {
      const u = (((tau - a) / per + ph) % 1); const r1 = 460 - 210 * u, r2 = r1 + 40;
      el.setAttribute('x1', r1 * Math.cos(ang)); el.setAttribute('y1', r1 * Math.sin(ang)); el.setAttribute('x2', r2 * Math.cos(ang)); el.setAttribute('y2', r2 * Math.sin(ang));
      op = Math.sin(Math.PI * u) * 0.8; } }
    if (ds.dashrun) { const [a, vv] = nums(ds.dashrun); op = cl((tau - a) / 0.4); el.style.strokeDashoffset = tau * vv; }
    if (ds.rxosc) { const [a, amp, per, ph] = nums(ds.rxosc); el.setAttribute('rx', Math.abs(amp * Math.cos(2 * Math.PI * (tau / per + ph)))); op = cl((tau - a) / 0.5); }
    if (ds.beam) { const [rx, ry, rot, vv, ph, sx2, sy2, a] = nums(ds.beam); const an = 2 * Math.PI * (ph + tau * vv);
      const x = rx * Math.cos(an), y = ry * Math.sin(an), rr = rot * Math.PI / 180;
      el.setAttribute('x1', sx2); el.setAttribute('y1', sy2); el.setAttribute('x2', x * Math.cos(rr) - y * Math.sin(rr)); el.setAttribute('y2', x * Math.sin(rr) + y * Math.cos(rr));
      el.style.strokeDashoffset = -tau * 60; op = tau < a ? 0 : (Math.sin(an) > -0.2 ? 0.9 : 0.15); }
    if (ds.sweep) { const [a, per, x0, x1] = nums(ds.sweep); const u = tau < a ? -1 : ((tau - a) % per) / per; op = u < 0 ? 0 : Math.sin(Math.PI * u);
      el.setAttribute('x', x0 + (x1 - x0) * Math.max(u, 0) - 60); }
    if (ds.floatup) { const [a, per, dist] = nums(ds.floatup); const u = tau < a ? -1 : ((tau - a) % per) / per;
      op = u < 0 ? 0 : Math.sin(Math.PI * u); el.setAttribute('transform', `translate(0 ${u < 0 ? 0 : -dist * u})`); }
    if (ds.punch) { const a = parseFloat(ds.punch); const u = cl((tau - a) / 0.35); el.style.transform = `scaleX(0.86) scale(${1 + 0.12 * Math.sin(Math.PI * u)})`; }
    if (ds.count) { const [to, a, d, dec] = nums(ds.count); const u = eout(cl((tau - a) / d)); el.textContent = (ds.pre || '') + fmt(to * u, dec) + (ds.suf || ''); }
    if (op !== null) el.style.opacity = op;
  }
};
"""


def make_motion(post, out_path, cfg):
    from playwright.sync_api import sync_playwright

    link, fonts = render.font_css()
    frames = os.environ.get("MOTION_FRAMES")  # aperçu : "12.5,20" = seulement ces instants (sans voix off)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        vo, statut = voix_off(post, cfg, tmp) if not frames else ({}, "aperçu")
        print(f"[motion] voix off : {statut}")
        body, data, duree, events, voices = build(post, cfg, vo)
        page = (f'<!doctype html><html lang="fr"><head><meta charset="utf-8">{link}<style>{fonts}{render.BASE_CSS}'
                f'{style_impact.CSS}{CSS}</style></head><body>{body}'
                f'<script>window.__DATA = {json.dumps(data)};</script><script>{JS}</script></body></html>')
        f = Path(tmp) / "motion.html"
        f.write_text(page, encoding="utf-8")
        browser = render._launch(p)
        pg = browser.new_page(viewport={"width": W, "height": H})
        pg.goto(f.as_uri(), wait_until="load")
        pg.evaluate(style_impact.LAYOUT_JS)
        if frames:
            for ts in frames.split(","):
                pg.evaluate(f"setT({float(ts)})")
                pg.screenshot(path=f"{os.path.splitext(out_path)[0]}_t{ts}.jpg", type="jpeg", quality=88,
                              clip={"x": 0, "y": 0, "width": W, "height": H})
            browser.close()
            return None
        for i in range(int(duree * FPS)):
            pg.evaluate(f"setT({i / FPS})")
            pg.screenshot(path=f"{tmp}/f_{i:04d}.jpg", type="jpeg", quality=90,
                          clip={"x": 0, "y": 0, "width": W, "height": H})
        browser.close()
        mus = cfg.get("musique_reels") or {}
        piste = Path(render.ROOT) / mus["fichier"] if mus.get("fichier") else None
        wav = audio.make_audio(f"{tmp}/son.wav", duree, events, mood="motion",
                               piste=piste if piste and piste.exists() else None, piste_debut=mus.get("debut", 0.0),
                               voices=[(t, w) for t, w, _ in voices] or None)
        tmp_out = out_path + ".tmp.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f_%04d.jpg", "-i", wav,
            "-shortest", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp_out,
        ], check=True)
        os.replace(tmp_out, out_path)
    # trace de la voix off à côté du Reel (vérifiée avant publication)
    el = cfg.get("elevenlabs") or {}
    trace = {"statut": statut, "voix": {r: el.get("noms", {}).get(r, r) for r in {v[2] for v in vo.values()}},
             "duree_reel": round(duree, 2),
             "lignes": [{"bloc": i, "role": vo[i][2], "debut": round(t, 2), "duree": round(vo[i][1], 2), "texte": vo[i][3]}
                        for t, _, i in voices]}
    with open(os.path.join(os.path.dirname(out_path) or ".", "voix_off.json"), "w", encoding="utf-8") as fh:
        json.dump(trace, fh, ensure_ascii=False, indent=1)
    return out_path
