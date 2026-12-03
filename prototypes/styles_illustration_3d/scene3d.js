// Version « 3D légère » (et partie 3D de la version mixte) avec three.js
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { T, cl, seg, lerp, sm, back, eo, eio, kf, wob } from './tl.js';
import { UW, UH, PAY } from './ui.js';

const D = 9, K = 960 / (Math.tan(15 * Math.PI / 180) * D);   // px par unité sur le plan z = 0

export function px2w(px, py, z = 0) { const f = (D - z) / D; return [(px - 540) / K * f, (960 - py) / K * f, z]; }

function shieldShape(s) {
  const sh = new THREE.Shape();
  sh.moveTo(0, 1.0 * s);
  sh.bezierCurveTo(0.45 * s, 0.78 * s, 0.72 * s, 0.74 * s, 0.8 * s, 0.72 * s);
  sh.bezierCurveTo(0.82 * s, -0.05 * s, 0.55 * s, -0.65 * s, 0, -1.0 * s);
  sh.bezierCurveTo(-0.55 * s, -0.65 * s, -0.82 * s, -0.05 * s, -0.8 * s, 0.72 * s);
  sh.bezierCurveTo(-0.72 * s, 0.74 * s, -0.45 * s, 0.78 * s, 0, 1.0 * s);
  return sh;
}
function triShape(s) {
  const r = 0.16 * s, pts = [[0, 1 * s], [0.95 * s, -0.68 * s], [-0.95 * s, -0.68 * s]];
  const sh = new THREE.Shape();
  for (let i = 0; i < 3; i++) {
    const p = pts[i], a = pts[(i + 2) % 3], b = pts[(i + 1) % 3];
    const da = [a[0] - p[0], a[1] - p[1]], db = [b[0] - p[0], b[1] - p[1]];
    const la = Math.hypot(...da), lb = Math.hypot(...db);
    const p1 = [p[0] + da[0] / la * r * 2, p[1] + da[1] / la * r * 2], p2 = [p[0] + db[0] / lb * r * 2, p[1] + db[1] / lb * r * 2];
    if (i === 0) sh.moveTo(...p1); else sh.lineTo(...p1);
    sh.quadraticCurveTo(p[0], p[1], ...p2);
  }
  sh.closePath(); return sh;
}
function labelTex() {
  const c = document.createElement("canvas"); c.width = 512; c.height = 320; const x = c.getContext("2d");
  x.fillStyle = "#F7F3EA"; x.fillRect(0, 0, 512, 320);
  x.fillStyle = "#111"; x.font = "800 64px Montserrat"; x.fillText("COLIS", 36, 92);
  x.font = "600 28px Montserrat"; x.fillStyle = "#444"; x.fillText("N° 7F3-29X-118", 36, 136);
  for (let i = 0; i < 46; i++) { const w = [3, 6, 2, 8][(i * 7) % 4]; x.fillStyle = "#111"; x.fillRect(36 + i * 9.5, 170, w, 110); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export async function create3D(canvas, { mode, uiCanvas, illu }) {
  const MIX = mode === "mix";
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true });
  r.setPixelRatio(1); r.setSize(1080, 1920, false);
  r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.05; r.outputColorSpace = THREE.SRGBColorSpace;
  r.shadowMap.enabled = !MIX; r.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene();
  scene.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.55;
  const cam = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.1, 100); cam.position.set(0, 0, D);

  const key = new THREE.DirectionalLight(0xffffff, 2.4); key.position.set(3, 5, 5); key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024); key.shadow.radius = 6; key.shadow.camera.left = -4; key.shadow.camera.right = 4; key.shadow.camera.top = 4; key.shadow.camera.bottom = -4;
  scene.add(key);
  const rim = new THREE.PointLight(0x3D8BFF, 40, 0, 2); rim.position.set(-3.2, 2.2, -1.5); scene.add(rim);
  const rim2 = new THREE.PointLight(0x7DBBFF, 18, 0, 2); rim2.position.set(3.4, -1.5, 1.5); scene.add(rim2);
  scene.add(new THREE.HemisphereLight(0x9CC8FF, 0x0A1020, 0.5));
  const red = new THREE.PointLight(0xFF3B3B, 0, 0, 2); red.position.set(0, 0.2, 3); scene.add(red);

  if (!MIX) {
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShadowMaterial({ opacity: 0.38 }));
    ground.rotation.x = -Math.PI / 2; ground.position.y = -2.25; ground.receiveShadow = true; scene.add(ground);
    const disc = new THREE.Mesh(new THREE.CircleGeometry(3.4, 64), new THREE.MeshBasicMaterial({ color: 0x3D8BFF, transparent: true, opacity: 0.07 }));
    disc.rotation.x = -Math.PI / 2; disc.position.y = -2.24; scene.add(disc);
  }

  // ── téléphone
  const phone = new THREE.Group(); scene.add(phone);
  const PW = 1.5, PH = 3.2, SW = 1.38, SH = SW * UH / UW;
  const body = new THREE.Mesh(new RoundedBoxGeometry(PW, PH, 0.17, 8, 0.22),
    new THREE.MeshPhysicalMaterial({ color: 0x1B2338, metalness: 0.75, roughness: 0.28, clearcoat: 1, clearcoatRoughness: 0.12 }));
  body.castShadow = true; phone.add(body);
  const tex = new THREE.CanvasTexture(uiCanvas); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(SW, SH), new THREE.MeshBasicMaterial({ map: tex, transparent: true, toneMapped: false }));
  screen.position.z = 0.0865; phone.add(screen);
  const gloss = new THREE.Mesh(new THREE.PlaneGeometry(SW, SH), new THREE.MeshPhysicalMaterial({ color: 0xffffff, transparent: true, opacity: 0.06, roughness: 0.05, metalness: 0 }));
  gloss.position.z = 0.088; phone.add(gloss);
  const camBump = new THREE.Mesh(new RoundedBoxGeometry(0.5, 0.5, 0.08, 4, 0.12), body.material); camBump.position.set(-0.38, 1.18, -0.1); phone.add(camBump);
  // anneaux de vibration
  const rings = [0, 1, 2].map(() => { const m = new THREE.Mesh(new THREE.TorusGeometry(1, 0.018, 8, 96), new THREE.MeshBasicMaterial({ color: 0x7DBBFF, transparent: true, opacity: 0 })); scene.add(m); return m; });
  // curseur (doigt) au-dessus du bouton « Payer »
  const cursor = new THREE.Group(); phone.add(cursor);
  const ringC = new THREE.Mesh(new THREE.TorusGeometry(0.16, 0.025, 12, 64), new THREE.MeshBasicMaterial({ color: 0x7DBBFF, transparent: true, opacity: 0, toneMapped: false })); cursor.add(ringC);
  const dotC = new THREE.Mesh(new THREE.SphereGeometry(0.07, 24, 16), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, toneMapped: false })); cursor.add(dotC);

  // ── colis (version 3D seulement)
  const parcel = new THREE.Group();
  if (!MIX) {
    scene.add(parcel);
    const box = new THREE.Mesh(new RoundedBoxGeometry(1.5, 1.05, 1.15, 4, 0.06), new THREE.MeshStandardMaterial({ color: 0xC68E58, roughness: 0.85 }));
    box.castShadow = true; parcel.add(box);
    const tape = new THREE.Mesh(new THREE.BoxGeometry(1.52, 0.02, 0.3), new THREE.MeshStandardMaterial({ color: 0xE8D2A6, roughness: 0.35 })); tape.position.y = 0.53; parcel.add(tape);
    const tape2 = new THREE.Mesh(new THREE.BoxGeometry(0.3, 1.07, 0.02), tape.material); tape2.position.z = 0.58; parcel.add(tape2);
    const lab = new THREE.Mesh(new THREE.PlaneGeometry(0.6, 0.375), new THREE.MeshStandardMaterial({ map: labelTex(), roughness: 0.6 })); lab.position.set(0.42, -0.12, 0.581); parcel.add(lab);
  }
  // badge « ! » au-dessus du colis
  const badge = new THREE.Group(); scene.add(badge);
  const redMat = new THREE.MeshPhysicalMaterial({ color: 0xFF4545, roughness: 0.3, clearcoat: 1, emissive: 0x551010 });
  const whiteMat = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffffff, emissiveIntensity: 0.4 });
  const ext = { depth: 0.12, bevelEnabled: true, bevelThickness: 0.04, bevelSize: 0.04, bevelSegments: 4, curveSegments: 24 };
  function warning(s) {
    const g = new THREE.Group();
    const tri = new THREE.Mesh(new THREE.ExtrudeGeometry(triShape(s), ext), redMat); tri.position.z = -0.06; tri.castShadow = true; g.add(tri);
    const bar = new THREE.Mesh(new RoundedBoxGeometry(0.16 * s, 0.62 * s, 0.08, 3, 0.05 * s), whiteMat); bar.position.set(0, 0.06 * s, 0.11); g.add(bar);
    const dot = new THREE.Mesh(new THREE.SphereGeometry(0.1 * s, 24, 16), whiteMat); dot.position.set(0, -0.42 * s, 0.11); g.add(dot);
    return g;
  }
  badge.add(warning(0.42));
  const warn = warning(0.95); scene.add(warn);
  // bouclier final
  const shield = new THREE.Group(); scene.add(shield);
  const blueMat = new THREE.MeshPhysicalMaterial({ color: 0x3D8BFF, metalness: 0.35, roughness: 0.22, clearcoat: 1, emissive: 0x0A2A66 });
  const shm = new THREE.Mesh(new THREE.ExtrudeGeometry(shieldShape(1), { ...ext, depth: 0.2, bevelThickness: 0.07, bevelSize: 0.07 }), blueMat);
  shm.position.z = -0.1; shm.castShadow = true; shield.add(shm);
  const chk = new THREE.Group(); shield.add(chk);
  const c1 = new THREE.Mesh(new RoundedBoxGeometry(0.2, 0.62, 0.12, 3, 0.08), whiteMat); c1.position.set(-0.26, -0.05, 0.22); c1.rotation.z = Math.PI / 4; chk.add(c1);
  const c2 = new THREE.Mesh(new RoundedBoxGeometry(0.2, 1.05, 0.12, 3, 0.08), whiteMat); c2.position.set(0.2, 0.14, 0.22); c2.rotation.z = -Math.PI / 5.2; chk.add(c2);
  const halo = new THREE.Mesh(new THREE.RingGeometry(1.25, 1.32, 96), new THREE.MeshBasicMaterial({ color: 0x7DBBFF, transparent: true, opacity: 0, toneMapped: false })); shield.add(halo);
  // petites étincelles
  const sparks = [];
  for (let i = 0; i < 14; i++) { const m = new THREE.Mesh(new THREE.OctahedronGeometry(0.05 + (i % 3) * 0.02), new THREE.MeshBasicMaterial({ color: i % 2 ? 0xffffff : 0x9CCBFF, transparent: true, opacity: 0, toneMapped: false })); scene.add(m); sparks.push(m); }

  const uiLocal = (ux, uy) => [(ux / UW - 0.5) * SW, (0.5 - uy / UH) * SH];

  function placeFromIllu(t) {          // version mixte : le téléphone 3D suit la main du personnage dessiné
    const tl = illu.tel; const [x, y] = px2w(tl.pos[0], tl.pos[1], 0);
    const sc = (148 * tl.s) / (PH * K);
    return { p: [x, y, 0], s: sc, r: [0, 0, -tl.rot * Math.PI / 180] };
  }

  function update(t, st) {
    tex.needsUpdate = true;
    const inC = t >= T.bc;
    const B = { p: [0, -0.46, 1.1], s: 0.82, r: [Math.sin(t * 0.9) * 0.04, Math.sin(t * 0.7) * 0.07, 0] };
    let P;
    if (!MIX) {
      const A = { p: [0.78, -0.55 + Math.sin(t * 1.6) * 0.04, 0], s: 0.62, r: [-0.12, -0.5 + t * 0.03, 0] };
      const C = { p: [0.98, -0.92 + Math.sin(t * 1.4) * 0.03, -0.2], s: 0.46, r: [-0.1, -0.45, 0] };
      const kAB = sm(t, T.ab, T.bIn + 0.25), kBC = sm(t, T.bc - 0.05, T.cIn + 0.5);
      const mixP = (X, Y, k) => ({ p: X.p.map((v, i) => lerp(v, Y.p[i], k)), s: lerp(X.s, Y.s, k), r: X.r.map((v, i) => lerp(v, Y.r[i], k)) });
      P = mixP(mixP(A, B, kAB), C, kBC);
      P.r[1] += Math.PI * 2 * eio(seg(t, T.bc, T.cIn + 0.6));                 // tour complet au passage vers la fin
    } else {
      const I = placeFromIllu(t);
      const kIn = sm(t, T.ab + 0.25, T.bIn + 0.3), kOut = sm(t, T.bc, T.cIn + 0.2);
      if (t < T.bc) P = { p: I.p.map((v, i) => lerp(v, B.p[i], kIn)), s: lerp(I.s, B.s, kIn), r: I.r.map((v, i) => lerp(v, B.r[i], kIn)) };
      else P = { p: B.p.map((v, i) => lerp(v, I.p[i], kOut)), s: lerp(B.s, I.s, kOut), r: B.r.map((v, i) => lerp(v, I.r[i], kOut)) };
      P.r[1] += Math.PI * 2 * eio(seg(t, T.bc, T.cIn + 0.2)) * (1 - 0);
    }
    const vib = t > T.vib && t < T.grab + 0.3 ? Math.sin(t * 90) * 0.06 : 0;
    phone.position.set(...P.p); phone.scale.setScalar(P.s); phone.rotation.set(P.r[0], P.r[1], P.r[2] + vib);
    // anneaux de vibration
    rings.forEach((m, i) => {
      const k = ((t - T.vib) * 1.4 + i / 3) % 1, on = t > T.vib && t < T.grab + 0.4 && t > T.vib + i * 0.12;
      m.position.copy(phone.position); m.scale.setScalar(P.s * (1.1 + k * 1.6)); m.rotation.set(0, 0, 0); m.material.opacity = on ? (1 - k) * 0.7 : 0;
    });
    // curseur au-dessus de « Payer »
    const [bx, by] = uiLocal(PAY.x + 115, PAY.y + 26);
    const ck = sm(t, T.thumbIn, T.hover) * (1 - sm(t, T.retract, T.retract + 0.5));
    const near = Math.sin(seg(t, T.hover, T.alert) * Math.PI) * 0.18;
    cursor.position.set(bx + Math.sin(t * 5) * 0.03, by + Math.cos(t * 4) * 0.03, 0.5 - near + (1 - ck) * 0.8 + sm(t, T.alert, T.retract + 0.5) * 0.6);
    const alertK = sm(t, T.alert, T.alert + 0.3);
    ringC.material.opacity = ck; dotC.material.opacity = ck * 0.9;
    ringC.material.color.setHex(alertK > 0.5 ? 0xFF4D4D : 0x7DBBFF); ringC.scale.setScalar(1 + 0.15 * Math.sin(t * 8));
    // colis + badge (3D)
    if (!MIX) {
      const pa = sm(t, T.ab, T.bIn + 0.2), pc = sm(t, T.cIn + 0.5, T.cIn + 1.3);
      const inCp = t >= T.cIn;
      parcel.position.set(inCp ? lerp(-3.6, -1.05, pc) : lerp(-0.55, -3.6, pa), (inCp ? -1.12 : -1.62) + Math.sin(t * 1.3) * 0.05, -0.25);
      parcel.rotation.set(0.12, 0.6 + t * 0.35, 0); parcel.scale.setScalar(inCp ? 0.7 : 0.86);
      const bk = back(seg(t, T.notif + 0.2, T.notif + 0.6)) * (1 - sm(t, T.ab, T.ab + 0.3));
      badge.position.set(parcel.position.x + 0.05, parcel.position.y + 1.05 + Math.sin(t * 3) * 0.05, parcel.position.z + 0.3);
      badge.scale.setScalar(Math.max(0.0001, bk)); badge.rotation.set(0, Math.sin(t * 2) * 0.3, 0);
    } else badge.visible = false;
    // triangle d'alerte : sort de l'écran, vient au centre sur « Ne clique pas », puis se retourne en bouclier
    const center = MIX ? (t >= T.bc + 0.2 ? px2w(illu.shieldTarget[0], illu.shieldTarget[1], 0.6) : [0, 0.35, 0.6]) : [0, 0.2, 0.6];
    const wIn = back(seg(t, T.alert, T.alert + 0.45)), wC = sm(t, T.bc - 0.1, T.stop + 0.1);
    const flip = seg(t, T.shield - 0.25, T.shield + 0.1);
    const nearW = [phone.position.x + 0.45 * phone.scale.x, phone.position.y + 0.95 * phone.scale.x, phone.position.z + 0.9];
    warn.position.set(lerp(nearW[0], center[0], wC), lerp(nearW[1], center[1], wC) + Math.sin(t * 3) * 0.04, lerp(nearW[2], center[2], wC));
    const wS = lerp(0.42, MIX ? 0.38 : 0.7, wC) * cl(wIn) * (flip < 1 ? 1 : 0);
    warn.scale.setScalar(Math.max(0.0001, wS)); warn.rotation.set(0, Math.sin(t * 2.4) * 0.2 * (1 - flip) + eio(flip) * Math.PI / 2, Math.sin(t * 3.1) * 0.05);
    red.intensity = 9 * sm(t, T.alert, T.alert + 0.3) * (1 - flip) * (0.7 + 0.3 * Math.sin(t * 14));
    red.position.set(warn.position.x, warn.position.y, warn.position.z + 2.2);
    // bouclier : apparaît en se retournant, à la place du triangle
    const sk = seg(t, T.shield + 0.1, T.shield + 0.5);
    shield.position.set(center[0], center[1] + Math.sin(t * 2) * 0.05 * sk, center[2]);
    const ss = (MIX ? 0.36 : 0.72) * (sk > 0 ? lerp(0.85, 1, back(sk)) : 0);
    shield.scale.setScalar(Math.max(0.0001, ss)); shield.rotation.set(0.05, -Math.PI / 2 * (1 - eo(sk)) + Math.sin(t * 1.5) * 0.25 * sk, 0);
    chk.scale.setScalar(Math.max(0.0001, back(seg(t, T.shield + 0.35, T.shield + 0.7))));
    halo.material.opacity = sm(t, T.shield + 0.4, T.shield + 0.7) * (0.5 + 0.3 * Math.sin(t * 5)); halo.scale.setScalar(1 + 0.08 * Math.sin(t * 3));
    sparks.forEach((m, i) => {
      const a = i / sparks.length * Math.PI * 2 + t * 0.4, rr = (MIX ? 0.6 : 1.15) + 0.12 * Math.sin(t * 2 + i);
      m.position.set(shield.position.x + Math.cos(a) * rr, shield.position.y + Math.sin(a) * rr * 1.1, shield.position.z + Math.sin(a * 2) * 0.3);
      m.rotation.set(t * 2 + i, t * 3, 0); m.material.opacity = sm(t, T.shield + 0.5, T.shield + 0.9) * (0.5 + 0.5 * Math.sin(t * 7 + i * 2));
    });
    // caméra : légère respiration (fixe en version mixte pour rester calée sur le dessin)
    if (!MIX) { cam.position.set(wob(t, 0.08, 1) * 0.15, 0.1 + wob(t, 0.06, 2) * 0.1, D - 0.35 * sm(t, 0, T.ab)); cam.lookAt(0, -0.1, 0); }
    else { cam.position.set(0, 0, D); cam.lookAt(0, 0, 0); }
    r.render(scene, cam);
  }
  return { update };
}
