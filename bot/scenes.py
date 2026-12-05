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
        if i in vo and len(vo[i]) > 2:
            out[-1]["role"] = vo[i][2]
        if i in vo and len(vo[i]) > 4 and vo[i][4]:
            out[-1]["sous"] = sous_titres(vo[i][4], t + 0.35, fin, p.get("mots_cles"), p.get("affichage"))
        t = fin
    return {"plans": out, "outro": round(t, 3), "duree": round(t + 2.0, 3)}


class _Muet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a, **k):
        pass


VIDES = {"LE", "LA", "LES", "L", "UN", "UNE", "DES", "DE", "DU", "D", "ET", "EN", "AU", "AUX", "A", "SA", "SON", "SES", "TA", "TON", "TES",
         "MA", "MON", "PAR", "QUE", "QUI", "TU", "TE", "IL", "ELLE", "CE", "CA", "EST", "POUR", "SUR", "PAS", "NE", "SI"}


def _norm(w):
    import unicodedata
    w = unicodedata.normalize("NFD", w.upper())
    return "".join(c for c in w if c.isalnum())


def _affichage(mots, affichage):
    """« treize euros cinquante » (écrit pour la voix) → « 13,50 € » à l'écran : les mots de la phrase sont fusionnés."""
    mots = [dict(x) for x in mots]
    toks = [_norm(x["w"]) for x in mots]
    for phrase, disp in (affichage or {}).items():
        pt = [_norm(t) for t in phrase.split() if _norm(t)]
        i = 0
        while pt and i <= len(mots) - len(pt):
            if toks[i:i + len(pt)] == pt:
                last = mots[i + len(pt) - 1]
                fin = last["w"][len(last["w"].rstrip(".,;:!?…\u202F ")):]
                mots[i:i + len(pt)] = [{"w": disp + fin, "a": mots[i]["a"], "b": last["b"]}]
                toks[i:i + len(pt)] = [_norm(disp)]
            i += 1
    return mots


def sous_titres(mots, debut, fin_plan, mots_cles=None, affichage=None):
    """Sous-titres dynamiques : groupes de 1 à 5 mots, coupés à la ponctuation et aux pauses, mots-clés repérés.
    affichage : {"phrase dite": "texte affiché"} pour montrer des chiffres quand la voix les dit en toutes lettres."""
    mots = _affichage(mots, affichage)
    m = [{"w": x["w"], "a": round(debut + x["a"], 3), "b": round(debut + x["b"], 3), "kw": False} for x in mots if x["w"].strip()]
    for x in m:   # affichage : on garde ? et !, on retire . , ; : …
        x["d"] = x["w"].rstrip(".,;:…\u202F ") or x["w"]
    toks = [_norm(x["w"].split("\u202F")[0]) for x in m]
    for k in mots_cles or []:
        kt = [_norm(x) for x in str(k).split() if _norm(x)]
        trouve = False
        for j, tk in enumerate(toks):            # mot-clé affiché d'un bloc (« 4 928 € »)
            if len(kt) > 1 and tk == _norm(k):
                m[j]["kw"] = trouve = True
        for i in range(len(toks) - len(kt) + 1):
            if kt and toks[i:i + len(kt)] == kt:
                for j in range(i, i + len(kt)):
                    m[j]["kw"] = trouve = True
        if not trouve:
            for j, tk in enumerate(toks):
                if tk in kt and tk not in VIDES and len(tk) >= 2:
                    m[j]["kw"] = True
    groupes, cur = [], []
    for i, x in enumerate(m):
        if cur:
            prec = cur[-1]
            lie = toks[i - 1].isdigit() or toks[i - 1] in VIDES      # « 2 | minutes », « de | la » : on ne coupe pas
            n_max, c_max = (4, 19) if lie else (3, 16)
            if prec["kw"] and x["kw"]:                                # ni au milieu d'un mot-clé (« David | Allen »)
                n_max, c_max = 5, 24
            coupe = (len(cur) >= n_max or sum(len(y["d"]) + 1 for y in cur) + len(x["d"]) > c_max
                     or prec["w"][-1] in ".,;:!?…" or x["a"] - prec["b"] > 0.35)
            if coupe:
                report = []
                if prec["kw"] and x["kw"] and prec["w"][-1] not in ".,;:!?…":   # le mot-clé passe en entier au groupe suivant
                    while len(cur) > 1 and cur[-1]["kw"]:
                        report.insert(0, cur.pop())
                groupes.append(cur)
                cur = report
        cur.append(x)
    if cur:
        groupes.append(cur)
    out = []
    for g, grp in enumerate(groupes):
        nxt = groupes[g + 1][0]["a"] if g + 1 < len(groupes) else min(grp[-1]["b"] + 0.5, fin_plan - 0.08)
        out.append({"a": grp[0]["a"], "b": round(max(nxt, grp[-1]["b"]), 3), "mots": grp})
    return out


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
        vo, statut = voix_plans(sc, cfg, str(tmp))
        print(f"[scenes] voix off : {statut}")
        if sc.get("voix_seule"):    # étape 1 d'un rendu local : GitHub synthétise les voix (mises en cache), l'image se fait ailleurs
            with open(os.path.join(os.path.dirname(out_path) or ".", "voix_off.json"), "w", encoding="utf-8") as fh:
                json.dump({"statut": statut, "voix_seule": True}, fh, ensure_ascii=False, indent=1)
            return None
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
        fps = int(sc.get("fps") or FPS)
        try:
            url = f"http://127.0.0.1:{srv.server_address[1]}/js/index.html"
            ts = [float(x) for x in frames] if frames else [i / fps for i in range(int(tim["duree"] * fps))]
            fdir = tmp / "f"; fdir.mkdir()
            jobs = [(i, t, f"{os.path.splitext(out_path)[0]}_t{t:.2f}.jpg" if frames else str(fdir / f"f_{i:05d}.jpg")) for i, t in enumerate(ts)]
            nproc = 1 if frames or len(jobs) < 400 else max(1, min(4, (os.cpu_count() or 2)))
            if nproc == 1:
                _render_frames(url, jobs)
            else:   # plusieurs navigateurs en parallèle (processus « spawn » : pas de blocage dû à fork + threads)
                import multiprocessing as mp
                from concurrent.futures import ProcessPoolExecutor
                parts = [jobs[j::nproc] for j in range(nproc)]
                print(f"[scenes] {len(jobs)} images à {fps} i/s, {nproc} navigateurs", flush=True)
                with ProcessPoolExecutor(nproc, mp_context=mp.get_context("spawn")) as ex:
                    list(ex.map(_render_frames, [url] * nproc, parts))
        finally:
            srv.shutdown()
        if frames:
            return None
        # son : musique de l'utilisateur, voix, bruitages aux changements de plan
        events = []
        for i, pt in enumerate(tim["plans"]):
            if sc.get("ultra"):
                events += _sons_ultra(plans[i], pt, i)
                continue
            if i:
                events.append((pt["t0"] - 0.05, "whoosh"))
            events.append((pt["t0"] + 0.3, "softpop" if plans[i].get("type") in ("scene", None) else "pop"))
            if plans[i].get("chiffre"):
                events.append((pt["t0"] + 0.45, "impact"))
        events += [(tim["outro"], "reveal"), (tim["outro"] + 0.9, "chime")]
        voices = [(tim["plans"][i]["voix"], vo[i][0]) for i in sorted(vo)]
        mus = cfg.get("musique_reels") or {}
        piste = ROOT / mus["fichier"] if mus.get("fichier") else None
        sans = sc.get("musique") is False      # ex. vidéo TikTok : le son tendance est ajouté à la publication
        wav = audio.make_audio(str(tmp / "son.wav"), tim["duree"], events, mood="aucune" if sans else "motion",
                               piste=None if sans else (piste if piste and piste.exists() else None), piste_debut=mus.get("debut", 0.0), voices=voices or None)
        tmp_out = out_path + ".tmp.mp4"
        qual = ["-preset", "medium", "-crf", "16", "-tune", "animation", "-maxrate", "24M", "-bufsize", "48M"] if sc.get("ultra") else ["-preset", "veryfast", "-crf", "20"]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(tmp / "f/f_%05d.jpg"), "-i", wav,
                        "-shortest", "-c:v", "libx264", *qual, "-pix_fmt", "yuv420p", "-r", str(fps),
                        "-c:a", "aac", "-b:a", "256k" if sc.get("ultra") else "192k", "-movflags", "+faststart", tmp_out], check=True)
        os.replace(tmp_out, out_path)
    trace = {"statut": statut, "style": sc.get("style"), "duree_reel": tim["duree"],
             "lignes": [{"plan": i, "debut": tim["plans"][i]["voix"], "duree": round(vo[i][1], 2), "texte": vo[i][3]} for i in sorted(vo)]}
    with open(os.path.join(os.path.dirname(out_path) or ".", "voix_off.json"), "w", encoding="utf-8") as fh:
        json.dump(trace, fh, ensure_ascii=False, indent=1)
    return out_path


def _render_frames(url, jobs):
    """Ouvre la page dans un navigateur et enregistre les images demandées [(i, t, fichier)]."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = _launch_gl(p)
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto(url)
        pg.wait_for_function("window.ready || window.err", timeout=90000)
        err = pg.evaluate("window.err || ''")
        if err:
            raise RuntimeError(f"page des scènes : {err[:400]}")
        for n, (i, t, name) in enumerate(jobs):
            pg.evaluate(f"setT({t})")
            pg.screenshot(path=name, type="jpeg", quality=92, clip={"x": 0, "y": 0, "width": 1080, "height": 1920})
            if n and n % 250 == 0:
                print(f"[scenes] {os.getpid()} : {n}/{len(jobs)} images", flush=True)
        b.close()


def _mot_t(pt, mot):
    for g in pt.get("sous") or []:
        for m in g["mots"]:
            if _norm(m.get("d", "")) == _norm(mot) or _norm(m["w"]) == _norm(mot):
                return m["a"]
    return None


def _sons_ultra(p, pt, i):
    """Bruitages d'un plan « ultra » : transition, ambiance continue, sons ponctuels, coupes des sous-scènes."""
    t0, t1 = pt["t0"], pt["t1"]
    ev = []
    tr = p.get("transition", "fondu")
    if i:
        ev.append((t0 - 0.05, "impact" if tr == "flash" else "whoosh" if tr in ("whip", "zoom") else "whoosh_doux"))
    # sous-scènes : début de chaque morceau (mot dit ou fraction du plan)
    morceaux = [(t0, p)]
    for e in p.get("sequence") or []:
        a = (_mot_t(pt, e["mot"]) if e.get("mot") else None)
        a = (a - 0.08) if a is not None else t0 + e.get("de", 0) * (t1 - t0)
        if a > t0 + 0.05:
            morceaux.append((a, {**p, **e}))
            ev.append((a, "whoosh"))
    if p.get("boucle"):
        n, pw = p["boucle"].get("n", 10), p["boucle"].get("puissance", 0.6)
        for j in range(1, n):
            ev.append((t0 + ((j / n) ** pw) * (t1 - t0), "tick"))
    for j, (a, q) in enumerate(morceaux):
        b = morceaux[j + 1][0] if j + 1 < len(morceaux) else t1
        for amb in [q["ambiance"]] if isinstance(q.get("ambiance"), str) else (q.get("ambiance") or []):
            ev.append((a - 0.1, "amb_" + amb, b - a + 0.45))
        for son in q.get("sons") or []:
            at = _mot_t(pt, son["mot"]) if son.get("mot") else None
            ev.append((at if at is not None else a + son.get("de", 0.2) * (b - a), son["son"]))
    if (p.get("chiffre") or {}).get("mot"):
        at = _mot_t(pt, p["chiffre"]["mot"])
        if at is not None:
            ev.append((at, "impact"))
    return ev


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
    if not os.environ.get("ELEVENLABS_API_KEY") and not (ROOT / "voix" / "cache").exists():
        return {}, "secret ELEVENLABS_API_KEY absent"
    champ = "voix" if any((p.get("voix") or "").strip() for p in plans) else "texte"
    lignes = [(i, p[champ].strip(), p.get("role") if roles.get(p.get("role")) else "narrateur")
              for i, p in enumerate(plans) if (p.get(champ) or "").strip()]
    total = sum(len(t) for _, t, _ in lignes)
    if total > max(el.get("max_caracteres_reel", 800), sc.get("max_caracteres") or 0):
        return {}, f"texte de voix off trop long ({total} caractères)"
    vitesse = 1 / float(el.get("vitesse_reels", 1.0))
    out = {}
    for i, texte, role in lignes:
        wav = os.path.join(dossier, f"voix_{i}.wav")
        try:
            d, mots = moteur.synth_elevenlabs_mots(texte, wav, roles[role], el.get("modele", "eleven_multilingual_v2"),
                                                   vitesse, (el.get("reglages") or {}).get(role))
        except Exception as e:
            return {}, f"ElevenLabs a échoué ({str(e)[:160]}) : Reel sans voix"
        out[i] = (wav, d, role, texte, mots)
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
