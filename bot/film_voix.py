"""Film « Tu reconnais sa voix. Pourtant, ce n'est pas lui. » — arnaques à la voix clonée par IA.

Fiction pédagogique de ~56 s en motion design (brief de l'utilisateur du 02/12/2026).
Voix de synthèse Piper (voix/voix_clonee/*.wav, synthétisées sur GitHub) : narrateur « Pierre » (UPMC),
faux frère « Gilles » filtré comme au téléphone. Aucune personne réelle imitée.

Usage : python -m bot.film_voix posts/<dossier>       (crée reel.mp4 + sous-titres.srt)
        FILM_FRAMES="3,9.5" python -m bot.film_voix /tmp/apercu   (quelques images seulement)
"""
import json
import math
import os
import sys
import wave
from pathlib import Path

import numpy as np

from . import audio, film
from .audio import SR, _add, _bp, _hp, _lp, _note, pad, pluck

ROOT = Path(__file__).resolve().parent.parent
VOIX = ROOT / "voix" / "voix_clonee"

NUIT, BLANC, BLEU, CORAIL = "#0B1A2E", "#F2EDE4", "#3D8BFF", "#FF5A4E"
ECRAN, GRIS, VERT = "#0E2240", "#9FB3C8", "#39C27A"

TEXTES = {
    "l1": "J'ai un problème. Tu peux m'envoyer de l'argent ?",
    "l2": "Tu reconnais la voix de ton frère. Tu ouvres ta banque. Ton doigt approche du bouton.",
    "l3a": "Sauf que ton frère…", "l3b": "ne t'a jamais appelé.",
    "l4": "Un extrait audio publié en ligne peut servir à imiter une voix avec l'IA.",
    "l5": "Ensuite, un escroc invente une urgence et se fait passer pour un proche.",
    "l6": "Le piège, ce n'est pas seulement la voix. C'est la peur qui te pousse à agir avant de vérifier.",
    "l7": "Le bon réflexe : raccroche.", "l8": "Rappelle ton proche au numéro que tu connais déjà.",
    "l9": "Et vérifie l'histoire avant d'envoyer de l'argent.",
    "l10": "Reconnaître une voix ne suffit pas. Partage ce réflexe.",
}


def durees():
    return json.loads((VOIX / "durees.json").read_text())


def timeline():
    """Instants clés, calés sur la durée réelle des répliques."""
    d = durees()
    T = {"l1": 1.15}
    T["s2"] = max(5.0, T["l1"] + d["l1"] + 0.6)
    T["l2"] = T["s2"] + 0.3
    T["gel"] = max(T["s2"] + 7.0, T["l2"] + d["l2"] + 0.8)          # tout se fige
    T["s3"] = T["gel"] + 0.8                                         # la caméra recule : révélation
    T["l3a"] = T["s3"] + 0.1
    T["l3b"] = T["l3a"] + d["l3a"] + 0.55                            # respiration avant la révélation
    T["s4"] = max(T["gel"] + 6.0, T["l3b"] + d["l3b"] + 1.1)
    T["l4"] = T["s4"] + 1.0
    T["l5"] = T["l4"] + d["l4"] + 0.6
    T["s5"] = max(T["s4"] + 13.0, T["l5"] + d["l5"] + 0.8)
    T["l6"] = T["s5"] + 0.5
    T["s6"] = max(T["s5"] + 9.0, T["l6"] + d["l6"] + 1.2)
    T["l7"] = T["s6"] + 0.6
    T["l8"] = T["l7"] + d["l7"] + 0.55
    T["l9"] = T["l8"] + d["l8"] + 0.5
    T["s7"] = max(T["s6"] + 9.8, T["l9"] + d["l9"] + 0.35)
    T["l10"] = T["s7"] + 0.4
    T["fin"] = T["l10"] + d["l10"] + 0.9
    return T, d


# ---------------------------------------------------------------- dessins

def kf(points):
    return json.dumps([[round(p, 3) if isinstance(p, float) else p for p in k] for k in points])


def main_svg(T):
    """Main stylisée (index tendu), le bout du doigt est à l'origine du groupe."""
    s = T
    pose = [
        [0, 640, 1500, -8, 1, 0],
        [s["l2"] + 3.4, 600, 1350, -8, 1, 0],
        [s["l2"] + 3.6, 560, 1250, -8, 1, 1],
        [s["gel"] - 0.05, 78, 372, -4, 1, 1],              # s'arrête juste avant le bouton
        [s["s3"] + 0.9, 78, 372, -4, 1, 1],
        [s["s3"] + 2.0, 620, 1450, -10, 1, 0],
        [s["s5"] + 0.4, 620, 1450, -10, 1, 0],
        [s["s5"] + 0.6, 560, 1250, -8, 1, 1],
        [s["s5"] + 2.2, 92, 386, -5, 1, 1],                # la pression : le doigt revient
        [s["s6"] + 0.05, 96, 392, -5, 1, 1],
        [s["s6"] + 0.75, 330, 760, -10, 1, 1],             # il s'éloigne
        [s["l7"] + 0.45, 330, 760, -10, 1, 1],
        [s["l7"] + 0.95, 26, 348, -6, 1, 1],               # raccroche
        [s["l7"] + 1.35, 26, 348, -6, 1, 1],
        [s["l7"] + 1.9, 330, 800, -10, 1, 1],
        [s["l8"] + 0.3, 330, 800, -10, 1, 1],
        [s["l8"] + 0.95, 32, 30, -6, 1, 1],                # le contact déjà connu
        [s["l8"] + 1.45, 32, 30, -6, 1, 1],
        [s["l8"] + 2.0, 30, 318, -6, 1, 1],                # appel
        [s["l8"] + 2.45, 30, 318, -6, 1, 1],
        [s["l8"] + 3.3, 620, 1450, -10, 1, 0],
    ]
    ombre = 'filter="url(#ombre)"'
    peau = f'fill="{BLANC}" stroke="#CFC6B8" stroke-width="3"'
    return f'''<g data-kf='{kf(pose)}'><g {ombre}><g transform="rotate(-24)">
<rect x="-70" y="355" width="250" height="520" rx="34" fill="#1F3E66"/>
<rect x="-78" y="340" width="266" height="46" rx="16" fill="#2D5A8F"/>
<rect x="-104" y="198" width="66" height="160" rx="33" {peau} transform="rotate(28 -70 210)"/>
<rect x="-58" y="150" width="212" height="225" rx="72" {peau}/>
<rect x="-26" y="0" width="54" height="248" rx="27" {peau}/>
<rect x="-15" y="10" width="32" height="38" rx="13" fill="#E4DBCD"/>
<rect x="18" y="160" width="132" height="56" rx="28" {peau}/>
<rect x="22" y="212" width="124" height="54" rx="27" {peau}/>
<rect x="26" y="262" width="112" height="52" rx="26" {peau}/>
</g></g></g>'''


def ui_text(x, y, txt, size=30, color=BLANC, cls="ui", weight=500, anchor="middle", extra=""):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="{cls}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" {extra}>{txt}</text>')


def icone_tel(cx, cy, r, couleur, raccroche=False):
    rot = 135 if raccroche else 0
    return (f'<g transform="translate({cx} {cy}) rotate({rot})"><circle r="{r}" fill="{couleur}"/>'
            f'<path d="M -16 -20 q -6 18 8 34 q 14 14 30 10 l 6 -8 l -10 -10 l -8 6 q -12 -4 -18 -18 l 6 -8 l -10 -10 z" '
            f'fill="#fff" transform="scale({r / 52:.2f})"/></g>')


def telephone(T):
    t = T
    ecrans = []
    # A. appel entrant (vibration)
    ecrans.append(f'''<g data-show="-1,{0.95},0.15">
{ui_text(0, -300, "Appel entrant", 28, GRIS)}
{ui_text(0, -245, "Numéro inconnu", 44, BLANC, "uib")}
<circle cx="0" cy="-40" r="95" fill="#1C3A60"/><circle cx="0" cy="-40" r="95" fill="none" stroke="{BLEU}" stroke-width="4" data-pulse="0,0.9,95,0.95"/>
{ui_text(0, -12, "?", 90, BLANC, "uib")}
{icone_tel(-110, 300, 56, CORAIL, True)}{icone_tel(110, 300, 56, VERT)}
<circle cx="110" cy="300" r="20" fill="none" stroke="#fff" stroke-width="5" data-tap="0.85"/>
</g>''')
    ecrans.append(ecrans[0].replace('data-show="-1,0.95,0.15"', f'data-show="{t["fin"] - 1.5},{t["fin"] + 1},0.4"')
                  .replace('data-tap="0.85"', 'data-tap="999"').replace('data-pulse="0,0.9,95,0.95"', f'data-pulse="{t["fin"] - 1.5},0.9,95,{t["fin"] + 1}"'))
    # B. en communication
    bars = "".join(f'<rect x="{-150 + k * 25}" y="-6" width="14" height="12" rx="7" fill="{BLEU}" '
                   f'data-bars="{t["l1"]},{t["l1"] + 2.9},110,{k * 3.1:.1f}" transform="translate(0 -40)"/>' for k in range(13))
    ecrans.append(f'''<g data-show="0.95,{t["l2"] + 1.9},0.25">
{ui_text(0, -300, "En communication", 28, GRIS)}
{ui_text(0, -245, "Numéro inconnu", 44, BLANC, "uib")}{ui_text(0, -195, "00:04", 30, GRIS)}
{bars}
<circle cx="-110" cy="150" r="44" fill="#1C3A60"/><circle cx="0" cy="150" r="44" fill="#1C3A60"/><circle cx="110" cy="150" r="44" fill="#1C3A60"/>
{icone_tel(0, 330, 60, CORAIL, True)}
</g>''')
    # C. banque fictive (sans aucune donnée réelle)
    def banque(t_in, t_out, grand=None):
        g = f'data-grow="{grand[0]},{grand[1]},1,1.75"' if grand else ""
        dim = f'data-show="{t_in},{t_out},0.4"'
        sec = f'style="opacity:1" data-fill=\'[[0,"{BLANC}"]]\''
        autres = (f'<g {"data-kf" if grand else "data-x"}=\'{kf([[grand[0], 0, 0, 0, 1, 1], [grand[0] + grand[1], 0, 0, 0, 1, 0.28]]) if grand else "[]"}\'>'
                  f'{ui_text(-170, -330, "Virement", 46, BLANC, "uib", anchor="start")}'
                  f'{ui_text(-170, -285, "Ma banque · compte courant", 24, GRIS, anchor="start")}'
                  f'<rect x="-180" y="-235" width="360" height="120" rx="22" fill="#15304F"/>'
                  f'{ui_text(-150, -190, "Bénéficiaire", 22, GRIS, anchor="start")}{ui_text(-150, -148, "Nouveau · •••• ••••", 30, BLANC, anchor="start", weight=600)}'
                  f'<rect x="-180" y="-95" width="360" height="120" rx="22" fill="#15304F"/>'
                  f'{ui_text(-150, -50, "Montant", 22, GRIS, anchor="start")}{ui_text(-150, -6, "••• €", 40, BLANC, anchor="start", weight=600)}'
                  f'{ui_text(0, 85, "Envoi immédiat", 24, CORAIL, weight=600)}</g>')
        return (f'<g {dim}>{autres}'
                f'<g {g}><circle cx="0" cy="290" r="85" fill="{BLEU}" data-fill=\'[[{t_in},"{BLEU}"],[{t_in + 3.5},"{BLEU}"],[{t_in + 4.5},"{CORAIL}"]]\'/>'
                f'{ui_text(0, 301, "PAYER", 32, "#fff", "uib")}</g></g>')
    ecrans.append(banque(t["l2"] + 1.9, t["s4"] + 7.9))
    # D. appel urgent (le mécanisme, scène 4)
    t_urg = t["l5"] + 1.6
    ecrans.append(f'''<g data-show="{t_urg},{t["s5"] + 0.3},0.3">
{ui_text(0, -300, "Appel entrant", 28, GRIS)}{ui_text(0, -245, "Numéro inconnu", 44, BLANC, "uib")}
<rect x="-80" y="-205" width="160" height="44" rx="22" fill="{CORAIL}"/>{ui_text(0, -174, "URGENT", 24, "#fff", "uib")}
<circle cx="0" cy="-10" r="95" fill="#3A1C24"/><circle cx="0" cy="-10" r="95" fill="none" stroke="{CORAIL}" stroke-width="5" data-pulse="{t_urg},0.8,95,{t["s5"]}"/>
{ui_text(0, 22, "!", 100, CORAIL, "uib")}
{icone_tel(-110, 300, 56, CORAIL, True)}{icone_tel(110, 300, 56, VERT)}
</g>''')
    # E. retour à la banque, le bouton grossit (scène 5)
    ecrans.append(banque(t["s5"] + 0.3, t["s6"] + 0.5, grand=(t["s5"] + 0.8, 5.2)))
    # F. en communication → raccrocher
    ecrans.append(f'''<g data-show="{t["s6"] + 0.35},{t["l7"] + 1.2},0.3">
{ui_text(0, -300, "En communication", 28, GRIS)}{ui_text(0, -245, "Numéro inconnu", 44, BLANC, "uib")}
{icone_tel(0, 330, 60, CORAIL, True)}
<circle cx="0" cy="330" r="20" fill="none" stroke="#fff" stroke-width="6" data-tap="{t["l7"] + 0.95}"/>
</g>''')
    # G. appel terminé
    ecrans.append(f'''<g data-show="{t["l7"] + 1.2},{t["l8"] + 0.15},0.3">
{ui_text(0, -40, "Appel terminé", 46, BLANC, "uib")}{ui_text(0, 10, "Numéro inconnu", 28, GRIS)}
</g>''')
    # H. contacts : le numéro déjà enregistré
    rows = ""
    for k, (nom, sous) in enumerate([("Inès", ""), ("Maman", ""), ("Thomas", "Frère ★"), ("Yanis", "")]):
        y = -200 + k * 110
        hl = (f'<rect x="-190" y="{y - 48}" width="380" height="96" rx="20" fill="{BLEU}" opacity="0" '
              f'data-show="{t["l8"] + 1.0},{t["l8"] + 1.8},0.12"/>') if nom == "Thomas" else ""
        rows += (f'{hl}<circle cx="-130" cy="{y}" r="34" fill="#1C3A60"/>{ui_text(-130, y + 11, nom[0], 30, BLANC, "uib")}'
                 f'{ui_text(-80, y + (0 if sous else 10), nom, 32, BLANC, anchor="start", weight=600)}'
                 + (ui_text(-80, y + 34, sous, 22, "#7DBBFF", anchor="start", weight=600) if sous else ""))
    ecrans.append(f'''<g data-show="{t["l8"] + 0.15},{t["l8"] + 1.6},0.3">
{ui_text(-170, -320, "Contacts", 46, BLANC, "uib", anchor="start")}{rows}
<circle cx="40" cy="20" r="20" fill="none" stroke="#fff" stroke-width="5" data-tap="{t["l8"] + 1.0}"/>
</g>''')
    ecrans.append(f'''<g data-show="{t["l8"] + 1.6},{t["l8"] + 2.6},0.25">
<circle cx="0" cy="-170" r="92" fill="{BLEU}"/>{ui_text(0, -140, "T", 90, "#fff", "uib")}
{ui_text(0, -20, "Thomas", 50, BLANC, "uib")}{ui_text(0, 25, "Frère", 28, GRIS)}
<rect x="-185" y="70" width="370" height="70" rx="20" fill="#15304F"/>
<path d="M -150 105 l 12 12 l 22 -26" fill="none" stroke="#7DBBFF" stroke-width="6" stroke-linecap="round"/>
{ui_text(-105, 114, "Numéro enregistré", 26, BLANC, anchor="start", weight=600)}
{icone_tel(0, 300, 60, VERT)}
<circle cx="0" cy="300" r="20" fill="none" stroke="#fff" stroke-width="5" data-tap="{t["l8"] + 2.0}"/>
</g>''')
    # I. appel vers le vrai numéro (onde calme dessinée par la forme vivante)
    ecrans.append(f'''<g data-show="{t["l8"] + 2.6},{t["s7"] + 1.0},0.3">
{ui_text(0, -300, "Appel en cours", 28, GRIS)}{ui_text(0, -245, "Thomas", 50, BLANC, "uib")}{ui_text(0, -200, "Frère · numéro enregistré", 26, "#7DBBFF", weight=600)}
{icone_tel(0, 330, 60, CORAIL, True)}
</g>''')
    corps = f'''<g filter="url(#ombre)"><rect x="-230" y="-470" width="460" height="940" rx="64" fill="{BLANC}"/></g>
<rect x="-212" y="-452" width="424" height="904" rx="50" fill="{ECRAN}"/>
<rect x="-55" y="-432" width="110" height="30" rx="15" fill="#08121F"/>
<rect x="231" y="-250" width="8" height="110" rx="4" fill="#D9D1C5"/>
<g clip-path="url(#clipecran)">{"".join(ecrans)}</g>'''
    return f'<g data-shake="0,0.95,7">{corps}</g>'


def module_ia(t):
    cx = -1800
    pins = "".join(f'<rect x="{cx - 200 + k * 50}" y="-262" width="16" height="44" rx="6" fill="{BLANC}"/>'
                   f'<rect x="{cx - 200 + k * 50}" y="218" width="16" height="44" rx="6" fill="{BLANC}"/>'
                   f'<rect x="{cx - 262}" y="{-200 + k * 50}" width="44" height="16" rx="6" fill="{BLANC}"/>'
                   f'<rect x="{cx + 218}" y="{-200 + k * 50}" width="44" height="16" rx="6" fill="{BLANC}"/>' for k in range(9))
    actif = t["l4"] + 3.0
    barres = "".join(f'<rect x="{cx - 70 + k * 22}" y="0" width="12" height="20" rx="6" fill="{BLEU}" '
                     f'data-bars="{actif},{actif + 2.2},120,{k * 2.7:.1f}"/>' for k in range(7))
    return f'''<g data-pop="{t["s3"] + 0.6}"><g filter="url(#ombre)">{pins}
<rect x="{cx - 230}" y="-230" width="460" height="460" rx="70" fill="#10243F" stroke="{BLANC}" stroke-width="8"/></g>
<g data-spin="40,{cx},0"><circle cx="{cx}" cy="0" r="165" fill="none" stroke="{BLEU}" stroke-width="6" stroke-dasharray="40 26"/></g>
<g data-spin="-65,{cx},0"><circle cx="{cx}" cy="0" r="120" fill="none" stroke="#7DBBFF" stroke-width="4" stroke-dasharray="8 18"/></g>
<circle cx="{cx}" cy="0" r="85" fill="#0B1A2E" stroke="{BLEU}" stroke-width="4"/>
<circle cx="{cx}" cy="0" r="85" fill="none" stroke="{BLEU}" stroke-width="4" data-pulse="{actif},0.7,85,{actif + 2.2}"/>
{barres}
<text x="{cx}" y="-185" text-anchor="middle" class="uib" font-size="34" fill="{BLANC}">IA</text></g>'''


def carte_video(t):
    cx = -3500
    bars = ""
    for k in range(24):
        h = 20 + 50 * abs(math.sin(k * 1.7) * math.cos(k * 0.6))
        x = cx - 225 + k * 19.5
        sel = 8 <= k < 14
        bars += f'<rect x="{x:.1f}" y="{300 - h / 2:.1f}" width="11" height="{h:.1f}" rx="5" fill="{"#1C3A60" if not sel else NUIT}"/>'
    frag_bars = "".join(f'<rect x="{-62 + k * 19.5:.1f}" y="{-(20 + 50 * abs(math.sin((k + 8) * 1.7) * math.cos((k + 8) * 0.6))) / 2:.1f}" '
                        f'width="11" height="{20 + 50 * abs(math.sin((k + 8) * 1.7) * math.cos((k + 8) * 0.6)):.1f}" rx="5" fill="{BLEU}"/>'
                        for k in range(6))
    a = t["l4"]
    sel = a + 0.5
    frag = kf([[0, cx - 225 + 11 * 19.5 + 6, 300, 0, 1, 0], [sel + 0.55, cx - 225 + 11 * 19.5 + 6, 300, 0, 1, 0],
               [sel + 0.6, cx - 225 + 11 * 19.5 + 6, 300, 0, 1, 1], [sel + 1.2, cx - 40, 120, -6, 1.15, 1],
               [a + 2.9, -2150, 10, 0, 1.0, 1], [a + 3.4, -1800, 0, 0, 0.25, 0]])
    return f'''<g filter="url(#ombre)"><rect x="{cx - 260}" y="-390" width="520" height="780" rx="44" fill="{BLANC}"/></g>
<circle cx="{cx - 195}" cy="-325" r="30" fill="#C9D6E4"/>
<rect x="{cx - 150}" y="-342" width="170" height="16" rx="8" fill="#C9D6E4"/><rect x="{cx - 150}" y="-314" width="110" height="12" rx="6" fill="#DCE4EE"/>
<rect x="{cx - 235}" y="-270" width="470" height="470" rx="26" fill="{NUIT}"/>
<circle cx="{cx + 90}" cy="-140" r="54" fill="#2D5A8F"/><path d="M {cx - 235} 160 L {cx - 80} 10 L {cx + 40} 120 L {cx + 120} 50 L {cx + 235} 160 L {cx + 235} 200 L {cx - 235} 200 Z" fill="#1C3A60"/>
<circle cx="{cx}" cy="-35" r="62" fill="rgba(242,237,228,0.9)"/><path d="M {cx - 18} -62 L {cx + 30} -35 L {cx - 18} -8 Z" fill="{NUIT}"/>
{bars}
<rect x="{cx - 225 + 8 * 19.5 - 8}" y="252" width="{6 * 19.5 + 6}" height="96" rx="16" fill="none" stroke="{BLEU}" stroke-width="6" pathLength="1" data-draw="{sel},0.5"/>
<path d="M {cx - 220} 370 l 0 0" />
<g data-kf='{frag}'><rect x="-72" y="-48" width="{6 * 19.5 + 16}" height="96" rx="16" fill="#E8F0FF" stroke="{BLEU}" stroke-width="6"/>{frag_bars}</g>'''


def identite(t):
    cx, cy = 230, 1900
    return f'''<g data-pop="{t["l10"] + 0.2}"><g filter="url(#ombre)"><rect x="{cx - 170}" y="{cy - 115}" width="340" height="230" rx="26" fill="{BLANC}"/></g>
<circle cx="{cx - 90}" cy="{cy - 25}" r="34" fill="#9FB3C8"/><path d="M {cx - 145} {cy + 70} q 55 -80 110 0 z" fill="#9FB3C8"/>
<rect x="{cx - 20}" y="{cy - 50}" width="150" height="18" rx="9" fill="#C9D6E4"/><rect x="{cx - 20}" y="{cy - 15}" width="120" height="14" rx="7" fill="#DCE4EE"/>
<rect x="{cx - 20}" y="{cy + 15}" width="135" height="14" rx="7" fill="#DCE4EE"/>
<rect x="{cx - 170}" y="{cy - 115}" width="340" height="44" rx="0" fill="{BLEU}" clip-path="url(#clipid)"/></g>
<g stroke="{BLANC}" stroke-width="14" stroke-linecap="round">
<path d="M -55 {cy - 22} L 55 {cy - 22}" pathLength="1" data-draw="{t["l10"] + 0.7},0.3"/>
<path d="M -55 {cy + 22} L 55 {cy + 22}" pathLength="1" data-draw="{t["l10"] + 0.85},0.3"/>
<path d="M 30 {cy - 70} L -30 {cy + 70}" stroke="{CORAIL}" pathLength="1" data-draw="{t["l10"] + 1.05},0.35"/></g>'''


def build(T, d):
    t = T
    fin = t["fin"]
    PH = (0, 0)
    fil_pts = [[-3236, 40], [-2700, -60], [-2240, 0], [-2040, 0], [-1560, 0], [-1000, 110], [-520, -40], [-232, -110]]
    fil_pts_ph = [[-1560, 0], [-1000, 110], [-520, -40], [-232, -110], [-60, -60], [0, 120]]
    btn = (0, 290)
    morph = [
        {"t": 0.0, "s": {"k": "onde", "cx": 0, "cy": 120, "w": 120, "a": 0, "seed": 1}},
        {"t": t["l1"], "s": {"k": "onde", "cx": 0, "cy": 120, "w": 300, "a": 40, "seed": 1}},
        {"t": t["s2"] - 0.3, "s": {"k": "onde", "cx": 0, "cy": 80, "w": 940, "a": 150, "seed": 1}},
        {"t": t["s2"] + 1.3, "s": {"k": "cercle", "cx": 0, "cy": 0, "r": 600, "wob": 0.035}},       # enveloppe le téléphone
        {"t": t["gel"] - 0.05, "s": {"k": "cercle", "cx": 40, "cy": 300, "r": 270, "wob": 0.05}},   # se resserre sur le bouton
        {"t": t["s3"], "s": {"k": "cercle", "cx": 40, "cy": 300, "r": 270, "wob": 0.05}},
        {"t": t["s3"] + 1.6, "s": {"k": "ligne", "pts": fil_pts_ph, "vib": 16}},                     # devient le fil
        {"t": t["s4"] + 0.2, "s": {"k": "ligne", "pts": fil_pts_ph, "vib": 16}},
        {"t": t["s4"] + 1.0, "s": {"k": "ligne", "pts": fil_pts, "vib": 10}},                        # on remonte le fil
        {"t": t["s5"], "s": {"k": "ligne", "pts": fil_pts, "vib": 14}},
        {"t": t["s5"] + 1.4, "s": {"k": "cercle", "cx": 60, "cy": 160, "r": 980, "wob": 0.03}},      # cercle de pression
        {"t": t["s5"] + 6.3, "s": {"k": "cercle", "cx": 50, "cy": 250, "r": 430, "wob": 0.08}},
        {"t": t["s6"] + 0.4, "s": {"k": "cercle", "cx": 50, "cy": 250, "r": 470, "wob": 0.03}},
        {"t": t["l7"] + 2.4, "s": {"k": "cercle", "cx": 0, "cy": 0, "r": 1500, "wob": 0.0}},        # le cercle se desserre
        {"t": t["l8"] + 2.6, "s": {"k": "onde", "cx": 0, "cy": -40, "w": 300, "a": 26, "calme": 1}},
        {"t": t["s7"] + 0.2, "s": {"k": "onde", "cx": 0, "cy": -40, "w": 300, "a": 26, "calme": 1}},
        {"t": t["s7"] + 1.0, "s": {"k": "onde", "cx": -250, "cy": 1900, "w": 300, "a": 70, "seed": 3}},
        {"t": fin - 1.3, "s": {"k": "onde", "cx": -250, "cy": 1900, "w": 300, "a": 70, "seed": 3}},
        {"t": fin, "s": {"k": "onde", "cx": 0, "cy": 120, "w": 120, "a": 0, "seed": 1}},
    ]
    style = [[0, 6, BLEU, 0], [t["l1"] - 0.1, 6, BLEU, 0], [t["l1"] + 0.3, 8, BLEU, 1], [t["s2"] - 0.3, 14, BLEU, 1],
             [t["s2"] + 1.3, 10, BLEU, 1], [t["gel"] - 0.05, 12, CORAIL, 1], [t["s3"] + 1.6, 10, BLEU, 1],
             [t["s4"] + 1.0, 16, BLEU, 1], [t["s5"], 16, BLEU, 1], [t["s5"] + 1.4, 12, CORAIL, 1], [t["s5"] + 6.3, 18, CORAIL, 1],
             [t["s6"] + 0.4, 14, CORAIL, 1], [t["l7"] + 2.4, 6, BLEU, 0], [t["l8"] + 2.3, 6, BLEU, 0], [t["l8"] + 2.7, 7, BLEU, 1],
             [t["s7"] + 1.0, 12, BLEU, 1], [fin - 1.3, 12, BLEU, 1], [fin - 0.2, 6, BLEU, 0]]

    # l'imitation : une nouvelle onde sort du module et rejoint le téléphone
    a = t["l4"] + 3.6
    onde_img = "".join(f'<rect x="{-130 + k * 22}" y="-6" width="12" height="12" rx="6" fill="#7DBBFF" '
                       f'data-bars="{a - 0.2},{a + 3.5},90,{k * 4.3:.1f}"/>' for k in range(12))
    imitation = kf([[0, -1560, 0, 0, 0.3, 0], [a - 0.1, -1560, 0, 0, 0.3, 0], [a + 0.3, -1420, 30, 0, 1, 1],
                    [a + 1.6, -760, 40, 0, 1, 1], [a + 2.4, -330, -90, 0, 0.9, 1], [a + 2.8, -120, -60, 0, 0.2, 0]])

    cam = [
        (0, 0, -40, 0.86, 0), (0.95, 0, -60, 0.9, 0), (t["l1"] + 0.2, 0, -150, 0.95, 0), (t["s2"] - 0.3, 0, -120, 1.15, 0),
        (t["s2"] + 0.4, 0, -90, 1.05, 0), (t["l2"] + 2.0, 0, -110, 1.0, 0), (t["l2"] + 3.3, 0, -60, 1.05, 0),
        (t["gel"], 55, 250, 1.85, 0), (t["s3"], 55, 250, 1.85, 0),
        (t["s3"] + 2.4, -900, -120, 0.44, 0), (t["s4"], -930, -120, 0.46, 0),
        (t["s4"] + 1.1, -3500, -170, 0.85, 0), (t["l4"] + 0.9, -3480, -150, 0.9, 0),
        (t["l4"] + 2.9, -1820, -150, 0.85, 0), (a, -1800, -170, 0.95, 0), (a + 2.5, -120, -230, 0.8, 0),
        (t["s5"] - 0.2, 0, -230, 0.82, 0), (t["s5"] + 2.0, 35, 230, 1.25, 0), (t["s6"] - 0.1, 45, 250, 1.4, 0),
        (t["s6"] + 0.8, 30, 150, 1.1, 0), (t["l7"] + 1.6, 0, -110, 0.92, 0), (t["l8"] + 0.3, 0, -130, 0.88, 0),
        (t["s7"] - 0.1, 0, -130, 0.88, 0), (t["s7"] + 1.1, 0, 1900, 1.0, 0), (fin - 1.4, 0, 1900, 1.05, 0), (fin, 0, -40, 0.86, 0),
    ]
    amb = [[0, NUIT, 150], [t["l2"] + 2.5, NUIT, 150], [t["gel"], "#091524", 92], [t["s3"], "#071220", 90],
           [t["s3"] + 2.2, NUIT, 150], [t["s5"] + 0.5, NUIT, 140], [t["s5"] + 6.3, "#091524", 68], [t["s6"], NUIT, 86],
           [t["l7"] + 2.0, "#16345A", 175], [t["s7"], "#16345A", 175], [t["s7"] + 1.0, "#12294A", 160], [fin, NUIT, 150]]

    caps = "".join([
        film.caption("Tu reconnais cette voix.", t["l1"] + 0.9, t["s2"] - 0.15, ["cette voix"]),
        film.caption("Tu vas payer.", t["l2"] + 4.3, t["gel"] + 0.05, [], ["payer"]),
        film.caption("Ce n'est pas lui.", t["l3b"] + 0.05, t["s4"] - 0.1, [], ["pas lui"]),
        film.caption("Un extrait", t["l4"] + 0.1, t["l4"] + 2.6, ["extrait"]),
        film.caption("Une imitation", t["l4"] + 2.9, t["l5"] + 0.6, ["imitation"]),
        film.caption("Une fausse urgence", t["l5"] + 1.6, t["s5"] - 0.2, [], ["fausse urgence"]),
        film.caption("L'urgence est le piège.", t["l6"] + 2.6, t["s6"] - 0.15, [], ["L'urgence"]),
        film.caption("Raccroche.", t["l7"] + 1.0, t["l8"] - 0.1, ["Raccroche."]),
        film.caption("Rappelle.", t["l8"] + 0.1, t["l9"] - 0.1, ["Rappelle."]),
        film.caption("Vérifie.", t["l9"] + 0.15, t["s7"] + 0.2, ["Vérifie."]),
        film.caption("Une voix ≠ une preuve.", t["l10"] + 0.5, fin - 0.6, ["une preuve"]),
    ])

    check = (f'<g data-show="{t["l9"] + 0.3},{t["s7"] + 0.6},0.3"><g data-pop="{t["l9"] + 0.3}"><circle cx="330" cy="-400" r="105" fill="{BLEU}" filter="url(#ombre)"/>'
             f'<path d="M 282 -402 l 34 34 l 64 -70" fill="none" stroke="#fff" stroke-width="20" stroke-linecap="round" '
             f'stroke-linejoin="round" pathLength="1" data-draw="{t["l9"] + 0.55},0.4"/></g></g>')
    blobs = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" opacity="{o}"/>' for x, y, r, c, o in
                    [(-200, -500, 380, "#16345A", 0.5), (900, 700, 520, "#132C4C", 0.55), (2100, -300, 420, "#16345A", 0.45),
                     (-1300, 900, 500, "#132C4C", 0.5), (3000, 600, 380, "#16345A", 0.4), (-2300, -600, 450, "#132C4C", 0.5)])
    dust = "".join(f'<circle cx="{(k * 397) % 3600 - 600}" cy="{(k * 251) % 2400 - 200}" r="{1.5 + (k % 4)}" fill="#C9D6E4" opacity="{0.15 + (k % 5) * 0.06:.2f}"/>'
                   for k in range(70))
    defs = (f'<svg width="0" height="0" style="position:absolute"><defs>'
            f'<filter id="mb" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur id="mbg" stdDeviation="0 0"/></filter>'
            f'<filter id="ombre" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="18" dy="34" stdDeviation="22" flood-color="#02060D" flood-opacity="0.6"/></filter>'
            f'<filter id="lueur" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="9" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<clipPath id="clipecran"><rect x="-212" y="-452" width="424" height="904" rx="50"/></clipPath>'
            f'<clipPath id="clipid"><rect x="60" y="1785" width="340" height="230" rx="26"/></clipPath>'
            f'</defs></svg>')
    monde = (f'<svg style="left:-5000px;top:-3000px" width="10000" height="8000" viewBox="-5000 -3000 10000 8000">'
             f'{carte_video(t)}{module_ia(t)}'
             f'<g data-kf=\'{imitation}\' filter="url(#lueur)">{onde_img}</g>'
             f'{telephone(t)}{check}{identite(t)}'
             f'<path id="vivante" d="" fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#lueur)"/>'
             f'{main_svg(t)}</svg>')
    body = (f'<div class="film">{defs}<div id="fond"></div>'
            f'<div class="para" data-k="0.25" style="position:absolute;left:0;top:0"><svg width="4000" height="3000" style="position:absolute;left:-600px;top:-400px" viewBox="-1200 -800 4000 3000" overflow="visible">{blobs}</svg></div>'
            f'<div class="para" data-k="0.5" style="position:absolute;left:0;top:0"><svg width="3600" height="2400" style="position:absolute;left:0;top:0" overflow="visible">{dust}</svg></div>'
            f'<div id="vue"><div id="world">{monde}</div></div>'
            f'<div id="vignette" class="ecran"></div><div class="ecran">{caps}</div></div>')
    data = {"cam": film.camera(cam, fin + 0.2), "fps": film.FPS, "gel": [t["gel"], t["s3"]],
            "morphs": [{"id": "vivante", "kf": morph, "style": style}], "ambiance": amb}
    return body, data, fin


# ---------------------------------------------------------------- montage accéléré

VITESSE_VOIX = {"l1": 1.1}            # les autres répliques : 1.17 (sans changer la hauteur de la voix)
VITESSE_DEFAUT = 1.17
ORDRE = ["l1", "s2", "l2", "gel", "s3", "l3a", "l3b", "s4", "l4", "l5", "s5", "l6", "s6", "l7", "l8", "l9", "s7", "l10", "fin"]
APRES = {"l1": 0.25, "l3a": 0.4, "l3b": 0.35, "l9": 0.2, "l10": 0.6}   # respirations gardées après une réplique
KMAX = 1.75                            # accélération maximale des animations


def voix_rapides(dossier):
    """Répliques accélérées (ffmpeg atempo) ; renvoie leurs nouvelles durées."""
    import subprocess
    os.makedirs(dossier, exist_ok=True)
    out = {}
    for nom in TEXTES:
        dst = os.path.join(dossier, f"{nom}.wav")
        k = VITESSE_VOIX.get(nom, VITESSE_DEFAUT)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(VOIX / f"{nom}.wav"), "-filter:a", f"atempo={k}",
                        "-ar", "22050", dst], check=True)
        with wave.open(dst) as w:
            out[nom] = w.getnframes() / w.getframerate()
    return out


def montage(T, dv):
    """Temps du récit (ancien) → temps réel (nouveau) : on resserre tout ce qui n'est pas de la parole."""
    from scipy.interpolate import PchipInterpolator
    old, new = [0.0], [0.0]
    pts = [("debut", 0.0)] + [(k, T[k]) for k in ORDRE]
    for (nom, a), (_, b) in zip(pts, pts[1:]):
        L = b - a
        if nom in dv:
            mini = dv[nom] + APRES.get(nom, 0.12)
        elif nom == "debut":
            mini = 0.55
        elif nom == "gel":
            mini = 0.45
        else:
            mini = 0.3
        nl = min(L, max(mini, L / KMAX))
        old.append(b)
        new.append(new[-1] + nl)
    f = PchipInterpolator(np.array(new), np.array(old))
    duree = new[-1]
    tn = np.arange(int(duree * film.FPS) + 2) / film.FPS
    to = f(np.minimum(tn, duree))
    M = lambda x: float(np.interp(x, to, tn))     # temps du récit → temps réel
    return to, M, duree


# ---------------------------------------------------------------- son

def _voix(nom, dossier):
    x = audio._load_voice(os.path.join(dossier, f"{nom}.wav"))
    if nom == "l1":   # le faux proche, au téléphone
        x = _bp(x, 320, 3400)
        x = np.tanh(x * 2.2) / np.tanh(2.2)
        x = x + np.random.default_rng(3).standard_normal(len(x)) * 0.004
        x = x / (np.max(np.abs(x)) + 1e-9) * 0.8
    return x


def _battement(rng):
    tt = np.arange(int(0.3 * SR)) / SR
    a = np.sin(2 * np.pi * 52 * tt) * np.exp(-tt * 16)
    b = np.sin(2 * np.pi * 46 * tt) * np.exp(-(tt - 0.12).clip(0) * 18) * (tt > 0.12)
    return (a + 0.7 * b) * 0.9


def _vibreur(d=0.5):
    tt = np.arange(int(d * SR)) / SR
    x = np.sign(np.sin(2 * np.pi * 165 * tt)) * 0.5 + np.sin(2 * np.pi * 330 * tt) * 0.3
    return _lp(x, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * tt)) * np.minimum(1, (d - tt) * 30)


def _clic():
    tt = np.arange(int(0.05 * SR)) / SR
    return np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 140) + np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 90) * 0.5


def _bip(f=440, d=0.18):
    tt = np.arange(int(d * SR)) / SR
    return np.sin(2 * np.pi * f * tt) * np.minimum(1, tt * 80) * np.minimum(1, (d - tt) * 60)


def _rembobine(rng, d=0.8):
    n = int(d * SR)
    x = _bp(rng.standard_normal(n), 400, 6000)
    tt = np.arange(n) / n
    sweep = np.sin(2 * np.pi * np.cumsum(2400 - 2000 * tt) / SR) * 0.25
    return (x * 0.6 + sweep) * np.sin(np.pi * tt) ** 1.5


def bande_son(T, dv, M, duree, path, dossier_voix):
    """Tout est placé en temps du récit puis converti en temps réel par M : le son suit le montage accéléré."""
    rng = np.random.default_rng(11)
    t = T
    n = int((duree + 0.3) * SR)
    mus, sfx, vox = np.zeros(n), np.zeros(n), np.zeros(n)

    def add(buf, sig, at_old, g):
        _add(buf, sig, M(at_old), g)

    def accord(notes, t0, dur, g):   # durée convertie en temps réel
        d_new = max(M(t0 + dur) - M(t0), 0.4)
        _add(mus, pad([_note(x) for x in notes], d_new + 0.3), M(t0), g)
    # tension (la mineur) + pulsation sourde qui accélère, coupée net au gel
    for t0 in np.arange(0.3, t["gel"], 2.0):
        accord([45, 57, 60, 64], t0, 2.0, 0.13)
    tb = 0.6
    while tb < t["gel"] - 0.05:
        add(mus, _battement(rng), tb, 0.6)
        tb += 60 / (78 + 22 * (tb / t["gel"]))
    # le temps du récit avance plus vite : on garde un tempo réel régulier pour le mécanisme
    s4, s5, s6 = M(t["s4"]), M(t["s5"]), M(t["s6"])
    for t0 in np.arange(M(t["s3"]), s4, 1.8):
        _add(mus, pad([_note(x) for x in [76, 81, 83, 88]], 2.1), t0, 0.07)
    prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    step = 60 / 116 / 2
    for k, t0 in enumerate(np.arange(s4 + 0.5, s5, step)):
        ch = prog[int((t0 - s4) / (step * 8)) % 4]
        _add(mus, pluck(_note(ch[k % 3] + 12), 0.4), t0, 0.07)
        if k % 2 == 0:
            _add(mus, audio.hat(rng), t0, 0.06)
        if k % 4 == 0:
            _add(mus, audio.kick(), t0, 0.32)
    for i, t0 in enumerate(np.arange(s4 + 0.5, s5, step * 8)):
        _add(mus, pad([_note(x - 12) for x in prog[i % 4]], step * 8 + 0.3), t0, 0.09)
    # la pression : battement qui revient, accélère, puis se relâche
    tb = s5 + 0.3
    while tb < s6 - 0.2:
        u = (tb - s5) / (s6 - s5)
        bpm = 92 + 34 * min(u / 0.75, 1) - (40 * (u - 0.75) / 0.25 if u > 0.75 else 0)
        _add(mus, _battement(rng), tb, 0.65 * (1 - max(0, u - 0.85) * 4))
        tb += 60 / bpm
    for t0 in np.arange(s5, s6, 1.8):
        _add(mus, pad([_note(x) for x in [50, 62, 65, 67]], 2.1), t0, 0.11)
    # apaisement : do - sol - la m - fa, plus ouvert
    cal = [[48, 60, 64, 67, 72], [43, 59, 62, 67, 74], [45, 57, 60, 64, 72], [41, 57, 60, 65, 69]]
    for i, t0 in enumerate(np.arange(s6 + 0.1, duree, 2.0)):
        _add(mus, pad([_note(x) for x in cal[i % 4]], 2.4), t0, 0.12)
        for j in range(4):
            _add(mus, pluck(_note(cal[i % 4][1 + j % 4] + 12), 0.7), t0 + j * 0.5, 0.05)
    fl = int(0.8 * SR)
    mus[-fl:] *= np.linspace(1, 0.15, fl)
    g0, g1 = int(M(t["gel"]) * SR), int(M(t["s3"]) * SR)            # coupure nette de la musique pendant le gel
    k = int(0.03 * SR)
    mus[g0:g0 + k] *= np.linspace(1, 0, k)
    mus[g0 + k:g1] = 0
    # bruitages synchronisés avec l'image (instants du récit)
    add(sfx, _vibreur(0.4), 0.0, 0.35)
    add(sfx, _clic(), 0.88, 0.5)
    add(sfx, audio.swell(rng, 0.8), t["s2"] + 0.4, 0.12)
    add(sfx, audio.swell(rng, 0.8), t["l2"] + 2.0, 0.1)
    add(sfx, audio.impact(rng), t["s3"], 0.34)
    add(sfx, audio.swell(rng, 1.2), t["s3"] + 0.4, 0.12)
    add(sfx, _rembobine(rng), t["s4"], 0.3)
    add(sfx, _clic(), t["l4"] + 1.1, 0.35)
    add(sfx, audio.swell(rng, 0.8), t["l4"] + 1.5, 0.1)
    for j in range(8):
        add(sfx, _bip(1200 + 140 * (j % 4), 0.05), t["l4"] + 3.0 + j * 0.26, 0.06)
    add(sfx, audio.swell(rng, 1.0), t["l4"] + 3.9, 0.12)
    for j in range(2):
        add(sfx, _bip(660, 0.12), t["l5"] + 1.6 + j * 0.45, 0.09)
        add(sfx, _bip(880, 0.12), t["l5"] + 1.78 + j * 0.45, 0.09)
    add(sfx, audio.swell(rng, 1.0), t["s5"] + 0.2, 0.12)
    add(sfx, _clic(), t["l7"] + 0.95, 0.4)
    add(sfx, _bip(480, 0.14), t["l7"] + 1.25, 0.07)
    add(sfx, _bip(480, 0.14), t["l7"] + 1.5, 0.07)
    add(sfx, _clic(), t["l8"] + 1.0, 0.3)
    add(sfx, _clic(), t["l8"] + 2.0, 0.3)
    add(sfx, _bip(440, 0.35), t["l8"] + 2.5, 0.04)
    for i, m in enumerate([72, 76, 79]):
        _add(sfx, pluck(_note(m), 1.0), M(t["l9"] + 0.55) + i * 0.06, 0.12)
    add(sfx, audio.swell(rng, 0.8), t["s7"] + 0.3, 0.1)
    for i, m in enumerate([67, 72, 76, 79]):
        _add(sfx, pluck(_note(m), 1.3), M(t["l10"] + 0.8) + i * 0.07, 0.1)
    # voix (déjà accélérées)
    for nom in ["l1", "l2", "l3a", "l3b", "l4", "l5", "l6", "l7", "l8", "l9", "l10"]:
        _add(vox, _voix(nom, dossier_voix), M(t[nom]), 1.0 if nom != "l1" else 0.85)
    env = film.smooth(np.abs(vox)[::441], 0.5)
    env = np.interp(np.arange(n) / 441, np.arange(len(env)), env)
    env = env / (env.max() + 1e-9)
    duck = 1 - 0.5 * np.clip(env * 4, 0, 1)                            # la musique s'efface sous la voix
    mix = mus * duck + sfx * (0.6 + 0.4 * duck) + vox * 0.95
    mix = np.tanh(mix * 1.2) / np.tanh(1.2)
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.88
    data = (np.stack([mix, mix], axis=1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    return path


def sous_titres(T, dv, M, path):
    """Sous-titres synchronisés (fichier à part, pas incrustés)."""
    def ts(x):
        h, r = divmod(x, 3600)
        m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"
    blocs = []
    for nom in ["l1", "l2", "l3a", "l3b", "l4", "l5", "l6", "l7", "l8", "l9", "l10"]:
        texte = TEXTES[nom]
        morceaux = [m.strip() for m in texte.replace("? ", "?|").replace(". ", ".|").split("|") if m.strip()]
        tot = sum(len(m) for m in morceaux)
        t0 = M(T[nom])
        for m in morceaux:
            dur = dv[nom] * len(m) / tot
            blocs.append((t0, t0 + dur, ("— " if nom == "l1" else "") + m))
            t0 += dur
    lignes = [f"{i}\n{ts(a)} --> {ts(b)}\n{txt}\n" for i, (a, b, txt) in enumerate(blocs, 1)]
    Path(path).write_text("\n".join(lignes), encoding="utf-8")
    return path


def main(out_dir):
    import tempfile
    T, d = timeline()
    body, data, fin = build(T, d)
    os.makedirs(out_dir, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        dv = voix_rapides(tmp)
        warp, M, duree = montage(T, dv)
        data["warp"] = [round(float(x), 4) for x in warp]
        frames = os.environ.get("FILM_FRAMES")
        if frames:
            return film.render_film(body, data, duree, os.path.join(out_dir, "film.mp4"), None,
                                    frames=[float(x) for x in frames.split(",")])
        wav = bande_son(T, dv, M, duree, os.path.join(out_dir, "film.wav"), tmp)
        sous_titres(T, dv, M, os.path.join(out_dir, "sous-titres.srt"))
        out = film.render_film(body, data, duree, os.path.join(out_dir, "reel.mp4"), wav)
        os.remove(wav)
    print(f"[film] {out} ({duree:.1f} s)")
    return out


if __name__ == "__main__":
    main(sys.argv[1])
