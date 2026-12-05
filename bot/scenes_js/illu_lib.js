// Bibliothèque « illustration animée » : personnages inventés, décors, icônes plates, gros plan téléphone.
import { cl, seg, lerp, eio, eo, back, wob } from './tl.js';

// ── Personnages (jamais de vraie personne) ───────────────────────────────────────────────
export const PERSOS = {
  alex: { skin: "#EDB389", skin2: "#D99A70", hair: "#221D35", coiffure: "court", haut: "#3D8BFF", haut2: "#2E6FD8", bas: "#1D2949", bas2: "#17213C", chaussures: "#F4F6FA" },
  sam: { skin: "#A86F4C", skin2: "#8A5638", hair: "#17121F", coiffure: "chignon", haut: "#FF7A59", haut2: "#E0603F", bas: "#2A2140", bas2: "#211A33", chaussures: "#F4F6FA" },
  noa: { skin: "#F3C9A6", skin2: "#DDAA85", hair: "#8A4B2A", coiffure: "boucles", haut: "#2FA36B", haut2: "#23885A", bas: "#1D2949", bas2: "#17213C", chaussures: "#F4F6FA" },
  // 05/12 : salarié en chemise (Thomas) et collègues de bureau (personnages inventés)
  thomas: { skin: "#EDB389", skin2: "#D99A70", hair: "#2A2238", coiffure: "court", haut: "#BFD4F2", haut2: "#9DB8E0", bas: "#2B3550", bas2: "#222B42", chaussures: "#1B2233" },
  thomas_libre: { skin: "#EDB389", skin2: "#D99A70", hair: "#2A2238", coiffure: "court", haut: "#FF7A3D", haut2: "#E05E24", bas: "#1D2949", bas2: "#17213C", chaussures: "#F4F6FA" },
  leo: { skin: "#C98E68", skin2: "#B07552", hair: "#3B2A20", coiffure: "court", haut: "#7B8AA6", haut2: "#66748F", bas: "#2A2F3F", bas2: "#212534", chaussures: "#1B2233", lunettes: true },
  ines: { skin: "#8E5B3E", skin2: "#774A31", hair: "#16111C", coiffure: "chignon", haut: "#C9A7E8", haut2: "#AF8AD3", bas: "#2A2140", bas2: "#211A33", chaussures: "#1B2233" },
};
const SH = [[-76, -246], [76, -246]];               // épaules (gauche, droite) par rapport aux hanches
function ik(S, P, a, b, out) {
  const dx = P[0] - S[0], dy = P[1] - S[1], d = Math.min(Math.hypot(dx, dy), a + b - 0.5);
  const th = Math.atan2(dy, dx), al = Math.acos(Math.max(-1, Math.min(1, (a * a + d * d - b * b) / (2 * a * d))));
  const e1 = [S[0] + a * Math.cos(th + al), S[1] + a * Math.sin(th + al)], e2 = [S[0] + a * Math.cos(th - al), S[1] + a * Math.sin(th - al)];
  return out > 0 ? (e1[0] > e2[0] ? e1 : e2) : (e1[0] < e2[0] ? e1 : e2);
}
// gestes : positions des mains (gauche, droite) par rapport aux hanches, pour chaque posture
export const GESTES = {
  repos: { debout: [[-104, -6], [104, -6]], assis: [[-46, -38], [120, -46]] },
  telephone: { debout: [[-40, -150], [96, -196]], assis: [[-46, -38], [136, -202]] },
  pouce: { debout: [[-178, -330], [104, -6]], assis: [[-152, -306], [120, -46]] },
  pense: { debout: [[-30, -130], [26, -352]], assis: [[-46, -38], [26, -352]] },
  pointe: { debout: [[-104, -6], [282, -270]], assis: [[-46, -38], [282, -262]] },
  fete: { debout: [[-196, -486], [196, -486]], assis: [[-190, -470], [190, -470]] },
  bras_croises: { debout: [[62, -168], [-58, -158]], assis: [[62, -168], [-58, -158]] },
  tape: { debout: [[150, -110], [230, -104]], assis: [[244, -78], [310, -72]] },
  lave: { debout: [[200, 6], [268, -4]], assis: [[200, 6], [268, -4]] },
  regarde: { debout: [[-104, -6], [104, -6]], assis: [[-46, -38], [120, -46]] },
  paie: { debout: [[-104, -6], [300, -205]], assis: [[-46, -38], [282, -190]] },
  barre: { debout: [[-104, -6], [118, -520]], assis: [[-46, -38], [118, -520]] },          // tient la barre du métro
  tasse: { debout: [[-104, -6], [70, -190]], assis: [[-46, -38], [70, -190]] },             // une tasse contre la poitrine
  remue: { debout: [[150, -150], [236, -96]], assis: [[150, -150], [236, -96]] },          // remue une casserole
  photo: { debout: [[-20, -330], [70, -360]], assis: [[-20, -330], [70, -360]] },          // téléphone levé pour une photo
  pose_lettre: { debout: [[-104, -6], [250, -30]], assis: [[-46, -38], [250, -30]] },
  etale: { debout: [[-150, -60], [150, -60]], assis: [[-150, -60], [150, -60]] },          // mains sur l'étal
};
const BOUCHE = {
  neutre: "M-18 -362 Q0 -354 20 -362", content: "M-24 -370 Q0 -340 26 -370", surpris: "M-6 -358 a 7 9 0 1 0 14 0 a 7 9 0 1 0 -14 0",
  inquiet: "M-20 -354 Q0 -366 22 -354", fatigue: "M-16 -358 L18 -358", pensif: "M-2 -360 Q10 -356 20 -363",
  rire: "M-28 -372 Q0 -330 30 -372 Z", soulage: "M-22 -366 Q0 -348 24 -366",
};
const SOURCILS = { neutre: [0, 0], content: [-4, -4], surpris: [-11, -11], inquiet: [-8, 4], fatigue: [4, 4], pensif: [-10, 0], rire: [-6, -6], soulage: [-6, -6] };

function cheveux(c, hair) {
  if (c === "chignon") return `<path d="M-90 -412 Q-96 -506 0 -514 Q96 -508 90 -412 Q72 -470 0 -476 Q-72 -470 -90 -412 Z" fill="${hair}"/><circle cx="6" cy="-528" r="36" fill="${hair}"/>`;
  if (c === "boucles") { let s = ""; [[-80, -440], [-60, -486], [-20, -508], [24, -510], [64, -488], [84, -446], [-88, -404], [88, -404]].forEach(([x, y]) => s += `<circle cx="${x}" cy="${y}" r="${30}" fill="${hair}"/>`); return s; }
  return `<path d="M-90 -418 Q-98 -510 0 -518 Q98 -512 92 -418 Q78 -468 30 -474 Q50 -452 26 -450 Q0 -478 -40 -466 Q-74 -454 -90 -418 Z" fill="${hair}"/>`;
}

// P = {posture, mainG, mainD, tete, regard, emotion, cligne, telephone:{lit, rot, mini}, pouce, doigt, respire}
export function persoSVG(d, P) {
  const assis = P.posture === "assis";
  const hL = P.mainG, hR = P.mainD;
  const eL = ik(SH[0], hL, 128, 124, -1), eR = ik(SH[1], hR, 128, 124, 1);
  const em = P.emotion || "neutre", br = SOURCILS[em] || [0, 0];
  const yeux = (em === "rire") ? `<path d="M-36 -398 Q-26 -410 -16 -398 M18 -398 Q28 -410 38 -398" stroke="#1B1830" stroke-width="6" fill="none" stroke-linecap="round"/>`
    : `<g transform="translate(${P.regard[0]} ${P.regard[1]})"><ellipse cx="-26" cy="-400" rx="9" ry="${(em === "fatigue" ? 5 : 12) * (P.cligne || 1)}" fill="#1B1830"/><ellipse cx="28" cy="-400" rx="9" ry="${(em === "fatigue" ? 5 : 12) * (P.cligne || 1)}" fill="#1B1830"/></g>`;
  const jambes = assis
    ? `<path d="M30 8 L212 34 L232 214" fill="none" stroke="${d.bas2}" stroke-width="78" stroke-linecap="round" stroke-linejoin="round"/><ellipse cx="254" cy="226" rx="50" ry="22" fill="${d.chaussures}"/>
       <path d="M-32 0 L172 10 L182 210" fill="none" stroke="${d.bas}" stroke-width="82" stroke-linecap="round" stroke-linejoin="round"/><ellipse cx="206" cy="224" rx="50" ry="22" fill="${d.chaussures}"/>`
    : `<path d="M34 0 L44 200 L52 404" fill="none" stroke="${d.bas2}" stroke-width="78" stroke-linecap="round"/><ellipse cx="68" cy="418" rx="52" ry="22" fill="${d.chaussures}"/>
       <path d="M-34 0 L-40 200 L-48 404" fill="none" stroke="${d.bas}" stroke-width="82" stroke-linecap="round"/><ellipse cx="-58" cy="418" rx="52" ry="22" fill="${d.chaussures}"/>`;
  const resp = 1 + (P.respire ?? 0.012) * Math.sin((P.t || 0) * 2.4), vo = P.voute || 0;
  const tel = P.telephone ? `<g transform="translate(${hR[0] + 6} ${hR[1] - 46}) rotate(${P.telephone.rot ?? -6})">
      <circle r="110" fill="url(#ilBlueGlow)" opacity="${0.6 * (P.telephone.lit ?? 1)}"/>
      <rect x="-38" y="-70" width="76" height="140" rx="15" fill="#0F1524" stroke="#2E3A55" stroke-width="3"/>
      <rect x="-32" y="-63" width="64" height="126" rx="11" fill="${P.telephone.lit ? "url(#ilLock)" : "#0A0F1A"}"/>
      ${P.telephone.mini === "alerte" ? `<path d="M0 -22 L22 16 L-22 16 Z" fill="#FF4D4D"/>` : P.telephone.mini === "ok" ? `<path d="M-14 0 L-4 10 L16 -12" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round"/>` : P.telephone.mini === "notif" ? `<rect x="-27" y="-44" width="54" height="16" rx="5" fill="#F5F7FC"/>` : ""}</g>` : "";
  const pouce = P.pouce ? `<rect x="${hL[0] - 12}" y="${hL[1] - 62}" width="24" height="46" rx="12" fill="${d.skin}"/>` : "";
  const doigt = P.doigt ? `<rect x="${hR[0] + 10}" y="${hR[1] - 10}" width="54" height="20" rx="10" fill="${d.skin}"/>` : "";
  return `<g>${jambes}
    <path d="M${SH[0]} L${eL} L${hL}" fill="none" stroke="${d.haut2}" stroke-width="56" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="${hL[0]}" cy="${hL[1]}" r="29" fill="${d.skin}"/>${pouce}
    <g transform="translate(${6 * vo} ${10 * vo}) scale(1 ${resp * (1 - 0.035 * vo)})"><path d="M-92 0 Q-104 -202 -70 -268 Q0 -312 72 -268 Q108 -202 96 0 Z" fill="${d.haut}"/>
    <path d="M-60 -102 Q0 -116 62 -102 L54 -42 Q0 -32 -52 -42 Z" fill="${d.haut2}" opacity=".6"/>
    ${P.cravate ? `<path d="M-30 -270 L0 -248 L30 -270 L22 -284 L0 -276 L-22 -284 Z" fill="#F4F6FA"/><path d="M-11 -256 L11 -256 L16 -110 L0 -88 L-16 -110 Z" fill="${P.cravate === true ? "#22304F" : P.cravate}"/>` : ""}
    <rect x="-20" y="-344" width="42" height="60" rx="12" fill="${d.skin2}"/><ellipse cx="0" cy="-276" rx="76" ry="24" fill="${d.haut2}"/></g>
    <g transform="translate(${14 * vo} ${26 * vo}) rotate(${(P.tete || 0) + 9 * vo} 0 -322)">
      <circle cx="-88" cy="-398" r="17" fill="${d.skin2}"/><circle cx="0" cy="-412" r="90" fill="${d.skin}"/>
      ${P.ecranVisage ? `<circle cx="40" cy="-380" r="100" fill="#7DBBFF" opacity="${P.ecranVisage}" clip-path="url(#ilFace)"/>` : ""}
      ${cheveux(d.coiffure, d.hair)}${yeux}
      <path d="M-42 ${-430 + br[0]} L-12 ${-434 + br[0] + (em === "inquiet" ? -6 : 0)} M14 ${-434 + br[1] + (em === "inquiet" ? -6 : 0)} L44 ${-430 + br[1]}" stroke="${d.hair}" stroke-width="7" stroke-linecap="round" fill="none"/>
      <circle cx="-42" cy="-366" r="15" fill="#FF8C8C" opacity="${em === "content" || em === "rire" || em === "soulage" ? 0.5 : 0.28}"/><circle cx="44" cy="-366" r="15" fill="#FF8C8C" opacity="${em === "content" || em === "rire" || em === "soulage" ? 0.5 : 0.28}"/>
      ${P.parle > 0.05 ? `<ellipse cx="2" cy="-360" rx="${15 + 4 * P.parle}" ry="${3 + 15 * P.parle}" fill="#5A2A2A"/><ellipse cx="2" cy="${-360 + 9 * P.parle}" rx="${9 + 2 * P.parle}" ry="${2 + 5 * P.parle}" fill="#E0707A" opacity=".8"/>`
        : `<path d="${BOUCHE[em] || BOUCHE.neutre}" fill="${em === "rire" ? "#5A2A2A" : "none"}" stroke="#5A2A2A" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>`}
      ${d.lunettes ? `<g fill="none" stroke="#1B1830" stroke-width="5"><rect x="-52" y="-422" width="48" height="38" rx="12"/><rect x="6" y="-422" width="48" height="38" rx="12"/><path d="M-4 -404 H6 M-52 -406 L-84 -414 M54 -406 L84 -414"/></g>` : ""}
      ${em === "fatigue" ? `<path d="M-40 -384 Q-26 -378 -12 -384 M14 -384 Q28 -378 42 -384" stroke="${d.skin2}" stroke-width="4" fill="none"/>` : ""}
    </g>
    <path d="M${SH[1]} L${eR} L${hR}" fill="none" stroke="${d.haut}" stroke-width="56" stroke-linecap="round" stroke-linejoin="round"/>
    ${tel}${P.tasse ? `<g transform="translate(${hR[0] - 6} ${hR[1] - 30})"><rect x="-30" y="-38" width="60" height="70" rx="12" fill="#F4F6FA"/><path d="M30 -20 q26 0 26 22 q0 22 -26 22" fill="none" stroke="#F4F6FA" stroke-width="9"/><rect x="-30" y="-38" width="60" height="14" rx="6" fill="#6B4A36"/>
      ${[0, 1].map(j => `<path d="M${-10 + j * 18} ${-52 - ((P.t * 30 + j * 20) % 40)} q8 -12 0 -24" stroke="#fff" stroke-width="5" fill="none" opacity="${0.35 - ((P.t * 30 + j * 20) % 40) / 140}"/>`).join("")}</g>` : ""}<circle cx="${hR[0]}" cy="${hR[1]}" r="29" fill="${d.skin}"/>${doigt}</g>`;
}

// ── Décors (1080×1920) : fond, premier plan, emplacements du personnage ───────────────────
function skyline(x0, y0, w0, h0) {
  let s = "", x = x0; const hs = [0.4, 0.62, 0.32, 0.7, 0.48, 0.56, 0.38];
  let i = 0; while (x < x0 + w0) {
    const w = 52 + (i % 3) * 8, h = h0 * hs[i % hs.length], y = y0 + h0 - h;
    s += `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#0F1E40"/>`;
    for (let r = y + 18; r < y0 + h0 - 20; r += 30) for (let c = x + 10; c < x + w - 10; c += 18)
      if ((r * 7 + c * 3 + i) % 5 < 2) s += `<rect x="${c}" y="${r}" width="8" height="12" rx="2" fill="#FFD27A" opacity="0.8"/>`;
    x += w + 4; i++;
  }
  return s;
}
function fenetre(x, y, w, h, id) {
  return `<g><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="26" fill="url(#ilNight)"/>
    <circle cx="${x + w - 90}" cy="${y + 90}" r="90" fill="#7DBBFF" opacity=".10"/><circle cx="${x + w - 90}" cy="${y + 90}" r="34" fill="#EAF1FF"/>
    <clipPath id="${id}"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="26"/></clipPath><g clip-path="url(#${id})">${skyline(x, y + h * 0.45, w, h * 0.55)}</g>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="26" fill="none" stroke="#24365C" stroke-width="14"/>
    <path d="M${x + w / 2} ${y} V${y + h} M${x} ${y + h / 2} H${x + w}" stroke="#24365C" stroke-width="10"/></g>`;
}
const MUR = `<rect width="1080" height="1920" fill="url(#ilWall)"/>`;

export const DECORS = {
  salon: {
    fond: `${MUR}<circle cx="940" cy="860" r="520" fill="url(#ilWarm)"/>${fenetre(90, 470, 400, 560, "w1")}
      <rect x="620" y="560" width="230" height="170" rx="10" fill="#13254A" stroke="#24365C" stroke-width="10"/><path d="M632 718 L700 640 L745 690 L780 655 L838 718 Z" fill="#1E3A6E"/>
      <line x1="940" y1="800" x2="940" y2="1590" stroke="#2A3B60" stroke-width="12"/><ellipse cx="940" cy="1596" rx="72" ry="16" fill="#1D2B48"/>
      <path d="M872 700 H1008 L1040 822 H840 Z" fill="#F3A65C"/><ellipse cx="940" cy="824" rx="102" ry="10" fill="#FFD9A0" opacity=".85"/>
      <rect y="1590" width="1080" height="330" fill="#080E1D"/><ellipse cx="540" cy="1712" rx="470" ry="92" fill="#132548"/><ellipse cx="540" cy="1604" rx="480" ry="30" fill="#000" opacity=".45"/>
      <rect x="130" y="1080" width="820" height="330" rx="80" fill="#1C3460"/><rect x="170" y="1110" width="360" height="230" rx="62" fill="#24427A"/><rect x="550" y="1110" width="360" height="230" rx="62" fill="#24427A"/>
      <rect x="110" y="1320" width="860" height="172" rx="58" fill="#26457E"/><rect x="68" y="1220" width="146" height="300" rx="66" fill="#1A3058"/><rect x="866" y="1220" width="146" height="300" rx="66" fill="#1A3058"/>
      <rect x="160" y="1490" width="34" height="56" rx="8" fill="#0E1A33"/><rect x="886" y="1490" width="34" height="56" rx="8" fill="#0E1A33"/>`,
    devant: "", places: { assis: [470, 1352], debout: [540, 1180] }, focus: [540, 1080],
  },
  cuisine: {
    fond: `${MUR}<circle cx="300" cy="600" r="480" fill="url(#ilWarm)"/>${fenetre(110, 470, 330, 360, "w2")}
      <line x1="300" y1="0" x2="300" y2="330" stroke="#2A3B60" stroke-width="6"/><path d="M220 400 A80 80 0 0 1 380 400 Z" fill="#F3A65C"/><ellipse cx="300" cy="402" rx="80" ry="8" fill="#FFD9A0"/>
      <rect x="500" y="420" width="540" height="300" rx="16" fill="#1F3A66"/><path d="M770 420 V720" stroke="#152B50" stroke-width="8"/><circle cx="740" cy="660" r="9" fill="#9AB0D0"/><circle cx="800" cy="660" r="9" fill="#9AB0D0"/>
      <rect x="0" y="900" width="1080" height="300" fill="#132850"/>${Array.from({ length: 18 }, (_, i) => `<path d="M${i * 60} 900 V1200" stroke="#1A3462" stroke-width="3"/>`).join("")}${[960, 1020, 1080, 1140].map(y => `<path d="M0 ${y} H1080" stroke="#1A3462" stroke-width="3"/>`).join("")}
      <rect x="930" y="640" width="150" height="960" rx="18" fill="#2A4A80"/><rect x="948" y="860" width="12" height="160" rx="6" fill="#9AB0D0"/><path d="M930 1100 H1080" stroke="#1E3A66" stroke-width="6"/>
      <rect y="1600" width="1080" height="320" fill="#080E1D"/>${Array.from({ length: 9 }, (_, i) => `<path d="M${i * 130} 1600 L${i * 130 - 60} 1920" stroke="#0E1730" stroke-width="4"/>`).join("")}`,
    devant: `<rect x="0" y="1200" width="930" height="36" rx="8" fill="#34588F"/><rect x="0" y="1236" width="930" height="364" fill="#1C345E"/>
      <path d="M310 1236 V1600 M620 1236 V1600" stroke="#152B50" stroke-width="8"/><circle cx="290" cy="1300" r="8" fill="#9AB0D0"/><circle cx="640" cy="1300" r="8" fill="#9AB0D0"/>
      <rect x="640" y="1192" width="250" height="22" rx="10" fill="#0E1A33"/>
      <path d="M800 1200 V1086 Q800 1060 774 1060 H730 Q712 1060 712 1080 V1104" fill="none" stroke="#9AB0D0" stroke-width="14" stroke-linecap="round"/>
      <g transform="translate(90 1200)"><rect x="-34" y="-70" width="68" height="70" rx="10" fill="#FF7A59"/><ellipse cx="-20" cy="-110" rx="26" ry="50" fill="#2FA36B" transform="rotate(-25 -20 -110)"/><ellipse cx="20" cy="-116" rx="26" ry="54" fill="#23885A" transform="rotate(20 20 -116)"/></g>`,
    places: { debout: [430, 1180], assis: [430, 1352] }, focus: [560, 1060],
  },
  bureau: {
    fond: `${MUR}${fenetre(620, 470, 380, 440, "w3")}<circle cx="520" cy="1180" r="420" fill="url(#ilBlueGlow2)"/>
      <rect x="80" y="600" width="340" height="18" rx="6" fill="#24365C"/><rect x="80" y="800" width="340" height="18" rx="6" fill="#24365C"/>
      ${[[100, "#FF7A59", 110], [140, "#3D8BFF", 130], [182, "#F3C14B", 100], [222, "#2FA36B", 120]].map(([x, c, h]) => `<rect x="${x}" y="${600 - h}" width="34" height="${h}" rx="4" fill="${c}"/>`).join("")}
      <g transform="translate(330 800)"><rect x="-30" y="-60" width="60" height="60" rx="8" fill="#F4F6FA"/><ellipse cx="-14" cy="-92" rx="20" ry="40" fill="#2FA36B" transform="rotate(-20 -14 -92)"/><ellipse cx="16" cy="-98" rx="20" ry="44" fill="#23885A" transform="rotate(18 16 -98)"/></g>
      <rect x="150" y="1150" width="230" height="300" rx="40" fill="#1A3058"/>
      <rect y="1600" width="1080" height="320" fill="#080E1D"/><ellipse cx="560" cy="1700" rx="460" ry="80" fill="#132548"/>`,
    devant: `<rect x="420" y="1262" width="660" height="30" rx="8" fill="#2E5088"/><rect x="460" y="1292" width="30" height="310" fill="#1F3A66"/><rect x="1000" y="1292" width="30" height="310" fill="#1F3A66"/>
      <path d="M600 1262 L860 1262 L840 1246 L620 1246 Z" fill="#9AB0D0"/><rect x="622" y="1066" width="216" height="180" rx="12" fill="#0F1626" stroke="#9AB0D0" stroke-width="6"/>
      <rect x="634" y="1078" width="192" height="156" rx="6" fill="url(#ilLock)" opacity=".9"/>
      <g transform="translate(950 1262)"><path d="M-40 0 H40 L24 -14 H-24 Z" fill="#24365C"/><path d="M0 -14 L-20 -120 L30 -170" stroke="#24365C" stroke-width="10" fill="none" stroke-linecap="round"/><path d="M14 -186 L70 -150 L48 -120 L-2 -160 Z" fill="#F3A65C"/></g>`,
    places: { assis: [330, 1330], debout: [330, 1180] }, focus: [560, 1080],
  },
  rue: {
    fond: `<rect width="1080" height="1920" fill="url(#ilNight)"/><circle cx="860" cy="360" r="46" fill="#EAF1FF"/><circle cx="860" cy="360" r="120" fill="#7DBBFF" opacity=".1"/>
      ${skyline(0, 560, 1080, 420)}
      <rect x="480" y="880" width="600" height="560" fill="#1A2F57"/><rect x="520" y="1060" width="300" height="300" rx="10" fill="#FFD9A0" opacity=".85"/><rect x="860" y="1100" width="160" height="340" rx="8" fill="#0F1E40"/>
      <path d="M470 960 H1080 V1030 H470 Z" fill="#F4F6FA"/>${Array.from({ length: 8 }, (_, i) => `<path d="M${470 + i * 80} 960 H${510 + i * 80} V1030 H${470 + i * 80} Z" fill="#FF7A59"/>`).join("")}
      <text x="780" y="930" font-family="Montserrat" font-weight="900" font-size="58" fill="#FFD27A" text-anchor="middle" letter-spacing="8">CAFÉ</text>
      <circle cx="160" cy="900" r="300" fill="url(#ilWarm)"/><line x1="160" y1="880" x2="160" y2="1440" stroke="#2A3B60" stroke-width="16"/><path d="M110 860 H210 L190 900 H130 Z" fill="#F3A65C"/>
      <rect y="1440" width="1080" height="170" fill="#1A2440"/><rect y="1610" width="1080" height="310" fill="#0B1222"/>${Array.from({ length: 6 }, (_, i) => `<rect x="${i * 200 + 40}" y="1760" width="110" height="14" rx="7" fill="#24365C"/>`).join("")}`,
    devant: "", places: { debout: [380, 1196], assis: [380, 1352] }, focus: [540, 1080],
  },
};

function etageres() {
  let s = "";
  [500, 680, 860].forEach((y, r) => {
    s += `<rect x="560" y="${y + 84}" width="500" height="16" rx="4" fill="#2E5088"/>`;
    for (let i = 0; i < 9; i++) { const x = 580 + i * 52, h = 76 - ((i + r) % 3) * 6;
      s += `<rect x="${x}" y="${y + 84 - h}" width="42" height="${h}" rx="5" fill="#4A4130"/><rect x="${x}" y="${y + 84 - h}" width="42" height="14" rx="5" fill="#3B3426"/><rect x="${x + 6}" y="${y + 84 - h + 30}" width="30" height="20" rx="3" fill="#ECE6D8" opacity=".85"/>`; }
  });
  return s;
}
DECORS.comptoir = {
  fond: `<rect width="1080" height="1920" fill="url(#ilWall)"/><circle cx="300" cy="700" r="460" fill="url(#ilWarm)"/>
    <rect x="540" y="430" width="540" height="560" rx="14" fill="#14284C"/>${etageres()}
    <g transform="translate(250 560)"><circle r="120" fill="#FF4D4D" opacity=".16"/><path d="M0 -105 L46 0 L0 105 L-46 0 Z" fill="#E0322B" stroke="#FFFFFF" stroke-width="6" stroke-linejoin="round"/>
      <text x="0" y="8" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="22" fill="#FFFFFF">TABAC</text></g>
    <rect x="0" y="1600" width="1080" height="320" fill="#080E1D"/>`,
  devant: `<rect x="520" y="1000" width="580" height="34" rx="8" fill="#3D63A3"/><rect x="540" y="1034" width="560" height="566" fill="#1C345E"/>
    ${[640, 780, 920].map(x => `<rect x="${x}" y="1080" width="8" height="480" fill="#17294B"/>`).join("")}`,
  places: { debout: [380, 1180], assis: [380, 1352] }, focus: [560, 1060],
};
// accessoire « paiement » : terminal de carte sur le comptoir, paquet qui glisse vers le client, « −13,50 € » qui s'envole
export function paiement(u, k, t, prix = "13,50 €") {
  const ok = k > 0.42, fl = ok ? Math.max(0, 1 - (k - 0.42) * 6) : 0, sl = eio(cl((k - 0.5) / 0.25));
  const pop = cl((k - 0.42) / 0.12), up = eo(cl((k - 0.42) / 0.5));
  return `<g transform="translate(700 948)"><rect x="-48" y="-62" width="96" height="120" rx="16" fill="#0F1524" stroke="#2E3A55" stroke-width="4"/>
      <rect x="-38" y="-52" width="76" height="46" rx="6" fill="${ok ? "#2FA36B" : "#1D3B78"}"/>
      <text x="0" y="-21" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="${ok ? 22 : 18}" fill="#FFFFFF">${ok ? "✓ PAYÉ" : prix}</text>
      ${[0, 1, 2].map(r => [0, 1, 2].map(c => `<rect x="${-30 + c * 22}" y="${6 + r * 14}" width="16" height="9" rx="3" fill="#3A4766"/>`).join("")).join("")}
      <circle r="${60 + fl * 50}" fill="#2FA36B" opacity="${0.35 * fl}"/></g>
    <g transform="translate(${lerp(960, 600, sl)} 986) rotate(${lerp(-12, 0, sl)})" opacity="${cl((k - 0.45) * 8)}">
      <rect x="-34" y="-58" width="68" height="62" rx="8" fill="#4A4130"/><rect x="-34" y="-58" width="68" height="16" rx="8" fill="#3B3426"/><rect x="-24" y="-30" width="48" height="24" rx="4" fill="#ECE6D8"/></g>
    <g transform="translate(690 ${860 - up * 170})" opacity="${pop * (1 - cl((k - 0.85) * 7))}"><rect x="-120" y="-50" width="240" height="78" rx="39" fill="#FF4D4D"/>
      <text x="0" y="8" text-anchor="middle" font-family="Anton" font-size="56" fill="#FFFFFF">−${prix}</text></g>`;
}

export const ILL_DEFS = `<defs>
  <linearGradient id="ilWall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0E1D3A"/><stop offset="1" stop-color="#050A16"/></linearGradient>
  <linearGradient id="ilNight" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#132A57"/><stop offset="1" stop-color="#0A1630"/></linearGradient>
  <radialGradient id="ilWarm"><stop offset="0" stop-color="#FFB86B" stop-opacity=".36"/><stop offset="1" stop-color="#FFB86B" stop-opacity="0"/></radialGradient>
  <radialGradient id="ilBlueGlow"><stop offset="0" stop-color="#7DBBFF" stop-opacity=".55"/><stop offset="1" stop-color="#7DBBFF" stop-opacity="0"/></radialGradient>
  <radialGradient id="ilBlueGlow2"><stop offset="0" stop-color="#3D8BFF" stop-opacity=".22"/><stop offset="1" stop-color="#3D8BFF" stop-opacity="0"/></radialGradient>
  <linearGradient id="ilLock" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2E5BB8"/><stop offset="1" stop-color="#0C1630"/></linearGradient>
  <clipPath id="ilFace"><circle cx="0" cy="-412" r="90"/></clipPath>
</defs>`;

// accessoire « tabac » : la boutique du décor « rue » devient un bureau de tabac (enseigne générique)
export function tabac(t) {
  const gl = 0.85 + 0.15 * Math.sin(t * 3);
  return `<rect x="500" y="884" width="560" height="70" rx="8" fill="#0F1E40"/><text x="780" y="935" text-anchor="middle" font-family="Anton" font-size="52" letter-spacing="6" fill="#FFD9A0">TABAC · PRESSE</text>
    <line x1="880" y1="660" x2="880" y2="700" stroke="#9AB0D0" stroke-width="8"/>
    <g transform="translate(880 800)" opacity="${gl}"><circle r="120" fill="#FF4D4D" opacity=".18"/><path d="M0 -105 L46 0 L0 105 L-46 0 Z" fill="#E0322B" stroke="#FFFFFF" stroke-width="6" stroke-linejoin="round"/>
    <text x="0" y="12" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="22" fill="#FFFFFF">TABAC</text></g>`;
}

// accessoire « vaisselle » (pile qui diminue quand le personnage lave)
export function vaisselle(n) {
  let s = ""; const k = Math.max(0, Math.round(n));
  for (let i = 0; i < k; i++) s += `<ellipse cx="${760 + (i % 2) * 6}" cy="${1190 - i * 16}" rx="${96 - i * 2}" ry="18" fill="${i % 3 === 2 ? "#BFD3EE" : "#E8EEF7"}" stroke="#9AB0D0" stroke-width="3"/>`;
  if (k > 3) s += `<g transform="translate(680 ${1170 - k * 8})"><rect x="-26" y="-40" width="52" height="56" rx="10" fill="#FF7A59"/><path d="M26 -28 q24 0 24 18 q0 18 -24 18" stroke="#FF7A59" stroke-width="8" fill="none"/></g>`;
  return s;
}

// ── Icônes plates animées (centrées sur 0,0, environ 460 px) ─────────────────────────────
// pièce bitcoin (le symbole est dessiné : « B » + deux barres, pour ne pas dépendre d'une police)
export function btcSVG(r) {
  const b = (x, y) => `<rect x="${x}" y="${y}" width="${r * 0.11}" height="${r * 0.24}" rx="${r * 0.04}" fill="#FFFFFF"/>`;
  return `<circle r="${r}" fill="#D9780C"/><circle r="${r * 0.86}" fill="#F7931A"/>
    <text y="${r * 0.37}" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="${r * 1.04}" fill="#FFFFFF">B</text>
    ${b(-r * 0.2, -r * 0.66)}${b(r * 0.06, -r * 0.66)}${b(-r * 0.2, r * 0.42)}${b(r * 0.06, r * 0.42)}`;
}
export function iconeSVG(nom, u, k, o = {}) {
  const pop = back(cl(u / 0.45));
  const g = inner => `<g transform="scale(${0.3 + 0.7 * pop})">${inner}</g>`;
  const B = "#3D8BFF", W = "#F4F6FA";
  switch (nom) {
    case "horloge": {
      const a = -90 + 360 * eio(cl(k * 1.2)) * (o.tour ?? 1), m = (u * 120) % 360;
      const arc = cl(k * 1.2) * (o.fraction ?? 1);
      const x = Math.cos((arc * 360 - 90) * Math.PI / 180) * 230, y = Math.sin((arc * 360 - 90) * Math.PI / 180) * 230;
      return g(`<circle r="250" fill="#3D8BFF" opacity=".15"/><path d="M0 -230 A230 230 0 ${arc > 0.5 ? 1 : 0} 1 ${x} ${y}" stroke="${B}" stroke-width="26" fill="none" stroke-linecap="round"/>
        <circle r="190" fill="${W}"/>${Array.from({ length: 12 }, (_, i) => `<rect x="-5" y="-176" width="10" height="${i % 3 ? 18 : 30}" rx="5" fill="#9AB0D0" transform="rotate(${i * 30})"/>`).join("")}
        <rect x="-8" y="-150" width="16" height="160" rx="8" fill="#0B1220" transform="rotate(${a + 90})"/><rect x="-10" y="-100" width="20" height="110" rx="10" fill="${B}" transform="rotate(${m})"/><circle r="18" fill="#0B1220"/>`);
    }
    case "liste": {
      const rows = o.lignes || 3;
      let s = `<rect x="-210" y="-250" width="420" height="500" rx="36" fill="${W}"/><rect x="-210" y="-250" width="420" height="90" rx="36" fill="${B}"/><rect x="-210" y="-196" width="420" height="36" fill="${B}"/>`;
      for (let i = 0; i < rows; i++) {
        const y = -100 + i * 120, c = cl(k * (rows + 1) - i - 0.4);
        s += `<rect x="-160" y="${y - 30}" width="60" height="60" rx="14" fill="none" stroke="#9AB0D0" stroke-width="8"/>
          <path d="M-150 ${y} L-132 ${y + 20} L-94 ${y - 26}" stroke="#2FA36B" stroke-width="12" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="${1 - c}"/>
          <rect x="-70" y="${y - 12}" width="${200 - (i % 2) * 50}" height="24" rx="12" fill="${c > 0.9 ? "#C9D3E6" : "#9AB0D0"}"/>`;
      }
      return g(s);
    }
    case "ampoule": {
      const gl = 0.5 + 0.5 * Math.sin(u * 5);
      return g(`<circle r="${240 + 20 * gl}" fill="#FFD27A" opacity="${0.12 + 0.08 * gl}"/>${Array.from({ length: 8 }, (_, i) => `<rect x="-8" y="-300" width="16" height="${50 + 20 * gl}" rx="8" fill="#FFD27A" transform="rotate(${i * 45})"/>`).join("")}
        <path d="M0 -190 C 110 -190 150 -100 150 -50 C 150 20 90 60 80 120 H-80 C-90 60 -150 20 -150 -50 C-150 -100 -110 -190 0 -190 Z" fill="#FFD27A"/><rect x="-80" y="130" width="160" height="40" rx="12" fill="#9AB0D0"/><rect x="-66" y="176" width="132" height="34" rx="12" fill="#7A8FB0"/>`);
    }
    case "calendrier": return g(`<rect x="-220" y="-220" width="440" height="440" rx="36" fill="${W}"/><rect x="-220" y="-220" width="440" height="110" rx="36" fill="#FF7A59"/><rect x="-220" y="-150" width="440" height="40" fill="#FF7A59"/>
        ${Array.from({ length: 12 }, (_, i) => `<rect x="${-170 + (i % 4) * 90}" y="${-70 + Math.floor(i / 4) * 90}" width="60" height="60" rx="12" fill="${i === (o.jour ?? 6) ? B : "#D9E2F0"}"/>`).join("")}
        <circle cx="${-140 + ((o.jour ?? 6) % 4) * 90}" cy="${-40 + Math.floor((o.jour ?? 6) / 4) * 90}" r="${60 * cl(k * 3)}" fill="none" stroke="#FF4D4D" stroke-width="10"/>`);
    case "piece": { const sx = Math.cos(u * 3); return g(`<g transform="scale(${0.25 + 0.75 * Math.abs(sx)} 1)"><circle r="210" fill="#D9A32E"/><circle r="180" fill="#F3C14B"/><text y="70" text-anchor="middle" font-family="Anton" font-size="210" fill="#B07D15">${o.texte || "€"}</text></g>`); }
    case "cadenas": { const c = eo(cl((k - 0.3) * 2.5)); return g(`<path d="M-110 -40 V-120 A110 110 0 0 1 110 -120 V${-40 - 80 * (1 - c)}" stroke="#9AB0D0" stroke-width="46" fill="none" stroke-linecap="round"/><rect x="-190" y="-50" width="380" height="300" rx="46" fill="${B}"/><circle cy="70" r="40" fill="#0B1220"/><rect x="-14" y="80" width="28" height="80" rx="14" fill="#0B1220"/>`); }
    case "bouclier": { const c = cl((k - 0.25) * 2.5); return g(`<circle r="260" fill="${B}" opacity=".15"/><path d="M0 -220 C 100 -172 160 -164 176 -160 C 180 12 124 144 0 220 C -124 144 -180 12 -176 -160 C -160 -164 -100 -172 0 -220 Z" fill="${B}" stroke="#9CCBFF" stroke-width="10"/>
        <path d="M-80 6 L-22 64 L90 -52" stroke="#fff" stroke-width="34" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="${1 - c}"/>`); }
    case "alerte": { const p = 1 + 0.05 * Math.sin(u * 10); return g(`<g transform="scale(${p})"><circle r="260" fill="#FF4D4D" opacity=".14"/><path d="M0 -210 L220 170 H-220 Z" fill="#FF4D4D" stroke="#FF4D4D" stroke-width="40" stroke-linejoin="round"/><rect x="-18" y="-90" width="36" height="150" rx="18" fill="#fff"/><circle cy="110" r="22" fill="#fff"/></g>`); }
    case "colis": return g(`<path d="M-200 -90 L0 -170 L200 -90 L0 -10 Z" fill="#D9A06A"/><path d="M-200 -90 L0 -10 V210 L-200 130 Z" fill="#C68E58"/><path d="M200 -90 L0 -10 V210 L200 130 Z" fill="#B27A47"/><path d="M-100 -130 L100 -50 V20 L60 4 V-40 L-140 -114 Z" fill="#E8D2A6"/>`);
    case "cible": { const f = eo(cl((k - 0.2) * 3)); return g(`${[230, 170, 110, 50].map((r, i) => `<circle r="${r}" fill="${i % 2 ? W : "#FF4D4D"}"/>`).join("")}<g transform="translate(${300 * (1 - f)} ${-300 * (1 - f)}) rotate(-45)"><rect x="-8" y="-10" width="16" height="240" fill="#0B1220"/><path d="M0 -30 L-26 10 H26 Z" fill="#0B1220"/><path d="M-20 200 L0 240 L20 200 Z" fill="${B}"/></g>`); }
    case "graphique": { const v = o.valeurs || [30, 55, 45, 80]; const mx = Math.max(...v); return g(`<rect x="-240" y="-240" width="480" height="480" rx="36" fill="${W}"/>` + v.map((x, i) => { const h = 340 * x / mx * eo(cl(k * 2 - i * 0.15)); return `<rect x="${-190 + i * (380 / v.length)}" y="${190 - h}" width="${380 / v.length - 24}" height="${h}" rx="12" fill="${i === v.length - 1 ? B : "#9AB0D0"}"/>`; }).join("")); }
    case "coeur": { const p = 1 + 0.08 * Math.max(0, Math.sin(u * 7)); return g(`<g transform="scale(${p})"><path d="M0 200 C -260 40 -220 -180 -60 -180 C 0 -180 0 -120 0 -120 C 0 -120 0 -180 60 -180 C 220 -180 260 40 0 200 Z" fill="#FF4D6D"/></g>`); }
    case "paquet_barre": {   // paquet neutre (générique) barré
      const c = eo(cl((k - 0.2) * 3)), l = eo(cl((k - 0.42) * 4));
      const cig = [-75, -25, 25, 75].map((x, i) => `<rect x="${x - 19}" y="${-262 + (i % 2) * 14}" width="38" height="120" rx="8" fill="#F4F6FA"/><rect x="${x - 19}" y="${-262 + (i % 2) * 14}" width="38" height="40" rx="8" fill="#E8A65A"/>`).join("");
      return g(`<circle r="270" fill="#FF4D4D" opacity=".10"/><g transform="rotate(-8)">${cig}
        <rect x="-140" y="-170" width="280" height="380" rx="20" fill="#4A4130"/><rect x="-140" y="-170" width="280" height="70" rx="20" fill="#3B3426"/>
        <rect x="-112" y="10" width="224" height="160" rx="12" fill="#ECE6D8"/>
        <text x="0" y="78" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="44" fill="#0B1220">FUMER</text>
        <text x="0" y="132" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="44" fill="#0B1220">TUE</text></g>
        <circle r="250" fill="none" stroke="#FF4D4D" stroke-width="36" pathLength="1" stroke-dasharray="${c} 1" transform="rotate(-90)" stroke-linecap="round"/>
        <path d="M-177 -177 L${-177 + 354 * l} ${-177 + 354 * l}" stroke="#FF4D4D" stroke-width="36" stroke-linecap="round" opacity="${l > 0 ? 1 : 0}"/>`);
    }
    case "tirelire": {        // une pièce tombe dans la tirelire, en boucle
      const q = (u * 0.85) % 1, y = -400 + 290 * eio(cl(q / 0.7)), op = q < 0.72 ? 1 : 0, bump = 1 + 0.04 * Math.max(0, Math.sin(cl((q - 0.7) / 0.15) * Math.PI));
      const P = "#FF8FB1", P2 = "#E86F95";
      return g(`<circle r="280" fill="${P}" opacity=".10"/>
        <g transform="translate(0 ${y})" opacity="${op}"><circle r="48" fill="#D9A32E"/><circle r="38" fill="#F3C14B"/><text y="17" text-anchor="middle" font-family="Anton" font-size="50" fill="#B07D15">€</text></g>
        <g transform="translate(0 40) scale(${bump})">
          <rect x="-150" y="110" width="56" height="90" rx="20" fill="${P2}"/><rect x="90" y="110" width="56" height="90" rx="20" fill="${P2}"/>
          <path d="M210 0 q60 -10 40 -60 q-20 -30 -40 0" fill="none" stroke="${P2}" stroke-width="14" stroke-linecap="round"/>
          <ellipse rx="220" ry="165" fill="${P}"/><path d="M-120 -130 L-80 -215 L-30 -150 Z" fill="${P2}"/>
          <ellipse cx="-200" cy="20" rx="52" ry="44" fill="${P2}"/><circle cx="-214" cy="14" r="9" fill="#8A3352"/><circle cx="-188" cy="14" r="9" fill="#8A3352"/>
          <circle cx="-120" cy="-40" r="14" fill="#1B1830"/><rect x="-55" y="-158" width="110" height="18" rx="9" fill="#8A3352"/>
          <ellipse cx="40" cy="-70" rx="90" ry="34" fill="#FFFFFF" opacity=".18"/></g>`);
    }
    case "epargne": {         // barres empilées : versé (clair) + gains (bleu), chacune avec sa valeur
      const b = o.barres || [], mx = Math.max(...b.map(x => x.total)), n = b.length, Hm = 400, base = 230;
      const pas = n > 1 ? 400 / (n - 1) : 0, bw = Math.min(120, 330 / Math.max(1, n));
      let s = `<line x1="-280" y1="${base}" x2="280" y2="${base}" stroke="#2E3A55" stroke-width="6" stroke-linecap="round"/>
        <rect x="-250" y="-330" width="36" height="36" rx="8" fill="#C9D3E6"/><text x="-200" y="-300" font-family="Montserrat" font-weight="800" font-size="34" fill="#C9D3E6">Versé</text>
        <rect x="20" y="-330" width="36" height="36" rx="8" fill="${B}"/><text x="70" y="-300" font-family="Montserrat" font-weight="800" font-size="34" fill="#7DBBFF">Gains</text>`;
      b.forEach((x, i) => {
        const t0 = (o.departs && o.departs[i] != null) ? o.departs[i] : (o.depart ?? 0.08) + i * (o.ecart ?? 0.24), gr = eo(cl((k - t0) / 0.18)), cx = n > 1 ? -200 + i * pas : 0;
        const hv = Hm * x.verse / mx * gr, ht = Hm * x.total / mx * gr;
        s += `<rect x="${cx - bw / 2}" y="${base - hv}" width="${bw}" height="${hv}" fill="#C9D3E6"/>
          <path d="M${cx - bw / 2} ${base - hv} V${base - ht + 14} q0 -14 14 -14 H${cx + bw / 2 - 14} q14 0 14 14 V${base - hv} Z" fill="${B}"/>
          <text x="${cx}" y="${base - ht - 22}" text-anchor="middle" font-family="Anton" font-size="${o.taille || 50}" fill="#FFFFFF" opacity="${cl(gr * 2 - 0.6)}">${x.texte || ""}</text>
          <text x="${cx}" y="${base + 52}" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="32" fill="#9AB0D0" opacity="${cl(gr * 3)}">${x.label || ""}</text>`;
      });
      return g(s);
    }
    case "compteur": {      // calendrier qui défile + somme dépensée qui grimpe ; chaque palier est atteint quand la voix dit le montant
      const et = o.etapes || [{ jour: 7 }, { jour: 30 }, { jour: 365 }], ks = (o.departs || et.map((_, i) => 0.2 + i * 0.25)).map(v => v + 0.06);
      const D = k > 0.001 ? u / k : 10, ramp = (o.rampes || [0.8, 0.9, 1.6]).map(x => x / D);
      let jour = 1;
      for (let i = 0; i < et.length; i++) {
        const prev = i ? et[i - 1].jour : 1, kt = ks[i], tenue = (o.tenue ?? 0.7) / D, ka = Math.min(kt - 0.15 / D, Math.max(i ? ks[i - 1] + tenue : 0, kt - ramp[i]));
        if (k >= kt) { jour = et[i].jour; continue; }
        if (k > ka) jour = prev + (et[i].jour - prev) * eio((k - ka) / Math.max(0.001, kt - ka));
        break;
      }
      jour = Math.max(1, Math.round(jour));
      const fin = et[et.length - 1].jour;
      const montant = (jour * (o.prix || 13.5)).toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      const flip = 1 - 0.06 * Math.abs(Math.sin(jour * 0.7 + u * 8)) * (jour < fin && !et.some(e => e.jour === jour) ? 1 : 0);
      return g(`<g transform="translate(0 -110) scale(1 ${flip})"><rect x="-190" y="-190" width="380" height="340" rx="34" fill="#F4F6FA"/>
          <rect x="-190" y="-190" width="380" height="96" rx="34" fill="#FF4D4D"/><rect x="-190" y="-130" width="380" height="36" fill="#FF4D4D"/>
          <text x="0" y="-122" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="40" fill="#FFFFFF" letter-spacing="6">JOUR</text>
          <text x="0" y="96" text-anchor="middle" font-family="Anton" font-size="190" fill="#0B1220">${jour}</text></g>
        <text x="0" y="200" text-anchor="middle" font-family="Anton" font-size="118" fill="#FF5A5A">−${montant} €</text>
        <text x="0" y="262" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="34" fill="#9AB0D0" letter-spacing="3">PARTIS EN FUMÉE</text>`);
    }
    case "courbe": {        // valeur réelle du placement vs somme versée, tracée au fil de la voix
      const val = o.valeur || [], ver = o.verse || [], n = val.length, mx = Math.max(...val, ...ver) * 1.08;
      const X = i => -280 + 560 * i / (n - 1), Y = v => 230 - 500 * v / mx;
      const rep = o.reperes || [], ks = o.departs || rep.map((_, i) => 0.15 + i * 0.2);
      const pts = [[0.02, 0], ...rep.map((r, i) => [ks[i] + 0.05, r])];
      let head = n - 1;
      for (let i = 1; i < pts.length; i++) if (k < pts[i][0]) { const [k0, a] = pts[i - 1], [k1, b] = pts[i]; head = a + (b - a) * cl((k - k0) / Math.max(0.01, k1 - k0)); break; }
      if (k < 0.02) head = 0;
      const h = Math.max(1, Math.floor(head)), path = arr => arr.slice(0, h + 1).map((v, i) => `${i ? "L" : "M"}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join(" ");
      const area = `${path(val)} L${X(h)} 230 L${X(0)} 230 Z`;
      const fmt = v => Math.round(v).toLocaleString("fr-FR") + " €";
      let s = `<defs><linearGradient id="crb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${B}" stop-opacity=".45"/><stop offset="1" stop-color="${B}" stop-opacity="0"/></linearGradient></defs>
        <line x1="-290" y1="230" x2="290" y2="230" stroke="#2E3A55" stroke-width="5"/>
        ${(o.annees || []).map(([i, lab]) => `<text x="${X(i)}" y="276" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="28" fill="#9AB0D0">${lab}</text>`).join("")}
        <rect x="-280" y="-330" width="30" height="30" rx="7" fill="#C9D3E6"/><text x="-238" y="-305" font-family="Montserrat" font-weight="800" font-size="30" fill="#C9D3E6">Versé</text>
        <rect x="-130" y="-330" width="30" height="30" rx="7" fill="${B}"/><text x="-88" y="-305" font-family="Montserrat" font-weight="800" font-size="30" fill="#7DBBFF">Valeur</text>
        <path d="${area}" fill="url(#crb)"/><path d="${path(ver)}" fill="none" stroke="#C9D3E6" stroke-width="5" stroke-dasharray="12 10"/>
        <path d="${path(val)}" fill="none" stroke="${B}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>`;
      (o.notes || []).forEach(([i, lab], j) => { if (head >= i) { const a = cl((head - i) / 3), dy = 62 + (j % 2) * 52; s += `<circle cx="${X(i)}" cy="${Y(val[i])}" r="10" fill="#FF4D4D" opacity="${a}"/><line x1="${X(i)}" y1="${Y(val[i]) - 10}" x2="${X(i)}" y2="${Y(val[i]) - dy + 20}" stroke="#FF4D4D" stroke-width="3" opacity="${a}"/><g opacity="${a}" transform="translate(${X(i)} ${Y(val[i]) - dy})"><rect x="-64" y="-22" width="128" height="40" rx="20" fill="#FF4D4D"/><text y="7" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="22" fill="#FFFFFF">${lab}</text></g>`; } });
      s += `<circle cx="${X(h)}" cy="${Y(val[h])}" r="14" fill="#FFFFFF"/><circle cx="${X(h)}" cy="${Y(val[h])}" r="26" fill="${B}" opacity=".35"/>
        <text x="${Math.min(X(h), 170)}" y="${Y(val[h]) - 34}" text-anchor="middle" font-family="Anton" font-size="44" fill="#FFFFFF" opacity="${(o.notes || []).some(([i]) => h > i - 2 && h < i + 22) ? 0 : 1}">${fmt(val[h])}</text>`;
      return g(s);
    }
    case "escalier": {      // la pièce bitcoin dévale les marches, du record au plus bas ; departs = [sommet, plus bas, pourcentage]
      const ks = o.departs || [0.1, 0.4, 0.75], n = 5, w = 112, x0 = -280, y0 = -150, dh = 88, r = 50;
      let st = `<path d="M${x0} 300 V${y0}`;
      for (let i = 0; i < n; i++) st += ` H${x0 + (i + 1) * w}${i < n - 1 ? ` V${y0 + (i + 1) * dh}` : ""}`;
      st += ` V300 Z" fill="#1D2949"/>`;
      for (let i = 0; i < n; i++) st += `<rect x="${x0 + i * w}" y="${y0 + i * dh - 6}" width="${w}" height="12" rx="6" fill="#3A4A70"/>`;
      const s = cl((k - ks[0] - 0.04) / Math.max(0.05, ks[1] - ks[0])) * (n - 1), i = Math.min(n - 2, Math.floor(s)), f = s - i;
      const cx = x0 + w / 2 + (i + f) * w, cy = y0 + (i + eio(f)) * dh - r - 70 * Math.sin(Math.PI * f) * (s < n - 1 ? 1 : 0);
      const arrive = cl((k - ks[1]) * 8), haut = eo(cl((k - ks[0] + 0.02) * 6)), pc = back(cl((k - ks[2]) / 0.12));
      return g(`${st}
        <g opacity="${haut}" transform="translate(${x0} ${y0 - 150})"><text y="0" font-family="Anton" font-size="84" fill="#FFFFFF">${o.haut || "126 000 $"}</text>
          <rect y="22" width="300" height="46" rx="23" fill="#F7931A"/><text x="150" y="54" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="24" fill="#0B1220">${o.haut_label || "RECORD · OCT. 2025"}</text></g>
        <g opacity="${arrive}" transform="translate(${x0 + n * w} ${y0 + (n - 1) * dh - 175})"><text text-anchor="end" font-family="Anton" font-size="84" fill="#FF5A5A">${o.bas || "41 980 $"}</text>
          <rect x="-260" y="22" width="260" height="46" rx="23" fill="#FF4D4D"/><text x="-130" y="54" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="24" fill="#FFFFFF">${o.bas_label || "PLUS BAS"}</text></g>
        <g transform="translate(${cx} ${cy}) rotate(${s * 90})">${btcSVG(r)}</g>
        <g transform="translate(110 -175) rotate(-8) scale(${Math.max(0.001, pc)})" opacity="${cl(pc * 2)}"><rect x="-170" y="-78" width="340" height="140" rx="26" fill="none" stroke="#FF4D4D" stroke-width="10"/>
          <text y="38" text-anchor="middle" font-family="Anton" font-size="112" fill="#FF4D4D">${o.pct || "−67 %"}</text></g>`);
    }
    case "taux": {          // banque centrale générique, flèche des taux qui grimpe, la pièce bitcoin éjectée ; departs = [flèche, éjection]
      const ks = o.departs || [0.15, 0.6], fl = eo(cl((k - ks[0]) / 0.25)), ej = eio(cl((k - ks[1]) / 0.35)), p = 1 + 0.05 * Math.sin(u * 6);
      const col = [-150, -50, 50, 150].map(x => `<rect x="${x - 24}" y="-10" width="48" height="190" rx="8" fill="#C9D3E6"/>`).join("");
      return g(`<circle cy="40" r="300" fill="${B}" opacity=".08"/>
        <path d="M-240 -40 L0 -160 L240 -40 Z" fill="#F4F6FA"/><rect x="-230" y="-44" width="460" height="34" rx="6" fill="#F4F6FA"/>${col}
        <rect x="-250" y="180" width="500" height="30" rx="8" fill="#F4F6FA"/><rect x="-280" y="210" width="560" height="30" rx="8" fill="#C9D3E6"/>
        <g transform="translate(0 -70) scale(${p})"><text y="22" text-anchor="middle" font-family="Anton" font-size="78" fill="#0B1220">%</text></g>
        <g transform="translate(200 -170)" opacity="${cl(fl * 3)}"><path d="M0 ${-260 * fl} L-56 ${-260 * fl + 70} H-22 V40 H22 V${-260 * fl + 70} H56 Z" fill="#FF4D4D"/></g>
        <g transform="translate(${-210 - 260 * ej} ${-150 + 520 * ej * ej}) rotate(${-200 * ej})" opacity="${1 - cl((ej - 0.7) * 3.3)}">${btcSVG(62)}</g>
        <g opacity="${cl((k - ks[0]) * 6)}"><rect x="-150" y="-330" width="240" height="56" rx="28" fill="#FF4D4D"/><text x="-30" y="-291" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="30" fill="#fff">${o.label || "TAUX ↑"}</text></g>`);
    }
    case "fuite": {         // coffre ouvert, billets qui s'échappent, compteur des sorties ; departs = [compteur, tampon]
      const ks = o.departs || [0.2, 0.7], c = eo(cl((k - ks[0]) / 0.3)), tp = back(cl((k - ks[1]) / 0.14)), v = (o.valeur || 6.2) * c;
      let billets = "";
      for (let i = 0; i < 9; i++) { const q = (u * 0.7 + i / 9) % 1, x = -100 + 420 * q, y = -110 - 170 * Math.sin(q * Math.PI) + (i % 3) * 40, op = q < 0.85 ? 1 : (1 - q) / 0.15;
        billets += `<g transform="translate(${x} ${y}) rotate(${-20 + 60 * q + i * 9})" opacity="${op * cl(u * 2)}"><rect x="-46" y="-24" width="92" height="48" rx="8" fill="#2FA36B"/><rect x="-38" y="-16" width="76" height="32" rx="6" fill="none" stroke="#9BE3BE" stroke-width="3"/><text y="11" text-anchor="middle" font-family="Anton" font-size="30" fill="#E9FFF2">$</text></g>`; }
      const roue = Array.from({ length: 3 }, (_, j) => `<rect x="-4" y="-38" width="8" height="76" rx="4" fill="#E6ECF5" transform="rotate(${j * 60 + u * 50})"/>`).join("");
      return g(`<circle cy="-80" r="270" fill="#2FA36B" opacity=".07"/>
        <rect x="-230" y="60" width="46" height="26" rx="6" fill="#3A4A70"/><rect x="0" y="60" width="46" height="26" rx="6" fill="#3A4A70"/>
        <rect x="-260" y="-280" width="330" height="350" rx="30" fill="#5C6E8F"/><rect x="-236" y="-256" width="282" height="302" rx="18" fill="#0B1220"/>
        <rect x="-214" y="-30" width="90" height="34" rx="6" fill="#D9A32E"/><rect x="-118" y="-30" width="90" height="34" rx="6" fill="#D9A32E" opacity="${1 - cl((k - 0.5) * 3)}"/><rect x="-170" y="-62" width="90" height="34" rx="6" fill="#F3C14B" opacity="${1 - cl((k - 0.3) * 3)}"/>
        <path d="M-260 -280 L-372 -236 V30 L-260 70 Z" fill="#7A8FB0" stroke="#9AB0D0" stroke-width="8" stroke-linejoin="round"/>
        <g transform="translate(-316 -104) scale(0.8 1)"><circle r="44" fill="none" stroke="#E6ECF5" stroke-width="9"/>${roue}<circle r="12" fill="#E6ECF5"/></g>
        ${billets}
        <g opacity="${cl((k - ks[0] + 0.04) * 12)}"><text x="0" y="200" text-anchor="middle" font-family="Anton" font-size="120" fill="#FF5A5A">−${v.toFixed(1).replace(".", ",")} Md$</text>
        <text x="0" y="262" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="30" fill="#9AB0D0" letter-spacing="2">${o.label || "SORTIS DES ETF BITCOIN · NOVEMBRE"}</text></g>
        <g transform="translate(190 -250) rotate(10) scale(${Math.max(0.001, tp)})" opacity="${cl(tp * 2)}"><rect x="-130" y="-46" width="260" height="92" rx="18" fill="none" stroke="#FF4D4D" stroke-width="9"/><text y="22" text-anchor="middle" font-family="Anton" font-size="62" fill="#FF4D4D">RECORD</text></g>`);
    }
    case "dominos": {       // une alerte fait tomber le premier domino, puis tous les autres ; departs = [alerte, chute, fin]
      const ks = o.departs || [0.15, 0.45, 0.8], n = 6, w = 58, h = 210, sp = 98, xb = -(n - 1) * sp / 2, base = 150;
      const al = back(cl((k - ks[0]) / 0.16)), d0 = ks[1] - 0.03, d1 = Math.max(d0 + 0.1, ks[2] - 0.08);
      let s = `<rect x="-330" y="${base}" width="660" height="14" rx="7" fill="#2E3A55"/>`;
      for (let i = n - 1; i >= 0; i--) {
        const a = d0 + (d1 - d0) * i / n, e = eio(cl((k - a) / ((d1 - d0) / n * 1.6))), ang = (i === n - 1 ? 84 : 64) * e, x = xb + i * sp;
        s += `<g transform="rotate(${ang} ${x + w / 2} ${base})"><rect x="${x - w / 2}" y="${base - h}" width="${w}" height="${h}" rx="12" fill="#F4F6FA"/>
          <rect x="${x - w / 2 + 6}" y="${base - h / 2 - 3}" width="${w - 12}" height="6" rx="3" fill="#C9D3E6"/>
          <g transform="translate(${x} ${base - h * 0.75})">${btcSVG(20)}</g><circle cx="${x}" cy="${base - h * 0.25}" r="9" fill="#FF4D4D"/></g>`;
      }
      const fin = back(cl((k - ks[2]) / 0.14));
      return g(`<circle cy="20" r="300" fill="#FF4D4D" opacity=".07"/>${s}
        <g transform="translate(${xb - 40} -210) scale(${Math.max(0.001, al)})" opacity="${cl(al * 2)}">
          <circle r="64" fill="#7C5CFF"/><g stroke="#fff" stroke-width="7" fill="none"><ellipse rx="46" ry="16"/><ellipse rx="46" ry="16" transform="rotate(60)"/><ellipse rx="46" ry="16" transform="rotate(-60)"/></g><circle r="9" fill="#fff"/>
          <rect x="80" y="-30" width="300" height="60" rx="30" fill="#7C5CFF"/><text x="230" y="11" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="26" fill="#fff">${o.alerte || "ALERTE QUANTIQUE"}</text></g>
        <g transform="translate(0 255) scale(${Math.max(0.001, fin)})" opacity="${cl(fin * 2)}"><rect x="-250" y="-44" width="500" height="88" rx="44" fill="#FF4D4D"/><text y="15" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="42" fill="#fff">${o.label || "VENTES FORCÉES"}</text></g>`);
    }
    default: return g(`<circle r="200" fill="${B}"/>`);
  }
}

// ── Gros plan sur le téléphone (mains dessinées) ──────────────────────────────────────────
export const ECRAN = { x: 268, y: 486, w: 544, h: 1179 };
export function grosPlanFond(d) {
  return `<ellipse cx="248" cy="1420" rx="120" ry="190" fill="${d.skin2}"/>
    <rect x="252" y="470" width="576" height="1211" rx="82" fill="#0D1220" stroke="#2A3550" stroke-width="5"/>
    <rect x="826" y="760" width="10" height="120" rx="5" fill="#1F2840"/><rect x="244" y="700" width="10" height="80" rx="5" fill="#1F2840"/>`;
}
export function grosPlanDevant(d, pouce, alerte) {
  const [x, y, on] = pouce;
  return `<rect x="246" y="464" width="588" height="1223" rx="88" fill="none" stroke="#FF4D4D" stroke-width="10" opacity="${alerte}"/>
    <g fill="${d.skin}"><rect x="214" y="1040" width="86" height="62" rx="31" transform="rotate(-8 257 1071)"/><rect x="210" y="1118" width="90" height="64" rx="32" transform="rotate(-4 255 1150)"/><rect x="214" y="1198" width="84" height="62" rx="31"/></g>
    <ellipse cx="${x + 30}" cy="${y + 46}" rx="70" ry="44" fill="#000" opacity="${0.28 * on}"/>
    <g transform="translate(${x} ${y}) rotate(-28)"><rect x="-50" y="-14" width="100" height="520" rx="50" fill="${d.skin}"/><rect x="-34" y="-2" width="68" height="84" rx="30" fill="#F7D6BC"/></g>`;
}
