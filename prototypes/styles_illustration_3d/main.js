// Orchestration des 3 versions : ?v=illu | 3d | mix
import { T, cl, seg, lerp, sm, back, eo } from './tl.js';
import { UW, UH, drawPhoneUI } from './ui.js';
import { createIllu, closeBackSVG, closeTopSVG, updateClose, SCREEN } from './illu.js';

const V = new URLSearchParams(location.search).get("v") || "illu";
const $ = id => document.getElementById(id);

// état de l'écran du téléphone, commun aux 3 versions
export function uiState(t) {
  return {
    notif: sm(t, T.notif, T.notif + 0.35),
    sms: sm(t, T.ab + 0.2, T.bIn + 0.1),
    hl: sm(t, T.hl, T.hl + 0.45),
    alert: sm(t, T.alert, T.alert + 0.3),
    safe: sm(t, T.bc, T.cIn),
  };
}

const CAPS = [
  { a: 0.45, b: T.ab + 0.1, lines: [["TON", "COLIS"], ["EST", "BLOQUÉ ?"]], kw: ["BLOQUÉ ?"], size: 150 },
  { a: T.v2 + 0.05, b: T.bc, lines: [["REGARDE", "BIEN"], ["LE", "LIEN"]], kw: ["LE", "LIEN"], size: 150 },
  { a: T.stop, b: 99, lines: [["NE", "CLIQUE", "PAS"]], kw: ["NE", "CLIQUE", "PAS"], size: 172 },
];

function buildCaptions() {
  $("cap").innerHTML = CAPS.map((c, i) => `<div class="capb" id="cap${i}" style="font-size:${c.size}px">` +
    c.lines.map(l => `<div class="l">${l.map(w => `<span class="w${c.kw.includes(w) ? " kw" : ""}">${w}</span>`).join(" ")}</div>`).join("") + `</div>`).join("");
}
function updateCaptions(t) {
  CAPS.forEach((c, i) => {
    const el = $("cap" + i), out = 1 - seg(t, c.b, c.b + 0.22);
    el.style.opacity = t < c.a - 0.05 ? 0 : out;
    el.querySelectorAll(".w").forEach((w, j) => {
      const k = cl((t - c.a - j * 0.08) / 0.32), s = 0.55 + 0.45 * back(k);
      w.style.opacity = cl(k * 2.5); w.style.transform = `translateY(${(1 - k) * 40}px) scale(${s})`;
    });
  });
  const sub = sm(t, T.v3 + 0.95, T.v3 + 1.35);
  $("sub").style.opacity = sub; $("sub").style.transform = `translateY(${(1 - sub) * 20}px)`;
  [[T.chip1, "chip1"], [T.chip2, "chip2"]].forEach(([a, id]) => { const k = back(seg(t, a, a + 0.35)); $(id).style.opacity = cl(k * 2); $(id).style.transform = `scale(${0.6 + 0.4 * k})`; });
}

let illu, three, uiCanvas, uiCtx;

export async function init() {
  await document.fonts.ready;
  for (const f of ["600 30px Montserrat", "800 30px Montserrat", "300 100px Montserrat", "100px Anton"]) { try { await document.fonts.load(f); } catch (e) {} }
  buildCaptions();
  uiCanvas = document.createElement("canvas"); uiCanvas.width = UW; uiCanvas.height = UH; uiCtx = uiCanvas.getContext("2d");
  if (V === "illu" || V === "mix") illu = createIllu($("wideL"), { phone: V === "illu", shield: V === "illu" });
  if (V === "illu" || V === "mix") {
    $("closeBg").innerHTML = `<svg viewBox="0 0 1080 1920" width="1080" height="1920"><g id="bgCam" filter="url(#blurBg)"><use href="#roomArt"/></g>
      <defs><filter id="blurBg" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="9"/></filter></defs>
      <rect width="1080" height="1920" fill="#02050C" opacity=".5"/></svg>`;
  }
  if (V === "illu") {
    $("closeWrap").innerHTML = closeBackSVG() + `<div id="scr" style="position:absolute;left:${SCREEN.x}px;top:${SCREEN.y}px;width:${SCREEN.w}px;height:${SCREEN.h}px"></div>` + closeTopSVG();
    uiCanvas.style.cssText = "width:100%;height:100%;display:block"; $("scr").appendChild(uiCanvas);
  }
  if (V === "3d" || V === "mix") {
    const m = await import('./scene3d.js');
    three = await m.create3D($("gl"), { mode: V, uiCanvas, illu });
  }
  window.setT = setT; setT(0); window.ready = true;
}

function setT(t) {
  drawPhoneUI(uiCtx, uiState(t), t);
  const inB = t > T.ab + 0.3 && t < T.cIn;
  if (illu) {
    illu.update(t);
    const wideOn = 1 - sm(t, T.bIn - 0.1, T.bIn + 0.1) + sm(t, T.bc + 0.1, T.cIn - 0.1);
    $("wideL").style.opacity = cl(wideOn);
    $("wideL").style.filter = `blur(${8 * sm(t, T.ab + 0.15, T.bIn) * (t < T.bc ? 1 : 0)}px)`;
    const bgk = sm(t, T.ab + 0.2, T.bIn + 0.1) * (1 - sm(t, T.bc, T.cIn - 0.1));
    $("closeBg").style.opacity = bgk;
    const z = lerp(2.0, 2.4, seg(t, T.ab, T.bc));
    const bc = document.getElementById("bgCam"); if (bc) bc.setAttribute("transform", `translate(540 960) scale(${z}) translate(-640 -1150)`);
  }
  if (V === "illu") {
    const k = sm(t, T.ab + 0.25, T.bIn + 0.2), o = sm(t, T.bc, T.bc + 0.35);
    const sway = Math.sin(t * 1.3) * 1.2, s = lerp(0.55, 1, k) * lerp(1, 1.35, o);
    $("closeWrap").style.opacity = cl(k * 1.5) * (1 - o);
    $("closeWrap").style.transform = `translateY(${(1 - k) * 260 + 40}px) rotate(${sway - 3 * (1 - k)}deg) scale(${s})`;
    updateClose($("closeWrap"), t);
  }
  if (three) three.update(t, uiState(t));
  $("flash").style.opacity = 0.55 * Math.sin(Math.PI * seg(t, T.bc, T.bc + 0.4));
  updateCaptions(t);
  $("fade").style.opacity = seg(t, T.end - 0.45, T.end);
}
