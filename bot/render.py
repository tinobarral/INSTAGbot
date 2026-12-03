"""Rendu des slides selon la DA « Savoir Paraître » (planche identité Instagram).

Chaque slide est une page HTML (gabarits de la planche) capturée en JPEG 1080x1350
par un navigateur sans interface (Playwright / Chromium).

Format "post" (par défaut) : une seule image, gabarit « Post actu — titre choc »
  (photo + voile Nuit, ou fond Nuit + motif du logo sans photo).

Format "carrousel" :
  - couverture photo   : photo plein cadre + voile Nuit (« actu chaude »)
  - couverture sans photo : fond Nuit + motif du logo (« décryptage »)
  - slides de contenu  : fond Papier, un point par slide
  - slide de fin       : abonnement + Enregistre / Partage / Ton avis ?
"""
import html
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
W, H = 1080, 1350

NUIT, ENCRE, BRUME, PAPIER = "#0D2239", "#071423", "#9FB3C8", "#F2F5F9"
LIGNE, ARDOISE, TEXTE_PAPIER = "#24405F", "#3E5670", "#24384F"

ARROW = '<path d="M5 12h14M13 6l6 6-6 6"/>'
LOGO_ARC = "M55.2 69.3A20 20 0 1 1 69.3 55.2"


def esc(s):
    return html.escape(s or "", quote=True)


def highlight(text, keyword, accent):
    """Met UN mot-clé du titre en couleur Signal (règle de la planche)."""
    t = esc(text)
    k = esc(keyword or "").strip()
    if k:
        m = re.search(re.escape(k), t, re.I)
        if m:
            return t[:m.start()] + f'<span style="color:{accent}">{t[m.start():m.end()]}</span>' + t[m.end():]
    return t


def logo(size, bg=NUIT, stroke_bg=LIGNE, fg="#FFFFFF", dot="#FFFFFF", sw=5, filled=False):
    ring = f'<circle cx="50" cy="50" r="50" fill="{bg}"/>' if filled else \
        f'<circle cx="50" cy="50" r="49.5" fill="{bg}" stroke="{stroke_bg}" stroke-width="1.5"/>'
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 100 100" aria-hidden="true">{ring}'
            f'<path d="{LOGO_ARC}" fill="none" stroke="{fg}" stroke-width="{sw}" stroke-linecap="round"/>'
            f'<circle cx="64.1" cy="64.1" r="6.5" fill="{dot}"/></svg>')


def font_css():
    """Polices : fichiers locaux du dépôt, sinon Google Fonts, sinon Anton en secours."""
    f = lambda name: (FONTS / name).as_uri()
    css = []
    for name, weight in [("Inter-Regular.otf", 400), ("Inter-Medium.otf", 500), ("Inter-SemiBold.otf", 600)]:
        if (FONTS / name).exists():
            css.append(f"@font-face{{font-family:'Inter';src:url('{f(name)}');font-weight:{weight}}}")
    for name, weight in [("JetBrainsMono-Regular.ttf", 500), ("JetBrainsMono-Bold.ttf", 700)]:
        if (FONTS / name).exists():
            css.append(f"@font-face{{font-family:'JetBrains Mono';src:url('{f(name)}');font-weight:{weight}}}")
    archivo = FONTS / "Archivo-Variable.ttf"
    ok = archivo.exists() and archivo.stat().st_size > 50_000 and archivo.read_bytes()[:4] in (b"\x00\x01\x00\x00", b"true")
    if ok:
        css.append(f"@font-face{{font-family:'Archivo';src:url('{archivo.as_uri()}');"
                   "font-weight:100 900;font-stretch:62% 125%}")
    if (FONTS / "Anton-Regular.ttf").exists():
        css.append(f"@font-face{{font-family:'Anton';src:url('{f('Anton-Regular.ttf')}')}}")
    if (FONTS / "Montserrat-Variable.ttf").exists():
        css.append(f"@font-face{{font-family:'Montserrat';src:url('{f('Montserrat-Variable.ttf')}');font-weight:100 900}}")
    link = "" if ok else (
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..900'
        '&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500;700&display=swap">')
    return link, "\n".join(css)


BASE_CSS = """
body{margin:0;background:#000}
.slide{position:relative;width:1080px;height:1350px;overflow:hidden;box-sizing:border-box;font-family:'Inter',sans-serif}
.mono{font-family:'JetBrains Mono',monospace}
.display{font-family:'Archivo','Anton',sans-serif;font-weight:850;font-stretch:78%;text-transform:uppercase;letter-spacing:-0.5px}
"""

# Réduit la taille d'un titre jusqu'à ce qu'il tienne dans sa hauteur max.
FIT_JS = """
async () => {
  await document.fonts.ready;
  for (const el of document.querySelectorAll('[data-fit]')) {
    const maxH = parseFloat(el.dataset.fit), minS = parseFloat(el.dataset.min || 56);
    let s = parseFloat(getComputedStyle(el).fontSize);
    while (el.scrollHeight > maxH && s > minS) { s -= 2; el.style.fontSize = s + 'px'; }
  }
  const imgs = [...document.images].map(i => i.complete ? 1 : new Promise(r => { i.onload = i.onerror = r; }));
  await Promise.all(imgs);
}
"""


def page(body, head_link, fonts):
    from . import style_impact
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8">{head_link}'
            f'<style>{fonts}{BASE_CSS}{style_impact.CSS}</style></head><body>{body}</body></html>')


def header(cfg, right_html):
    """Logo + @ en haut à gauche, tag catégorie en haut à droite (slides sombres)."""
    return (f'<div style="position:absolute;top:56px;left:56px;right:56px;display:flex;align-items:center;justify-content:space-between">'
            f'<div style="display:flex;align-items:center;gap:16px">{logo(64)}'
            f'<div class="mono" style="font-weight:700;font-size:24px;text-shadow:0 1px 8px rgba(7,20,35,0.6)">{esc(cfg["handle"])}</div></div>'
            f'{right_html}</div>')


def tag(text, accent, filled_bg=True):
    bg = f"background:{ENCRE};" if filled_bg else ""
    return (f'<div class="mono" style="font-weight:700;font-size:24px;letter-spacing:2px;padding:10px 18px;{bg}'
            f'border:2px solid {accent};color:{accent}">{esc(text.upper())}</div>')


def bottom_block(post, cfg, date):
    """Date · source, titre choc avec mot-clé Signal, ligne « ce que ça change » + rond flèche (gabarit Post actu)."""
    a = cfg["accent"]
    c = post["cover"]
    return f'''<div style="position:absolute;left:56px;right:56px;bottom:56px;display:flex;flex-direction:column;gap:28px">
<div class="mono" style="display:flex;align-items:center;gap:14px;font-weight:500;font-size:24px;color:{BRUME}"><div style="width:16px;height:16px;border-radius:50%;background:{a}"></div>{date} · Source : {esc(post["source_media"])}</div>
<div class="display" data-fit="312" data-min="72" style="font-size:108px;line-height:0.94">{highlight(c["titre"], c.get("mot_cle"), a)}</div>
<div style="display:flex;align-items:center;justify-content:space-between;gap:24px;padding-top:24px;border-top:2px solid {LIGNE}">
<div style="font-size:28px;font-weight:500;color:{BRUME}">{esc(c.get("sous_titre", ""))}</div>
<div style="flex-shrink:0;width:64px;height:64px;border-radius:50%;background:{a};display:flex;align-items:center;justify-content:center"><svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="{ENCRE}" stroke-width="2.5" stroke-linecap="square">{ARROW}</svg></div>
</div></div>'''


def cover_photo(post, cfg, photo_uri, credit, date):
    """Actu chaude : photo plein cadre + voile Nuit."""
    credit_html = ""  # crédit photo : uniquement dans la description (choix éditorial)
    return f'''<div class="slide" style="background:{NUIT};color:#fff">
<img src="{photo_uri}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:center 30%">
<div style="position:absolute;left:0;right:0;bottom:0;height:900px;background:linear-gradient(180deg,rgba(13,34,57,0) 0%,rgba(13,34,57,0.85) 38%,{NUIT} 62%)"></div>
<div style="position:absolute;left:0;right:0;top:0;height:260px;background:linear-gradient(180deg,rgba(7,20,35,0.55),rgba(7,20,35,0))"></div>
{header(cfg, tag(post["categorie"], cfg["accent"]))}
{credit_html}
{bottom_block(post, cfg, date)}</div>'''


def post_plain(post, cfg, date):
    """Post unique sans photo : fond Nuit + grand motif du logo, même bas de page que le Post actu."""
    a = cfg["accent"]
    return f'''<div class="slide" style="background:{NUIT};color:#fff">
<svg style="position:absolute;right:-220px;top:-120px" width="1000" height="1000" viewBox="0 0 100 100"><path d="M59.4 84.5A42 42 0 1 1 84.5 59.4" fill="none" stroke="#1A3350" stroke-width="1.2" stroke-linecap="round"/><circle cx="74.7" cy="74.7" r="14" fill="none" stroke="{a}" stroke-width="1.2"/></svg>
{header(cfg, tag(post["categorie"], a))}
{bottom_block(post, cfg, date)}</div>'''


def cover_plain(post, cfg, total):
    a = cfg["accent"]
    c = post["cover"]
    n = len(post["points"])
    dots = f'<div style="width:36px;height:12px;border-radius:6px;background:{a}"></div>' + \
        "".join(f'<div style="width:12px;height:12px;border-radius:50%;background:{LIGNE}"></div>' for _ in range(min(total - 1, 6)))
    return f'''<div class="slide" style="background:{NUIT};color:#fff">
<svg style="position:absolute;right:-180px;bottom:-160px" width="900" height="900" viewBox="0 0 100 100"><path d="M59.4 84.5A42 42 0 1 1 84.5 59.4" fill="none" stroke="#1A3350" stroke-width="1.2" stroke-linecap="round"/><circle cx="74.7" cy="74.7" r="14" fill="none" stroke="{a}" stroke-width="1.2"/></svg>
{header(cfg, tag(post["categorie"], a, filled_bg=False))}
<div style="position:absolute;left:56px;right:56px;top:300px;display:flex;flex-direction:column;gap:36px">
<div class="mono" style="font-weight:700;font-size:28px;letter-spacing:3px;color:{BRUME}">{n} POINTS À RETENIR</div>
<div class="display" data-fit="470" data-min="72" style="font-size:124px;line-height:0.92">{highlight(c["titre"], c.get("mot_cle"), a)}</div>
<div style="font-size:32px;line-height:1.4;color:{BRUME};max-width:760px">{esc(c.get("sous_titre", ""))}</div>
</div>
<div style="position:absolute;left:56px;bottom:64px;display:flex;align-items:center;gap:18px">
<div style="display:flex;gap:10px">{dots}</div>
<div class="mono" style="font-weight:700;font-size:24px;letter-spacing:2px">SWIPE</div>
<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="square">{ARROW}</svg>
</div></div>'''


def visual_block(point, photo_uri, accent):
    grid = ("background-color:#E3E9F0;background-image:linear-gradient(#D3DCE6 1px,transparent 1px),"
            "linear-gradient(90deg,#D3DCE6 1px,transparent 1px);background-size:48px 48px;")
    ch = point.get("chiffre") or {}
    if ch.get("valeur"):
        return (f'<div style="flex-grow:1;min-height:0;{grid}display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;padding:32px">'
                f'<div class="display" data-fit="300" data-min="80" style="font-size:200px;line-height:0.9;color:{NUIT};text-align:center">{esc(ch["valeur"])}</div>'
                f'<div style="width:72px;height:8px;background:{accent}"></div>'
                f'<div class="mono" style="font-weight:700;font-size:26px;letter-spacing:1.5px;color:{ARDOISE};text-align:center;max-width:820px">{esc(ch.get("legende", "").upper())}</div></div>')
    if photo_uri:
        return (f'<div style="flex-grow:1;min-height:0;position:relative;background:{NUIT}">'
                f'<img src="{photo_uri}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></div>')
    return (f'<div style="flex-grow:1;min-height:0;{grid}display:flex;align-items:center;justify-content:center">'
            f'<svg width="260" height="260" viewBox="0 0 100 100"><path d="{LOGO_ARC}" fill="none" stroke="#C5D1DE" stroke-width="3" stroke-linecap="round"/>'
            f'<circle cx="64.1" cy="64.1" r="6" fill="{accent}"/></svg></div>')


def content_slide(i, total, num, point, post, cfg, photo_uri):
    a = cfg["accent"]
    counter = f'<div class="mono" style="font-weight:700;font-size:22px;color:{ARDOISE}">{i} / {total}</div>'
    return f'''<div class="slide" style="background:{PAPIER};color:{ENCRE};padding:56px;display:flex;flex-direction:column;gap:44px">
<div style="display:flex;align-items:center;justify-content:space-between">
<div style="display:flex;align-items:center;gap:16px">{logo(56, filled=True)}<div class="mono" style="font-weight:700;font-size:22px">{esc(cfg["handle"])}</div></div>
{counter}</div>
<div style="display:flex;flex-direction:column;gap:30px">
<div class="mono" style="align-self:flex-start;font-weight:700;font-size:44px;padding:14px 22px;background:{NUIT};color:{a}">{num:02d}</div>
<div class="display" data-fit="250" data-min="56" style="font-size:84px;line-height:0.96;font-stretch:80%">{esc(point["titre"])}</div>
<div data-fit="320" data-min="28" style="font-size:36px;line-height:1.45;color:{TEXTE_PAPIER};max-width:940px">{esc(point["texte"])}</div>
</div>
{visual_block(point, photo_uri, a)}
<div class="mono" style="display:flex;align-items:center;justify-content:space-between;font-weight:500;font-size:20px;color:{ARDOISE}">
<div>Source : {esc(post["source_media"])}</div>
<div style="display:flex;align-items:center;gap:12px">Suite<div style="width:40px;height:40px;border-radius:50%;background:{NUIT};display:flex;align-items:center;justify-content:center"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="square">{ARROW}</svg></div></div>
</div></div>'''


def end_slide(total, cfg):
    a = cfg["accent"]
    btn = lambda icon, label: (f'<div style="display:flex;align-items:center;gap:12px;padding:16px 24px;border:2px solid {LIGNE};font-size:24px;font-weight:600">'
                               f'<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2">{icon}</svg>{label}</div>')
    return f'''<div class="slide" style="background:{NUIT};color:#fff;padding:56px;display:flex;flex-direction:column;justify-content:space-between;align-items:center;text-align:center">
<div class="mono" style="font-weight:700;font-size:22px;color:{BRUME};align-self:flex-end">{total} / {total}</div>
<div style="display:flex;flex-direction:column;align-items:center;gap:48px">
{logo(200, bg=ENCRE, stroke_bg=LIGNE, dot=a, sw=4.6)}
<div class="display" style="font-size:112px;line-height:0.92">{highlight(cfg["fin_titre"], cfg["fin_mot_cle"], a)}</div>
<div class="mono" style="font-weight:700;font-size:32px">{esc(cfg["handle"])}</div>
</div>
<div style="display:flex;gap:20px">
{btn('<path d="M6 3h12v18l-6-4-6 4z"/>', "Enregistre")}
{btn('<path d="M22 3L11 14M22 3l-7 19-4-8-8-4z"/>', "Partage")}
{btn('<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.7A8 8 0 1 1 21 12z"/>', "Ton avis ?")}
</div></div>'''


def _incrustation(post):
    """Image ronde en incrustation : post["incrustation"] = {"banque": slug, "image": "n.jpg"} ou "slug/n.jpg"."""
    inc = post.get("incrustation")
    if not inc:
        return None
    if isinstance(inc, dict):
        inc = f'{inc.get("banque")}/{inc.get("image", "1.jpg")}'
    f = ROOT / "banque" / inc
    return f.resolve().as_uri() if f.exists() else None


def build_pages(post, cfg, photo=None, credit=None):
    photo_uri = Path(photo).resolve().as_uri() if photo else None
    date = datetime.now(ZoneInfo("Europe/Paris")).strftime("%d.%m.%Y")
    if cfg.get("style") == "impact":
        from . import style_impact
        bodies = [style_impact.cover(post, cfg, photo_uri, _incrustation(post))]
        car = post.get("carrousel") or {}
        if car.get("slides"):  # carrousel « tendance » : couverture + une slide par point + fin
            slides = car["slides"][:6]
            total = len(slides) + 2
            bodies[0] = bodies[0][:bodies[0].rindex("</div>")] + style_impact.glisse() + "</div>"
            bodies += [style_impact.slide_point(sp, k, total, cfg) for k, sp in enumerate(slides, 2)]
            bodies.append(style_impact.slide_fin(car.get("fin"), total, cfg))
            return bodies
        if post.get("trio"):  # 2e slide : 3 bandeaux photo légendés
            pans = []
            for p in post["trio"]:
                f = ROOT / "banque" / p["visuel"]
                if f.exists():
                    pans.append(dict(p, uri=f.resolve().as_uri()))
            if len(pans) == 3:
                bodies.append(style_impact.trio(pans, cfg))
        return bodies
    if cfg.get("format", "post") != "carrousel":
        return [cover_photo(post, cfg, photo_uri, credit, date) if photo_uri else post_plain(post, cfg, date)]
    points = post["points"]
    total = len(points) + 2
    bodies = [cover_photo(post, cfg, photo_uri, credit, date) if photo_uri else cover_plain(post, cfg, total)]
    photo_used = False
    for k, pt in enumerate(points, 1):
        use_photo = None
        if photo_uri and not photo_used and not (pt.get("chiffre") or {}).get("valeur") and cfg.get("photo_dans_slides", True):
            use_photo, photo_used = photo_uri, True
        bodies.append(content_slide(k + 1, total, k, pt, post, cfg, use_photo))
    bodies.append(end_slide(total, cfg))
    return bodies


def _launch(p):
    try:
        return p.chromium.launch()
    except Exception:
        for exe in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
            if os.path.exists(exe):
                return p.chromium.launch(executable_path=exe)
        raise


def render(post, out_dir, cfg, photo=None, credit=None):
    """Crée slide_1.jpg … slide_N.jpg dans out_dir et renvoie leurs chemins."""
    from playwright.sync_api import sync_playwright
    from . import style_impact

    os.makedirs(out_dir, exist_ok=True)
    link, fonts = font_css()
    paths = []
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        browser = _launch(p)
        pg = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        for i, body in enumerate(build_pages(post, cfg, photo, credit), 1):
            f = Path(tmp) / f"slide_{i}.html"
            f.write_text(page(body, link, fonts), encoding="utf-8")
            pg.goto(f.as_uri(), wait_until="load")
            pg.evaluate(FIT_JS)
            pg.evaluate(style_impact.LAYOUT_JS)
            out = os.path.join(out_dir, f"slide_{i}.jpg")
            pg.locator(".slide").screenshot(path=out, type="jpeg", quality=92)
            paths.append(out)
        browser.close()
    return paths
