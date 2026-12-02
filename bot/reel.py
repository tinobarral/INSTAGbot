"""Reel vertical (1080x1920, ~13 s) dans la DA Savoir Paraître, à partir d'un post.

Déroulé :
  0 – 3,5 s   accroche : photo en zoom lent + titre qui apparaît ligne par ligne
  3,5 – 11 s  3 faits clés qui s'empilent (champ "reel.points" du post)
  11 – 13 s   fin : logo, @compte, « Tous les détails en légende »

Rendu : une page HTML pilotée image par image (Playwright), puis encodage MP4 avec ffmpeg.
Pas de musique : l'ajouter dans l'appli Instagram (sons tendance) si publication manuelle.
"""
import os
import subprocess
import tempfile
from pathlib import Path

from . import render

W, H, FPS, DUREE = 1080, 1920, 30, 13.0

CSS = """
.reel{position:relative;width:1080px;height:1920px;overflow:hidden;background:#0D2239;color:#fff;font-family:'Inter',sans-serif}
.bg{position:absolute;inset:0;background-size:cover;background-position:center 35%}
.veil{position:absolute;inset:0;background:linear-gradient(180deg,rgba(7,20,35,.55) 0%,rgba(13,34,57,.25) 30%,rgba(13,34,57,.88) 58%,#0D2239 80%)}
.line{display:block;opacity:0;transform:translateY(40px)}
.fact{display:flex;gap:24px;align-items:flex-start;padding:30px 32px;background:rgba(7,20,35,.72);border-left:0;border:2px solid #24405F;opacity:0;transform:translateX(-60px)}
.num{flex-shrink:0;font-family:'JetBrains Mono',monospace;font-weight:700;font-size:38px;padding:8px 14px;background:#071423;color:var(--a)}
.ftxt{font-size:44px;line-height:1.25;font-weight:600}
.end{position:absolute;inset:0;background:#0D2239;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:56px;opacity:0;text-align:center}
"""

# Animation déterministe : setT(t) place chaque élément à l'instant t (en secondes).
JS = """
window.setT = (t) => {
  const ease = x => 1 - Math.pow(1 - Math.min(Math.max(x, 0), 1), 3);
  const bg = document.querySelector('.bg');
  bg.style.transform = `scale(${1.08 + 0.10 * Math.min(t / 11, 1)})`;
  document.querySelectorAll('.line').forEach((el, i) => {
    const k = ease((t - 0.25 - i * 0.35) / 0.45);
    el.style.opacity = k; el.style.transform = `translateY(${40 * (1 - k)}px)`;
  });
  const top = document.querySelector('.titleblock');
  const up = ease((t - 3.3) / 0.6);
  top.style.transform = `translateY(${-560 * up}px) scale(${1 - 0.28 * up})`;
  document.querySelectorAll('.fact').forEach((el, i) => {
    const k = ease((t - 3.9 - i * 2.2) / 0.5);
    el.style.opacity = k; el.style.transform = `translateX(${-60 * (1 - k)}px)`;
  });
  const end = document.querySelector('.end');
  const e = ease((t - 11.0) / 0.5);
  end.style.opacity = e;
  const dot = document.querySelector('.enddot');
  if (dot) dot.style.transform = `scale(${0.6 + 0.4 * ease((t - 11.3) / 0.4)})`;
};
"""


def _page(post, cfg, photo_uri):
    a = cfg["accent"]
    c = post["cover"]
    # titre découpé en lignes (~15 caractères) ; les mots du mot-clé passent en couleur Signal
    titre, kw = c["titre"], (c.get("mot_cle") or "").strip()
    k0 = titre.lower().find(kw.lower()) if kw else -1
    k1 = k0 + len(kw) if k0 >= 0 else -1
    words, pos = [], 0
    for w in titre.split(" "):
        i = titre.index(w, pos)
        pos = i + len(w)
        hl = k0 >= 0 and i < k1 and pos > k0
        words.append(f'<span style="color:{a}">{render.esc(w)}</span>' if hl else render.esc(w))
        words[-1] = (words[-1], len(w))
    fixed, cur, n = [], [], 0
    for html_w, ln_w in words:
        if cur and n + 1 + ln_w > 15:
            fixed.append(" ".join(cur))
            cur, n = [], 0
        cur.append(html_w)
        n += ln_w + (1 if n else 0)
    fixed.append(" ".join(cur))
    lines_html = "".join(f'<span class="line">{ln}</span>' for ln in fixed)

    points = (post.get("reel") or {}).get("points") or []
    facts = "".join(
        f'<div class="fact"><div class="num">{i:02d}</div><div class="ftxt">{render.esc(p)}</div></div>'
        for i, p in enumerate(points[:3], 1))
    bg = f"background-image:url('{photo_uri}')" if photo_uri else \
        "background:radial-gradient(circle at 80% 20%,#1A3350,#0D2239 60%)"
    tag = render.esc(post.get("categorie", "").upper())
    return f'''<div class="reel" style="--a:{a}">
<div class="bg" style="{bg}"></div><div class="veil"></div>
<div style="position:absolute;top:150px;left:64px;right:64px;display:flex;align-items:center;justify-content:space-between">
  <div style="display:flex;align-items:center;gap:18px">{render.logo(76)}<div class="mono" style="font-weight:700;font-size:30px">{render.esc(cfg["handle"])}</div></div>
  <div class="mono" style="font-weight:700;font-size:28px;letter-spacing:2px;padding:10px 18px;background:#071423;border:2px solid {a};color:{a}">{tag}</div>
</div>
<div class="titleblock" style="position:absolute;left:64px;right:64px;top:880px;transform-origin:left top">
  <div class="display" style="font-size:132px;line-height:0.95">{lines_html}</div>
</div>
<div style="position:absolute;left:64px;right:64px;top:780px;display:flex;flex-direction:column;gap:28px">{facts}</div>
<div class="end">
  {render.logo(220, bg="#071423", dot=a, sw=4.6).replace('<circle cx="64.1"', '<circle class="enddot" style="transform-origin:64px 64px" cx="64.1"')}
  <div class="display" style="font-size:96px;line-height:0.95;padding:0 80px">TOUS LES DÉTAILS<br><span style="color:{a}">EN LÉGENDE</span></div>
  <div class="mono" style="font-weight:700;font-size:38px">{render.esc(cfg["handle"])}</div>
  <div style="font-size:34px;color:#9FB3C8">Abonne-toi pour l'actu tech, sans le bruit</div>
</div>
</div>'''


def make_reel(post, out_path, cfg, photo=None):
    from playwright.sync_api import sync_playwright

    link, fonts = render.font_css()
    photo_uri = Path(photo).resolve().as_uri() if photo else None
    html = (f'<!doctype html><html lang="fr"><head><meta charset="utf-8">{link}<style>{fonts}{render.BASE_CSS}{CSS}</style>'
            f'</head><body>{_page(post, cfg, photo_uri)}<script>{JS}</script></body></html>')
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        f = Path(tmp) / "reel.html"
        f.write_text(html, encoding="utf-8")
        browser = render._launch(p)
        pg = browser.new_page(viewport={"width": W, "height": H})
        pg.goto(f.as_uri(), wait_until="load")
        pg.evaluate("async () => { await document.fonts.ready; await Promise.all([...document.images].map(i => i.complete || new Promise(r => i.onload = i.onerror = r))); }")
        n = int(DUREE * FPS)
        for i in range(n):
            pg.evaluate(f"setT({i / FPS})")
            pg.locator(".reel").screenshot(path=f"{tmp}/f_{i:04d}.jpg", type="jpeg", quality=90)
        browser.close()
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f_%04d.jpg",
            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-shortest", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out_path,
        ], check=True)
    return out_path
