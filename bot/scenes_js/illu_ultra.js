// Bibliothèque « ultra » (05/12) : décors animés (métro, quai avec affiche, chambre, open space, coin café, marché,
// rayons), accessoires (sauce, étiquettes, lettre, réveil, rêves barrés, compteur) et étalonnage par plan.
// Les décors ont un fond et un premier plan fixes + des fonctions anim(t) pour ce qui bouge (lumières, pluie, vapeur…).
import { cl, seg, lerp, eio, eo, back, wob } from './tl.js';

export const ULTRA_DEFS = `<defs>
  <linearGradient id="ulTunnel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#04060C"/><stop offset=".55" stop-color="#0B1220"/><stop offset="1" stop-color="#03050A"/></linearGradient>
  <linearGradient id="ulWagon" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2B3854"/><stop offset="1" stop-color="#1A2338"/></linearGradient>
  <linearGradient id="ulNeon" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F4F8FF" stop-opacity=".55"/><stop offset="1" stop-color="#F4F8FF" stop-opacity="0"/></linearGradient>
  <linearGradient id="ulAff" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FF7A2E"/><stop offset=".55" stop-color="#F0441E"/><stop offset="1" stop-color="#B81E1A"/></linearGradient>
  <linearGradient id="ulSheen" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
  <linearGradient id="ulSauce" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E8361C"/><stop offset="1" stop-color="#9E1610"/></linearGradient>
  <linearGradient id="ulSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5D6B82"/><stop offset="1" stop-color="#2B3547"/></linearGradient>
  <linearGradient id="ulTile" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E9E3D3"/><stop offset="1" stop-color="#CFC6B2"/></linearGradient>
  <radialGradient id="ulWarm"><stop offset="0" stop-color="#FFB36B" stop-opacity=".55"/><stop offset="1" stop-color="#FFB36B" stop-opacity="0"/></radialGradient>
  <radialGradient id="ulRed"><stop offset="0" stop-color="#FF4D2E" stop-opacity=".55"/><stop offset="1" stop-color="#FF4D2E" stop-opacity="0"/></radialGradient>
  <radialGradient id="ulCold"><stop offset="0" stop-color="#9FC2FF" stop-opacity=".35"/><stop offset="1" stop-color="#9FC2FF" stop-opacity="0"/></radialGradient>
  <pattern id="ulTiles" width="72" height="44" patternUnits="userSpaceOnUse"><rect width="72" height="44" fill="#BDB4A0"/><rect x="2" y="2" width="68" height="40" rx="10" fill="url(#ulTile)"/><rect x="8" y="6" width="40" height="6" rx="3" fill="#fff" opacity=".35"/></pattern>
  <pattern id="ulSeat" width="40" height="40" patternUnits="userSpaceOnUse"><rect width="40" height="40" fill="#2C3F70"/><path d="M0 40 L40 0 M-10 10 L10 -10 M30 50 L50 30" stroke="#3B5290" stroke-width="7"/><circle cx="20" cy="20" r="4" fill="#E0603F"/></pattern>
  <pattern id="ulCarpet" width="24" height="24" patternUnits="userSpaceOnUse"><rect width="24" height="24" fill="#1E2738"/><circle cx="6" cy="6" r="2" fill="#253049"/><circle cx="18" cy="18" r="2" fill="#253049"/></pattern>
  <filter id="ulB2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.2"/></filter>
  <filter id="ulB4" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="4.5"/></filter>
  <filter id="ulB10" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="10"/></filter>
  <filter id="ulGlow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="8" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>`;

const R = (x, y, w, h, f, rx = 0, extra = "") => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${rx}" fill="${f}" ${extra}/>`;
const T = (x, y, txt, size, f, w = 800, anchor = "middle", fam = "Montserrat", extra = "") =>
  `<text x="${x}" y="${y}" font-family="${fam}" font-weight="${w}" font-size="${size}" fill="${f}" text-anchor="${anchor}" ${extra}>${txt}</text>`;
const hash = n => { const x = Math.sin(n * 127.1) * 43758.5453; return x - Math.floor(x); };

// ── la marque inventée de Thomas : pot de sauce et affiche ─────────────────────────────────
export function pot(x, y, s = 1, glow = 0) {
  return `<g transform="translate(${x} ${y}) scale(${s})">
    ${glow ? `<circle cy="-60" r="130" fill="url(#ulRed)" opacity="${glow}"/>` : ""}
    <rect x="-46" y="-150" width="92" height="22" rx="6" fill="#1B1B22"/><rect x="-42" y="-146" width="84" height="6" rx="3" fill="#3A3A48"/>
    <path d="M-50 -128 H50 Q60 -128 60 -112 V-14 Q60 0 46 0 H-46 Q-60 0 -60 -14 V-112 Q-60 -128 -50 -128 Z" fill="url(#ulSauce)"/>
    <path d="M-44 -120 Q-50 -64 -42 -12" stroke="#fff" stroke-width="8" opacity=".35" fill="none" stroke-linecap="round"/>
    <rect x="-52" y="-96" width="104" height="58" rx="8" fill="#FFF4E6"/>
    <path d="M-30 -58 Q-24 -88 -6 -84 Q-2 -70 -16 -62 Z" fill="#E8361C"/><path d="M-10 -86 q6 -10 14 -6" stroke="#2FA36B" stroke-width="5" fill="none"/>
    ${T(16, -60, "THOMAS", 17, "#1B1B22", 900)}${T(16, -44, "sauce piquante", 11, "#B81E1A", 700)}</g>`;
}
export function affiche(x, y, w, h, t = 0, sheen = true) {
  const sx = ((t * 0.33) % 1.6 - 0.3) * w;
  return `<g transform="translate(${x} ${y})">
    ${R(-18, -18, w + 36, h + 36, "#11151F", 14)}<clipPath id="ulAffClip"><rect width="${w}" height="${h}" rx="6"/></clipPath>
    <g clip-path="url(#ulAffClip)">${R(0, 0, w, h, "url(#ulAff)")}
      <circle cx="${w * 0.72}" cy="${h * 0.58}" r="${h * 0.42}" fill="#FFD25A" opacity=".22"/>
      ${[0, 1, 2, 3, 4].map(j => `<path d="M${w * 0.55 + j * 52} ${h} Q${w * 0.52 + j * 52} ${h * 0.7} ${w * 0.6 + j * 52 + 20 * Math.sin(t * 3 + j)} ${h * 0.46} Q${w * 0.66 + j * 52} ${h * 0.72} ${w * 0.6 + j * 52 + 30} ${h}" fill="#FFB02E" opacity=".55"/>`).join("")}
      ${pot(w * 0.74, h * 0.9, h / 360)}
      ${T(44, h * 0.3, "FAITE LE SOIR.", h * 0.15, "#fff", 400, "start", "Anton")}
      ${T(44, h * 0.48, "ADORÉE LE JOUR.", h * 0.15, "#FFE9C2", 400, "start", "Anton")}
      ${R(44, h * 0.6, w * 0.36, h * 0.09, "#1B1B22", h * 0.045)}${T(44 + w * 0.18, h * 0.66, "LA SAUCE DE THOMAS", h * 0.042, "#fff", 900)}
      ${T(44, h * 0.84, "Disponible en magasin", h * 0.045, "#FFE9C2", 700, "start")}
      ${sheen ? `<rect x="${sx}" y="-40" width="${w * 0.35}" height="${h + 80}" fill="url(#ulSheen)" transform="skewX(-18)"/>` : ""}
    </g></g>`;
}

// ── personnages de fond (anonymes, sans visage détaillé) ───────────────────────────────────
function silhouette(x, y, s, c, tel = false, t = 0) {
  return `<g transform="translate(${x} ${y}) scale(${s})"><path d="M-70 0 Q-80 -150 -50 -210 Q0 -240 50 -210 Q80 -150 70 0 Z" fill="${c}"/>
    <circle cy="-280" r="62" fill="${c}"/>${tel ? `<rect x="10" y="-170" width="34" height="56" rx="6" fill="#9FC2FF" opacity=".85"/><circle cx="27" cy="-150" r="70" fill="#9FC2FF" opacity=".12"/>` : ""}</g>`;
}

// ── décors ────────────────────────────────────────────────────────────────────────────────
export const DECORS_ULTRA = {
  metro: {
    places: { debout: [470, 1170], assis: [470, 1340] }, focus: [540, 1040],
    fond: `${R(0, 0, 1080, 1920, "url(#ulWagon)")}${R(0, 190, 1080, 70, "#141B2B")}
      ${R(40, 290, 1000, 64, "#E9EEF6", 10)}<path d="M80 322 H1000" stroke="#2FA36B" stroke-width="10"/>${[0, 1, 2, 3, 4, 5, 6, 7, 8].map(j => `<circle cx="${110 + j * 108}" cy="322" r="${j === 4 ? 14 : 9}" fill="${j === 4 ? "#FF7A3D" : "#fff"}" stroke="#2FA36B" stroke-width="6"/>`).join("")}
      ${[60, 580].map(x => `${R(x, 510, 440, 470, "url(#ulTunnel)", 46)}`).join("")}
      ${R(0, 1010, 1080, 40, "#33415E")}${R(0, 1180, 1080, 420, "#202B44")}
      ${R(30, 1230, 1020, 190, "url(#ulSeat)", 40)}${R(30, 1400, 1020, 130, "#24376A", 30)}
      ${silhouette(150, 1330, 1, "#161E31", true)}${silhouette(860, 1330, 1, "#141B2C", false)}${silhouette(990, 1320, 0.9, "#161E31", true)}
      ${R(0, 1600, 1080, 320, "#0E1320")}<path d="M0 1610 H1080" stroke="#F3C14B" stroke-width="6" opacity=".6"/>
      ${R(586, 250, 22, 1360, "#C9D3E6", 11)}${R(578, 250, 38, 26, "#9AB0D0", 6)}${R(578, 1588, 38, 22, "#9AB0D0", 6)}
      <path d="M0 384 H1080" stroke="#C9D3E6" stroke-width="12"/>${R(370, 396, 340, 104, "#05070C", 16)}${R(384, 410, 312, 76, "#140A04", 8)}`,
    devant: `<g filter="url(#ulB10)">${R(985, 0, 46, 1920, "#DCE4F2", 23)}${R(955, 0, 22, 1920, "#9AB0D0", 11)}</g>`,
    anim: (t, o = {}) => {
      // lumières du tunnel qui défilent derrière les vitres + néon qui grésille + horloge
      let s = "";
      [60, 580].forEach((x0, w) => {
        s += `<clipPath id="ulWin${w}"><rect x="${x0}" y="510" width="440" height="470" rx="46"/></clipPath><g clip-path="url(#ulWin${w})">`;
        if (o.vitre_affiche) { const ax = x0 + 440 - ((t * 520 + w * 300) % 1500); s += affiche(ax, 600, 520, 300, t, false); }
        for (let j = 0; j < 4; j++) { const xx = x0 + 440 - ((t * 1900 + j * 260 + w * 140) % 900); s += `<rect x="${xx}" y="${640 + j * 70}" width="220" height="10" rx="5" fill="#FFD27A" opacity=".75" filter="url(#ulB4)"/>`; }
        s += `<path d="M${x0 + 40} 980 L${x0 + 200} 510" stroke="#fff" stroke-width="40" opacity=".05"/></g>`;
        s += `<rect x="${x0}" y="510" width="440" height="470" rx="46" fill="none" stroke="#3A4766" stroke-width="18"/>`;
      });
      const fl = (hash(Math.floor(t * 9)) > 0.93 ? 0.45 : 1) * (0.9 + 0.1 * Math.sin(t * 50));
      s += `<rect x="0" y="200" width="1080" height="20" fill="#F4F8FF" opacity="${0.9 * fl}"/><rect x="0" y="220" width="1080" height="260" fill="url(#ulNeon)" opacity="${0.5 * fl}"/>`;
      s += T(540, 470, o.heure || "07:42", 64, "#FF9A3D", 400, "middle", "Anton", `filter="url(#ulGlow)" letter-spacing="6"`);
      return s;
    },
  },
  quai: {
    places: { debout: [300, 1200], assis: [300, 1350] }, focus: [540, 900],
    fond: `${R(0, 0, 1080, 1920, "#1B2130")}<path d="M-60 1460 V360 Q540 -80 1140 360 V1460 Z" fill="url(#ulTiles)"/>
      <path d="M-60 360 Q540 -80 1140 360" fill="none" stroke="#8F8673" stroke-width="10" opacity=".5"/>
      ${R(380, 300, 320, 84, "#1E3A8A", 12)}${R(388, 308, 304, 68, "none", 8, 'stroke="#fff" stroke-width="4"')}${T(540, 360, "DÉPART", 52, "#fff", 900)}
      ${R(0, 1440, 1080, 480, "#3B3F4A")}${R(0, 1440, 1080, 26, "#E9E3D3")}${R(0, 1466, 1080, 16, "#C9B96A")}
      ${R(0, 1760, 1080, 160, "#0B0E14")}<path d="M0 1800 H1080 M0 1860 H1080" stroke="#4A4F5C" stroke-width="10"/>
      ${R(860, 1180, 160, 26, "#8A94A8", 8)}${R(880, 1206, 14, 90, "#6B7488")}${R(986, 1206, 14, 90, "#6B7488")}`,
    devant: "",
    anim: (t, o = {}) => affiche(120, 470, 840, 560, t) + `<circle cx="540" cy="760" r="520" fill="url(#ulWarm)" opacity=".25"/>`,
  },
  chambre: {
    places: { assis: [520, 1300], debout: [520, 1180] }, focus: [540, 1080],
    fond: `${R(0, 0, 1080, 1920, "#121A2E")}<circle cx="820" cy="620" r="420" fill="url(#ulCold)"/>
      ${R(620, 430, 360, 420, "#0A1022", 20)}<path d="M800 430 V850 M620 640 H980" stroke="#22304F" stroke-width="12"/>${R(620, 430, 360, 420, "none", 20, 'stroke="#22304F" stroke-width="16"')}
      <circle cx="900" cy="520" r="26" fill="#EAF1FF" opacity=".8"/>
      ${R(110, 980, 860, 240, "#22345C", 40)}${R(130, 1180, 830, 200, "#E9EEF6", 30)}${R(130, 1280, 830, 170, "#BFD0EC", 30)}${R(160, 1150, 210, 90, "#F4F6FA", 30)}
      ${R(110, 1440, 860, 40, "#16213B", 10)}${R(0, 1560, 1080, 360, "#0A0F1C")}
      ${R(30, 1180, 150, 260, "#1C2A4A", 14)}`,
    devant: "",
    anim: (t, o = {}) => {
      const on = o.reveil === false ? 0 : (Math.floor(t * 2) % 2 === 0 ? 1 : 0.35), vib = o.sonne ? Math.sin(t * 60) * 4 : 0;
      return `<g transform="translate(${105 + vib} 1130)">${R(-62, -46, 124, 78, "#0B0F1A", 16)}${T(0, 12, o.heure || "06:30", 46, "#FF4D4D", 400, "middle", "Anton", `opacity="${on}" filter="url(#ulGlow)"`)}</g>
        ${o.sonne ? `<path d="M30 1060 q-20 -20 0 -40 M180 1060 q20 -20 0 -40" stroke="#FF4D4D" stroke-width="6" fill="none" opacity="${0.5 + 0.5 * Math.sin(t * 30)}"/>` : ""}`;
    },
  },
  openspace: {
    places: { assis: [400, 1330], debout: [400, 1180] }, focus: [540, 1060],
    fond: `${R(0, 0, 1080, 1920, "#1C2537")}${[0, 1, 2].map(j => R(60 + j * 340, 300, 280, 360, "#26324A", 10) + [0, 1, 2, 3, 4, 5, 6, 7].map(r => R(70 + j * 340, 312 + r * 44, 260, 26, "#33415E", 4)).join("")).join("")}
      ${[0, 1, 2].map(j => `${R(120 + j * 320, 120, 200, 24, "#F4F8FF", 6)}<rect x="${120 + j * 320}" y="144" width="200" height="260" fill="url(#ulNeon)" opacity=".45"/>`).join("")}
      ${R(0, 860, 1080, 26, "#3A4766")}${[0, 1, 2].map(j => `${R(70 + j * 340, 760, 150, 100, "#0F1626", 8)}${R(78 + j * 340, 768, 134, 84, "#DCEFE2", 4)}${[0, 1, 2, 3].map(r => `<path d="M${78 + j * 340} ${789 + r * 21} H${212 + j * 340}" stroke="#7FB894" stroke-width="2"/>`).join("")}${silhouette(260 + j * 340, 900, 0.62, "#26324A")}`).join("")}
      ${R(0, 886, 1080, 30, "#2A3654")}${R(0, 1560, 1080, 360, "url(#ulCarpet)")}`,
    devant: `${R(560, 1210, 520, 30, "#3A4F78", 8)}${R(600, 1240, 30, 360, "#26324A")}${R(1020, 1240, 30, 360, "#26324A")}
      ${R(640, 1010, 300, 190, "#0F1626", 12)}${R(652, 1022, 276, 166, "#E8F4EC", 6)}${[0, 1, 2, 3, 4, 5].map(r => `<path d="M652 ${1046 + r * 24} H928" stroke="#9CCBAA" stroke-width="2"/>`).join("")}${[0, 1, 2, 3].map(c => `<path d="M${700 + c * 60} 1022 V1188" stroke="#9CCBAA" stroke-width="2"/>`).join("")}
      ${R(756, 1200, 70, 14, "#9AB0D0", 4)}${R(700, 1196, 180, 10, "#26324A", 4)}`,
    anim: (t, o = {}) => {
      if (!o.excel_actif) return "";
      const r = Math.floor(t * 6) % 6, c = Math.floor(t * 3) % 4;
      return `<rect x="${652 + c * 60}" y="${1022 + r * 24}" width="60" height="24" fill="#3D8BFF" opacity=".55"/>`;
    },
  },
  cafe_bureau: {
    places: { debout: [330, 1190], assis: [330, 1350] }, focus: [540, 1060],
    fond: `${R(0, 0, 1080, 1920, "#1E2A40")}${R(0, 700, 1080, 480, "url(#ulTiles)", 0, 'opacity=".35"')}
      ${R(80, 260, 420, 400, "#0D1424", 10)}${[0, 1, 2, 3, 4, 5, 6, 7, 8].map(r => R(84, 272 + r * 42, 412, 24, "#2A3A5C", 3)).join("")}
      <circle cx="300" cy="460" r="300" fill="url(#ulCold)"/>
      ${R(0, 1150, 1080, 34, "#3A4F78", 6)}${R(0, 1184, 1080, 420, "#26324A")}${R(0, 1560, 1080, 360, "#0E1422")}
      <g transform="translate(760 0)">${R(-130, 820, 260, 330, "#2A2F3B", 22)}${R(-110, 840, 220, 90, "#14171F", 12)}${T(0, 896, "ESPRESSO", 26, "#6FE3A0", 800, "middle", "Montserrat", 'filter="url(#ulGlow)"')}
        ${[-70, -20, 30, 80].map(x => `<circle cx="${x}" cy="965" r="14" fill="#9AB0D0"/>`).join("")}${R(-30, 990, 60, 40, "#14171F", 8)}${R(-26, 1090, 52, 56, "#F4F6FA", 10)}</g>
      ${[0, 1, 2].map(j => R(920 + j * 46, 1108, 38, 42, ["#FF7A59", "#F4F6FA", "#3D8BFF"][j], 8)).join("")}
      <g transform="translate(110 1150)">${R(-34, -70, 68, 70, "#F4F6FA", 10)}<ellipse cx="-20" cy="-110" rx="26" ry="50" fill="#2FA36B" transform="rotate(-25 -20 -110)"/><ellipse cx="20" cy="-116" rx="26" ry="54" fill="#23885A" transform="rotate(20 20 -116)"/></g>`,
    devant: "",
    anim: (t) => [0, 1, 2].map(j => { const q = (t * 0.8 + j / 3) % 1; return `<path d="M${750 + j * 10} ${1080 - q * 120} q${14 * Math.sin(t * 3 + j)} -20 0 -40" stroke="#fff" stroke-width="8" fill="none" opacity="${0.4 * (1 - q)}" stroke-linecap="round"/>`; }).join(""),
  },
  marche: {
    places: { debout: [540, 1130], assis: [540, 1330] }, focus: [540, 1040],
    fond: `${R(0, 0, 1080, 1920, "url(#ulSky)")}
      ${[[0, 520, 260, "#3A4457"], [250, 440, 300, "#434E63"], [540, 500, 280, "#3A4457"], [810, 420, 300, "#47536A"]].map(([x, y, w, c]) => R(x, y, w, 900, c) + [0, 1, 2, 3, 4].map(r => [0, 1, 2].map(cc => R(x + 30 + cc * (w / 3.2), y + 50 + r * 120, w / 6, 70, hash(x + r * 7 + cc) > 0.6 ? "#F3C98B" : "#2B3446", 4)).join("")).join("")).join("")}
      ${R(0, 1400, 1080, 520, "#2B313D")}${[0, 1, 2, 3].map(j => `<ellipse cx="${160 + j * 260}" cy="${1700 + (j % 2) * 80}" rx="120" ry="16" fill="#4A5468" opacity=".6"/>`).join("")}
      ${R(120, 760, 16, 700, "#8A94A8")}${R(944, 760, 16, 700, "#8A94A8")}
      <g>${Array.from({ length: 12 }, (_, j) => `<path d="M${80 + j * 77} 700 L${80 + (j + 1) * 77} 700 L${80 + (j + 1) * 77 + 6} 860 Q${80 + j * 77 + 44} 890 ${80 + j * 77 + 6} 860 Z" fill="${j % 2 ? "#F4F6FA" : "#E0402A"}"/>`).join("")}</g>
      ${R(70, 680, 940, 26, "#B8321F", 8)}`,
    devant: `${R(80, 1230, 920, 34, "#6B4A36", 6)}${R(90, 1264, 900, 300, "#E9E3D3")}${Array.from({ length: 12 }, (_, j) => `<path d="M${90 + j * 75} 1264 V1564" stroke="#D2C8B0" stroke-width="20" opacity=".6"/>`).join("")}
      ${[[200, 1230], [280, 1230], [360, 1230], [240, 1110], [320, 1110], [280, 990]].map(([x, y]) => pot(x, y, 0.85)).join("")}
      <g transform="translate(800 1230) rotate(-4)">${R(-80, -210, 160, 200, "#1B1F26", 10)}${R(-70, -200, 140, 180, "#2E3A33", 6)}${T(0, -140, "SAUCE", 30, "#F4F6FA", 800, "middle", "Montserrat")}${T(0, -100, "MAISON", 30, "#F4F6FA", 800, "middle", "Montserrat")}${T(0, -50, "6 €", 44, "#FFD25A", 400, "middle", "Anton")}</g>`,
    anim: (t, o = {}) => {
      if (o.pluie === false) return "";
      let s = `<g stroke="#C9D6EE" stroke-width="3" opacity=".45">`;
      for (let j = 0; j < 70; j++) { const x = hash(j) * 1180 - 50, sp = 1600 + hash(j + 9) * 600, y = ((t * sp + hash(j + 3) * 2000) % 2100) - 100; s += `<path d="M${x} ${y} l-14 46"/>`; }
      s += `</g>`;
      for (let j = 0; j < 5; j++) { const q = (t * 0.9 + j * 0.23) % 1; s += `<ellipse cx="${150 + j * 200}" cy="${1720 + (j % 2) * 60}" rx="${10 + 60 * q}" ry="${3 + 12 * q}" fill="none" stroke="#C9D6EE" stroke-width="3" opacity="${0.5 * (1 - q)}"/>`; }
      return s;
    },
  },
  rayon: {
    places: { debout: [540, 1180], assis: [540, 1330] }, focus: [540, 980],
    fond: `${R(0, 0, 1080, 1920, "#E8ECF2")}${[0, 1, 2].map(j => `${R(100 + j * 320, 120, 240, 24, "#FFFFFF", 6)}<rect x="${100 + j * 320}" y="144" width="240" height="200" fill="url(#ulNeon)" opacity=".5"/>`).join("")}
      ${R(40, 300, 1000, 1300, "#C9D1DE", 14)}${[0, 1, 2, 3, 4].map(r => R(40, 520 + r * 250, 1000, 26, "#8A94A8", 4)).join("")}
      ${[0, 1, 2, 3, 4].map(r => Array.from({ length: 9 }, (_, c) => { const h = 120 + hash(r * 9 + c) * 70, col = ["#3D8BFF", "#2FA36B", "#F3C14B", "#C9A7E8", "#FF9A7A", "#7FB2D9"][Math.floor(hash(c * 3 + r) * 6)]; return R(70 + c * 108, 520 + r * 250 - h, 92, h, col, 8) + R(84 + c * 108, 520 + r * 250 - h + 22, 64, 30, "#fff", 4, 'opacity=".7"'); }).join("")).join("")}
      ${R(0, 1600, 1080, 320, "#B9C1CE")}<path d="M0 1600 L1080 1600" stroke="#8A94A8" stroke-width="6"/>`,
    devant: "",
    anim: (t, o = {}) => {
      // la rangée de pots de Thomas, en évidence (rangée du milieu)
      const n = o.pots ?? 7, k = o.k ?? 1;
      let s = `${R(40, 794, 1000, 236, "#C9D1DE")}<rect x="40" y="794" width="1000" height="236" fill="#FF4D2E" opacity="${0.10 + 0.05 * Math.sin(t * 4)}"/>`;
      for (let c = 0; c < n; c++) { const a = eo(cl(k * 1.6 - c * 0.12)); s += pot(n > 1 ? 130 + c * (820 / (n - 1)) : 540, 1020 + (1 - a) * 40, 1.25, 0.6 * a); }
      s += `${R(40, 1020, 1000, 26, "#8A94A8", 4)}${R(470, 1046, 140, 50, "#FFD25A", 6)}${T(540, 1083, "6,90 €", 32, "#1B1B22", 400, "middle", "Anton")}`;
      return s;
    },
  },
};

// ── accessoires de scène ─────────────────────────────────────────────────────────────────
export function sauce(t, k) {   // casserole qui mijote + pots sur le plan de travail (décor cuisine)
  let steam = "";
  for (let j = 0; j < 4; j++) { const q = (t * 0.7 + j / 4) % 1; steam += `<path d="M${700 + j * 22} ${1120 - q * 200} q${18 * Math.sin(t * 2 + j)} -30 0 -60" stroke="#fff" stroke-width="12" fill="none" opacity="${0.3 * (1 - q)}" stroke-linecap="round" filter="url(#ulB2)"/>`; }
  const bub = [0, 1, 2].map(j => { const q = (t * 1.3 + j * 0.37) % 1; return `<circle cx="${700 + j * 40}" cy="${1132}" r="${4 + 8 * q}" fill="#FF6A3D" opacity="${1 - q}"/>`; }).join("");
  return `<circle cx="720" cy="1120" r="240" fill="url(#ulWarm)" opacity=".6"/>${steam}
    <ellipse cx="720" cy="1132" rx="120" ry="22" fill="#C42A16"/>${bub}<path d="M600 1132 Q604 1196 640 1200 H800 Q836 1196 840 1132" fill="#2F3442"/><ellipse cx="720" cy="1132" rx="120" ry="22" fill="none" stroke="#454B5C" stroke-width="10"/>
    ${R(840, 1124, 90, 16, "#2F3442", 8)}
    ${[160, 240, 320].map((x, j) => pot(x, 1200, 0.7)).join("")}
    <path d="M430 1196 q20 -40 50 -30 q6 22 -24 34 Z" fill="#E8361C"/><path d="M478 1166 q8 -12 18 -8" stroke="#2FA36B" stroke-width="5" fill="none"/>
    <path d="M500 1198 q22 -36 52 -24 q4 20 -26 30 Z" fill="#C42A16"/>`;
}
export function etiquettes(t, k) {  // pots alignés, Thomas colle les étiquettes une à une
  let s = "";
  for (let j = 0; j < 5; j++) {
    const a = eo(cl(k * 5 - j * 0.9)), x = 560 + j * 100;
    s += `<g transform="translate(${x} 1200) scale(.72)"><rect x="-46" y="-150" width="92" height="22" rx="6" fill="#1B1B22"/><path d="M-50 -128 H50 Q60 -128 60 -112 V-14 Q60 0 46 0 H-46 Q-60 0 -60 -14 V-112 Q-60 -128 -50 -128 Z" fill="url(#ulSauce)"/>
      <g transform="translate(0 ${(1 - a) * -120}) rotate(${(1 - a) * -20})" opacity="${a > 0 ? 1 : 0}">${R(-52, -96, 104, 58, "#FFF4E6", 8)}${T(0, -60, "THOMAS", 17, "#1B1B22", 900)}</g></g>`;
  }
  return `<circle cx="760" cy="1100" r="300" fill="url(#ulWarm)" opacity=".5"/>${s}`;
}
export function lettre(u, k, t) {   // la lettre de démission glisse sur le bureau, la main tremble
  const a = eio(seg(k, 0.12, 0.42)), tr = (1 - seg(k, 0.5, 0.75)) * Math.sin(t * 38) * 3;
  return `<g transform="translate(${lerp(560, 640, a) + tr} ${lerp(1150, 1268, a)}) rotate(${lerp(-12, -3, a)})">
    ${R(-110, -64, 220, 128, "#F4F6FA", 8)}<path d="M-110 -64 L0 6 L110 -64" fill="none" stroke="#C9D3E6" stroke-width="6"/>${T(0, 44, "DÉMISSION", 30, "#1B2233", 900)}</g>`;
}
export function reves(u, k, t, o = {}) {   // bulles de rêves au-dessus des collègues, barrées une à une
  const items = o.items || [{ x: 250, y: 640, ic: "avion" }, { x: 560, y: 560, ic: "guitare" }, { x: 860, y: 640, ic: "boutique" }];
  const ks = o.departs || [0.1, 0.25, 0.4], kx = o.croix ?? 0.62;
  const icon = ic => ic === "avion" ? `<path d="M-60 6 L60 -10 Q76 -12 76 0 Q76 12 60 10 L-60 -2 Z M-6 -6 L-36 -50 H-20 L20 -8 M-6 4 L-36 48 H-20 L20 6 M-52 0 L-66 -24 H-56 L-40 -2" fill="#3D8BFF"/>`
    : ic === "guitare" ? `<circle cx="-14" cy="18" r="30" fill="#F3A65C"/><circle cx="10" cy="-6" r="22" fill="#F3A65C"/><circle cx="-8" cy="10" r="9" fill="#5A3A22"/><rect x="18" y="-70" width="12" height="70" rx="4" fill="#5A3A22" transform="rotate(40 24 -35)"/>`
    : `<path d="M-56 -10 H56 V44 H-56 Z" fill="#F4F6FA"/><path d="M-64 -10 L-52 -44 H52 L64 -10 Z" fill="#E0402A"/><rect x="-14" y="10" width="28" height="34" fill="#3D8BFF"/><rect x="-46" y="4" width="22" height="20" fill="#9FC2FF"/>`;
  return items.map((it, j) => {
    const a = back(cl((k - ks[j]) / 0.14)), x = eo(cl((k - kx - j * 0.06) / 0.1));
    return `<g transform="translate(${it.x} ${it.y + wob(t, 0.3, j) * 6}) scale(${Math.max(0.001, a)})" opacity="${cl(a * 2)}">
      <circle cx="-70" cy="120" r="14" fill="#F4F6FA"/><circle cx="-50" cy="90" r="20" fill="#F4F6FA"/>
      <ellipse rx="120" ry="90" fill="#F4F6FA"/>${icon(it.ic)}
      ${x > 0 ? `<path d="M-70 -50 L${-70 + 140 * x} ${-50 + 100 * x}" stroke="#FF3B3B" stroke-width="14" stroke-linecap="round"/><path d="M70 -50 L${70 - 140 * x} ${-50 + 100 * x}" stroke="#FF3B3B" stroke-width="14" stroke-linecap="round" opacity="${x > 0.5 ? 1 : 0}"/>` : ""}</g>`;
  }).join("");
}
export function compteurPots(u, k, o = {}) {   // grand compteur qui décolle
  const de = o.de ?? 3, a = o.a ?? 100000, q = Math.pow(eio(seg(k, o.debut ?? 0.1, o.fin ?? 0.9)), 2.2), v = Math.round(de + (a - de) * q);
  const txt = v.toLocaleString("fr-FR").replace(/ | /g, " ");
  return `<g transform="translate(540 ${o.y ?? 360})"><rect x="-330" y="-120" width="660" height="210" rx="34" fill="#0B1220" opacity=".82"/>
    ${T(0, 20, txt, 130, "#FFD25A", 400, "middle", "Anton")}${T(0, 72, o.label || "POTS VENDUS", 34, "#fff", 800)}</g>`;
}
export function chaise(x, y, s = 1) {   // chaise de bureau (personnage assis tourné vers la droite)
  return `<g transform="translate(${x} ${y}) scale(${s})">${R(-120, -300, 46, 300, "#2A3654", 18)}${R(-110, 8, 230, 34, "#2A3654", 14)}${R(-8, 42, 22, 130, "#1B2233")}<path d="M-80 190 H100" stroke="#1B2233" stroke-width="16" stroke-linecap="round"/></g>`;
}
export function rires(t, x, y, a = 1) {   // « HA HA » qui flottent
  return [0, 1].map(j => { const q = (t * 0.9 + j * 0.5) % 1; return `<g transform="translate(${x + j * 70} ${y - q * 120}) rotate(${-8 + j * 14})" opacity="${a * (1 - q)}">${T(0, 0, "HA HA", 44, "#FFD25A", 400, "middle", "Anton")}</g>`; }).join("");
}

// ── étalonnage par plan (couleur de chaque étape) ─────────────────────────────────────────
export const GRADES = {
  matrice: { sat: 0.38, bri: 0.9, con: 1.06, tint: [70, 96, 140, 0.24], vig: 0.75 },
  bureau: { sat: 0.6, bri: 0.95, con: 1.04, tint: [80, 110, 160, 0.14], vig: 0.55 },
  chaud: { sat: 1.18, bri: 1.03, con: 1.05, tint: [255, 140, 60, 0.16], vig: 0.5 },
  pluie: { sat: 0.85, bri: 0.97, con: 1.05, tint: [90, 120, 170, 0.12], vig: 0.6 },
  vif: { sat: 1.32, bri: 1.06, con: 1.08, tint: [255, 190, 110, 0.06], vig: 0.35 },
  neutre: { sat: 1, bri: 1, con: 1, tint: [0, 0, 0, 0], vig: 0.45 },
};
export function grade(g, k) {
  const A = typeof g === "string" ? GRADES[g] : GRADES[g.de], B = typeof g === "string" ? GRADES[g] : GRADES[g.a];
  const e = typeof g === "string" ? 0 : eio(seg(k, g.debut ?? 0.3, g.fin ?? 0.9));
  const m = (a, b) => a + (b - a) * e;
  return { sat: m(A.sat, B.sat), bri: m(A.bri, B.bri), con: m(A.con, B.con), tint: A.tint.map((v, i) => m(v, B.tint[i])), vig: m(A.vig, B.vig) };
}
