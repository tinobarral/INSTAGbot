"""DA « Impact » (v2) : photo plein cadre qui plonge dans le noir, très gros titre condensé
justifié sur toute la largeur, mots-clés en bleu texturé, label de marque centré entre deux filets,
pastille ronde en incrustation reliée par une flèche dessinée.

Règles maintenues : pas de portrait (univers de la personnalité seulement), crédits dans la
description uniquement, logo jamais sujet principal.

Activée par "style": "impact" dans config.json (sinon l'ancienne DA reste utilisée).
"""
import html
import json
import re
from pathlib import Path

NOIR = "#000000"
NBSP = chr(0x202F)   # espace fine insécable : jamais élargie par la justification
BLEU, BLEU_CLAIR = "#3D8BFF", "#7DBBFF"


def esc(s):
    return html.escape(s or "", quote=True)


# Texture « glace brossée » des mots-clés : stries blanches horizontales sur dégradé bleu.
_TEXTURE = (
    "<svg xmlns='http://www.w3.org/2000/svg' width='900' height='260'>"
    "<filter id='n' x='0' y='0'><feTurbulence type='fractalNoise' baseFrequency='0.006 0.11' numOctaves='3' seed='11'/>"
    "<feColorMatrix values='0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.7 -0.95'/></filter>"
    "<rect width='100%' height='100%' filter='url(%23n)'/></svg>"
)
TEXTURE_URI = "data:image/svg+xml;utf8," + _TEXTURE.replace("<", "%3C").replace(">", "%3E").replace("#", "%23")

CSS = f"""
.impact{{font-family:'Anton',sans-serif;text-transform:uppercase;color:#fff;letter-spacing:0}}
.impact .l{{white-space:nowrap;display:block}}
.kw{{color:transparent;background-image:url("{TEXTURE_URI}"),linear-gradient(180deg,{BLEU_CLAIR} 0%,{BLEU} 100%);
  background-size:900px 260px,100% 100%;-webkit-background-clip:text;background-clip:text;
  padding-top:0.22em;margin-top:-0.22em}}
.label{{font-family:'Montserrat','Archivo Black',sans-serif;font-weight:900;text-transform:uppercase;color:#fff}}
"""

# Mise en page des titres : coupe le titre en 1 à 5 lignes, choisit la coupe qui donne les plus
# grosses lettres, puis cale chaque ligne exactement sur la largeur (espaces élargis).
LAYOUT_JS = """
async () => {
  await document.fonts.ready;
  try { await document.fonts.load('100px Anton', 'AÉ'); } catch (e) {}
  for (const el of document.querySelectorAll('[data-impact]')) {
    const words = JSON.parse(el.dataset.words);
    const W = el.clientWidth, maxH = parseFloat(el.dataset.impact);
    const maxS = parseFloat(el.dataset.max || 200), lh = parseFloat(el.dataset.lh || 1.0);
    const maxL = parseInt(el.dataset.lines || 5);
    const C = parseFloat(el.dataset.condense || 0.86);  // lettres resserrées (effet « condensed »)
    const ctx = document.createElement('canvas').getContext('2d');
    ctx.font = `100px ${getComputedStyle(el).fontFamily}`;
    const ww = words.map(w => C * ctx.measureText((w[0] + (w[2] || '')).toUpperCase()).width);
    const sp = C * ctx.measureText(' ').width;
    const n = words.length;
    const lw = (i, j) => { let s = 0; for (let x = i; x < j; x++) s += ww[x]; return s + sp * (j - i - 1); };
    // accents en capitales (É, Ê…) : un peu d'air au-dessus de la ligne pour ne pas toucher la précédente
    const txt = (i, j) => words.slice(i, j).map(w => w[0] + (w[2] || '')).join(' ').toUpperCase();
    const gapAbove = (lines, x) => x === 0 ? 0 : (/[ÀÂÄÉÈÊËÎÏÔÖÙÛÜŸ]/.test(txt(...lines[x])) ? 0.15 : 0)
      + (/[,;ÇQ]/.test(txt(...lines[x - 1])) ? 0.07 : 0);
    let best = null;
    for (let L = 1; L <= Math.min(maxL, n); L++) {
      // coupe en L lignes qui minimise la ligne la plus longue
      const dp = [...Array(L + 1)].map(() => Array(n + 1).fill(Infinity));
      const cut = [...Array(L + 1)].map(() => Array(n + 1).fill(0));
      dp[0][0] = 0;
      for (let l = 1; l <= L; l++) for (let j = l; j <= n; j++) for (let i = l - 1; i < j; i++) {
        const v = Math.max(dp[l - 1][i], lw(i, j));
        if (v < dp[l][j]) { dp[l][j] = v; cut[l][j] = i; }
      }
      const lines = []; let j = n;
      for (let l = L; l >= 1; l--) { const i = cut[l][j]; lines.unshift([i, j]); j = i; }
      // chaque ligne remplit la largeur, sans dépasser 1,3 fois la plus petite ligne
      let sizes = lines.map(([i, j]) => Math.min(W / lw(i, j) * 100, maxS));
      const lo = Math.min(...sizes);
      sizes = sizes.map(s => Math.min(s, lo * 1.3));
      const H = sizes.reduce((a, s, x) => a + s * (lh + gapAbove(lines, x)), 0);
      const k = H > maxH ? maxH / H : 1;
      sizes = sizes.map(s => s * k);
      const fill = Math.min(...lines.map(([i, j], x) => Math.min(1, (lw(i, j) + (j - i - 1) * 32 * C) * sizes[x] / 100 / W)));
      const mean = sizes.reduce((a, s) => a + s, 0) / sizes.length;
      const score = (Math.min(...sizes) * 0.6 + mean * 0.4) * (fill < 0.8 ? 0.85 : 1);
      if (!best || score > best.score) best = { score, lines, sizes, k };
    }
    el.innerHTML = '';
    best.lines.forEach(([i, j], x) => {
      const d = document.createElement('div');
      d.className = 'l';
      d.style.lineHeight = lh;
      d.style.textAlign = 'left';
      const inner = document.createElement('span');
      inner.style.display = 'inline-block';
      inner.style.transform = `scaleX(${C})`;
      inner.style.transformOrigin = 'left center';
      words.slice(i, j).forEach((w, y) => {
        if (y) inner.appendChild(document.createTextNode(' '));
        const s = document.createElement('span');
        s.textContent = w[0];
        if (w[1]) s.className = w[1] === 2 ? 'kwc' : 'kw';
        inner.appendChild(s);
        if (w[2]) { const s2 = document.createElement('span'); s2.textContent = w[2]; inner.appendChild(s2); }
      });
      d.appendChild(inner);
      el.appendChild(d);
      let size = best.sizes[x];
      d.style.fontSize = size + 'px';
      d.style.marginTop = (gapAbove(best.lines, x) * size) + 'px';
      // mesure réelle, puis calage exact sur la largeur (espaces élargis si la ligne est pleine)
      let nat = inner.getBoundingClientRect().width;  // largeur visible (après resserrage)
      if (nat > W) { size = size * W / nat; d.style.fontSize = size + 'px'; nat = inner.getBoundingClientRect().width; }
      const gaps = j - i - 1;
      if (gaps > 0 && el.dataset.justify !== '0') {  // espaces élargis pour caler la ligne, sans trous béants (max 0,32 em)
        const extra = Math.min((W - nat) / gaps, 0.32 * size * C);
        inner.style.wordSpacing = (extra / C - 0.5) + 'px';
      }
      d.style.width = W + 'px';
      nat = inner.getBoundingClientRect().width;
      inner.style.transform = `translateX(${Math.max(0, (W - nat) / 2)}px) scaleX(${C})`;
    });
  }
}
"""


def _mots_cles(cover, extra=()):
    kws = cover.get("mots_cles") or cover.get("mot_cle") or []
    if isinstance(kws, str):
        kws = [k.strip() for k in kws.split("|")]
    return [k for k in list(kws) + list(extra) if k]


def noms_banque():
    """Noms et marques connus de la banque (mis en bleu automatiquement dans les titres)."""
    try:
        idx = json.loads(Path("banque/index.json").read_text(encoding="utf-8"))
    except Exception:
        return []
    out = []
    for p in idx:
        if p.get("type") == "theme":
            continue
        out += p.get("noms", []) + p.get("alias", [])
    return out


def words_json(titre, keywords, auto_noms=True, corail=()):
    """Découpe le titre en mots [texte, en_bleu], ponctuation française collée au mot précédent."""
    milliers = lambda x: re.sub(r"(?<=\d) (?=\d{3}\b|[€$])", NBSP, x or "")   # « 1 700 » et « 19,99 € » ne se coupent jamais
    t = milliers(titre)
    keywords = [milliers(k) for k in keywords]
    spans = []
    for k in keywords:
        m = re.search(re.escape(k), t, re.I)
        if m:
            spans.append((m.start(), m.end()))
    if auto_noms:
        for nom in noms_banque():
            m = re.search(rf"(?<![\w-]){re.escape(nom)}(?![\w-])", t)
            if m:
                spans.append((m.start(), m.end()))
    rouges = []
    for k in corail:   # mots de tension (rouge corail), utilisés par les films
        m = re.search(re.escape(k), t, re.I)
        if m:
            rouges.append((m.start(), m.end()))
    words = []
    for m in re.finditer(r"[^ \t\n]+", t):   # l'espace fine insécable reste dans le mot
        k = any(a < m.end() and m.start() < b for a, b in spans)
        if any(a < m.end() and m.start() < b for a, b in rouges):
            k = 2
        w = m.group(0)
        if words and re.fullmatch(r"[:;!?»%]+", w):
            words[-1][2] += NBSP + w   # ponctuation : collée au mot, jamais en bleu
            continue
        if words and words[-1][0] == "«":
            words[-1][0] += NBSP + w
            words[-1][1] = k
            continue
        words.append([w, k, ""])
    return esc(json.dumps(words, ensure_ascii=False))


def label(text, size=30, filet=210):
    f = f'<div style="width:{filet}px;height:2px;background:rgba(255,255,255,0.8)"></div>'
    return (f'<div style="display:flex;align-items:center;justify-content:center;gap:22px">{f}'
            f'<div class="label" style="font-size:{size}px;letter-spacing:0.5px;white-space:nowrap">{esc(text)}</div>{f}</div>')


FLECHE = """<svg style="position:absolute;{pos}" width="230" height="170" viewBox="0 0 230 170" fill="none"
 stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round">
<path d="M205 18 C 190 95, 120 140, 40 128"/><path d="M78 98 L 36 128 L 80 156"/></svg>"""


def pastille(uri, cx, cy, d=360, fleche=True):
    """Image ronde en incrustation (cerclée de blanc) + flèche dessinée vers le sujet principal."""
    x, y = cx - d // 2, cy - d // 2
    out = (f'<div style="position:absolute;left:{x}px;top:{y}px;width:{d}px;height:{d}px;border-radius:50%;'
           f'overflow:hidden;border:9px solid #F2F2F2;box-shadow:0 18px 50px rgba(0,0,0,0.55);box-sizing:border-box">'
           f'<img src="{uri}" style="width:100%;height:100%;object-fit:cover"></div>')
    if fleche:
        out += FLECHE.format(pos=f"left:{x - 175}px;top:{y + d - 70}px")
    return out


def cover(post, cfg, photo_uri, inset_uri=None):
    c = post["cover"]
    marque = cfg.get("label")  # vide par défaut : pas de label au-dessus du titre
    words = words_json(c["titre"], _mots_cles(c))
    inset = pastille(inset_uri, 1080 - 56 - 180, 360) if inset_uri else ""
    fond = (f'<img src="{photo_uri}" style="position:absolute;left:0;top:0;width:100%;height:1080px;object-fit:cover;'
            f'object-position:center {post.get("photo_pos", "40%")}">') if photo_uri else (
        '<div style="position:absolute;inset:0;background:radial-gradient(120% 80% at 70% 20%,#12335C 0%,#050B14 55%,#000 100%)"></div>')
    return f'''<div class="slide" style="background:{NOIR};color:#fff">
{fond}
<div style="position:absolute;left:0;right:0;top:560px;height:560px;background:linear-gradient(180deg,rgba(0,0,0,0) 0%,rgba(0,0,0,0.55) 40%,rgba(0,0,0,0.92) 75%,#000 100%)"></div>
<div style="position:absolute;left:0;right:0;top:1110px;bottom:0;background:#000"></div>
<div style="position:absolute;left:0;right:0;top:0;height:200px;background:linear-gradient(180deg,rgba(0,0,0,0.35),rgba(0,0,0,0))"></div>
{inset}
<div style="position:absolute;left:34px;right:34px;bottom:40px;display:flex;flex-direction:column;gap:20px">
{label(marque) if marque else ""}
<div class="impact" data-impact="440" data-max="210" data-lh="0.98" data-words="{words}"></div>
</div></div>'''


def trio(panneaux, cfg, compteur=""):
    """Slide en 3 bandeaux photo superposés, chacun avec sa légende (ex. parcours d'une personnalité)."""
    h = 1350 // 3
    out = []
    for i, p in enumerate(panneaux[:3]):
        words = words_json(p["texte"], _mots_cles(p), auto_noms=False)
        out.append(
            f'<div style="position:absolute;left:0;right:0;top:{i * h}px;height:{h - (4 if i < 2 else 0)}px;overflow:hidden;background:#111">'
            f'<img src="{p["uri"]}" style="width:100%;height:100%;object-fit:cover;object-position:center {p.get("pos", "50%")}">'
            f'<div style="position:absolute;left:0;right:0;bottom:0;height:62%;background:linear-gradient(180deg,rgba(0,0,0,0),rgba(0,0,0,0.85))"></div>'
            f'<div class="impact" data-impact="170" data-max="120" data-lines="2" data-justify="0" data-lh="0.98" data-words="{words}" '
            f'style="position:absolute;left:90px;right:90px;bottom:26px"></div></div>')
    marque = cfg.get("label") or cfg.get("brand", "")
    tag = (f'<div class="label" style="position:absolute;top:30px;right:40px;font-size:24px;'
           f'text-shadow:0 2px 12px rgba(0,0,0,0.7)">{esc(marque)}</div>')
    return f'<div class="slide" style="background:#000">{"".join(out)}{tag}{compteur}</div>'


# ───────────────────────── Carrousel « tendance » (format du 03/12) ─────────────────────────
# post["carrousel"] = {"slides": [{"titre", "mots_cles", "texte", "icone"?}, …],   # 4 à 6 slides
#                      "fin": {"titre", "mots_cles", "texte"}}
# Slide 1 = couverture photo habituelle (+ « Glisse → »), puis une slide noire par point, puis la fin.

SIGNET = '<path d="M6 3h12v18l-6-4.5L6 21z"/>'


def _gras(texte):
    """**mot** → mot en blanc gras dans le texte courant (le reste reste gris)."""
    return re.sub(r"\*\*(.+?)\*\*", r'<b style="color:#fff;font-weight:800">\1</b>', esc(texte))


def _icone_svg(nom, taille=96):
    from .motion import ALL_ICONS
    raw = SIGNET if nom == "signet" else (ALL_ICONS.get(nom) or "")
    if not raw:
        return ""
    return (f'<svg width="{taille}" height="{taille}" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round">{raw}</svg>')


def _cadre(cfg, k, total, contenu, fleche=True):
    marque = esc((cfg.get("brand") or "").upper())
    segs = "".join(f'<div style="flex:1;height:6px;border-radius:3px;background:{BLEU if i == k else "rgba(255,255,255,0.18)"}"></div>'
                   for i in range(1, total + 1))
    suite = ('<div class="label" style="font-size:30px;margin-left:26px;color:#fff">→</div>' if fleche else "")
    return f'''<div class="slide" style="background:{NOIR};color:#fff;overflow:hidden">
<div style="position:absolute;inset:0;background:radial-gradient(90% 55% at 50% 0%,#0E2A52 0%,rgba(0,0,0,0) 70%)"></div>
<div style="position:absolute;left:60px;right:60px;top:52px;display:flex;justify-content:space-between;align-items:center">
<div class="label" style="font-size:22px;letter-spacing:2px;opacity:0.7">{marque}</div>
<div class="label" style="font-size:24px;opacity:0.85">{k}/{total}</div></div>
{contenu}
<div style="position:absolute;left:60px;right:60px;bottom:58px;display:flex;align-items:center">
<div style="flex:1;display:flex;gap:8px">{segs}</div>{suite}</div></div>'''


def slide_point(sp, k, total, cfg):
    words = words_json(sp["titre"], _mots_cles(sp), auto_noms=False)
    ico = _icone_svg(sp.get("icone", ""), 92)
    ico = (f'<div style="width:170px;height:170px;border-radius:50%;border:5px solid {BLEU};display:flex;'
           f'align-items:center;justify-content:center;margin:0 auto">{ico}</div>') if ico else ""
    num = (f'<div class="impact-num" style="font-family:Anton,sans-serif;font-size:{120 if ico else 210}px;line-height:1;'
           f'text-align:center"><span class="kw">{k - 1:02d}</span></div>')
    contenu = f'''<div style="position:absolute;left:70px;right:70px;top:130px;bottom:150px;display:flex;flex-direction:column;
justify-content:center;gap:44px">
<div style="display:flex;flex-direction:column;gap:26px">{ico}{num}</div>
<div class="impact" data-impact="{330 if ico else 400}" data-max="150" data-lines="4" data-lh="1.0" data-words="{words}"></div>
<div style="font-family:Montserrat,sans-serif;font-weight:500;font-size:44px;line-height:1.34;color:#C9C9C9;text-align:center">{_gras(sp.get("texte", ""))}</div>
</div>'''
    return _cadre(cfg, k, total, contenu)


def slide_fin(fin, total, cfg):
    fin = fin or {}
    titre = fin.get("titre") or "Enregistre-le pour plus tard"
    words = words_json(titre, fin.get("mots_cles") or [titre.split()[0]], auto_noms=False)
    contenu = f'''<div style="position:absolute;left:70px;right:70px;top:130px;bottom:150px;display:flex;flex-direction:column;
justify-content:center;align-items:stretch;gap:46px">
<div style="width:190px;height:190px;border-radius:50%;background:{BLEU};display:flex;align-items:center;justify-content:center;margin:0 auto">{_icone_svg("signet", 104)}</div>
<div class="impact" data-impact="360" data-max="170" data-lines="3" data-lh="1.0" data-words="{words}"></div>
<div style="font-family:Montserrat,sans-serif;font-weight:500;font-size:44px;line-height:1.34;color:#C9C9C9;text-align:center">{_gras(fin.get("texte", ""))}</div>
<div style="text-align:center;margin-top:10px"><div class="label" style="font-size:40px">{esc(cfg.get("handle", ""))}</div>
<div style="font-family:Montserrat,sans-serif;font-weight:600;font-size:28px;color:#8A8A8A;margin-top:12px;letter-spacing:1px">BUSINESS · TECH · MOTIVATION</div></div>
</div>'''
    return _cadre(cfg, total, total, contenu, fleche=False)


def glisse():
    """Pastille « Glisse → » en haut à droite de la couverture d'un carrousel."""
    return ('<div class="label" style="position:absolute;top:44px;right:44px;font-size:26px;padding:14px 26px;'
            'border:3px solid #fff;border-radius:40px;background:rgba(0,0,0,0.45);letter-spacing:1px">GLISSE →</div>')
