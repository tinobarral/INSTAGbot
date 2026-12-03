// Bibliothèque « 3D légère » (three.js) : objets réutilisables + plans types (heros, duo, ecran, trio).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { cl, seg, lerp, eio, eo, back, wob } from './tl.js';
import { drawScreen, HOT } from './ui.js';

const D = 9;
const M = {
  corps: () => new THREE.MeshPhysicalMaterial({ color: 0x1B2338, metalness: 0.75, roughness: 0.28, clearcoat: 1, clearcoatRoughness: 0.12 }),
  bleu: () => new THREE.MeshPhysicalMaterial({ color: 0x3D8BFF, metalness: 0.35, roughness: 0.22, clearcoat: 1, emissive: 0x0A2A66 }),
  rouge: () => new THREE.MeshPhysicalMaterial({ color: 0xFF4545, roughness: 0.3, clearcoat: 1, emissive: 0x551010 }),
  blanc: () => new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffffff, emissiveIntensity: 0.35 }),
  or: () => new THREE.MeshPhysicalMaterial({ color: 0xF3C14B, metalness: 0.9, roughness: 0.25, clearcoat: 0.6 }),
  alu: () => new THREE.MeshPhysicalMaterial({ color: 0xC9D3E6, metalness: 0.85, roughness: 0.3 }),
  carton: () => new THREE.MeshStandardMaterial({ color: 0xC68E58, roughness: 0.85 }),
};
const EXT = { depth: 0.12, bevelEnabled: true, bevelThickness: 0.04, bevelSize: 0.04, bevelSegments: 4, curveSegments: 24 };
const shadowAll = g => { g.traverse(o => { if (o.isMesh) o.castShadow = true; }); return g; };

function canvasTex(w, h) {
  const c = document.createElement("canvas"); c.width = w; c.height = h;
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return { c, x: c.getContext("2d"), t };
}
function shieldShape(s) {
  const sh = new THREE.Shape(); sh.moveTo(0, s);
  sh.bezierCurveTo(0.45 * s, 0.78 * s, 0.72 * s, 0.74 * s, 0.8 * s, 0.72 * s); sh.bezierCurveTo(0.82 * s, -0.05 * s, 0.55 * s, -0.65 * s, 0, -s);
  sh.bezierCurveTo(-0.55 * s, -0.65 * s, -0.82 * s, -0.05 * s, -0.8 * s, 0.72 * s); sh.bezierCurveTo(-0.72 * s, 0.74 * s, -0.45 * s, 0.78 * s, 0, s); return sh;
}
function triShape(s) {
  const r = 0.16 * s, pts = [[0, s], [0.95 * s, -0.68 * s], [-0.95 * s, -0.68 * s]], sh = new THREE.Shape();
  for (let i = 0; i < 3; i++) {
    const p = pts[i], a = pts[(i + 2) % 3], b = pts[(i + 1) % 3], da = [a[0] - p[0], a[1] - p[1]], db = [b[0] - p[0], b[1] - p[1]];
    const la = Math.hypot(...da), lb = Math.hypot(...db), p1 = [p[0] + da[0] / la * r * 2, p[1] + da[1] / la * r * 2], p2 = [p[0] + db[0] / lb * r * 2, p[1] + db[1] / lb * r * 2];
    if (i === 0) sh.moveTo(...p1); else sh.lineTo(...p1); sh.quadraticCurveTo(p[0], p[1], ...p2);
  }
  sh.closePath(); return sh;
}

// ── Objets : chaque fabrique renvoie un groupe (~2 unités) avec anim(u, k, t)
export const OBJETS = {
  telephone(o = {}) {
    const g = new THREE.Group(); const SW = 1.38, SH = SW * 1560 / 720;
    g.add(new THREE.Mesh(new RoundedBoxGeometry(1.5, 3.2, 0.17, 8, 0.22), M.corps()));
    const ct = canvasTex(720, 1560);
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(SW, SH), new THREE.MeshBasicMaterial({ map: ct.t, transparent: true, toneMapped: false })); scr.position.z = 0.0865; g.add(scr);
    const cam = new THREE.Mesh(new RoundedBoxGeometry(0.5, 0.5, 0.08, 4, 0.12), M.corps()); cam.position.set(-0.38, 1.18, -0.1); g.add(cam);
    g.userData.local = (fx, fy) => [(fx - 0.5) * SW, (0.5 - fy) * SH];
    g.anim = (u, k, t) => { drawScreen(ct.x, 720, 1560, o.ecran, k, t); ct.t.needsUpdate = true; };
    g.userData.w = 1.5; g.userData.h = 3.2; return shadowAll(g);
  },
  ordinateur(o = {}) {
    const g = new THREE.Group();
    const base = new THREE.Mesh(new RoundedBoxGeometry(3.0, 0.12, 2.0, 4, 0.05), M.alu()); base.position.set(0, -0.9, 0.6); g.add(base);
    const pad = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 0.55), new THREE.MeshStandardMaterial({ color: 0xAEB9CC, roughness: 0.5 })); pad.rotation.x = -Math.PI / 2; pad.position.set(0, -0.835, 1.15); g.add(pad);
    const lid = new THREE.Group(); lid.position.set(0, -0.86, -0.38); g.add(lid);
    const back = new THREE.Mesh(new RoundedBoxGeometry(3.0, 1.95, 0.08, 4, 0.05), M.alu()); back.position.y = 0.98; lid.add(back);
    const ct = canvasTex(1280, 800);
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(2.8, 1.75), new THREE.MeshBasicMaterial({ map: ct.t, toneMapped: false })); scr.position.set(0, 0.98, 0.045); lid.add(scr);
    lid.rotation.x = -0.18;
    g.anim = (u, k, t) => { lid.rotation.x = -0.18 - (1 - eo(cl(u / 0.8))) * 1.2; drawScreen(ct.x, 1280, 800, o.ecran || { type: "ok", titre: "", texte: "" }, k, t); ct.t.needsUpdate = true; };
    g.userData.w = 3.0; g.userData.h = 2.2; return shadowAll(g);
  },
  carte(o = {}) {
    const g = new THREE.Group(); const ct = canvasTex(1024, 640), x = ct.x;
    const gr = x.createLinearGradient(0, 0, 1024, 640); gr.addColorStop(0, "#1D3B78"); gr.addColorStop(1, "#0A1430"); x.fillStyle = gr; x.fillRect(0, 0, 1024, 640);
    x.fillStyle = "rgba(125,187,255,.18)"; x.beginPath(); x.arc(860, 120, 300, 0, 7); x.fill();
    x.fillStyle = "#E8C46A"; x.fillRect(90, 230, 150, 115); x.strokeStyle = "#B38B2E"; x.lineWidth = 4; x.strokeRect(90, 230, 150, 115);
    x.fillStyle = "#fff"; x.font = "600 56px Montserrat"; x.fillText("••••  ••••  ••••  4821", 90, 470); x.font = "800 40px Montserrat"; x.fillText(o.texte || "CARTE BANCAIRE", 90, 120);
    const mat = [M.corps(), M.corps(), M.corps(), M.corps(), new THREE.MeshPhysicalMaterial({ map: ct.t, roughness: 0.55, clearcoat: 0.25, clearcoatRoughness: 0.4 }), M.corps()];
    g.add(new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.62, 0.05), mat));
    g.anim = (u) => { g.children[0].rotation.y = Math.sin(u * 1.2) * 0.35; };
    g.userData.w = 2.6; g.userData.h = 1.7; return shadowAll(g);
  },
  piece(o = {}) {
    const g = new THREE.Group(); const ct = canvasTex(512, 512), x = ct.x;
    x.fillStyle = "#F3C14B"; x.fillRect(0, 0, 512, 512); x.strokeStyle = "#C99A2A"; x.lineWidth = 22; x.beginPath(); x.arc(256, 256, 220, 0, 7); x.stroke();
    x.fillStyle = "#B07D15"; x.font = "260px Anton"; x.textAlign = "center"; x.fillText(o.texte || "€", 256, 350);
    const face = new THREE.MeshPhysicalMaterial({ map: ct.t, metalness: 0.8, roughness: 0.3 });
    const coin = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 0.16, 64), [M.or(), face, face]); coin.rotation.x = Math.PI / 2; g.add(coin);
    g.anim = (u) => { g.rotation.y = u * 2.2; };
    g.userData.w = 2.0; g.userData.h = 2; return shadowAll(g);
  },
  cadenas(o = {}) {
    const g = new THREE.Group();
    const body = new THREE.Mesh(new RoundedBoxGeometry(1.5, 1.2, 0.55, 5, 0.16), M.bleu()); body.position.y = -0.4; g.add(body);
    const hole = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.1, 24), new THREE.MeshStandardMaterial({ color: 0x0B1220 })); hole.rotation.x = Math.PI / 2; hole.position.set(0, -0.32, 0.28); g.add(hole);
    const sh = new THREE.Group(); g.add(sh);
    const arc = new THREE.Mesh(new THREE.TorusGeometry(0.46, 0.11, 16, 48, Math.PI), M.alu()); arc.position.y = 0.45; sh.add(arc);
    [-0.46, 0.46].forEach(xx => { const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.5, 20), M.alu()); leg.position.set(xx, 0.2, 0); sh.add(leg); });
    const ouvert = o.etat === "ouvert";
    g.anim = (u, k) => { const c = ouvert ? 0 : eo(cl((k - 0.25) * 3)); sh.position.y = 0.42 * (1 - c); sh.rotation.y = (1 - c) * 0.6; };
    g.userData.w = 1.6; g.userData.h = 2.2; return shadowAll(g);
  },
  routeur(o = {}) {
    const g = new THREE.Group();
    g.add(new THREE.Mesh(new RoundedBoxGeometry(2.3, 0.5, 1.3, 5, 0.14), M.corps()));
    [-0.8, 0.8].forEach(xx => { const a = new THREE.Mesh(new RoundedBoxGeometry(0.14, 1.2, 0.14, 3, 0.06), M.corps()); a.position.set(xx, 0.8, -0.45); a.rotation.z = xx < 0 ? 0.12 : -0.12; g.add(a); });
    const leds = [-0.6, -0.3, 0, 0.3].map((xx, i) => { const l = new THREE.Mesh(new THREE.SphereGeometry(0.05, 12, 8), new THREE.MeshBasicMaterial({ color: i === 3 ? 0x2FA36B : 0x7DBBFF, toneMapped: false })); l.position.set(xx, 0, 0.66); g.add(l); return l; });
    const waves = [0, 1, 2].map(() => { const w = new THREE.Mesh(new THREE.TorusGeometry(1, 0.05, 8, 64, Math.PI * 0.55), new THREE.MeshBasicMaterial({ color: 0x7DBBFF, transparent: true, opacity: 0, toneMapped: false })); w.rotation.z = Math.PI * 0.225; w.position.y = 0.55; g.add(w); return w; });
    g.anim = (u) => {
      leds.forEach((l, i) => l.visible = Math.sin(u * (6 + i * 2) + i) > -0.3);
      waves.forEach((w, i) => { const p = ((u * 0.9) + i / 3) % 1; w.scale.setScalar(0.5 + p * 1.6); w.material.opacity = (1 - p) * 0.85; });
    };
    g.userData.w = 2.3; g.userData.h = 2.2; return shadowAll(g);
  },
  alerte() {
    const g = new THREE.Group();
    const tri = new THREE.Mesh(new THREE.ExtrudeGeometry(triShape(1), EXT), M.rouge()); tri.position.z = -0.06; g.add(tri);
    const bar = new THREE.Mesh(new RoundedBoxGeometry(0.16, 0.62, 0.08, 3, 0.05), M.blanc()); bar.position.set(0, 0.06, 0.11); g.add(bar);
    const dot = new THREE.Mesh(new THREE.SphereGeometry(0.1, 24, 16), M.blanc()); dot.position.set(0, -0.42, 0.11); g.add(dot);
    g.anim = (u) => { g.rotation.z = Math.sin(u * 3) * 0.05; const p = 1 + 0.04 * Math.sin(u * 10); g.scale.setScalar(p); };
    g.userData.w = 1.9; g.userData.h = 2; return shadowAll(g);
  },
  bouclier() {
    const g = new THREE.Group();
    const s = new THREE.Mesh(new THREE.ExtrudeGeometry(shieldShape(1), { ...EXT, depth: 0.2, bevelThickness: 0.07, bevelSize: 0.07 }), M.bleu()); s.position.z = -0.1; g.add(s);
    const chk = new THREE.Group(); g.add(chk);
    const c1 = new THREE.Mesh(new RoundedBoxGeometry(0.2, 0.62, 0.12, 3, 0.08), M.blanc()); c1.position.set(-0.26, -0.05, 0.22); c1.rotation.z = Math.PI / 4; chk.add(c1);
    const c2 = new THREE.Mesh(new RoundedBoxGeometry(0.2, 1.05, 0.12, 3, 0.08), M.blanc()); c2.position.set(0.2, 0.14, 0.22); c2.rotation.z = -Math.PI / 5.2; chk.add(c2);
    g.anim = (u) => { chk.scale.setScalar(Math.max(1e-4, back(cl((u - 0.35) / 0.4)))); };
    g.userData.w = 1.7; g.userData.h = 2.1; return shadowAll(g);
  },
  colis() {
    const g = new THREE.Group();
    g.add(new THREE.Mesh(new RoundedBoxGeometry(1.6, 1.1, 1.2, 4, 0.06), M.carton()));
    const tm = new THREE.MeshStandardMaterial({ color: 0xE8D2A6, roughness: 0.35 });
    const t1 = new THREE.Mesh(new THREE.BoxGeometry(1.62, 0.02, 0.3), tm); t1.position.y = 0.56; g.add(t1);
    const t2 = new THREE.Mesh(new THREE.BoxGeometry(0.3, 1.12, 0.02), tm); t2.position.z = 0.61; g.add(t2);
    g.anim = (u) => { g.rotation.y = 0.5 + u * 0.4; };
    g.userData.w = 2.0; g.userData.h = 1.3; return shadowAll(g);
  },
  horloge(o = {}) {
    const g = new THREE.Group();
    const face = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 0.16, 64), [M.bleu(), new THREE.MeshStandardMaterial({ color: 0xF4F6FA, roughness: 0.5 }), M.bleu()]); face.rotation.x = Math.PI / 2; g.add(face);
    const rim = new THREE.Mesh(new THREE.TorusGeometry(1.0, 0.09, 16, 64), M.bleu()); g.add(rim);
    for (let i = 0; i < 12; i++) { const m = new THREE.Mesh(new THREE.BoxGeometry(0.05, i % 3 ? 0.1 : 0.18, 0.02), new THREE.MeshStandardMaterial({ color: 0x9AB0D0 })); const a = i / 12 * Math.PI * 2; m.position.set(Math.sin(a) * 0.82, Math.cos(a) * 0.82, 0.09); m.rotation.z = -a; g.add(m); }
    const hm = new THREE.Mesh(new RoundedBoxGeometry(0.08, 0.7, 0.04, 2, 0.02), new THREE.MeshStandardMaterial({ color: 0x0B1220 })); hm.geometry.translate(0, 0.3, 0); hm.position.z = 0.12; g.add(hm);
    const hh = new THREE.Mesh(new RoundedBoxGeometry(0.1, 0.45, 0.04, 2, 0.03), new THREE.MeshStandardMaterial({ color: 0x3D8BFF })); hh.geometry.translate(0, 0.18, 0); hh.position.z = 0.14; g.add(hh);
    g.anim = (u) => { hm.rotation.z = -u * 2.4; hh.rotation.z = -u * 0.3; };
    g.userData.w = 2.2; g.userData.h = 2.2; return shadowAll(g);
  },
  graphique(o = {}) {
    const g = new THREE.Group(); const v = o.valeurs || [30, 55, 45, 80], mx = Math.max(...v);
    const bars = v.map((x, i) => { const b = new THREE.Mesh(new RoundedBoxGeometry(0.42, 1, 0.42, 3, 0.06), i === v.length - 1 ? M.bleu() : M.alu()); b.geometry.translate(0, 0.5, 0); b.position.set(-0.75 + i * (1.5 / (v.length - 1 || 1)), -1, 0); g.add(b); return b; });
    g.anim = (u) => bars.forEach((b, i) => b.scale.y = Math.max(0.01, 2 * v[i] / mx * eo(cl(u * 1.4 - i * 0.15))));
    g.userData.w = 2.0; g.userData.h = 2.2; return shadowAll(g);
  },
};

// ── Scène 3D
export async function create3D(canvas, plans, tim, opt = {}) {
  const H = opt.haut || 0;   // décalage vers le haut (place des sous-titres)
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true });
  r.setPixelRatio(1); r.setSize(1080, 1920, false);
  r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.05; r.outputColorSpace = THREE.SRGBColorSpace;
  r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene();
  scene.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.55;
  const cam = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.1, 100); cam.position.set(0, 0, D);
  const key = new THREE.DirectionalLight(0xffffff, 2.4); key.position.set(3, 5, 5); key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024); Object.assign(key.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4 }); scene.add(key);
  const rim = new THREE.PointLight(0x3D8BFF, 40, 0, 2); rim.position.set(-3.2, 2.2, -1.5); scene.add(rim);
  const rim2 = new THREE.PointLight(0x7DBBFF, 18, 0, 2); rim2.position.set(3.4, -1.5, 1.5); scene.add(rim2);
  scene.add(new THREE.HemisphereLight(0x9CC8FF, 0x0A1020, 0.5));
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShadowMaterial({ opacity: 0.38 })); ground.rotation.x = -Math.PI / 2; ground.position.y = -2.25; ground.receiveShadow = true; scene.add(ground);
  const disc = new THREE.Mesh(new THREE.CircleGeometry(3.4, 64), new THREE.MeshBasicMaterial({ color: 0x3D8BFF, transparent: true, opacity: 0.07 })); disc.rotation.x = -Math.PI / 2; disc.position.y = -2.24; scene.add(disc);
  // poussières lumineuses (profondeur)
  const dust = []; for (let i = 0; i < 26; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(0.02 + (i % 3) * 0.012, 8, 6), new THREE.MeshBasicMaterial({ color: 0x7DBBFF, transparent: true, opacity: 0.35, toneMapped: false })); m.userData.s = [Math.sin(i * 12.9) * 2.4, Math.cos(i * 7.3) * 3.6, -1.5 - (i % 5) * 0.6, i]; scene.add(m); dust.push(m); }

  // un groupe par plan
  const groups = plans.map(p => {
    const G = new THREE.Group(); G.visible = false; scene.add(G);
    const noms = p.objets ? p.objets : (p.objet ? [p.objet] : []);
    const objs = noms.map(o => { const spec = typeof o === "string" ? { nom: o } : o; const f = OBJETS[spec.nom] || OBJETS.bouclier; const obj = f({ ...spec, ecran: spec.ecran || p.ecran }); obj.userData.spec = spec; G.add(obj); return obj; });
    const n = objs.length, type = p.type || (n === 1 ? "heros" : n === 2 ? "duo" : "trio");
    objs.forEach((o, i) => {
      const fit = (W, H) => Math.min(W / (o.userData.w || 2), H / (o.userData.h || 2));
      if (type === "ecran") { o.position.set(0, H ? -0.3 : -0.55, 1.1); o.userData.s0 = Math.min(H ? 0.78 : 0.92, 2.2 / (o.userData.w || 1.5)); }
      else if (n === 1) { o.position.set(0, -0.15, 0.3); o.userData.s0 = fit(1.95, 2.2); }
      else if (n === 2) { o.position.set(i ? 0.64 : -0.64, -0.25, 0.1); o.userData.s0 = fit(1.0, 1.85); }
      else { o.position.set(-0.85 + i * 0.85, -0.25, 0); o.userData.s0 = fit(0.72, 1.3); }
      o.userData.p0 = o.position.clone();
    });
    // flux de particules entre deux objets
    const flux = [];
    if (p.flux && n >= 2) for (let i = 0; i < 12; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(0.05, 12, 8), new THREE.MeshBasicMaterial({ color: p.flux === "rouge" ? 0xFF6060 : 0x7DBBFF, transparent: true, toneMapped: false })); G.add(m); flux.push(m); }
    // curseur au-dessus d'un bouton ou d'un lien (plan écran)
    let cursor = null;
    if (type === "ecran" && p.curseur) { cursor = new THREE.Group(); const ring = new THREE.Mesh(new THREE.TorusGeometry(0.16, 0.025, 12, 64), new THREE.MeshBasicMaterial({ color: 0x7DBBFF, transparent: true, toneMapped: false })); cursor.add(ring); const dot = new THREE.Mesh(new THREE.SphereGeometry(0.07, 24, 16), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, toneMapped: false })); cursor.add(dot); objs[0].add(cursor); }
    return { G, objs, flux, cursor, type, p };
  });

  function update(t) {
    groups.forEach((gr, i) => {
      const T0 = tim[i].t0, T1 = tim[i].t1, u = t - T0, k = cl(u / (T1 - T0));
      const vis = t >= T0 - 0.02 && t <= T1 + 0.4; gr.G.visible = vis; if (!vis) return;
      const tin = eo(cl(u / 0.45)), tout = eio(cl((t - T1) / 0.4));
      gr.G.position.set(3.6 * (1 - tin) - 3.6 * tout, 0, 0); gr.G.rotation.y = -0.5 * (1 - tin) + 0.5 * tout;
      gr.objs.forEach((o, j) => {
        const d = gr.type === "trio" ? j * 0.25 : gr.type === "duo" ? j * 0.15 : 0;
        const pop = back(cl((u - d) / 0.5));
        o.scale.setScalar(Math.max(1e-4, o.userData.s0 * pop));
        const fl = gr.type === "ecran" ? 0.03 : 0.08;
        o.position.y = o.userData.p0.y + Math.sin(t * 1.5 + j) * fl;
        if (gr.type === "ecran") o.rotation.set(Math.sin(t * 0.9) * 0.04, Math.sin(t * 0.7) * 0.07, 0);
        else if (!["piece", "colis"].includes(o.userData.spec.nom)) o.rotation.set(-0.08, (gr.type === "heros" ? Math.sin(t * 0.6) * 0.45 : (j ? -0.35 : 0.35)) + (1 - pop) * 2, 0);
        o.anim && o.anim(u - d, k, t);
      });
      gr.flux.forEach((m, j) => {
        const a = gr.objs[0].position, b = gr.objs[1].position, q = ((u * 0.7) + j / gr.flux.length) % 1;
        m.position.set(lerp(a.x, b.x, q), lerp(a.y, b.y, q) + Math.sin(q * Math.PI) * 0.9, lerp(a.z, b.z, q) + 0.4);
        m.material.opacity = Math.sin(q * Math.PI) * cl(u * 2);
      });
      if (gr.cursor) {
        const h = (gr.p.curseur === "lien" ? HOT.lien : HOT.bouton) || { x: 0.5, y: 0.7 };
        const [lx, ly] = gr.objs[0].userData.local(h.x + (h.w || 0) / 2, h.y + 0.012);
        const near = Math.sin(k * Math.PI) * 0.18, on = cl((u - 0.3) / 0.4) * (1 - cl((k - 0.85) / 0.15));
        gr.cursor.position.set(lx + Math.sin(t * 5) * 0.03, ly + Math.cos(t * 4) * 0.03, 0.5 - near + (1 - on) * 0.8);
        gr.cursor.children.forEach(c => c.material.opacity = on);
      }
    });
    dust.forEach(m => { const [x, y, z, i] = m.userData.s; m.position.set(x + Math.sin(t * 0.3 + i) * 0.3, y + ((t * 0.08 + i * 0.13) % 1) * 1.2, z); });
    cam.position.set(wob(t, 0.08, 1) * 0.12, 0.08 - H + wob(t, 0.06, 2) * 0.08, D); cam.lookAt(0, -0.1 - H, 0);
    r.render(scene, cam);
  }
  return { update };
}
