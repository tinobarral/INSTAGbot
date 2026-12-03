"""Moteur de « petits films » en motion design (scènes écrites à la main, caméra continue).

Un film = un décor SVG/HTML dont chaque élément porte ses animations en attributs data-* (temps
absolus, en secondes), une liste d'images clés de caméra, une forme « vivante » qui se transforme
(onde → fil → cercle → bouton…), des textes à l'écran posés au mot près, une bande-son mixée.

Attributs reconnus (t = temps absolu ; les animations « d'ambiance » utilisent un temps qui peut être
figé, cf. gel=[début, fin]) :
  data-kf='[[t,x,y,rot,echelle,opacite],...]'   trajectoire d'un groupe SVG (interpolation douce)
  data-show="t_in,t_out,durée"                  apparition / disparition en fondu
  data-draw="t,durée"                           tracé progressif (élément avec pathLength="1")
  data-pop="t"                                  apparition avec rebond
  data-pulse="t0,période,r0,t1"                 onde qui s'élargit (cercle)
  data-shake="t0,t1,amplitude"                  vibration (téléphone)
  data-spin="vitesse,cx,cy"                     rotation continue
  data-bars="t0,t1,amplitude,phase"             barre d'égaliseur (hauteur animée)
  data-tap="t"                                  cercle d'appui du doigt
  data-fill='[[t,"#hex"],...]'                  couleur de remplissage animée
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from . import render, style_impact

W, H, FPS = 1080, 1920, 30


def smooth(arr, sigma_s):
    sig = max(sigma_s * FPS, 0.5)
    k = np.arange(-int(3 * sig), int(3 * sig) + 1)
    g = np.exp(-0.5 * (k / sig) ** 2)
    g /= g.sum()
    pad = len(k) // 2
    a = np.concatenate([np.full(pad, arr[0]), arr, np.full(pad, arr[-1])])
    return np.convolve(a, g, mode="valid")


def camera(keys, duree, sigma=0.12):
    """keys : [(t, x, y, échelle, rotation)] ; interpolation smootherstep (zoom exponentiel), puis lissage."""
    n = int(duree * FPS) + 2
    t = np.arange(n) / FPS
    keys = sorted(keys)
    kt = np.array([k[0] for k in keys])
    out = {c: np.zeros(n) for c in "xysr"}
    for i in range(n):
        j = np.searchsorted(kt, t[i], side="right") - 1
        if j < 0:
            a = b = keys[0]
            u = 0
        elif j >= len(keys) - 1:
            a = b = keys[-1]
            u = 0
        else:
            a, b = keys[j], keys[j + 1]
            u = (t[i] - a[0]) / max(b[0] - a[0], 1e-6)
        e = u * u * u * (u * (u * 6 - 15) + 10)
        out["x"][i] = a[1] + (b[1] - a[1]) * e
        out["y"][i] = a[2] + (b[2] - a[2]) * e
        out["s"][i] = np.exp(np.log(a[3]) + (np.log(b[3]) - np.log(a[3])) * e)
        out["r"][i] = a[4] + (b[4] - a[4]) * e
    for c in "xyr":
        out[c] = smooth(out[c], sigma)
    out["s"] = np.exp(smooth(np.log(out["s"]), sigma))
    v = np.hypot(np.gradient(out["x"]), np.gradient(out["y"])) * out["s"]
    return {"x": out["x"].round(2).tolist(), "y": out["y"].round(2).tolist(), "s": out["s"].round(4).tolist(),
            "r": out["r"].round(3).tolist(), "v": v.round(2).tolist()}


CSS = """
body{margin:0;background:#000}
.film{position:relative;width:1080px;height:1920px;overflow:hidden}
#fond{position:absolute;inset:0}
#vue{position:absolute;inset:0}
#world{position:absolute;left:0;top:0;transform-origin:0 0}
#world > svg{position:absolute;overflow:visible}
.ecran{position:absolute;inset:0;pointer-events:none}
.cap{position:absolute;left:90px;right:90px;display:flex;justify-content:center;align-items:flex-end}
.cap .impact{width:900px}
.cap{z-index:0}
.cap::before{content:'';position:absolute;left:-140px;right:-140px;top:-90px;bottom:-70px;z-index:-1;
  background:radial-gradient(58% 55% at 50% 58%,rgba(4,9,20,0.78),rgba(4,9,20,0.45) 55%,rgba(4,9,20,0) 100%)}
.impact .l{perspective:700px}
.impact .l span span{display:inline-block}
.kwc{color:transparent;background-image:linear-gradient(180deg,#FF8A7E 0%,#FF5A4E 100%);-webkit-background-clip:text;background-clip:text;
  padding-top:0.22em;margin-top:-0.22em}
.ui{font-family:'Inter',sans-serif}
.uib{font-family:'Montserrat',sans-serif;font-weight:800}
"""

JS = r"""
const D = window.__DATA, C = D.cam;
const ease = u => u * u * u * (u * (u * 6 - 15) + 10);
const eout = x => 1 - Math.pow(1 - x, 3);
const back = x => { const c1 = 1.7, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const cl = x => Math.max(0, Math.min(1, x));
let READY = false, ANIM = [], MORPHS = [], CAPS = [];
const N = 160;

function hexrgb(h) { const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
function mixc(a, b, u) { const A = hexrgb(a), B = hexrgb(b); return `rgb(${A.map((v, i) => Math.round(v + (B[i] - v) * u)).join(',')})`; }
function kfval(kf, t) {   // [[t, v1, v2...]] -> valeurs interpolées
  if (t <= kf[0][0]) return kf[0].slice(1);
  for (let i = 0; i < kf.length - 1; i++) { const a = kf[i], b = kf[i + 1];
    if (t <= b[0]) { const u = ease((t - a[0]) / Math.max(b[0] - a[0], 1e-6));
      return a.slice(1).map((v, k) => typeof v === 'string' ? (u < 0.5 ? v : b[k + 1]) : v + (b[k + 1] - v) * u); } }
  return kf[kf.length - 1].slice(1);
}
function animT(t) { if (!D.gel) return t; const [a, b] = D.gel; return t < a ? t : (t < b ? a : t - (b - a)); }

// ---- formes « vivantes » : chaque forme donne N points, on interpole d'une forme à l'autre ----
function speech(u, ta, seed) {   // une voix : salves irrégulières
  const s = Math.sin, g = 0.55 + 0.45 * s(ta * 2.3 + seed) * s(ta * 0.9 + 1.7 * seed);
  return g * (s(u * 38 + ta * 9) * 0.6 + s(u * 71 - ta * 13 + seed) * 0.3 + s(u * 17 + ta * 4) * 0.4);
}
function shape(sp, ta) {
  const P = [];
  if (sp.k === 'onde') {   // cx, cy, w, a (amplitude), seed, calme (0..1)
    for (let i = 0; i < N; i++) { const u = i / (N - 1), env = Math.pow(Math.sin(Math.PI * u), 0.8);
      const y = sp.calme ? Math.sin(u * 14 + ta * 3) * 0.5 : speech(u, ta, sp.seed || 0);
      P.push([sp.cx - sp.w / 2 + sp.w * u, sp.cy + sp.a * env * y]); }
  } else if (sp.k === 'ligne') {   // pts : polyligne
    const pts = sp.pts, L = []; let tot = 0;
    for (let i = 1; i < pts.length; i++) { const d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); L.push(d); tot += d; }
    for (let i = 0; i < N; i++) { let d = tot * i / (N - 1), k = 0; while (k < L.length - 1 && d > L[k]) { d -= L[k]; k++; }
      const f = L[k] ? d / L[k] : 0; let x = pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, y = pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f;
      if (sp.vib) y += sp.vib * Math.sin(i * 0.9 - ta * 14) * Math.sin(Math.PI * i / (N - 1));
      P.push([x, y]); }
  } else if (sp.k === 'cercle') {   // cx, cy, r, wob, a0
    for (let i = 0; i < N; i++) { const th = (sp.a0 || Math.PI / 2) + 2 * Math.PI * i / (N - 1);
      const r = sp.r * (1 + (sp.wob || 0) * Math.sin(7 * th + ta * 5) * Math.sin(3 * th - ta * 2));
      P.push([sp.cx + r * Math.cos(th), sp.cy + r * Math.sin(th)]); }
  }
  return P;
}
function morphPts(m, t, ta) {
  const K = m.kf;
  if (t <= K[0].t) return shape(K[0].s, ta);
  for (let i = 0; i < K.length - 1; i++) { const a = K[i], b = K[i + 1];
    if (t <= b.t) { const u = ease((t - a.t) / Math.max(b.t - a.t, 1e-6)), A = shape(a.s, ta), B = shape(b.s, ta);
      return A.map((p, k) => [p[0] + (B[k][0] - p[0]) * u, p[1] + (B[k][1] - p[1]) * u]); } }
  return shape(K[K.length - 1].s, ta);
}

function init() {
  document.querySelectorAll('[data-kf],[data-show],[data-draw],[data-pop],[data-pulse],[data-shake],[data-spin],[data-bars],[data-tap],[data-fill],[data-grow],[data-flow],[data-drift],[data-count],[data-beat],[data-flicker]')
    .forEach(el => { ANIM.push(el); if (el.dataset.kf) el._kf = JSON.parse(el.dataset.kf); if (el.dataset.fill) el._fill = JSON.parse(el.dataset.fill);
      if (el.dataset.draw) el.style.strokeDasharray = '1 1'; });
  D.morphs.forEach(m => MORPHS.push([document.getElementById(m.id), m]));
  document.querySelectorAll('.impact .l > span > span').forEach(w => {   // « ≠ » absent de la police : « = » barré
    if (w.textContent.trim() === '≠') { w.innerHTML = '<svg viewBox="0 0 60 100" style="height:0.74em;width:0.46em;vertical-align:baseline;overflow:visible">'
      + '<rect x="2" y="26" width="56" height="14" rx="3" fill="#fff"/><rect x="2" y="60" width="56" height="14" rx="3" fill="#fff"/>'
      + '<rect x="24" y="4" width="12" height="92" rx="5" fill="#FF5A4E" transform="rotate(24 30 50)"/></svg>'; } });
  document.querySelectorAll('.cap').forEach(c => {
    const [a] = c.dataset.show.split(',').map(parseFloat);
    c.querySelectorAll('.impact .l > span > span').forEach((w, k) => { w._rise = a + 0.05 + k * 0.09; });
    CAPS.push(c);
  });
  READY = true;
}

window.setT = (tn) => {
  if (!READY) init();
  // montage accéléré : le temps « du récit » avance plus vite que le temps réel là où il n'y a rien à attendre
  let t = tn, rate = 1;
  if (D.warp) { const i = Math.min(Math.round(tn * D.fps), D.warp.length - 1); t = D.warp[i];
    rate = (D.warp[Math.min(i + 1, D.warp.length - 1)] - D.warp[Math.max(i - 1, 0)]) * D.fps / 2; }
  const ta = animT(t);
  const f = Math.min(Math.round(t * D.fps), C.x.length - 1);
  const cx = C.x[f], cy = C.y[f], s = C.s[f], r = C.r[f];
  document.getElementById('world').style.transform = `translate(540px, 960px) rotate(${r}deg) scale(${s}) translate(${-cx}px, ${-cy}px)`;
  const v = C.v[f] * rate, vue = document.getElementById('vue');
  if (v > 7) { document.getElementById('mbg').setAttribute('stdDeviation', `${Math.min(v * 0.2, 14).toFixed(1)} ${Math.min(v * 0.04, 3).toFixed(1)}`); vue.style.filter = 'url(#mb)'; }
  else vue.style.filter = 'none';
  // ambiance globale : couleur du fond, vignette (resserrement), parallaxe
  const [fond, vig] = kfval(D.ambiance, t);
  document.getElementById('fond').style.background = `radial-gradient(85% 60% at 50% 52%, ${mixc(fond, '#FFFFFF', 0.06)} 0%, ${fond} 55%, ${mixc(fond, '#000000', 0.55)} 100%)`;
  document.getElementById('vignette').style.background = `radial-gradient(${vig}% ${vig * 0.62}% at 50% 56%, rgba(3,8,18,0) 55%, rgba(3,8,18,0.92) 100%)`;
  document.querySelectorAll('.para').forEach(p => { const k = parseFloat(p.dataset.k);
    p.style.transform = `translate(${-cx * s * k % 2400}px, ${-cy * s * k}px)`; });
  for (const el of ANIM) {
    const ds = el.dataset; let op = null;
    if (el._kf) { const [x, y, rot, sc, o] = kfval(el._kf, t); el.setAttribute('transform', `translate(${x} ${y}) rotate(${rot}) scale(${sc})`); op = o; }
    if (ds.show) { const [a, b, d] = ds.show.split(',').map(parseFloat); const u = Math.min(cl((t - a) / (d || 0.4)), cl((b - t) / (d || 0.4))); op = (op === null ? 1 : op) * eout(u); }
    if (ds.draw) { const [a, d] = ds.draw.split(',').map(parseFloat); el.style.strokeDashoffset = 1 - eout(cl((t - a) / d)); }
    if (ds.pop) { const a = parseFloat(ds.pop); const u = cl((t - a) / 0.45); el.style.transformBox = 'fill-box'; el.style.transformOrigin = 'center';
      el.style.transform = `scale(${u > 0 ? back(u) : 0})`; if (op === null) op = u > 0 ? 1 : 0; }
    if (ds.grow) { const [a, d, s0, s1] = ds.grow.split(',').map(parseFloat); const u = ease(cl((t - a) / d)); el.style.transformBox = 'fill-box'; el.style.transformOrigin = 'center';
      el.style.transform = `scale(${s0 + (s1 - s0) * u})`; }
    if (ds.pulse) { const [a, per, r0, b] = ds.pulse.split(',').map(parseFloat); const on = t >= a && (!b || t < b);
      const u = on ? ((ta - animT(a)) % per) / per : 0; el.setAttribute('r', r0 * (1 + 0.6 * eout(u))); op = (op === null ? 1 : op) * (on ? 0.8 * (1 - u) : 0); }
    if (ds.shake) { const [a, b, amp] = ds.shake.split(',').map(parseFloat); const on = t >= a && t < b && ((t - a) % 0.9) < 0.55;
      const k = on ? amp : 0; el.setAttribute('transform', `translate(${k * Math.sin(t * 190)} ${k * 0.4 * Math.cos(t * 230)}) rotate(${k * 0.25 * Math.sin(t * 170)})`); }
    if (ds.spin) { const [vv, x, y] = ds.spin.split(',').map(parseFloat); el.setAttribute('transform', `rotate(${ta * vv} ${x} ${y})`); }
    if (ds.bars) { const [a, b, amp, ph] = ds.bars.split(',').map(parseFloat); const on = t >= a && t < b;
      const h = on ? amp * (0.25 + 0.75 * Math.abs(speech(ph / 40, ta, ph))) : amp * 0.12;
      el.setAttribute('height', h); el.setAttribute('y', -h / 2); }
    if (ds.tap) { const a = parseFloat(ds.tap); const u = cl((t - a) / 0.6); el.setAttribute('r', 20 + 90 * eout(u)); op = u > 0 && u < 1 ? 0.8 * (1 - u) : 0; }
    if (el._fill) { const i = el._fill.findIndex(([tt]) => tt > t); const a = el._fill[Math.max(0, (i < 0 ? el._fill.length : i) - 1)], b = el._fill[i < 0 ? el._fill.length - 1 : i];
      const u = b[0] > a[0] ? ease(cl((t - a[0]) / (b[0] - a[0]))) : 1; el.style.fill = mixc(a[1], b[1], u); }
    if (ds.flow) {   // particule qui suit un chemin en boucle : "idChemin,période,phase,t0,t1"
      const [id, per, ph, a, b] = ds.flow.split(','); const path = document.getElementById(id);
      const A = parseFloat(a), B = parseFloat(b || 1e9);
      if (path) { if (!path._len) path._len = path.getTotalLength();
        const u = ((((ta - animT(A)) / parseFloat(per)) + parseFloat(ph)) % 1 + 1) % 1; const q = path.getPointAtLength(u * path._len);
        el.setAttribute('transform', `translate(${q.x} ${q.y})`);
        const on = t >= A && t < B; op = (op === null ? 1 : op) * (on ? Math.min(1, u * 8, (1 - u) * 8) : 0); } }
    if (ds.drift) {  // bouffée qui monte, grossit et s'efface : "t0,t1,période,phase,dx,dy,s0,s1"
      const [a, b, per, ph, dx, dy, s0, s1] = ds.drift.split(',').map(parseFloat);
      const on = t >= a && t < b; const u = (((ta - a) / per + ph) % 1 + 1) % 1;
      el.setAttribute('transform', `translate(${dx * u} ${dy * u}) scale(${s0 + (s1 - s0) * u})`);
      op = (op === null ? 1 : op) * (on ? Math.sin(Math.PI * u) : 0); }
    if (ds.count) {  // compteur : "valeur,t0,durée"
      const [to, a, d] = ds.count.split(',').map(parseFloat); const u = eout(cl((t - a) / d));
      el.textContent = (ds.pre || '') + Math.round(to * u).toLocaleString('fr-FR').replace(/\u202f/g, '\u00a0') + (ds.suf || ''); }
    if (ds.beat) {   // battement : "période,amplitude"
      const [per, amp] = ds.beat.split(',').map(parseFloat); const u = (ta % per) / per;
      const k = 1 + amp * (Math.exp(-Math.pow((u - 0.1) / 0.06, 2)) + 0.6 * Math.exp(-Math.pow((u - 0.32) / 0.06, 2)));
      el.style.transformBox = 'fill-box'; el.style.transformOrigin = 'center'; el.style.transform = `scale(${k})`; }
    if (ds.flicker) { // braise / LED qui scintille : "t0,t1"
      const [a, b] = ds.flicker.split(',').map(parseFloat); const on = t >= a && t < b;
      op = (op === null ? 1 : op) * (on ? 0.75 + 0.25 * Math.sin(ta * 23) * Math.sin(ta * 7.3 + 1) : 0); }
    if (op !== null) el.style.opacity = op;
  }
  for (const [el, m] of MORPHS) {
    const P = morphPts(m, t, ta);
    el.setAttribute('d', 'M' + P.map(p => p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join('L'));
    if (m.style) { const [w, col, o] = kfval(m.style, t); el.style.strokeWidth = w; el.style.stroke = col; el.style.opacity = o; }
  }
  for (const c of CAPS) { const [a, b] = c.dataset.show.split(',').map(parseFloat);
    const out = cl((t - b) / 0.35); c.style.opacity = t < a ? 0 : 1 - out; c.style.filter = out > 0.01 ? `blur(${10 * out}px)` : 'none';
    c.style.transform = `translateY(${-40 * eout(out)}px)`;
    c.querySelectorAll('.impact .l > span > span').forEach(w => { const u = eout(cl((t - w._rise) / 0.35));
      w.style.opacity = u; w.style.transform = `translateY(${(1 - u) * 0.5}em) rotateX(${(1 - u) * 70}deg)`; w.style.filter = u < 0.99 ? `blur(${(1 - u) * 6}px)` : 'none'; }); }
};
"""

STRIP_COLORS = {}


def caption(texte, t_in, t_out, mots_bleus=(), mots_corail=(), top=250, maxh=380, maxs=170):
    """Mots-clés à l'écran (2 à 5 mots), posés au moment où ils prennent leur sens."""
    words = style_impact.words_json(texte, list(mots_bleus), auto_noms=False, corail=list(mots_corail))
    return (f'<div class="cap" data-show="{t_in:.2f},{t_out:.2f}" style="top:{top}px;height:{maxh}px">'
            f'<div class="impact" data-impact="{maxh}" data-max="{maxs}" data-lh="1.06" data-justify="0" data-words="{words}"></div></div>')


def render_film(html_body, data, duree, out_path, wav_path, frames=None):
    from playwright.sync_api import sync_playwright
    link, fonts = render.font_css()
    page = (f'<!doctype html><html lang="fr"><head><meta charset="utf-8">{link}<style>{fonts}{render.BASE_CSS}'
            f'{style_impact.CSS}{CSS}</style></head><body>{html_body}'
            f'<script>window.__DATA = {json.dumps(data)};</script><script>{JS}</script></body></html>')
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        f = Path(tmp) / "film.html"
        f.write_text(page, encoding="utf-8")
        browser = render._launch(p)
        pg = browser.new_page(viewport={"width": W, "height": H})
        pg.goto(f.as_uri(), wait_until="load")
        pg.evaluate(style_impact.LAYOUT_JS)
        if frames:
            outs = []
            for ts in frames:
                pg.evaluate(f"setT({ts})")
                o = f"{os.path.splitext(out_path)[0]}_t{ts}.jpg"
                pg.screenshot(path=o, type="jpeg", quality=88, clip={"x": 0, "y": 0, "width": W, "height": H})
                outs.append(o)
            browser.close()
            return outs
        for i in range(int(duree * FPS)):
            pg.evaluate(f"setT({i / FPS})")
            pg.screenshot(path=f"{tmp}/f_{i:05d}.jpg", type="jpeg", quality=90, clip={"x": 0, "y": 0, "width": W, "height": H})
        browser.close()
        tmp_out = out_path + ".tmp.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f_%05d.jpg", "-i", wav_path,
                        "-shortest", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp_out], check=True)
        os.replace(tmp_out, out_path)
    return out_path
