// Écran du téléphone, dessiné sur un canvas 720×1560 (réutilisé en illustration et en texture 3D).
// st = {lock, notif, sms, hl, alert, safe} : chaque valeur de 0 à 1.
export const UW = 720, UH = 1560;
const F = "Montserrat, sans-serif";

function rr(ctx, x, y, w, h, r) {
  ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
}
function lines(ctx, txt, maxW) {
  const out = []; let cur = "";
  for (const w of txt.split(" ")) { const t = cur ? cur + " " + w : w; if (ctx.measureText(t).width > maxW && cur) { out.push(cur); cur = w; } else cur = t; }
  if (cur) out.push(cur); return out;
}
const cl = v => Math.max(0, Math.min(1, v));

function colisIcon(ctx, x, y, s) {           // pictogramme colis
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  rr(ctx, -30, -30, 60, 60, 14); ctx.fillStyle = "#3D8BFF"; ctx.fill();
  ctx.strokeStyle = "#fff"; ctx.lineWidth = 4; ctx.lineJoin = "round";
  ctx.beginPath(); ctx.moveTo(-16, -6); ctx.lineTo(0, -14); ctx.lineTo(16, -6); ctx.lineTo(16, 12); ctx.lineTo(0, 20); ctx.lineTo(-16, 12); ctx.closePath(); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(-16, -6); ctx.lineTo(0, 2); ctx.lineTo(16, -6); ctx.moveTo(0, 2); ctx.lineTo(0, 20); ctx.stroke();
  ctx.restore();
}

export function shieldPath(ctx, cx, cy, s) {
  ctx.beginPath();
  ctx.moveTo(cx, cy - 1.0 * s);
  ctx.bezierCurveTo(cx + 0.45 * s, cy - 0.78 * s, cx + 0.72 * s, cy - 0.74 * s, cx + 0.8 * s, cy - 0.72 * s);
  ctx.bezierCurveTo(cx + 0.82 * s, cy + 0.05 * s, cx + 0.55 * s, cy + 0.65 * s, cx, cy + 1.0 * s);
  ctx.bezierCurveTo(cx - 0.55 * s, cy + 0.65 * s, cx - 0.82 * s, cy + 0.05 * s, cx - 0.8 * s, cy - 0.72 * s);
  ctx.bezierCurveTo(cx - 0.72 * s, cy - 0.74 * s, cx - 0.45 * s, cy - 0.78 * s, cx, cy - 1.0 * s);
  ctx.closePath();
}

export const LINK = { x: 70, y: 640, w: 520, h: 56 };   // zone du lien (pour le pouce et les surlignages)
export const PAY = { x: 76, y: 1000, w: 230, h: 52 };   // bouton « Payer » de l'aperçu

export function drawPhoneUI(ctx, st, t = 0) {
  const W = UW, H = UH;
  ctx.save(); ctx.clearRect(0, 0, W, H);
  rr(ctx, 0, 0, W, H, 78); ctx.clip();
  // ── écran verrouillé + notification
  const g = ctx.createLinearGradient(0, 0, W, H); g.addColorStop(0, "#1D3B78"); g.addColorStop(0.55, "#0E1A38"); g.addColorStop(1, "#05080F");
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = "rgba(125,187,255,0.10)"; ctx.beginPath(); ctx.arc(W * 0.85, H * 0.2, 260, 0, 7); ctx.fill();
  ctx.fillStyle = "#fff"; ctx.textAlign = "center";
  ctx.font = `600 34px ${F}`; ctx.fillText("jeudi 3 décembre", W / 2, 250);
  ctx.font = `300 170px ${F}`; ctx.fillText("21:42", W / 2, 420);
  const n = cl(st.notif || 0);
  if (n > 0) {
    const y = 520 - (1 - n) * 120;
    ctx.globalAlpha = n; rr(ctx, 40, y, W - 80, 190, 40); ctx.fillStyle = "rgba(245,247,252,0.94)"; ctx.fill();
    colisIcon(ctx, 100, y + 62, 1);
    ctx.textAlign = "left"; ctx.fillStyle = "#0B1220"; ctx.font = `800 30px ${F}`; ctx.fillText("COLIS-INFO", 150, y + 55);
    ctx.fillStyle = "#6B7280"; ctx.font = `500 26px ${F}`; ctx.textAlign = "right"; ctx.fillText("maintenant", W - 70, y + 55);
    ctx.textAlign = "left"; ctx.fillStyle = "#111827"; ctx.font = `600 32px ${F}`;
    ctx.fillText("Votre colis est bloqué.", 76, y + 115); ctx.fillStyle = "#374151"; ctx.font = `500 30px ${F}`; ctx.fillText("Frais de réexpédition à régler.", 76, y + 158);
    ctx.globalAlpha = 1;
  }
  // ── conversation SMS
  const s = cl(st.sms || 0);
  if (s > 0) {
    ctx.globalAlpha = s; ctx.fillStyle = "#0E1524"; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = "#162036"; ctx.fillRect(0, 0, W, 250);
    ctx.fillStyle = "#7DBBFF"; ctx.font = `600 64px ${F}`; ctx.textAlign = "left"; ctx.fillText("‹", 40, 175);
    ctx.fillStyle = "#3D8BFF"; ctx.beginPath(); ctx.arc(W / 2, 140, 46, 0, 7); ctx.fill();
    ctx.fillStyle = "#fff"; ctx.font = `800 40px ${F}`; ctx.textAlign = "center"; ctx.fillText("C", W / 2, 154);
    ctx.font = `700 28px ${F}`; ctx.fillText("COLIS-INFO", W / 2, 228);
    ctx.fillStyle = "#8A94A8"; ctx.font = `500 24px ${F}`; ctx.fillText("SMS · aujourd'hui 21:42", W / 2, 300);
    // bulle
    ctx.font = `500 33px ${F}`; ctx.textAlign = "left";
    const ls = lines(ctx, "Votre colis n'a pas pu être livré. Des frais de réexpédition de 1,99 € sont à régler ici :", 520);
    const bh = 60 + ls.length * 46 + 70;
    rr(ctx, 40, 350, 600, bh, 38); ctx.fillStyle = "#222D44"; ctx.fill();
    ctx.fillStyle = "#E8ECF4"; ls.forEach((l, i) => ctx.fillText(l, 76, 412 + i * 46));
    LINK.y = 412 + ls.length * 46 + 8 - 38;
    const ly = 412 + ls.length * 46 + 8;
    ctx.fillStyle = "#7DBBFF"; ctx.font = `600 32px ${F}`; ctx.fillText("colis-suivi-fr.info/payer", 76, ly);
    const lw = ctx.measureText("colis-suivi-fr.info/payer").width; LINK.x = 70; LINK.w = lw + 14;
    ctx.fillRect(76, ly + 8, lw, 3);
    // aperçu du faux site
    const py = 350 + bh + 30;
    rr(ctx, 40, py, 600, 330, 34); ctx.fillStyle = "#1A2335"; ctx.fill();
    const gg = ctx.createLinearGradient(40, py, 640, py + 150); gg.addColorStop(0, "#FFB25B"); gg.addColorStop(1, "#FF7A45");
    ctx.save(); rr(ctx, 40, py, 600, 150, 34); ctx.clip(); ctx.fillStyle = gg; ctx.fillRect(40, py, 600, 160); ctx.restore();
    colisIcon(ctx, 340, py + 75, 1.5);
    ctx.fillStyle = "#9AA4B8"; ctx.font = `500 24px ${F}`; ctx.fillText("colis-suivi-fr.info", 76, py + 196);
    ctx.fillStyle = "#fff"; ctx.font = `700 30px ${F}`; ctx.fillText("Réglez vos frais de livraison", 76, py + 238);
    rr(ctx, 76, py + 260, 230, 52, 26); ctx.fillStyle = "#FF8A3D"; ctx.fill(); PAY.y = py + 260;
    ctx.fillStyle = "#fff"; ctx.font = `800 26px ${F}`; ctx.textAlign = "center"; ctx.fillText("PAYER 1,99 €", 191, py + 295);
    ctx.textAlign = "left";
    // surlignage du lien
    const h = cl(st.hl || 0);
    if (h > 0) {
      ctx.strokeStyle = `rgba(255,77,77,${h})`; ctx.lineWidth = 6; rr(ctx, 62, ly - 44, (lw + 28) * Math.min(1, h * 1.4), 64, 18); ctx.stroke();
      ctx.beginPath(); for (let x = 0; x <= lw * h; x += 4) ctx.lineTo(76 + x, ly + 18 + Math.sin(x / 9 + t * 8) * 4); ctx.stroke();
      ctx.fillStyle = `rgba(255,77,77,${h})`; ctx.font = `800 28px ${F}`; ctx.fillText("un tiret en trop", 76, ly - 62);
    }
    // alerte
    const a = cl(st.alert || 0);
    if (a > 0) {
      ctx.fillStyle = `rgba(255,45,45,${0.16 * a * (0.75 + 0.25 * Math.sin(t * 14))})`; ctx.fillRect(0, 0, W, H);
      rr(ctx, 30, 1240 - (1 - a) * 80, W - 60, 150, 36); ctx.fillStyle = `rgba(255,60,60,${0.95 * a})`; ctx.fill();
      ctx.fillStyle = `rgba(255,255,255,${a})`; ctx.font = `900 40px ${F}`; ctx.textAlign = "center";
      ctx.fillText("⚠  LIEN SUSPECT", W / 2, 1300 - (1 - a) * 80); ctx.font = `600 28px ${F}`;
      ctx.fillText("Ce n'est pas le site du transporteur", W / 2, 1350 - (1 - a) * 80); ctx.textAlign = "left";
    }
    ctx.globalAlpha = 1;
  }
  // ── écran rassurant
  const z = cl(st.safe || 0);
  if (z > 0) {
    ctx.globalAlpha = z; const gs = ctx.createLinearGradient(0, 0, 0, H); gs.addColorStop(0, "#123A7A"); gs.addColorStop(1, "#071226");
    ctx.fillStyle = gs; ctx.fillRect(0, 0, W, H);
    ctx.save(); const k = 0.7 + 0.3 * z; ctx.translate(W / 2, 640); ctx.scale(k, k);
    shieldPath(ctx, 0, 0, 230); ctx.fillStyle = "#3D8BFF"; ctx.fill(); ctx.lineWidth = 10; ctx.strokeStyle = "#7DBBFF"; ctx.stroke();
    ctx.strokeStyle = "#fff"; ctx.lineWidth = 34; ctx.lineCap = "round"; ctx.lineJoin = "round";
    ctx.beginPath(); ctx.moveTo(-90, 10); ctx.lineTo(-25, 75); ctx.lineTo(100, -60); ctx.stroke(); ctx.restore();
    ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.font = `800 44px ${F}`; ctx.fillText("Vérifie dans", W / 2, 1030);
    ctx.fillText("l'appli officielle", W / 2, 1088);
    rr(ctx, 150, 1170, W - 300, 84, 42); ctx.fillStyle = "rgba(255,255,255,0.12)"; ctx.fill();
    ctx.font = `700 32px ${F}`; ctx.fillText("Signale au 33700", W / 2, 1224); ctx.globalAlpha = 1;
  }
  ctx.restore();
}
