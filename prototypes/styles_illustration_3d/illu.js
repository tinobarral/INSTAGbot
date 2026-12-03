// Version « illustration animée » : salon de nuit, personnage inventé (formes simples), gros plan sur le téléphone.
import { T, cl, seg, lerp, eio, eo, back, sm, kf, wob } from './tl.js';
import { UW, UH, PAY, LINK } from './ui.js';

const SKIN = "#EDB389", SKIN2 = "#D99A70", HOOD = "#3D8BFF", HAIR = "#221D35";
const NS = "http://www.w3.org/2000/svg";

export const SCREEN = { x: 268, y: 486, w: 544, h: 1179 };   // écran du gros plan (px dans la vidéo)

function skyline() {
  let s = "", x = 96;
  const hs = [150, 230, 120, 260, 180, 210, 140];
  hs.forEach((h, i) => {
    const w = 52 + (i % 3) * 8, y = 1024 - h;
    s += `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#0F1E40"/>`;
    for (let r = y + 18; r < 1000; r += 30) for (let c = x + 10; c < x + w - 10; c += 18)
      if ((r * 7 + c * 3 + i) % 5 < 2) s += `<rect x="${c}" y="${r}" width="8" height="12" rx="2" fill="#FFD27A" opacity="0.8"/>`;
    x += w + 4;
  });
  return s;
}

export function roomSVG() {
  return `<g id="roomArt">
  <rect width="1080" height="1920" fill="url(#wall)"/>
  <circle cx="940" cy="860" r="520" fill="url(#warm)"/>
  <g><rect x="90" y="470" width="400" height="560" rx="28" fill="url(#night)"/>
    <circle cx="398" cy="562" r="95" fill="#7DBBFF" opacity="0.10"/><circle cx="398" cy="562" r="38" fill="#EAF1FF"/>
    <circle cx="170" cy="540" r="3" fill="#fff" opacity=".7"/><circle cx="250" cy="600" r="2.5" fill="#fff" opacity=".6"/><circle cx="320" cy="520" r="2" fill="#fff" opacity=".6"/>
    <clipPath id="win"><rect x="90" y="470" width="400" height="560" rx="28"/></clipPath><g clip-path="url(#win)">${skyline()}</g>
    <rect x="90" y="470" width="400" height="560" rx="28" fill="none" stroke="#24365C" stroke-width="14"/>
    <path d="M290 470 V1030 M90 750 H490" stroke="#24365C" stroke-width="10"/></g>
  <g><rect x="620" y="560" width="230" height="170" rx="10" fill="#13254A" stroke="#24365C" stroke-width="10"/>
    <path d="M632 718 L700 640 L745 690 L780 655 L838 718 Z" fill="#1E3A6E"/><circle cx="800" cy="610" r="16" fill="#F3A65C" opacity=".8"/></g>
  <g><line x1="940" y1="800" x2="940" y2="1590" stroke="#2A3B60" stroke-width="12"/>
    <ellipse cx="940" cy="1596" rx="72" ry="16" fill="#1D2B48"/>
    <path d="M872 700 H1008 L1040 822 H840 Z" fill="#F3A65C"/><ellipse cx="940" cy="824" rx="102" ry="10" fill="#FFD9A0" opacity=".85"/></g>
  <rect y="1590" width="1080" height="330" fill="#080E1D"/>
  <ellipse cx="540" cy="1712" rx="470" ry="92" fill="#132548"/>
  <ellipse cx="540" cy="1604" rx="480" ry="30" fill="#000" opacity=".45"/>
  <rect x="130" y="1080" width="820" height="330" rx="80" fill="#1C3460"/>
  <rect x="170" y="1110" width="360" height="230" rx="62" fill="#24427A"/>
  <rect x="550" y="1110" width="360" height="230" rx="62" fill="#24427A"/>
  <rect x="110" y="1320" width="860" height="172" rx="58" fill="#26457E"/>
  <path d="M170 1336 H910" stroke="#2F5394" stroke-width="6" stroke-linecap="round" opacity=".7"/>
  <rect x="68" y="1220" width="146" height="300" rx="66" fill="#1A3058"/><rect x="866" y="1220" width="146" height="300" rx="66" fill="#1A3058"/>
  <rect x="160" y="1490" width="34" height="56" rx="8" fill="#0E1A33"/><rect x="886" y="1490" width="34" height="56" rx="8" fill="#0E1A33"/>
  </g>`;
}

export const DEFS = `<defs>
  <linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0E1D3A"/><stop offset="1" stop-color="#050A16"/></linearGradient>
  <linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#132A57"/><stop offset="1" stop-color="#0A1630"/></linearGradient>
  <radialGradient id="warm"><stop offset="0" stop-color="#FFB86B" stop-opacity=".38"/><stop offset="1" stop-color="#FFB86B" stop-opacity="0"/></radialGradient>
  <radialGradient id="blueglow"><stop offset="0" stop-color="#7DBBFF" stop-opacity=".55"/><stop offset="1" stop-color="#7DBBFF" stop-opacity="0"/></radialGradient>
  <radialGradient id="redglow"><stop offset="0" stop-color="#FF4D4D" stop-opacity=".6"/><stop offset="1" stop-color="#FF4D4D" stop-opacity="0"/></radialGradient>
  <linearGradient id="lock" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2E5BB8"/><stop offset="1" stop-color="#0C1630"/></linearGradient>
  <clipPath id="face"><circle cx="470" cy="940" r="90"/></clipPath>
  <filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="18"/></filter>
</defs>`;

function ik(S, P, a, b, out) {
  const dx = P[0] - S[0], dy = P[1] - S[1], d = Math.min(Math.hypot(dx, dy), a + b - 0.5);
  const th = Math.atan2(dy, dx), al = Math.acos(Math.max(-1, Math.min(1, (a * a + d * d - b * b) / (2 * a * d))));
  const e1 = [S[0] + a * Math.cos(th + al), S[1] + a * Math.sin(th + al)], e2 = [S[0] + a * Math.cos(th - al), S[1] + a * Math.sin(th - al)];
  return out > 0 ? (e1[0] > e2[0] ? e1 : e2) : (e1[0] < e2[0] ? e1 : e2);
}

const SHIELD = "M0 -150 C 70 -118 110 -112 122 -110 C 124 8 84 98 0 150 C -84 98 -124 8 -122 -110 C -110 -112 -70 -118 0 -150 Z";

export function personSVG(withPhone) {
  return `<g id="perso">
  <path d="M500 1360 L682 1386 L702 1566" fill="none" stroke="#17213C" stroke-width="78" stroke-linecap="round" stroke-linejoin="round"/>
  <ellipse cx="724" cy="1578" rx="50" ry="22" fill="#E9EDF5"/>
  <path d="M438 1352 L642 1362 L652 1562" fill="none" stroke="#1D2949" stroke-width="82" stroke-linecap="round" stroke-linejoin="round"/>
  <ellipse cx="676" cy="1576" rx="50" ry="22" fill="#F4F6FA"/>
  <g id="armLg"><path id="armL" fill="none" stroke="#3378E6" stroke-width="56" stroke-linecap="round" stroke-linejoin="round"/>
    <g id="handLg"><circle r="29" fill="${SKIN}"/><rect id="thumbUp" x="-12" y="-62" width="24" height="46" rx="12" fill="${SKIN}" opacity="0"/></g></g>
  <g id="torso"><path d="M378 1352 Q 366 1150 400 1084 Q 470 1040 542 1084 Q 578 1150 566 1352 Z" fill="${HOOD}"/>
    <path d="M410 1250 Q 470 1236 532 1250 L 524 1310 Q 470 1320 418 1310 Z" fill="#3478E8"/>
    <path d="M454 1080 L448 1150 M488 1080 L494 1150" stroke="#E9F1FF" stroke-width="5" stroke-linecap="round"/>
    <rect x="450" y="1008" width="42" height="60" rx="12" fill="${SKIN2}"/>
    <ellipse cx="470" cy="1076" rx="76" ry="24" fill="#2E6FD8"/></g>
  <g id="head"><circle cx="382" cy="954" r="17" fill="${SKIN2}"/>
    <circle cx="470" cy="940" r="90" fill="${SKIN}"/>
    <circle id="faceLight" cx="520" cy="980" r="110" fill="#7DBBFF" opacity="0" clip-path="url(#face)"/>
    <path d="M380 934 Q 372 842 470 834 Q 568 840 562 934 Q 548 884 500 878 Q 520 900 496 902 Q 470 874 430 886 Q 396 898 380 934 Z" fill="${HAIR}"/>
    <g id="eyes"><ellipse id="eyeL" cx="444" cy="952" rx="9" ry="12" fill="#1B1830"/><ellipse id="eyeR" cx="498" cy="952" rx="9" ry="12" fill="#1B1830"/></g>
    <path id="browL" stroke="${HAIR}" stroke-width="7" stroke-linecap="round" fill="none"/><path id="browR" stroke="${HAIR}" stroke-width="7" stroke-linecap="round" fill="none"/>
    <circle id="blushL" cx="428" cy="986" r="15" fill="#FF8C8C" opacity=".3"/><circle id="blushR" cx="514" cy="986" r="15" fill="#FF8C8C" opacity=".3"/>
    <path id="mouth" fill="none" stroke="#5A2A2A" stroke-width="6" stroke-linecap="round"/></g>
  <g id="armRg"><path id="armR" fill="none" stroke="${HOOD}" stroke-width="56" stroke-linecap="round" stroke-linejoin="round"/></g>
  ${withPhone ? `<g id="tel"><circle r="120" fill="url(#blueglow)" id="telGlow" opacity="0"/>
    <path id="vib" d="M-62 -40 Q -78 0 -62 40 M-80 -56 Q -102 0 -80 56 M62 -40 Q 78 0 62 40 M80 -56 Q 102 0 80 56" stroke="#7DBBFF" stroke-width="6" fill="none" stroke-linecap="round" opacity="0"/>
    <rect x="-38" y="-70" width="76" height="140" rx="15" fill="#0F1524" stroke="#2E3A55" stroke-width="3"/>
    <rect id="telScr" x="-32" y="-63" width="64" height="126" rx="11" fill="#0A0F1A"/>
    <rect id="telNotif" x="-27" y="-44" width="54" height="16" rx="5" fill="#F5F7FC" opacity="0"/>
    <path id="telShield" d="${SHIELD}" transform="scale(0.16)" fill="#3D8BFF" opacity="0"/></g>` : ""}
  <g id="handRg"><circle r="29" fill="${SKIN}"/></g>
  <g id="bubble" opacity="0"><rect x="0" y="0" width="450" height="128" rx="32" fill="#F5F7FC"/>
    <path d="M60 126 L40 168 L104 126 Z" fill="#F5F7FC"/>
    <rect x="22" y="26" width="76" height="76" rx="18" fill="#3D8BFF"/>
    <path d="M42 54 L60 46 L78 54 L78 76 L60 84 L42 76 Z M42 54 L60 62 L78 54 M60 62 V84" fill="none" stroke="#fff" stroke-width="4" stroke-linejoin="round"/>
    <text x="118" y="56" font-family="Montserrat" font-weight="800" font-size="27" fill="#0B1220">COLIS-INFO</text>
    <text x="118" y="96" font-family="Montserrat" font-weight="600" font-size="25" fill="#1F2937">Votre colis est bloqué.</text></g>
  <g id="shieldC" opacity="0"><circle r="260" fill="url(#blueglow)"/>
    <path d="${SHIELD}" fill="#3D8BFF" stroke="#9CCBFF" stroke-width="8"/>
    <path id="check" d="M-58 4 L-16 46 L64 -38" fill="none" stroke="#fff" stroke-width="26" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>
    <g id="spark" fill="#FFFFFF"><path d="M-190 -120 l8 -22 l8 22 l22 8 l-22 8 l-8 22 l-8 -22 l-22 -8 z"/><path d="M180 -60 l6 -16 l6 16 l16 6 l-16 6 l-6 16 l-6 -16 l-16 -6 z"/><path d="M150 140 l5 -14 l5 14 l14 5 l-14 5 l-5 14 l-5 -14 l-14 -5 z"/><path d="M-170 110 l5 -13 l5 13 l13 5 l-13 5 l-5 13 l-5 -13 l-13 -5 z"/></g></g>
  </g>`;
}

const MOUTH = {
  calme: "M452 990 Q 471 1000 490 990",
  o: "M464 996 a 7 9 0 1 0 14 0 a 7 9 0 1 0 -14 0",
  inquiet: "M450 1000 Q 471 988 492 1000",
  sourire: "M446 984 Q 471 1016 496 984",
};

// Pose du personnage au temps t (positions en px de la vidéo)
export function pose(t) {
  const lift = sm(t, T.grab + 0.3, T.lift + 0.45);
  const reach = sm(t, T.grab, T.grab + 0.3);
  const inC = t >= T.cIn - 0.4;
  let hR, telPos, telRot;
  const cushion = [708, 1318];
  if (!inC) {
    const restR = [590, 1306];
    hR = reach < 1 ? [lerp(restR[0], cushion[0], reach), lerp(restR[1], cushion[1] + 4, reach)] : [lerp(cushion[0], 606, lift), lerp(cushion[1], 1150, lift)];
    const vib = t > T.vib && t < T.grab + 0.25 ? Math.sin(t * 95) * 5 : 0;
    telPos = lift > 0 ? [hR[0] + 6, hR[1] - 46] : [cushion[0], cushion[1] - 6];
    telRot = lerp(-78, -6, lift) + vib;
    if (lift <= 0) telPos = [cushion[0] + Math.sin(t * 90) * (t > T.vib && t < T.grab ? 2.5 : 0), cushion[1] - 6];
  } else {
    const k = sm(t, T.cIn - 0.4, T.cIn + 0.5);
    hR = [lerp(606, 650, k), lerp(1150, 1170, k)];
    telPos = [hR[0] + 6, hR[1] - 46]; telRot = lerp(-6, 7, k);
  }
  const up = sm(t, 9.55, 10.15);
  const hL = inC ? [lerp(424, 318, up), lerp(1314, 1046, up)] : [424, 1314];
  const headRot = inC ? lerp(2, -5, sm(t, 9.4, 10.0)) : kf(t, [[1.9, 0], [2.25, 7], [3.0, 4]]);
  const look = inC ? [lerp(2, 0, up), lerp(4, -7, sm(t, 9.7, 10.1))] : kf(t, [[1.9, [0, 0]], [2.2, [7, 5]], [2.9, [4, 8]]]);
  return { hR, hL, telPos, telRot, headRot, look, up };
}

export function createIllu(root, { phone = true, shield = true } = {}) {
  root.innerHTML = `<svg id="wide" viewBox="0 0 1080 1920" width="1080" height="1920" style="position:absolute;inset:0">${DEFS}
    <g id="cam">${roomSVG()}${personSVG(phone)}</g></svg>`;
  const $ = id => root.querySelector("#" + id);
  const set = (id, a, v) => { const e = $(id); if (e) e.setAttribute(a, v); };
  const SR = [546, 1106], SL = [394, 1106];

  function update(t) {
    const inC = t >= T.cIn - 0.4;
    const p = pose(t);
    // caméra : lente avancée, puis plongée vers le téléphone
    let s = lerp(1.03, 1.1, sm(t, 0, T.ab)), fx = 540, fy = 1080;
    if (!inC) { const z = Math.pow(sm(t, T.ab, T.bIn + 0.15), 1.6); s = lerp(s, 3.4, z); fx = lerp(540, p.telPos[0], z); fy = lerp(1080, p.telPos[1], z); }
    else { s = lerp(1.16, 1.04, sm(t, T.cIn - 0.4, T.cIn + 0.9)); fy = lerp(1100, 1075, sm(t, T.cIn, 11)); }
    const dx = wob(t, 0.09, 1) * 6, dy = wob(t, 0.07, 2) * 5;
    set("cam", "transform", `translate(${540 + dx} ${960 + dy}) scale(${s}) translate(${-fx} ${-fy})`);
    const scr = (X, Y) => [540 + dx + s * (X - fx), 960 + dy + s * (Y - fy)];
    api.tel = { pos: scr(...p.telPos), s, rot: p.telRot };
    const shk = inC ? seg(t, T.shield - 0.1, T.shield + 0.55) : 0;
    api.shield = { pos: scr(lerp(p.telPos[0], 540, eo(shk)), lerp(p.telPos[1], 715, eo(shk))), k: shk, s };
    api.shieldTarget = scr(540, 690);
    // bras (cinématique inverse)
    const eR = ik(SR, p.hR, 128, 124, 1), eL = ik(SL, p.hL, 128, 124, -1);
    set("armR", "d", `M${SR} L${eR} L${p.hR}`); set("armL", "d", `M${SL} L${eL} L${p.hL}`);
    set("handRg", "transform", `translate(${p.hR})`); set("handLg", "transform", `translate(${p.hL}) rotate(${-14 * p.up})`);
    set("thumbUp", "opacity", p.up);
    // tête, yeux, sourcils, bouche
    set("head", "transform", `rotate(${p.headRot} 470 1030)`);
    const blink = [1.25, 5.0, 10.9].some(b => t > b && t < b + 0.11) ? 0.12 : 1;
    set("eyes", "transform", `translate(${p.look[0]} ${p.look[1]}) translate(0 952) scale(1 ${blink}) translate(0 -952)`);
    const surprised = !inC && t > T.notif + 0.1, relieved = inC && t > 9.4;
    const by = surprised ? -9 : relieved ? -5 : 0;
    set("browL", "d", `M428 ${922 + by} L458 ${918 + by}`); set("browR", "d", `M484 ${918 + by} L514 ${922 + by}`);
    set("mouth", "d", relieved ? MOUTH.sourire : surprised ? MOUTH.o : t > 2.0 && !inC ? MOUTH.inquiet : MOUTH.calme);
    set("faceLight", "opacity", (inC ? 0.14 : 0.22 * sm(t, T.lift, T.lift + 0.4)));
    set("blushL", "opacity", relieved ? 0.5 : 0.3); set("blushR", "opacity", relieved ? 0.5 : 0.3);
    // téléphone
    if (phone) {
      set("tel", "transform", `translate(${p.telPos}) rotate(${p.telRot})`);
      const lit = t > T.vib ? 1 : 0;
      set("telScr", "fill", lit ? "url(#lock)" : "#0A0F1A");
      set("telGlow", "opacity", lit * (inC ? 0.7 : 0.6 + 0.4 * Math.sin(t * 6)));
      set("vib", "opacity", t > T.vib && t < T.grab + 0.2 ? 0.5 + 0.5 * Math.sin(t * 40) : 0);
      set("telNotif", "opacity", !inC && t > T.notif ? 1 : 0);
      set("telShield", "opacity", inC ? 1 : 0);
    }
    // bulle de notification
    const b = !inC ? back(seg(t, T.notif + 0.1, T.notif + 0.5)) * (1 - seg(t, T.ab, T.ab + 0.2)) : 0;
    set("bubble", "opacity", cl(b)); set("bubble", "transform", `translate(566 ${p.telPos[1] - 290}) scale(${0.6 + 0.4 * b})`);
    // bouclier final
    const sh = inC ? seg(t, T.shield - 0.1, T.shield + 0.55) : 0;
    set("shieldC", "opacity", shield ? cl(sh * 3) : 0);
    set("shieldC", "transform", `translate(${lerp(p.telPos[0], 540, eo(sh))} ${lerp(p.telPos[1], 715, eo(sh)) + Math.sin(t * 2.2) * 8 * sh}) scale(${0.15 + 0.85 * back(sh)})`);
    set("check", "stroke-dashoffset", 1 - sm(t, T.shield + 0.3, T.shield + 0.8));
    set("spark", "opacity", sm(t, T.shield + 0.5, T.shield + 0.8) * (0.6 + 0.4 * Math.sin(t * 9)));
  }
  const api = { update, pose };
  return api;
}

// ── Gros plan (temps B) : mains dessinées, pouce qui hésite au-dessus du bouton « Payer »
export function closeBackSVG() {
  return `<svg viewBox="0 0 1080 1920" width="1080" height="1920" style="position:absolute;inset:0">
    <ellipse cx="248" cy="1420" rx="120" ry="190" fill="${SKIN2}"/>
    <rect id="bodyB" x="252" y="470" width="576" height="1211" rx="82" fill="#0D1220" stroke="#2A3550" stroke-width="5"/>
    <rect x="826" y="760" width="10" height="120" rx="5" fill="#1F2840"/><rect x="244" y="700" width="10" height="80" rx="5" fill="#1F2840"/></svg>`;
}
export function closeTopSVG() {
  return `<svg viewBox="0 0 1080 1920" width="1080" height="1920" style="position:absolute;inset:0;overflow:visible">
    <rect id="alertRing" x="246" y="464" width="588" height="1223" rx="88" fill="none" stroke="#FF4D4D" stroke-width="10" opacity="0"/>
    <g fill="${SKIN}"><rect x="214" y="1040" width="86" height="62" rx="31" transform="rotate(-8 257 1071)"/><rect x="210" y="1118" width="90" height="64" rx="32" transform="rotate(-4 255 1150)"/>
      <rect x="214" y="1198" width="84" height="62" rx="31"/></g>
    <ellipse id="thumbShadow" rx="70" ry="44" fill="#000" opacity="0"/>
    <g id="thumb"><rect x="-50" y="-14" width="100" height="520" rx="50" fill="${SKIN}"/><rect x="-34" y="-2" width="68" height="84" rx="30" fill="#F7D6BC"/>
      <path d="M-30 190 Q 0 205 30 190" stroke="${SKIN2}" stroke-width="5" fill="none" stroke-linecap="round"/></g></svg>`;
}
export function uiToPx(ux, uy) { return [SCREEN.x + ux * SCREEN.w / UW, SCREEN.y + uy * SCREEN.h / UH]; }

export function updateClose(root, t) {
  const $ = id => root.querySelector("#" + id);
  const target = uiToPx(PAY.x + 120, PAY.y + 40);
  const start = [1010, 2150], hover = [target[0] + 26, target[1] + 34];
  const inK = sm(t, T.thumbIn, T.hover), outK = sm(t, T.retract, T.retract + 0.7);
  const near = Math.sin(seg(t, T.hover, T.alert) * Math.PI) * 18;     // s'approche… puis hésite
  let x = lerp(start[0], hover[0], inK) + Math.sin(t * 5.3) * 10 * inK, y = lerp(start[1], hover[1] - near, inK) + Math.cos(t * 4.1) * 8 * inK;
  x = lerp(x, start[0] + 80, outK); y = lerp(y, start[1] + 120, outK);
  const th = $("thumb"); if (th) th.setAttribute("transform", `translate(${x} ${y}) rotate(-28)`);
  const sh = $("thumbShadow"); if (sh) { sh.setAttribute("cx", x + 30); sh.setAttribute("cy", y + 46); sh.setAttribute("opacity", 0.28 * inK * (1 - outK)); }
  const ar = $("alertRing"); if (ar) ar.setAttribute("opacity", sm(t, T.alert, T.alert + 0.25) * (0.6 + 0.4 * Math.sin(t * 14)));
}
