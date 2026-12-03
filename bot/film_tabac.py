"""Reel test « Cigarette ou vapoteuse : ce qui se passe dans ton corps » — 100 % motion design.

Un seul corps, coupé en deux : à gauche la cigarette, à droite la vapoteuse. La caméra voyage dans le
corps (bouche → poumons → sang → cerveau), recule pour le bilan, puis revient à la première image
(boucle). Sans voix off, sur la musique de l'utilisateur (assets/musique), bruitages discrets.

Faits (vérifiés, voir post.json) : Santé publique France / Santé Canada (plus de 7 000 substances, dont au
moins 70 cancérogènes), RESPADD 2026 (combustion 600-800 °C, vapeur ≤ 220 °C, composition du e-liquide,
goudrons et CO fortement limités), Anses 2025 (risques possibles du vapotage, avérés pour le tabac ;
vapotage à envisager seulement pour arrêter de fumer, ne pas inciter les non-fumeurs ni les jeunes),
Tabac Info Service 39 89.

Usage : python -m bot.film_tabac posts/<dossier>     FILM_FRAMES="3,9.5" pour quelques images.
"""
import json
import math
import os
import random
import sys
import wave
from pathlib import Path

import numpy as np

from . import audio, film
from .audio import SR, _add, _bp, _lp, _note, pluck

ROOT = Path(__file__).resolve().parent.parent
NUIT, BLANC, BLEU, BLEU_C, CORAIL = "#0B1A2E", "#F2EDE4", "#3D8BFF", "#9CC7FF", "#FF5A4E"
POUMON, GOUDRON = "#E9C3BC", "#4A3530"

TEMPS, PHASE = 0.604, 0.058          # rythme du morceau (99 BPM)


def cale(x):
    """Cale un instant sur le temps de la musique le plus proche."""
    return PHASE + round((x - PHASE) / TEMPS) * TEMPS


T = {k: cale(v) for k, v in {"s2": 3.0, "s3": 7.0, "s4": 11.6, "s5": 16.0, "s6": 20.6, "s7": 25.0,
                               "s8": 30.2, "fin": 35.6}.items()}
T["fin"] = round(T["fin"], 3)


def kf(points):
    return json.dumps([[round(p, 3) if isinstance(p, float) else p for p in k] for k in points])


def txt(x, y, s, size=34, color=BLANC, cls="uib", anchor="middle", extra=""):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="{cls}" font-size="{size}" fill="{color}" {extra}>{s}</text>'


def label(x, y, s, t_in, t_out=None, size=34, color=BLANC, fond=None):
    t_out = t_out or T["fin"] + 1
    w = len(s) * size * 0.62 + 40
    bg = f'<rect x="{x - w / 2:.0f}" y="{y - size * 0.95:.0f}" width="{w:.0f}" height="{size * 1.35:.0f}" rx="{size * 0.67:.0f}" fill="{fond}"/>' if fond else ""
    return f'<g data-show="{t_in:.2f},{t_out:.2f},0.3">{bg}{txt(x, y, s, size, color)}</g>'


def corps():
    t = T
    tronc = ("M -70 -600 C -170 -600 -330 -580 -360 -450 L -330 720 L 330 720 L 360 -450 "
             "C 330 -580 170 -600 70 -600 Z")
    poumon_g = "M -32 -170 C -110 -235 -300 -110 -318 120 C -332 322 -262 402 -150 386 C -70 373 -36 320 -36 250 Z"
    poumon_d = "M 32 -170 C 110 -235 300 -110 318 120 C 332 322 262 402 150 386 C 70 373 36 320 36 250 Z"
    # taches de goudron dans le poumon gauche
    rng = random.Random(4)
    taches = ""
    for k in range(18):
        x, y = rng.uniform(-280, -70), rng.uniform(-120, 340)
        taches += (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rng.uniform(8, 22):.0f}" fill="#2A1C18" opacity="0.85" '
                   f'data-pop="{t["s4"] + 0.3 + k * 0.18:.2f}"/>')
    brume = "".join(f'<circle cx="{rng.uniform(80, 280):.0f}" cy="{rng.uniform(-100, 330):.0f}" r="{rng.uniform(18, 34):.0f}" '
                    f'fill="{BLEU_C}" opacity="0.35" data-drift="{t["s3"] + 0.8},{t["s5"]},{rng.uniform(1.8, 2.6):.2f},{rng.uniform(0, 1):.2f},0,-30,0.6,1.3"/>'
                    for _ in range(10))
    coeur = ('<path d="M 0 430 C -90 370 -95 300 -50 290 C -22 284 -6 300 0 318 C 6 300 22 284 50 290 C 95 300 90 370 0 430 Z" '
             f'fill="{CORAIL}" data-beat="0.85,0.07"/>')
    cerveau_g = ("M -8 -965 C -90 -1000 -200 -955 -205 -862 C -210 -790 -150 -748 -8 -758 Z")
    cerveau_d = "M 8 -965 C 90 -1000 200 -955 205 -862 C 210 -790 150 -748 8 -758 Z"
    plis = "".join(f'<path d="{d}" fill="none" stroke="{BLEU_C}" stroke-width="5" stroke-linecap="round" opacity="0.6"/>' for d in [
        "M -160 -900 C -120 -930 -80 -880 -40 -910", "M -170 -830 C -130 -860 -90 -800 -40 -840", "M -120 -790 C -90 -810 -60 -780 -30 -800",
        "M 160 -900 C 120 -930 80 -880 40 -910", "M 170 -830 C 130 -860 90 -800 40 -840", "M 120 -790 C 90 -810 60 -780 30 -800"])
    glow_c = f'data-fill=\'[[0,"#22385A"],[{t["s6"] + 1.9},"#22385A"],[{t["s6"] + 2.5},"{BLEU}"]]\''
    return f'''
<g filter="url(#ombre)"><path d="{tronc}" fill="#11264A" stroke="{BLANC}" stroke-width="5" stroke-opacity="0.75"/>
<rect x="-70" y="-660" width="140" height="80" fill="#11264A"/>
<circle cx="0" cy="-830" r="205" fill="#11264A" stroke="{BLANC}" stroke-width="5" stroke-opacity="0.75"/></g>
<path d="M -42 -728 Q 0 -712 42 -728" fill="none" stroke="{BLANC}" stroke-width="7" stroke-linecap="round"/>
<g data-show="{t["s6"] - 0.3},{t["s8"] + 1.2},0.4"><path d="{cerveau_g}" {glow_c} stroke="{BLEU_C}" stroke-width="4"/><path d="{cerveau_d}" {glow_c} stroke="{BLEU_C}" stroke-width="4"/>{plis}</g>
<g data-show="{t["s3"] + 0.4},{t["s8"] + 2.2},0.6">
<path d="M 0 -620 L 0 -260 M 0 -260 C -40 -200 -100 -150 -150 -60 M 0 -260 C 40 -200 100 -150 150 -60
 M -90 -150 L -200 -110 M 90 -150 L 200 -110 M -150 -60 L -220 60 M 150 -60 L 220 60" fill="none" stroke="{BLANC}" stroke-width="10" stroke-linecap="round" opacity="0.55"/>
<g data-beat="3.2,0.015"><path d="{poumon_g}" fill="{POUMON}" stroke="{BLANC}" stroke-width="4"
 data-fill=\'[[0,"{POUMON}"],[{t["s4"] + 0.2},"{POUMON}"],[{t["s4"] + 3.6},"{GOUDRON}"]]\'/>{taches}</g>
<g data-beat="3.2,0.015"><path d="{poumon_d}" fill="{POUMON}" stroke="{BLANC}" stroke-width="4"/>{brume}</g>
{coeur}</g>'''


def objets():
    t = T
    eteint = t["s8"] + 2.4
    rng = random.Random(9)
    fumee = "".join(
        f'<g transform="translate(-700 -730)"><circle r="24" fill="#8E99A6" data-drift="0.35,{eteint},{rng.uniform(1.8, 2.6):.2f},{k / 9:.2f},'
        f'{rng.uniform(-70, 50):.0f},-420,0.5,2.4"/></g>' for k in range(9))
    vapeur = "".join(
        f'<g transform="translate(150 -715)"><circle r="16" fill="{BLEU_C}" data-drift="{t["s2"] + 0.5},{eteint},{rng.uniform(1.6, 2.2):.2f},{k / 6:.2f},'
        f'-90,-40,0.4,1.6"/></g>' for k in range(6))
    ondes = "".join(
        f'<g transform="translate({-700 + dx} -760)"><path d="M 0 0 C -14 -24 14 -40 0 -64 C -14 -88 14 -104 0 -128" fill="none" stroke="{CORAIL}" '
        f'stroke-width="6" stroke-linecap="round" data-drift="{t["s2"]},{t["s3"] + 0.6},1.2,{k / 3:.2f},0,-120,1,1.2"/></g>'
        for k, dx in enumerate((-40, 0, 40)))
    thermo = ""
    for x, couleur, haut, lab, sous in ((-390, CORAIL, 1.0, "600 – 800 °C", "COMBUSTION"),
                                        (390, BLEU, 0.32, "≤ 220 °C", "PAS DE COMBUSTION")):
        y0, y1 = -300, -620
        yh = y0 + (y1 - y0) * haut
        thermo += (f'<g data-show="{t["s2"] + 0.1},{t["s3"] + 0.4},0.35">'
                   f'<rect x="{x - 26}" y="{y1 - 20}" width="52" height="{y0 - y1 + 40}" rx="26" fill="#0E2240" stroke="{BLANC}" stroke-width="5"/>'
                   f'<circle cx="{x}" cy="{y0 + 40}" r="44" fill="{couleur}" stroke="{BLANC}" stroke-width="5"/>'
                   f'<path d="M {x} {y0 + 20} L {x} {yh:.0f}" stroke="{couleur}" stroke-width="26" stroke-linecap="round" pathLength="1" data-draw="{t["s2"] + 0.3},1.4"/>'
                   f'{txt(x, y0 + 150, lab, 50, couleur, "uib")}{txt(x, y0 + 196, sous, 30, BLANC)}</g>')
    return f'''
<g data-show="-1,{t["fin"] + 1},0.2">
<rect x="-690" y="-737" width="490" height="44" rx="10" fill="{BLANC}"/>
<rect x="-330" y="-737" width="130" height="44" rx="8" fill="#E8A25A"/>
<circle cx="-700" cy="-715" r="90" fill="url(#braise)" data-flicker="0.3,{eteint}"/>
<rect x="-716" y="-737" width="30" height="44" rx="8" fill="#FF6A3D" data-flicker="0.3,{eteint}"/>
<rect x="-716" y="-737" width="30" height="44" rx="8" fill="#5D5A58" data-show="{eteint},{t["fin"] + 1},0.4"/>
{fumee}{ondes}
<rect x="205" y="-752" width="410" height="74" rx="30" fill="#2B3E5C" stroke="{BLANC}" stroke-width="4"/>
<rect x="150" y="-737" width="70" height="44" rx="14" fill="#1C2D47" stroke="{BLANC}" stroke-width="4"/>
<rect x="330" y="-735" width="120" height="40" rx="12" fill="#0E2240"/>
<rect x="340" y="-726" width="100" height="22" rx="8" fill="#FF9A4D" opacity="0" data-flicker="{t["s2"] + 0.4},{t["s3"] + 0.6}"/>
<circle cx="575" cy="-715" r="12" fill="{BLEU_C}" data-flicker="0.5,{eteint}"/>
{vapeur}{thermo}
{label(-470, -880, "CIGARETTE", 0.1, t["s6"] - 0.2, size=46, color=CORAIL)}{label(430, -880, "VAPOTEUSE", 0.1, t["s6"] - 0.2, size=46, color=BLEU_C)}
{label(-470, -880, "CIGARETTE", t["s7"] + 0.2, None, size=46, color=CORAIL)}{label(430, -880, "VAPOTEUSE", t["s7"] + 0.2, None, size=46, color=BLEU_C)}
</g>'''


def inhalation():
    t = T
    a, b = t["s3"] + 0.4, t["s5"]
    chem = ('<path id="pg" d="M -200 -715 L -40 -715 C -12 -700 -10 -650 -10 -600 L -10 -260 C -10 -180 -60 -140 -110 -90 '
            'C -160 -40 -180 40 -180 140" fill="none"/>'
            '<path id="pd" d="M 150 -715 L 40 -715 C 12 -700 10 -650 10 -600 L 10 -260 C 10 -180 60 -140 110 -90 '
            'C 160 -40 180 40 180 140" fill="none"/>')
    parts = "".join(f'<circle r="{9 + (k % 3) * 2}" fill="#6B5A4E" data-flow="pg,1.5,{k / 24:.3f},{a},{b}"/>' for k in range(24))
    parts += "".join(f'<circle r="{7 + (k % 3) * 2}" fill="{BLEU_C}" opacity="0.8" data-flow="pd,1.7,{k / 20:.3f},{a},{b}"/>' for k in range(20))
    # ce que contient chaque bouffée
    c = t["s3"] + 1.2
    gauche = (f'<g data-show="{c},{t["s4"] + 0.2},0.3">'
              f'<text x="-560" y="-130" text-anchor="middle" class="impact" font-size="150" fill="{CORAIL}" data-count="7000,{c},1.3" data-pre="+ ">7 000</text>'
              f'{txt(-560, -60, "SUBSTANCES", 46)}{txt(-560, 10, "DONT AU MOINS 70", 40, CORAIL)}{txt(-560, 58, "CANCÉROGÈNES", 40, CORAIL)}</g>')
    ingr = ["NICOTINE*", "PROPYLÈNE GLYCOL", "GLYCÉRINE", "ARÔMES", "EAU"]
    droite = (f'<g data-show="{c},{t["s4"] + 0.2},0.3">'
              f'<text x="560" y="-130" text-anchor="middle" class="impact" font-size="150" fill="{BLEU_C}">5</text>{txt(560, -60, "INGRÉDIENTS", 46)}'
              + "".join(f'<g data-pop="{c + 0.3 + k * 0.22:.2f}"><rect x="{560 - (len(s) * 22 + 40) / 2:.0f}" y="{-20 + k * 76}" width="{len(s) * 22 + 40:.0f}" height="62" rx="31" fill="#15304F" stroke="{BLEU}" stroke-width="3"/>'
                        f'{txt(560, 22 + k * 76, s, 34, BLANC)}</g>' for k, s in enumerate(ingr))
              + f'{txt(560, 410, "* NICOTINE FACULTATIVE", 26, BLEU_C)}</g>')
    lab4 = (label(-300, 500, "GOUDRONS + CO", t["s4"] + 0.3, t["s5"] + 0.3, 46, CORAIL)
            + label(-300, 556, "S'ACCUMULENT", t["s4"] + 0.5, t["s5"] + 0.3, 34, BLANC)
            + label(300, 500, "GOUDRONS + CO", t["s4"] + 0.3, t["s5"] + 0.3, 46, BLEU_C)
            + label(300, 556, "FORTEMENT LIMITÉS", t["s4"] + 0.5, t["s5"] + 0.3, 34, BLANC))
    return chem + parts + gauche + droite + lab4


def sang():
    t = T
    y = 2400
    out = []
    for side, cx in (("g", -265), ("d", 265)):
        out.append(f'<rect x="{cx - 240}" y="{y - 135}" width="480" height="270" rx="135" fill="#3A1220" stroke="{CORAIL}" stroke-width="6"/>')
        out.append(f'<path id="v{side}" d="M {cx - 230} {y} L {cx + 230} {y}" fill="none"/>')
        for k in range(6):
            fill = (f'data-fill=\'[[0,"#D94A4A"],[{t["s5"] + 1.7 + k * 0.15:.2f},"#D94A4A"],[{t["s5"] + 2.6 + k * 0.15:.2f},"#7D7D86"]]\''
                    if side == "g" else 'fill="#D94A4A"')
            mol = ('<circle cx="-14" cy="-30" r="11" fill="#55555E"/><circle cx="6" cy="-30" r="11" fill="#E05A5A"/>' if side == "g"
                   else '<circle cx="-12" cy="-30" r="11" fill="#FFFFFF"/><circle cx="10" cy="-30" r="11" fill="#FFFFFF"/>')
            mol_show = f'data-show="{t["s5"] + 1.6 + k * 0.15:.2f},{t["fin"] + 1},0.3"' if side == "g" else ""
            out.append(f'<g data-flow="v{side},2.6,{k / 6:.3f},{t["s5"] + 0.6},{t["s6"] + 0.4}">'
                       f'<ellipse rx="40" ry="28" {fill} stroke="#FFB3B3" stroke-width="3"/><ellipse rx="18" ry="10" fill="#B63636" opacity="0.6"/>'
                       f'<g {mol_show}>{mol}</g></g>')
    out.append(label(-265, y - 200, "LE CO PREND LA PLACE", t["s5"] + 1.4, t["s6"] + 0.3, 30, CORAIL))
    out.append(label(-265, y - 160, "DE L'OXYGÈNE", t["s5"] + 1.5, t["s6"] + 0.3, 30, CORAIL))
    out.append(label(265, y - 200, "PAS DE COMBUSTION :", t["s5"] + 1.4, t["s6"] + 0.3, 30, BLEU_C))
    out.append(label(265, y - 160, "L'OXYGÈNE CIRCULE", t["s5"] + 1.5, t["s6"] + 0.3, 30, BLEU_C))
    out.append(label(-265, y + 210, "O₂ ↓", t["s5"] + 2.4, t["s6"] + 0.3, 44, CORAIL))
    out.append(label(265, y + 210, "O₂ ✓", t["s5"] + 2.4, t["s6"] + 0.3, 44, BLEU_C))
    return "".join(out)


def nicotine():
    t = T
    a, b = t["s6"] + 0.8, t["s7"] + 0.4
    chem = ('<path id="ng" d="M -180 80 C -140 -200 -40 -500 -90 -860" fill="none"/>'
            '<path id="nd" d="M 180 80 C 140 -200 40 -500 90 -860" fill="none"/>')
    parts = "".join(f'<circle r="9" fill="{BLEU_C}" data-flow="n{s},1.0,{k / 12:.3f},{a},{b}"/>' for s in "gd" for k in range(12))
    out = chem + parts
    for x, col in ((-325, CORAIL), (325, BLEU_C)):
        out += (f'<g data-show="{a},{t["s7"] + 0.3},0.3"><text x="{x}" y="-905" text-anchor="middle" class="impact" font-size="100" fill="{col}" '
                f'data-count="7,{a + 0.1},1.6" data-pre="≈ " data-suf=" S">≈ 7 S</text>{txt(x, -850, "VERS LE CERVEAU", 25, BLANC)}</g>')
    out += (f'<g data-show="{t["s6"] + 2.4},{t["s7"] + 0.3},0.3">'
            f'<rect x="-210" y="-640" width="420" height="64" rx="32" fill="{BLEU}"/>{txt(0, -596, "DÉPENDANCE × 2", 34, "#fff")}</g>')
    return out


def bilan():
    t = T
    a = t["s7"] + 0.8
    return (f'<g data-show="{a},{t["s8"] + 0.6},0.5"><ellipse cx="-260" cy="0" rx="420" ry="900" fill="url(#rougeur)"/>'
            f'<ellipse cx="260" cy="0" rx="420" ry="900" fill="url(#bleuet)"/></g>'
            + label(-420, 560, "RISQUES AVÉRÉS", a + 0.2, t["s8"] + 0.6, 66, CORAIL, fond="#1A0E16")
            + label(-420, 640, "CANCERS · CŒUR · POUMONS", a + 0.5, t["s8"] + 0.6, 36, BLANC, fond="#1A0E16")
            + label(420, 860, "RISQUES POSSIBLES", a + 0.9, t["s8"] + 0.6, 66, BLEU_C, fond="#0A1730")
            + label(420, 940, "ENCORE ÉTUDIÉS", a + 1.2, t["s8"] + 0.6, 36, BLANC, fond="#0A1730"))


def build():
    t = T
    fin = t["fin"]
    cam = [
        (0, -660, -705, 1.55, 0), (0.75, -640, -705, 1.6, 0), (1.3, 520, -705, 1.6, 0), (1.85, -52, -650, 0.78, 0),
        (t["s2"] - 0.2, -52, -670, 0.8, 0), (t["s3"] - 0.1, -30, -600, 0.86, 0),
        (t["s3"] + 1.1, 0, -230, 0.68, 0), (t["s4"] - 0.2, 0, -210, 0.7, 0),
        (t["s4"] + 0.9, 0, 70, 0.95, 0), (t["s5"] - 0.05, 0, 90, 0.98, 0),
        (t["s5"] + 0.55, 0, 370, 2.4, 0), (t["s5"] + 1.3, 0, 2400, 1.0, 0), (t["s6"] - 0.05, 0, 2400, 1.03, 0),
        (t["s6"] + 1.1, 0, -860, 1.12, 0), (t["s7"] - 0.05, 0, -860, 1.18, 0),
        (t["s7"] + 1.1, 0, -150, 0.48, 0), (t["s8"] - 0.05, 0, -130, 0.5, 0),
        (t["s8"] + 1.2, -52, -650, 0.78, 0), (fin - 0.6, -52, -650, 0.8, 0), (fin, -660, -705, 1.55, 0),
    ]
    amb = [[0, NUIT, 150], [t["s4"], NUIT, 140], [t["s5"] + 0.5, "#140E1C", 120], [t["s6"], NUIT, 140],
           [t["s7"], NUIT, 150], [t["s8"] + 1.0, "#12294A", 165], [fin, NUIT, 150]]
    caps = "".join([
        film.caption("Cigarette ou vapoteuse ?", 0.05, 1.55, ["vapoteuse"], ["Cigarette"]),
        film.caption("Ce qui se passe dans ton corps", 1.6, t["s2"] - 0.05, ["ton corps"]),
        film.caption("L'une brûle, l'autre chauffe.", t["s2"] + 0.05, t["s3"] - 0.05, ["chauffe."], ["brûle,"]),
        film.caption("Ce que tu respires vraiment", t["s3"] + 0.5, t["s4"] - 0.1, ["respires"]),
        film.caption("Les goudrons tapissent tes poumons", t["s4"] + 0.2, t["s5"] - 0.1, [], ["goudrons"]),
        film.caption("Le CO vole l'oxygène de ton sang", t["s5"] + 1.3, t["s6"] - 0.1, ["l'oxygène"], ["Le CO"]),
        film.caption("La nicotine rend accro des deux côtés", t["s6"] + 1.1, t["s7"] - 0.1, ["des deux côtés"]),
        film.caption("Moins nocive ≠ sans danger", t["s7"] + 1.0, t["s8"] - 0.1, [], ["sans danger"]),
        film.caption("Une aide pour arrêter, pas pour commencer.", t["s8"] + 0.3, fin - 0.35, ["arrêter,"], ["commencer."]),
        film.caption("Envie d'arrêter ? Tabac Info Service : 39 89", t["s8"] + 1.4, fin - 0.35, ["39 89"], [],
                     top=1330, maxh=130, maxs=58),
    ])
    defs = (f'<svg width="0" height="0" style="position:absolute"><defs>'
            f'<filter id="mb" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur id="mbg" stdDeviation="0 0"/></filter>'
            f'<filter id="ombre" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="16" dy="30" stdDeviation="22" flood-color="#02060D" flood-opacity="0.6"/></filter>'
            f'<radialGradient id="braise"><stop offset="0" stop-color="#FF8A3D" stop-opacity="0.9"/><stop offset="1" stop-color="#FF5A1E" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="rougeur"><stop offset="0" stop-color="{CORAIL}" stop-opacity="0.28"/><stop offset="1" stop-color="{CORAIL}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="bleuet"><stop offset="0" stop-color="{BLEU}" stop-opacity="0.2"/><stop offset="1" stop-color="{BLEU}" stop-opacity="0"/></radialGradient>'
            f'</defs></svg>')
    rng = random.Random(2)
    blobs = "".join(f'<circle cx="{rng.uniform(-1500, 2500):.0f}" cy="{rng.uniform(-1000, 2600):.0f}" r="{rng.uniform(250, 520):.0f}" '
                    f'fill="{rng.choice(["#16345A", "#132C4C"])}" opacity="{rng.uniform(0.35, 0.55):.2f}"/>' for _ in range(9))
    dust = "".join(f'<circle cx="{(k * 397) % 3600 - 600}" cy="{(k * 251) % 2400 - 200}" r="{1.5 + (k % 4)}" fill="#C9D6E4" '
                   f'opacity="{0.15 + (k % 5) * 0.06:.2f}"/>' for k in range(70))
    split = (f'<path d="M 0 -1080 L 0 760" stroke="{BLANC}" stroke-width="4" stroke-dasharray="18 16" opacity="0.5" '
             f'pathLength="1" data-draw="{t["s3"] + 0.3},0.9"/>')
    monde = (f'<svg style="left:-5000px;top:-3000px" width="10000" height="8000" viewBox="-5000 -3000 10000 8000">'
             f'{corps()}{split}{inhalation()}{sang()}{nicotine()}{bilan()}{objets()}</svg>')
    body = (f'<div class="film">{defs}<div id="fond"></div>'
            f'<div class="para" data-k="0.25" style="position:absolute;left:0;top:0"><svg width="4000" height="3600" style="position:absolute;left:-600px;top:-400px" viewBox="-1500 -1000 4000 3600" overflow="visible">{blobs}</svg></div>'
            f'<div class="para" data-k="0.5" style="position:absolute;left:0;top:0"><svg width="3600" height="2400" style="position:absolute;left:0;top:0" overflow="visible">{dust}</svg></div>'
            f'<div id="vue"><div id="world">{monde}</div></div>'
            f'<div id="vignette" class="ecran"></div><div class="ecran">{caps}</div></div>')
    data = {"cam": film.camera(cam, fin + 0.2, sigma=0.1), "fps": film.FPS, "gel": None, "morphs": [], "ambiance": amb}
    return body, data, fin


# ---------------------------------------------------------------- son

def _briquet(rng):
    n = int(0.25 * SR)
    tt = np.arange(n) / SR
    clic = np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt * 120)
    souffle = _bp(rng.standard_normal(n), 800, 5000) * np.exp(-tt * 9) * 0.5
    return clic + souffle


def _crepite(rng, d=3.5):
    n = int(d * SR)
    x = np.zeros(n)
    for _ in range(int(d * 14)):
        i = rng.integers(0, n - 400)
        x[i:i + 400] += rng.standard_normal(400) * np.exp(-np.arange(400) / 60) * rng.uniform(0.2, 1)
    return _bp(x, 1500, 7000) * np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.3 * SR))


def _souffle(rng, d=1.2):
    n = int(d * SR)
    tt = np.arange(n) / n
    return _bp(rng.standard_normal(n), 600, 6000) * np.sin(np.pi * tt) ** 2 * 0.6


def _battement():
    tt = np.arange(int(0.3 * SR)) / SR
    return (np.sin(2 * np.pi * 52 * tt) * np.exp(-tt * 16) + 0.7 * np.sin(2 * np.pi * 46 * tt) * np.exp(-(tt - 0.12).clip(0) * 18) * (tt > 0.12))


def bande_son(path, fin):
    rng = np.random.default_rng(5)
    t = T
    n = int((fin + 0.2) * SR)
    sfx = np.zeros(n)
    _add(sfx, _briquet(rng), 0.15, 0.5)
    _add(sfx, _crepite(rng), t["s2"] + 0.1, 0.12)
    _add(sfx, _souffle(rng), t["s2"] + 0.5, 0.18)
    for k in ("s3", "s4", "s5", "s6", "s7", "s8"):
        _add(sfx, audio.swell(rng, 0.9), t[k] - 0.15, 0.13)
    for j in range(10):
        _add(sfx, audio.tick(), t["s3"] + 1.2 + j * 0.13, 0.08)
    for j in range(5):
        _add(sfx, audio.pop(), t["s3"] + 1.5 + j * 0.22, 0.12)
    tb = t["s5"] + 0.6
    while tb < t["s6"]:
        _add(sfx, _battement(), tb, 0.45)
        tb += 0.85
    for i, m in enumerate([76, 79, 83]):
        _add(sfx, pluck(_note(m), 0.9), t["s6"] + 1.9 + i * 0.06, 0.1)
    _add(sfx, audio.boom(rng), t["s7"] + 0.1, 0.35)
    _add(sfx, _souffle(rng, 0.6), t["s8"] + 2.4, 0.15)        # la braise s'éteint
    for i, m in enumerate([67, 72, 76, 79]):
        _add(sfx, pluck(_note(m), 1.3), t["s8"] + 0.5 + i * 0.07, 0.1)
    cfg = json.load(open(ROOT / "config.json", encoding="utf-8"))
    mus = cfg.get("musique_reels") or {}
    track = audio._load_track(ROOT / mus["fichier"], mus.get("debut", 0.0), n)
    env = np.ones(n)
    fl = int(1.0 * SR)
    env[-fl:] = np.linspace(1, 0, fl)
    mix = track * 0.82 * env[:, None] + (sfx * 0.6)[:, None]
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.89
    data = (mix * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    return path


def main(out_dir):
    body, data, fin = build()
    os.makedirs(out_dir, exist_ok=True)
    frames = os.environ.get("FILM_FRAMES")
    if frames:
        return film.render_film(body, data, fin, os.path.join(out_dir, "film.mp4"), None,
                                frames=[float(x) for x in frames.split(",")])
    wav = bande_son(os.path.join(out_dir, "film.wav"), fin)
    out = film.render_film(body, data, fin, os.path.join(out_dir, "reel.mp4"), wav)
    os.remove(wav)
    print(f"[film] {out} ({fin:.1f} s)")
    return out


if __name__ == "__main__":
    main(sys.argv[1])
