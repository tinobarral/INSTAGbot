// Temps communs aux 3 versions (secondes) et petits outils d'animation.
export const T = {
  v1: 0.5, v2: 4.2, v3: 8.9,           // départs des 3 phrases de Hugo
  vib: 1.9, turn: 1.95, grab: 2.3, notif: 2.6, lift: 2.65,
  ab: 3.6, bIn: 4.05,                  // passage plan large → gros plan
  thumbIn: 4.55, hover: 5.15, hl: 5.7, alert: 6.6, retract: 6.75,
  bc: 8.45, cIn: 8.8,                  // gros plan → plan de fin
  stop: 8.95, shield: 9.8, chip1: 10.25, chip2: 10.6,
  end: 12.5,
};
export const cl = v => Math.max(0, Math.min(1, v));
export const seg = (t, a, b) => cl((t - a) / (b - a));
export const lerp = (a, b, k) => a + (b - a) * k;
export const eio = k => k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
export const eo = k => 1 - Math.pow(1 - k, 3);
export const ei = k => k * k * k;
export const back = k => { const c = 1.9; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); };
export const sm = (t, a, b) => eio(seg(t, a, b));
// valeur pilotée par images clés [[t, v], …] avec lissage
export function kf(t, keys, ease = eio) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) if (t <= keys[i][0]) {
    const [t0, v0] = keys[i - 1], [t1, v1] = keys[i];
    const k = ease((t - t0) / (t1 - t0));
    return Array.isArray(v0) ? v0.map((x, j) => lerp(x, v1[j], k)) : lerp(v0, v1, k);
  }
  return keys[keys.length - 1][1];
}
// bruit doux déterministe
export const wob = (t, f = 1, s = 0) => Math.sin(t * f * 6.283 + s) * 0.6 + Math.sin(t * f * 2.71 * 6.283 + s * 1.7) * 0.4;
