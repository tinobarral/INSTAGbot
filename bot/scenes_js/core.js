// Moteur de scènes : lit window.__S (script) et window.__TIM (minutage) et dessine l'image au temps t (setT).
import { cl, seg, lerp, eio, eo, back, wob } from './tl.js';
import { drawScreen, HOT } from './ui.js';
import { PERSOS, GESTES, DECORS, ILL_DEFS, persoSVG, iconeSVG, vaisselle, tabac, paiement, ECRAN, grosPlanFond, grosPlanDevant } from './illu_lib.js';
import { DECORS_ULTRA, ULTRA_DEFS, sauce, etiquettes, lettre, reves, compteurPots, rires, chaise, grade } from './illu_ultra.js';
Object.assign(DECORS, DECORS_ULTRA);
// cuisine du soir : même cuisine, sans l'évier ni le robinet (la casserole prend leur place)
DECORS.cuisine_soir = { ...DECORS.cuisine, devant: DECORS.cuisine.devant.replace(/<rect x="640" y="1192"[^>]*\/>/, "").replace(/<path d="M800 1200 V1086[^>]*\/>/, "") };

const S = window.__S, $ = id => document.getElementById(id);
const plans = S.plans;
let TIM = window.__TIM;
if (!TIM) {                     // minutage de secours (aperçu sans voix)
  let t = 0; TIM = { plans: [] };
  plans.forEach(p => { const d = Math.max(2.6, 1.0 + 0.058 * String(p.voix || p.texte || "").length); TIM.plans.push({ t0: t, t1: t + d }); t += d; });
  TIM.outro = t; TIM.duree = t + 2.0;
}
const ILLU = S.style !== "3d";
// sous-titres dynamiques (03/12) : quand la voix off a son minutage mot à mot, ils remplacent les titres
const DYN = TIM.plans.some(p => p.sous && p.sous.length);
const UP = DYN ? 210 : 0;          // le visuel remonte pour laisser le bas de l'écran aux sous-titres

// ── sous-titres (DA : Anton, mots-clés en bleu texturé)
const mctx = document.createElement("canvas").getContext("2d");
function layoutCaption(txt, kws) {
  const T = String(txt || "").toUpperCase(), words = T.split(/\s+/).filter(Boolean);
  const spans = []; (kws || []).forEach(k => { const i = T.indexOf(String(k).toUpperCase()); if (i >= 0) spans.push([i, i + k.length]); });
  let pos = 0; const W = words.map(w => { const i = T.indexOf(w, pos); pos = i + w.length; return { w, kw: spans.some(([a, b]) => a < i + w.length && i < b) }; });
  // ponctuation collée au mot précédent
  const W2 = []; W.forEach(x => { if (W2.length && /^[:;!?»%]+$/.test(x.w)) W2[W2.length - 1].w += " " + x.w; else W2.push(x); });
  for (let size = 158; size >= 90; size -= 6) {
    mctx.font = `${size}px Anton`; const lines = []; let cur = [];
    const width = arr => mctx.measureText(arr.map(x => x.w).join(" ")).width * 0.92;
    W2.forEach(x => { const tryL = [...cur, x]; if (width(tryL) > 950 && cur.length) { lines.push(cur); cur = [x]; } else cur = tryL; });
    if (cur.length) lines.push(cur);
    if (lines.length <= 2 || (lines.length <= 3 && size <= 120)) return { size, lines };
  }
  return { size: 90, lines: [W2] };
}
function buildCaptions() {
  if (DYN) {
    $("stage").classList.add("dyn");
    if (S.format === "tiktok") $("stage").classList.add("tiktok");   // zones de l'interface TikTok : sous-titres et chiffre un peu plus loin des bords
    $("nums").innerHTML = plans.map((p, i) => p.chiffre ? `<div class="num ${p.chiffre.position || "haut"}" id="num${i}"><div class="v kw">${p.chiffre.valeur}</div><div class="u">${p.chiffre.unite || ""}</div></div>` : "").join("");
    return;
  }
  $("cap").innerHTML = plans.map((p, i) => {
    const L = layoutCaption(p.texte, p.mots_cles);
    return `<div class="capb" id="cap${i}" style="font-size:${L.size}px">` + L.lines.map(l => `<div class="l">${l.map(x => `<span class="w${x.kw ? " kw" : ""}">${x.w}</span>`).join(" ")}</div>`).join("") + `</div>`;
  }).join("");
  $("nums").innerHTML = plans.map((p, i) => p.chiffre ? `<div class="num ${p.chiffre.position || (ILLU ? "bas" : "haut")}" id="num${i}"><div class="v kw">${p.chiffre.valeur}</div><div class="u">${p.chiffre.unite || ""}</div></div>` : "").join("");
}
const esc = x => String(x).replace(/&/g, "&amp;").replace(/</g, "&lt;");
function layoutSub(g) {
  const W = g.mots.map(m => m.d.toUpperCase());
  const wd = arr => mctx.measureText(arr.join(" ")).width * 1.06;
  for (let size = 124; size >= 92; size -= 4) { mctx.font = `${size}px Anton`; if (wd(W) <= 960) return { size, lines: [W.map((_, j) => j)] }; }
  for (let size = 116; size >= 80; size -= 4) {
    mctx.font = `${size}px Anton`; let best = null;
    for (let c = 1; c < W.length; c++) { const a = wd(W.slice(0, c)), b = wd(W.slice(c)); if (a <= 960 && b <= 960 && (!best || Math.max(a, b) < best[1])) best = [c, Math.max(a, b)]; }
    if (best) return { size, lines: [W.slice(0, best[0]).map((_, j) => j), W.slice(best[0]).map((_, j) => j + best[0])] };
  }
  return { size: 80, lines: [W.map((_, j) => j)] };
}
// style karaoké : le groupe apparaît en entier, chaque mot s'allume quand la voix le dit (mot en cours sur fond bleu)
function updateSubs(t) {
  let g = null;
  if (t < TIM.outro) for (const p of TIM.plans) for (const c of (p.sous || [])) if (t >= c.a - 0.06 && t < c.b) g = c;
  const el = $("sub");
  if (!g) { if (el._g) { el.innerHTML = ""; el._g = null; } return; }
  if (g !== el._g) {
    el._g = g; const L = layoutSub(g); el.style.fontSize = L.size + "px";
    el.innerHTML = `<div class="grp">` + L.lines.map(l => `<div class="l">${l.map(j => `<span class="w" data-j="${j}">${esc(g.mots[j].d.toUpperCase())}</span>`).join(" ")}</div>`).join("") + `</div>`;
  }
  const kg = cl((t - g.a + 0.06) / 0.2);
  el.firstChild.style.transform = `translateY(${(1 - kg) * 26}px) scale(${0.86 + 0.14 * back(kg)})`;
  el.firstChild.style.opacity = cl(kg * 2.5);
  el.querySelectorAll(".w").forEach(w => {
    const j = +w.dataset.j, m = g.mots[j], nx = g.mots[j + 1] ? g.mots[j + 1].a : g.b;
    const dit = t >= m.a - 0.03, act = dit && t < nx - 0.03, k = cl((t - m.a + 0.03) / 0.14);
    w.style.opacity = dit ? 1 : 0.38;
    if (S.ultra && m.kw && dit) {   // mot fort : il arrive gros, avec une petite secousse, puis se pose
      const pk = cl((t - m.a + 0.03) / 0.24);
      w.style.transform = pk < 1 ? `scale(${1.28 - 0.28 * eo(pk)}) translateY(${(1 - eo(pk)) * -8}px)` : (act ? `scale(${1 + 0.06 * back(k)})` : "none");
    } else w.style.transform = act ? `scale(${1 + 0.1 * back(k)})` : "none";
    w.className = "w" + (act ? " act" : (dit && m.kw) ? " kw" : "");
  });
}
function updateCaptions(t) {
  if (DYN) updateSubs(t);
  plans.forEach((p, i) => {
    const { t0, t1 } = TIM.plans[i];
    const el = $("cap" + i);
    if (el) {
    el.style.opacity = (t < t0 - 0.05 ? 0 : 1) * (1 - seg(t, t1 - 0.05, t1 + 0.18));
    el.querySelectorAll(".w").forEach((w, j) => {
      const k = cl((t - t0 - 0.05 - j * 0.07) / 0.3), s = 0.55 + 0.45 * back(k);
      w.style.opacity = cl(k * 2.5); w.style.transform = `translateY(${(1 - k) * 40}px) scale(${s})`;
    });
    }
    const n = $("num" + i);
    if (n) { const ta = p.chiffre.mot ? (motT(i, p.chiffre.mot) ?? t0 + 0.35) - 0.05 : t0 + 0.35;
      const k = back(cl((t - ta) / (S.ultra ? 0.3 : 0.45))); n.style.opacity = cl(k * 2) * (1 - seg(t, t1 - 0.05, t1 + 0.2));
      n.style.transform = `scale(${0.5 + 0.5 * k}) rotate(${S.ultra ? (1 - cl((t - ta) / 0.35)) * 6 * Math.sin(t * 60) : 0}deg)`; }
  });
  const o = cl((t - TIM.outro) / 0.5);
  $("outro").style.opacity = o;
  $("ring").style.strokeDashoffset = 1 - eo(cl((t - TIM.outro - 0.2) / 0.9));
  $("dot").style.transform = `scale(${back(cl((t - TIM.outro - 0.8) / 0.4))})`;
  $("fade").style.opacity = seg(t, TIM.duree - 0.35, TIM.duree);
}

// ── illustration : un calque par plan
let decorPrec = "salon";
const layers = [];
function initIllu() {
  plans.forEach((p, i) => {
    if (p.type === "scene" || !p.type) decorPrec = p.decor || decorPrec;
    p._decor = p.decor || decorPrec;
    const div = document.createElement("div"); div.className = "L plan"; div.style.opacity = 0; $("planes").appendChild(div);
    const L = { div, p, i };
    if (p.type === "telephone") {
      const perso = PERSOS[p.perso || "alex"];
      div.innerHTML = `<div class="blur"></div><div class="cw" style="position:absolute;inset:0;transform-origin:540px 1075px">
        <svg viewBox="0 0 1080 1920" width="1080" height="1920" style="position:absolute;inset:0">${grosPlanFond(perso)}</svg>
        <canvas width="720" height="1560" style="position:absolute;left:${ECRAN.x}px;top:${ECRAN.y}px;width:${ECRAN.w}px;height:${ECRAN.h}px"></canvas>
        <svg class="top" viewBox="0 0 1080 1920" width="1080" height="1920" style="position:absolute;inset:0;overflow:visible"></svg></div>`;
      L.ctx = div.querySelector("canvas").getContext("2d"); L.top = div.querySelector("svg.top"); L.perso = perso;
    } else if (p.type === "icone") div.innerHTML = `<div class="blur"></div><svg class="main" viewBox="0 0 1080 1920" width="1080" height="1920" style="position:absolute;inset:0"></svg>`;
    else div.innerHTML = `<svg class="main" viewBox="0 0 1080 1920" width="1080" height="1920" style="position:absolute;inset:0"></svg>`;
    if (S.ultra) { div.insertAdjacentHTML("beforeend", `<div class="tint L"></div><div class="pvig L"></div>`); L.tint = div.querySelector(".tint"); L.vig = div.querySelector(".pvig"); }
    if (div.querySelector(".blur")) {
      const d = DECORS[p._decor] || DECORS.salon;
      div.querySelector(".blur").innerHTML = `<svg viewBox="0 0 1080 1920" width="1080" height="1920" style="position:absolute;inset:0;filter:blur(14px)">${ILL_DEFS}<g transform="translate(540 960) scale(1.5) translate(-540 -1080)">${d.fond}${d.devant}</g></svg><div style="position:absolute;inset:0;background:rgba(2,5,12,.55)"></div>`;
    }
    L.svg = div.querySelector("svg.main"); layers.push(L);
  });
}
function figurant(p, t, u) {
  const f = p.figurant; if (!f) return "";
  const pr = PERSOS[f.perso || "sam"], g0 = GESTES[f.geste || "repos"].debout;
  const P = { posture: "debout", mainG: g0[0], mainD: g0[1], tete: wob(t, 0.25, 3) * 2, regard: f.regard || [-6, 2], emotion: f.emotion || "content",
    cligne: [0.8, 2.9, 4.7].some(b => u > b && u < b + 0.11) ? 0.12 : 1, t };
  return `<g transform="translate(${f.x ?? 860} ${f.y ?? 1180}) scale(${f.echelle ?? 0.92})">${persoSVG(pr, P)}</g>`;
}
function sceneSVG(p, u, k, t) {
  const d = DECORS[p._decor] || DECORS.salon, perso = PERSOS[p.perso || "alex"];
  const posture = p.posture || (d.places.assis && p._decor === "salon" ? "assis" : "debout"), base = d.places[posture] || d.places.debout;
  const g = GESTES[p.geste || "repos"] || GESTES.repos, g0 = GESTES.repos;
  const e = eio(seg(u, 0.15, 0.65));
  const mix = (a, b) => [lerp(a[0], b[0], e), lerp(a[1], b[1], e)];
  let hL = mix(g0[posture][0], g[posture][0]), hR = mix(g0[posture][1], g[posture][1]);
  if (p.geste === "lave" || p.geste === "tape") { const f = p.geste === "lave" ? 7 : 11; hL = [hL[0] + Math.sin(t * f) * 12 * e, hL[1] + Math.cos(t * f) * 6 * e]; hR = [hR[0] + Math.sin(t * f + 2) * 12 * e, hR[1] + Math.cos(t * f + 1) * 6 * e]; }
  const em = (p.emotion_fin && k > 0.55) ? p.emotion_fin : (p.emotion || "neutre");
  const geste = p.geste || "repos";
  const regard = geste === "telephone" ? [4, 8] : geste === "regarde" ? [7, 4] : geste === "pense" ? [-4, -8] : geste === "lave" ? [8, 7] : geste === "tape" ? [8, 5] : [0, 0];
  const tete = (geste === "telephone" ? 4 : geste === "regarde" ? 6 : geste === "pense" ? -6 : geste === "lave" ? 6 : 0) * e + wob(t, 0.2, p._i) * 1.5;
  const blink = [1.1, 3.4, 5.6].some(b => u > b && u < b + 0.11) ? 0.12 : 1;
  const P = { posture, mainG: hL, mainD: hR, tete, regard: [regard[0] * e, regard[1] * e], emotion: em, cligne: blink, t,
    telephone: geste === "telephone" ? { lit: 1, rot: -6, mini: p.ecran_mini || "notif" } : null, pouce: geste === "pouce" && e > 0.5, doigt: geste === "pointe" && e > 0.5,
    ecranVisage: geste === "telephone" ? 0.2 : 0 };
  const flip = p.miroir ? `translate(${2 * base[0]} 0) scale(-1 1)` : "";
  const proche = p.camera === "proche";
  const s = proche ? lerp(1.55, 1.65, k) : lerp(1.14, 1.2, k), fx = proche ? base[0] + 40 : d.focus[0], fy = proche ? base[1] - 330 : d.focus[1];
  const dx = wob(t, 0.09, 1) * 6, dy = wob(t, 0.07, 2) * 5;
  let acc = "";
  if (p.accessoire === "tabac") acc = tabac(t);
  if (p.accessoire === "paiement") acc = paiement(u, k, t, p.prix);
  if (p.accessoire === "vaisselle") { const [a, b] = p.vaisselle || [8, 8]; acc = vaisselle(lerp(a, b, eio(seg(k, 0.25, 0.9)))); }
  let bulle = "";
  if (p.bulle) {
    const bk = back(cl((u - (p.bulle.a ?? 0.6)) / 0.4)), bx = base[0] + 80, by = base[1] - 700;
    bulle = `<g transform="translate(${bx} ${by}) scale(${Math.max(0.001, bk)})" opacity="${cl(bk * 2)}"><rect x="0" y="0" width="${Math.max(260, 26 * String(p.bulle.texte).length)}" height="110" rx="30" fill="#F5F7FC"/><path d="M40 108 L24 150 L84 108 Z" fill="#F5F7FC"/>
      <text x="30" y="70" font-family="Montserrat" font-weight="800" font-size="40" fill="#0B1220">${p.bulle.texte}</text></g>`;
  }
  return `${ILL_DEFS}<g transform="translate(${540 + dx} ${960 - UP + dy}) scale(${s}) translate(${-fx} ${-fy})"><rect x="-600" y="1880" width="2280" height="700" fill="#070C19"/>${d.fond}
    <g transform="translate(${base[0]} ${base[1]}) ${flip ? "" : ""}"><g transform="${p.miroir ? "scale(-1 1)" : ""}">${persoSVG(perso, P)}</g></g>${figurant(p, t, u)}${d.devant}${acc}${bulle}</g>`;
}
// options.synchro : chaque élément de l'icône (ex. une barre) apparaît quand la voix dit le mot indiqué
const normMot = x => String(x || "").toUpperCase().replace(/[^\p{L}\p{N}]/gu, "");
function optionsSynchro(L) {
  const o = L.p.options || {}, tp = TIM.plans[L.i];
  if (!o.synchro || !tp.sous) return o;
  if (!L.departs) {
    const ws = tp.sous.flatMap(g => g.mots), d = tp.t1 - tp.t0;
    const ks = o.synchro.map(x => { if (!x) return null; const w = ws.find(m => normMot(m.d) === normMot(x)); return w ? cl((w.a - tp.t0) / d - 0.05) : null; });
    ks.forEach((v, j) => { if (v == null) { const a = ks.slice(0, j).reverse().find(z => z != null), b = ks.slice(j + 1).find(z => z != null);
      ks[j] = a != null && b != null ? (a + b) / 2 : a != null ? a + 0.15 : b != null ? Math.max(0, b - 0.15) : null; } });
    L.departs = ks;
  }
  return { ...o, departs: L.departs };
}
function updateIllu(t) {
  layers.forEach(L => {
    const { t0, t1 } = TIM.plans[L.i], u = t - t0, k = cl(u / (t1 - t0)), p = L.p; p._i = L.i;
    const vis = t >= t0 - 0.02 && t <= t1 + 0.35;
    L.div.style.display = vis ? "block" : "none"; if (!vis) return;
    const fin = L.i === 0 ? 1 : eio(cl(u / 0.32)), fout = 1 - eio(cl((t - t1) / 0.32));   // le premier plan est visible dès la première image (accroche)
    L.div.style.opacity = Math.min(fin, fout);
    L.div.style.transform = `scale(${lerp(1.06, 1, eo(cl(u / 0.5))) * lerp(1, 0.97, 1 - fout)})`;
    if (p.type === "icone") {
      L.svg.innerHTML = `<g transform="translate(540 ${(p.chiffre ? 940 : 1060) - (DYN ? 240 : 0)}) scale(1.3)">${iconeSVG(p.icone, u, k, optionsSynchro(L))}</g>`;
    } else if (p.type === "telephone") {
      drawScreen(L.ctx, 720, 1560, p.ecran, k, t);
      const h = (p.pouce_vers === "lien" ? HOT.lien : HOT.bouton) || { x: 0.5, y: 0.75 };
      const tx = ECRAN.x + (h.x + (h.w || 0) / 2) * ECRAN.w, ty = ECRAN.y + h.y * ECRAN.h;
      const on = p.pouce === "aucun" ? 0 : eo(seg(u, 0.3, 0.9)) * (1 - eio(seg(k, 0.82, 1)));
      const tap = p.pouce === "tape" ? Math.max(0, Math.sin(seg(k, 0.45, 0.6) * Math.PI)) * 30 : 0;
      const near = p.pouce === "survol" ? Math.sin(seg(k, 0.2, 0.75) * Math.PI) * 18 : 0;
      const x = lerp(1010, tx + 26, on) + Math.sin(t * 5.3) * 8 * on, y = lerp(2150, ty + 34 - near + tap, on) + Math.cos(t * 4.1) * 6 * on;
      L.top.innerHTML = grosPlanDevant(L.perso, [x, y, on], p.alerte ? cl((k - (p.alerte_a ?? 0.5)) * 5) * (0.6 + 0.4 * Math.sin(t * 14)) : 0);
      L.div.querySelector(".cw").style.transform = `translateY(${40 - (DYN ? 190 : 0) + (1 - eo(cl(u / 0.5))) * 200}px) rotate(${Math.sin(t * 1.3) * 1.2}deg)`;
    } else L.svg.innerHTML = sceneSVG(p, u, k, t);
  });
}


// ══ mode « ultra » (05/12) : caméra continue, parallaxe, flou de profondeur, étalonnage, enchaînements, sous-scènes, bouches qui parlent
const normM = x => String(x || "").toUpperCase().replace(/[^\p{L}\p{N}]/gu, "");
function motT(i, mot) {             // instant (absolu) où la voix dit ce mot dans le plan i
  const tp = TIM.plans[i]; if (!tp || !tp.sous) return null;
  const w = tp.sous.flatMap(g => g.mots).find(m => normM(m.d) === normM(mot) || normM(m.w) === normM(mot));
  return w ? w.a : null;
}
function parle(i, t) {              // ouverture de bouche (0..1) quand la voix secondaire dit un mot
  const tp = TIM.plans[i]; if (!tp || tp.role !== "secondaire" || !tp.sous) return 0;
  for (const g of tp.sous) for (const m of g.mots) if (t >= m.a - 0.02 && t <= m.b) return 0.3 + 0.7 * Math.abs(Math.sin((t - m.a) * 15 + 0.4));
  return 0;
}
// sous-scène active : p.sequence = [{de: 0..1 | mot: "…", …champs remplacés}], p.boucle = {scenes: […], n, puissance}
function sousPlan(L, t) {
  const p = L.p, { t0, t1 } = TIM.plans[L.i];
  if (p.boucle) {
    const B = p.boucle, n = B.n || 10, pw = B.puissance || 0.6, k = cl((t - t0) / (t1 - t0));
    const cuts = Array.from({ length: n - 1 }, (_, j) => Math.pow((j + 1) / n, pw));
    let j = 0; while (j < cuts.length && k >= cuts[j]) j++;
    const a = j ? t0 + cuts[j - 1] * (t1 - t0) : t0, b = j < cuts.length ? t0 + cuts[j] * (t1 - t0) : t1;
    return { q: { ...p, ...B.scenes[j % B.scenes.length] }, a, b, cut: j ? t - a : 99 };
  }
  if (!p.sequence) return { q: p, a: t0, b: t1, cut: 99 };
  const starts = p.sequence.map(e => e.mot ? (motT(L.i, e.mot) ?? t0 + (e.de ?? 0) * (t1 - t0)) - 0.08 : t0 + (e.de ?? 0) * (t1 - t0));
  let j = -1; starts.forEach((a, m) => { if (t >= a) j = m; });
  const a = j >= 0 ? starts[j] : t0, b = j + 1 < starts.length ? starts[j + 1] : t1;
  if (j < 0) return { q: { ...p, sequence: null }, a, b, cut: 99 };
  return { q: { ...p, ...p.sequence[j], sequence: null }, a, b, cut: t - a };
}
function camera(q, d, base, k, t) {
  const c = q.camera;
  let x, y, s;
  if (c && typeof c === "object") {
    const A = c.de || [d.focus[0], d.focus[1], 1.18], B = c.a || A, e = c.lineaire ? k : eio(k);
    x = lerp(A[0], B[0], e); y = lerp(A[1], B[1], e); s = lerp(A[2], B[2], e);
  } else if (c === "proche") { x = base[0] + 40; y = base[1] - 330; s = lerp(1.55, 1.68, k); }
  else { x = d.focus[0]; y = d.focus[1]; s = lerp(1.14, 1.22, eio(k)); }
  const sh = (c && c.secousse) || 0;
  const jx = sh * (Math.sin(t * 23.1) * 2.6 + Math.sin(t * 41.7 + 1) * 1.6 + Math.sin(t * 7.3) * 3);
  const jy = sh * (Math.sin(t * 19.3) * 3.2 + Math.sin(t * 37.9 + 2) * 1.8 + Math.abs(Math.sin(t * 5.1)) * 4);
  return { x: x + jx + wob(t, 0.09, 1) * 5, y: y + jy + wob(t, 0.07, 2) * 4, s, x0: (c && c.de ? c.de[0] : x), y0: (c && c.de ? c.de[1] : y) };
}
function persoP(q, nom, o, t, u, e, parleA) {
  const posture = o.posture || "debout", g = GESTES[o.geste || "repos"] || GESTES.repos, g0 = GESTES.repos;
  const mix = (a, b) => [lerp(a[0], b[0], e), lerp(a[1], b[1], e)];
  let hL = mix(g0[posture][0], g[posture][0]), hR = mix(g0[posture][1], g[posture][1]);
  const geste = o.geste || "repos";
  if (geste === "lave" || geste === "tape" || geste === "remue") { const f = geste === "lave" ? 7 : geste === "remue" ? 4.5 : 11;
    hR = [hR[0] + Math.sin(t * f + 2) * (geste === "remue" ? 26 : 12) * e, hR[1] + Math.cos(t * f + 1) * (geste === "remue" ? 10 : 6) * e];
    if (geste !== "remue") hL = [hL[0] + Math.sin(t * f) * 12 * e, hL[1] + Math.cos(t * f) * 6 * e]; }
  if (o.tremble) hR = [hR[0] + Math.sin(t * 40) * 3 * o.tremble, hR[1] + Math.cos(t * 33) * 3 * o.tremble];
  const regard = o.regard || (geste === "telephone" || geste === "photo" ? [4, 8] : geste === "pense" ? [-4, -8] : geste === "remue" || geste === "lave" ? [8, 7] : geste === "tape" ? [8, 5] : [0, 0]);
  const tete = (o.tete ?? (geste === "telephone" ? 4 : geste === "pense" ? -6 : geste === "remue" ? 7 : 0)) * e + wob(t, 0.2, nom.length) * 1.6;
  const seed = nom.length * 1.7, blink = [0.9, 3.1, 5.2, 7.4].some(b => ((u + seed) % 8.2) > b && ((u + seed) % 8.2) < b + 0.11) ? 0.12 : 1;
  return { posture, mainG: hL, mainD: hR, tete, regard: [regard[0] * e, regard[1] * e], emotion: o.emotion || "neutre", cligne: blink, t,
    telephone: geste === "telephone" || geste === "photo" ? { lit: 1, rot: geste === "photo" ? 4 : -6, mini: o.ecran_mini || "notif" } : null,
    pouce: geste === "pouce" && e > 0.5, doigt: geste === "pointe" && e > 0.5, ecranVisage: geste === "telephone" ? 0.2 : 0,
    voute: o.voute || 0, cravate: o.cravate, tasse: geste === "tasse", parle: parleA, respire: o.respire };
}
function sceneUltra(L, t) {
  const R = sousPlan(L, t), q = R.q, u = t - R.a, k = cl(u / Math.max(0.3, R.b - R.a));
  const d = DECORS[q.decor] || DECORS.salon, base = (q.position || d.places[q.posture || "debout"] || d.places.debout);
  const C = camera(q, d, base, k, t), e = q.pose_fixe ? 1 : eio(seg(u, 0.1, 0.55));
  const lip = parle(L.i, t);
  const em = (q.emotion_fin && k > (q.emotion_k ?? 0.55)) ? q.emotion_fin : (q.emotion || "neutre");
  let perso = "";
  if (q.perso && q.perso !== "aucun") {
    const P = persoP(q, q.perso, { ...q, emotion: em }, t, u, e, q.parle ? lip : 0);
    perso = `<g transform="translate(${base[0]} ${base[1]}) scale(${q.echelle || 1})"><g transform="${q.miroir ? "scale(-1 1)" : ""}">${persoSVG(PERSOS[q.perso] || PERSOS.alex, P)}</g></g>`;
  }
  const figs = (q.figurants || []).map((f, j) => {
    const P = persoP(q, f.perso + j, f, t, u, e, f.parle ? lip : 0);
    return `<g transform="translate(${f.x} ${f.y}) scale(${f.echelle ?? 0.92})"><g transform="${f.miroir ? "scale(-1 1)" : ""}">${q.chaises && f.posture === "assis" ? chaise(0, 0) : ""}${persoSVG(PERSOS[f.perso] || PERSOS.sam, P)}</g></g>`;
  });
  const devantFigs = figs.filter((_, j) => (q.figurants[j].plan || "milieu") === "devant").join("");
  const fondFigs = figs.filter((_, j) => (q.figurants[j].plan || "milieu") === "fond").join("");
  const milieuFigs = figs.filter((_, j) => !["devant", "fond"].includes(q.figurants[j].plan || "milieu")).join("");
  const accs = [].concat(q.accessoire || []).map(a => a === "sauce" ? sauce(t, k) : a === "etiquettes" ? etiquettes(t, k) : a === "lettre" ? lettre(u, k, t)
    : a === "reves" ? reves(u, k, t, { ...(q.reves || {}), ...(q.reves && q.reves.croix_mot && motT(L.i, q.reves.croix_mot) != null ? { croix: (motT(L.i, q.reves.croix_mot) - R.a) / Math.max(0.3, R.b - R.a) } : {}) }) : a === "tabac" ? tabac(t) : a === "paiement" ? paiement(u, k, t, q.prix)
    : a === "vaisselle" ? vaisselle(lerp((q.vaisselle || [8, 8])[0], (q.vaisselle || [8, 8])[1], eio(seg(k, 0.25, 0.9)))) : "").join("");
  const rire = q.rires ? rires(t, q.rires.x, q.rires.y, cl(u * 3)) : "";
  const anim = d.anim ? d.anim(t, { ...(q.decor_options || {}), k }) : "";
  // parallaxe : le fond suit la caméra à 55 %, le premier plan à 150 % ; flou de profondeur sur le fond
  const px = (C.x - C.x0), py = (C.y - C.y0), fl = q.flou ?? d.flou ?? 1;
  const fond = `<g transform="translate(${px * 0.45} ${py * 0.45})" ${fl ? `filter="url(#ulB2)"` : ""}>${d.fond}${q.anim_devant ? "" : anim}${fondFigs}</g>`;
  const milieu = `${q.anim_devant ? anim : ""}${perso}${milieuFigs}${q.acc_devant ? "" : accs}${rire}`;
  const devant = `<g transform="translate(${-px * 0.5} ${-py * 0.5})">${q.sans_devant ? "" : (d.devant || "")}${devantFigs}</g>${q.acc_devant ? accs : ""}`;
  const punch = R.cut < 0.25 ? 1 + 0.07 * (1 - eo(cl(R.cut / 0.25))) : 1;
  let over = "";
  if (q.boucle_compteur || (L.p.boucle && L.p.boucle.compteur)) {
    const c = L.p.boucle.compteur, tp = TIM.plans[L.i], kk = cl((t - tp.t0) / (tp.t1 - tp.t0)), v = Math.max(c.de ?? 1, Math.round((c.de ?? 1) + ((c.a ?? 2190) - (c.de ?? 1)) * Math.pow(kk, 2.3)));
    over += `<g transform="translate(540 ${300})"><rect x="-300" y="-96" width="600" height="160" rx="30" fill="#05070C" opacity=".78"/>
      <text x="0" y="36" text-anchor="middle" font-family="Anton" font-size="112" fill="#fff" letter-spacing="4">${c.label || "JOUR"} ${v.toLocaleString("fr-FR").replace(/ | /g, " ")}</text></g>`;
  }
  if (q.compteur) over += compteurPots(u, k, q.compteur);
  if (L.p.mention) { const o = cl((t - TIM.plans[L.i].t0 - 0.6) * 2);
    over += `<g opacity="${o}"><rect x="40" y="1080" width="300" height="50" rx="25" fill="#05070C" opacity=".72"/><text x="190" y="1114" text-anchor="middle" font-family="Montserrat" font-weight="700" font-size="27" fill="#fff">${L.p.mention}</text></g>`; }
  return { svg: `<g transform="translate(540 ${960 - UP}) scale(${C.s * punch}) translate(${-C.x} ${-C.y})"><rect x="-800" y="-800" width="2680" height="3520" fill="#070C19"/>${fond}${milieu}${devant}</g>${over}`,
    q, k, cut: R.cut };
}
function transIn(type, x) {      // x : 0 → 1 au début du plan
  if (type === "whip") return { tx: (1 - eo(x)) * 900, blur: (1 - x) * 26, op: x > 0 ? 1 : 0, sc: 1 };
  if (type === "zoom") return { tx: 0, blur: (1 - x) * 18, op: cl(x * 3), sc: lerp(1.45, 1, eo(x)) };
  if (type === "cut" || type === "flash") return { tx: 0, blur: 0, op: 1, sc: lerp(1.05, 1, eo(x)) };
  return { tx: 0, blur: 0, op: eio(x), sc: lerp(1.06, 1, eo(x)) };
}
function transOut(type, x) {     // x : 0 → 1 juste après la fin du plan
  if (type === "whip") return { tx: -eio(x) * 900, blur: x * 26, op: x < 1 ? 1 : 0, sc: 1 };
  if (type === "zoom") return { tx: 0, blur: x * 18, op: 1 - x, sc: lerp(1, 2.1, eio(x)) };
  if (type === "cut" || type === "flash") return { tx: 0, blur: 0, op: x > 0 ? 0 : 1, sc: 1 };
  return { tx: 0, blur: 0, op: 1 - eio(x), sc: lerp(1, 0.97, x) };
}
function updateUltra(t) {
  let flash = 0;
  layers.forEach(L => {
    const { t0, t1 } = TIM.plans[L.i], p = L.p, D = 0.3;
    const vis = t >= t0 - 0.01 && t <= t1 + D;
    L.div.style.display = vis ? "block" : "none"; if (!vis) return;
    const tin = L.i === 0 ? "cut" : (p.transition || "fondu"), tout = plans[L.i + 1] ? (plans[L.i + 1].transition || "fondu") : "fondu";
    const A = transIn(tin, cl((t - t0) / D)), B = t > t1 ? transOut(tout, cl((t - t1) / D)) : { tx: 0, blur: 0, op: 1, sc: 1 };
    if (tin === "flash" && L.i) flash = Math.max(flash, 1 - cl((t - t0) / 0.28));
    let q = p, k = cl((t - t0) / (t1 - t0)), cut = 99;
    if (p.type === "icone") L.svg.innerHTML = `<g transform="translate(540 ${(p.chiffre ? 940 : 1060) - (DYN ? 240 : 0)}) scale(1.3)">${iconeSVG(p.icone, t - t0, k, optionsSynchro(L))}</g>`;
    else { const r = sceneUltra(L, t); L.svg.innerHTML = r.svg; q = r.q; k = r.k; cut = r.cut; }
    if (cut < 0.12) flash = Math.max(flash, 0.55 * (1 - cut / 0.12));
    const g = grade(q.etalonnage || p.etalonnage || "neutre", k), blur = A.blur + B.blur;
    L.div.style.filter = `saturate(${g.sat}) brightness(${g.bri}) contrast(${g.con})${blur > 0.3 ? ` blur(${blur.toFixed(1)}px)` : ""}`;
    L.tint.style.background = `rgba(${g.tint.map((v, j) => j < 3 ? Math.round(v) : v.toFixed(3)).join(",")})`;
    L.vig.style.opacity = g.vig;
    L.div.style.opacity = Math.min(A.op, B.op);
    L.div.style.transform = `translateX(${A.tx + B.tx}px) scale(${A.sc * B.sc})`;
  });
  $("flash").style.opacity = flash;
}

let three = null;
export async function init() {
  await document.fonts.ready;
  for (const f of ["600 30px Montserrat", "800 30px Montserrat", "300 100px Montserrat", "100px Anton"]) { try { await document.fonts.load(f); } catch (e) {} }
  buildCaptions();
  if (ILLU) { $("stage").insertAdjacentHTML("afterbegin", `<svg width="0" height="0" style="position:absolute">${ILL_DEFS}${ULTRA_DEFS}</svg>`); initIllu(); }
  else { const m = await import('./d3_lib.js'); three = await m.create3D($("gl"), plans, TIM.plans, { haut: DYN ? 0.62 : 0 }); }
  $("handle").textContent = S.handle || "@savoirparaitre"; $("slogan").textContent = S.slogan || "BUSINESS · TECH · MOTIVATION";
  window.setT = setT; window.DUREE = TIM.duree; setT(0); window.ready = true;
}
function setT(t) {
  if (ILLU) (S.ultra ? updateUltra : updateIllu)(t); else three.update(t);
  updateCaptions(t);
}
