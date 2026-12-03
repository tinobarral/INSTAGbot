"""Reels « illustration animée » et « 3D légère » (styles validés le 03/12), écrits sous forme de script.

post.json → "scenes": {"style": "illustration" | "3d", "plans": [ … ]}
Chaque plan : {"type": …, "texte": sous-titre, "mots_cles": […], "voix": phrase dite (facultative), "role": "secondaire"?, "chiffre": {valeur, unite}?}
  Illustration — "scene" {decor: salon|cuisine|bureau|rue, perso: alex|sam|noa, posture: debout|assis,
                 geste: repos|telephone|pouce|pense|pointe|fete|bras_croises|tape|lave|regarde, emotion: neutre|content|surpris|
                 inquiet|fatigue|pensif|rire|soulage, emotion_fin?, camera: large|proche, miroir?, accessoire: vaisselle?, vaisselle: [début, fin]?,
                 bulle: {texte}?, ecran_mini: notif|alerte|ok}
               — "icone" {icone: horloge|liste|ampoule|calendrier|piece|cadenas|bouclier|alerte|colis|cible|graphique|coeur, options?, decor?}
               — "telephone" {ecran: {…}, pouce: survol|tape|aucun, pouce_vers: bouton|lien, alerte?: true}
  3D           — "heros" {objet} | "duo" {objets: [a, b], flux?: true|"rouge"} | "trio" {objets: [a, b, c]} | "ecran" {objet: telephone|ordinateur, ecran, curseur?: bouton|lien}
                 objets : telephone, ordinateur, carte, piece, cadenas, routeur, alerte, bouclier, colis, horloge, graphique
                 (un objet peut être {"nom": …, "ecran"|"texte"|"valeurs"|"etat": …})
Écrans : {type: verrouille {notif:{app,texte}} | message {expediteur, texte, lien?, surligne?, bouton?, reponse?} | alerte {titre, texte} |
          ok {titre, texte} | liste {titre, items:[{label, valeur?, coche?, alerte?}]} | jauge {titre, valeur, label} | wifi {reseaux:[{nom, info?, alerte?}]} | appel {nom, numero}}
"""
import json
import math
import os
import shutil
import subprocess
import tempfile
import threading
import functools
import http.server
import socketserver
from pathlib import Path

from . import audio
from .motion import FPS

ROOT = Path(__file__).resolve().parent.parent
JS = Path(__file__).resolve().parent / "scenes_js"
THREE_DIRS = [os.environ.get("THREE_DIR", ""), "/home/claude/three_dl/three", "/tmp/three/node_modules/three", str(ROOT / "node_modules/three")]


def three_dir():
    for d in THREE_DIRS:
        if d and (Path(d) / "build/three.module.js").exists():
            return Path(d)
    raise RuntimeError("three.js introuvable (THREE_DIR)")


def timings(plans, vo, cfg=None):
    """Durée de chaque plan = sa phrase + une respiration (ou une durée de lecture sans voix).
    Les changements de plan tombent sur un demi-temps de la musique (comme les Reels motion)."""
    mus = (cfg or {}).get("musique_reels") or {}
    pas, ph = (mus.get("temps") or 0) / 2, mus.get("phase", 0.0)
    out, t = [], 0.0
    for i, p in enumerate(plans):
        if i in vo:
            d = max(2.4, 0.35 + vo[i][1] + 0.45)
        else:
            d = max(2.6, 1.0 + 0.058 * len(p.get("voix") or p.get("texte") or ""))
        fin = t + d
        if pas:
            fin = ph + math.ceil((fin - ph) / pas - 1e-6) * pas
        out.append({"t0": round(t, 3), "t1": round(fin, 3), "voix": round(t + 0.35, 3)})
        t = fin
    return {"plans": out, "outro": round(t, 3), "duree": round(t + 2.0, 3)}


class _Muet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a, **k):
        pass


def _serve(root):
    h = functools.partial(_Muet, directory=str(root))
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def make_scene_reel(post, out_path, cfg, frames=None):
    from playwright.sync_api import sync_playwright
    sc = post["scenes"]
    plans = sc["plans"]
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        # voix off (même règles que les Reels motion : Hugo, voix secondaire Niet, tout ou rien)
        vo, statut = voix_plans(sc, cfg, str(tmp)) if not frames else ({}, "aperçu sans voix")
        print(f"[scenes] voix off : {statut}")
        tim = timings(plans, vo, cfg)
        # page : fichiers JS + three.js + polices servis par un petit serveur local
        site = tmp / "site"
        shutil.copytree(JS, site / "js")
        os.symlink(three_dir(), site / "three")
        os.symlink(ROOT / "fonts", site / "fonts")
        page = (JS / "page.html").read_text(encoding="utf-8")
        page = (page.replace("__FONTS__", "/fonts").replace("__THREE__", "/three").replace("__KWCSS__", _kw_css())
                .replace("__SCRIPT__", json.dumps({**sc, "handle": cfg.get("handle"), "slogan": cfg.get("slogan_scenes", "BUSINESS · TECH · MOTIVATION")}, ensure_ascii=False))
                .replace("__TIM__", json.dumps(tim)))
        (site / "js" / "index.html").write_text(page, encoding="utf-8")
        srv = _serve(site)
        try:
            with sync_playwright() as p:
                b = _launch_gl(p)
                pg = b.new_page(viewport={"width": 1080, "height": 1920})
                pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/js/index.html")
                pg.wait_for_function("window.ready || window.err", timeout=90000)
                err = pg.evaluate("window.err || ''")
                if err:
                    raise RuntimeError(f"page des scènes : {err[:400]}")
                ts = [float(x) for x in frames] if frames else [i / FPS for i in range(int(tim["duree"] * FPS))]
                fdir = tmp / "f"; fdir.mkdir()
                for i, t in enumerate(ts):
                    pg.evaluate(f"setT({t})")
                    name = f"{os.path.splitext(out_path)[0]}_t{t:.2f}.jpg" if frames else str(fdir / f"f_{i:04d}.jpg")
                    pg.screenshot(path=name, type="jpeg", quality=90, clip={"x": 0, "y": 0, "width": 1080, "height": 1920})
                b.close()
        finally:
            srv.shutdown()
        if frames:
            return None
        # son : musique de l'utilisateur, voix, bruitages aux changements de plan
        events = []
        for i, pt in enumerate(tim["plans"]):
            if i:
                events.append((pt["t0"] - 0.05, "whoosh"))
            events.append((pt["t0"] + 0.3, "softpop" if plans[i].get("type") in ("scene", None) else "pop"))
            if plans[i].get("chiffre"):
                events.append((pt["t0"] + 0.45, "impact"))
        events += [(tim["outro"], "reveal"), (tim["outro"] + 0.9, "chime")]
        voices = [(tim["plans"][i]["voix"], vo[i][0]) for i in sorted(vo)]
        mus = cfg.get("musique_reels") or {}
        piste = ROOT / mus["fichier"] if mus.get("fichier") else None
        wav = audio.make_audio(str(tmp / "son.wav"), tim["duree"], events, mood="motion",
                               piste=piste if piste and piste.exists() else None, piste_debut=mus.get("debut", 0.0), voices=voices or None)
        tmp_out = out_path + ".tmp.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(tmp / "f/f_%04d.jpg"), "-i", wav,
                        "-shortest", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp_out], check=True)
        os.replace(tmp_out, out_path)
    trace = {"statut": statut, "style": sc.get("style"), "duree_reel": tim["duree"],
             "lignes": [{"plan": i, "debut": tim["plans"][i]["voix"], "duree": round(vo[i][1], 2), "texte": vo[i][3]} for i in sorted(vo)]}
    with open(os.path.join(os.path.dirname(out_path) or ".", "voix_off.json"), "w", encoding="utf-8") as fh:
        json.dump(trace, fh, ensure_ascii=False, indent=1)
    return out_path


def voix_plans(sc, cfg, dossier):
    """Une réplique par plan ({plan: (wav, durée, rôle, texte)}, statut). Sans aucun champ "voix", les sous-titres sont lus."""
    from . import voix as moteur
    el = cfg.get("elevenlabs") or {}
    roles = el.get("voix") or {}
    plans = sc["plans"]
    if not el.get("reels") or sc.get("voix_off") is False:
        return {}, "voix off désactivée"
    if not roles.get("narrateur"):
        return {}, "aucune voix de narrateur dans config.json"
    if not os.environ.get("ELEVENLABS_API_KEY"):
        return {}, "secret ELEVENLABS_API_KEY absent"
    champ = "voix" if any((p.get("voix") or "").strip() for p in plans) else "texte"
    lignes = [(i, p[champ].strip(), p.get("role") if roles.get(p.get("role")) else "narrateur")
              for i, p in enumerate(plans) if (p.get(champ) or "").strip()]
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


GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]


def _launch_gl(p):
    """Chrome avec WebGL logiciel (SwiftShader) : marche sans carte graphique, sur GitHub comme en local."""
    for exe in (os.environ.get("CHROME_PATH", ""), "/usr/bin/google-chrome"):
        if exe and os.path.exists(exe):
            return p.chromium.launch(executable_path=exe, args=GL_ARGS)
    return p.chromium.launch(args=GL_ARGS)


def _kw_css():
    from . import style_impact
    return style_impact.CSS
