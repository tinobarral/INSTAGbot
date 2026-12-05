// Écrans génériques (téléphone 720×1560 ou ordinateur 1280×800), pilotés par le script.
// ecran = {type: verrouille|message|alerte|ok|liste|jauge|wifi|cours|appel, …} ; k = avancement du plan (0 → 1)
const F = "Montserrat, sans-serif";
export const cl = v => Math.max(0, Math.min(1, v));
const eo = k => 1 - Math.pow(1 - cl(k), 3);

export function rr(ctx, x, y, w, h, r) {
  ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
}
export function wrap(ctx, txt, maxW) {
  const out = []; let cur = "";
  for (const w of String(txt || "").split(" ")) { const t = cur ? cur + " " + w : w; if (ctx.measureText(t).width > maxW && cur) { out.push(cur); cur = w; } else cur = t; }
  if (cur) out.push(cur); return out;
}
function appIcon(ctx, x, y, s, color = "#3D8BFF") {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s); rr(ctx, -30, -30, 60, 60, 14); ctx.fillStyle = color; ctx.fill();
  ctx.strokeStyle = "#fff"; ctx.lineWidth = 4; ctx.lineJoin = "round"; ctx.beginPath();
  ctx.moveTo(-14, -4); ctx.lineTo(0, -12); ctx.lineTo(14, -4); ctx.lineTo(14, 12); ctx.lineTo(0, 20); ctx.lineTo(-14, 12); ctx.closePath(); ctx.stroke(); ctx.restore();
}
export function shield(ctx, cx, cy, s) {
  ctx.beginPath(); ctx.moveTo(cx, cy - s);
  ctx.bezierCurveTo(cx + 0.45 * s, cy - 0.78 * s, cx + 0.72 * s, cy - 0.74 * s, cx + 0.8 * s, cy - 0.72 * s);
  ctx.bezierCurveTo(cx + 0.82 * s, cy + 0.05 * s, cx + 0.55 * s, cy + 0.65 * s, cx, cy + s);
  ctx.bezierCurveTo(cx - 0.55 * s, cy + 0.65 * s, cx - 0.82 * s, cy + 0.05 * s, cx - 0.8 * s, cy - 0.72 * s);
  ctx.bezierCurveTo(cx - 0.72 * s, cy - 0.74 * s, cx - 0.45 * s, cy - 0.78 * s, cx, cy - s); ctx.closePath();
}
function triangle(ctx, cx, cy, s) {
  ctx.beginPath(); ctx.moveTo(cx, cy - s); ctx.lineTo(cx + s * 1.05, cy + s * 0.8); ctx.lineTo(cx - s * 1.05, cy + s * 0.8); ctx.closePath();
}
export const HOT = {};   // zones utiles (bouton, lien) pour le pouce du gros plan

export function drawScreen(ctx, W, H, e, k = 1, t = 0) {
  e = e || { type: "verrouille" };
  const L = W > H;                       // écran d'ordinateur (paysage)
  const S = L ? H / 800 : W / 720;      // échelle des tailles de texte
  const px = v => v * S;
  ctx.save(); ctx.clearRect(0, 0, W, H);
  if (!L) { rr(ctx, 0, 0, W, H, px(78)); ctx.clip(); }
  const bg = ctx.createLinearGradient(0, 0, W, H); bg.addColorStop(0, "#1D3B78"); bg.addColorStop(0.55, "#0E1A38"); bg.addColorStop(1, "#05080F");
  const flat = "#0E1524";
  const center = (txt, y, size, w = 700, color = "#fff") => { ctx.fillStyle = color; ctx.font = `${w} ${px(size)}px ${F}`; ctx.textAlign = "center"; ctx.fillText(txt, W / 2, y); ctx.textAlign = "left"; };
  const header = (title, sub) => {
    ctx.fillStyle = flat; ctx.fillRect(0, 0, W, H); ctx.fillStyle = "#162036"; ctx.fillRect(0, 0, W, px(200));
    center(title || "", px(120), 34, 800); if (sub) center(sub, px(168), 24, 500, "#8A94A8");
  };
  const ty = e.type;
  if (ty === "verrouille" || !ty) {
    ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
    center(e.date || "jeudi 3 décembre", px(250), 34, 600); center(e.heure || "21:42", px(420), 170, 300);
    if (e.notif) {
      const n = eo((k - 0.15) * 4), y = px(520) - (1 - n) * px(120);
      ctx.globalAlpha = n; rr(ctx, px(40), y, W - px(80), px(200), px(40)); ctx.fillStyle = "rgba(245,247,252,0.95)"; ctx.fill();
      appIcon(ctx, px(100), y + px(62), S, e.notif.couleur || "#3D8BFF");
      ctx.fillStyle = "#0B1220"; ctx.font = `800 ${px(30)}px ${F}`; ctx.fillText((e.notif.app || "").toUpperCase(), px(150), y + px(56));
      ctx.fillStyle = "#6B7280"; ctx.font = `500 ${px(26)}px ${F}`; ctx.textAlign = "right"; ctx.fillText("maintenant", W - px(70), y + px(56)); ctx.textAlign = "left";
      ctx.fillStyle = "#111827"; ctx.font = `600 ${px(32)}px ${F}`;
      wrap(ctx, e.notif.texte, W - px(170)).slice(0, 2).forEach((l, i) => ctx.fillText(l, px(76), y + px(118) + i * px(42)));
      ctx.globalAlpha = 1;
    }
  } else if (ty === "message") {
    header(e.expediteur || "Message", e.sous_titre || "SMS");
    ctx.font = `500 ${px(33)}px ${F}`;
    const ls = wrap(ctx, e.texte, W - px(200));
    const bh = px(60) + ls.length * px(46) + (e.lien ? px(60) : 0);
    rr(ctx, px(40), px(260), W - px(120), bh, px(38)); ctx.fillStyle = "#222D44"; ctx.fill();
    ctx.fillStyle = "#E8ECF4"; ls.forEach((l, i) => ctx.fillText(l, px(76), px(322) + i * px(46)));
    if (e.lien) {
      const ly = px(322) + ls.length * px(46) + px(10);
      ctx.fillStyle = "#7DBBFF"; ctx.font = `600 ${px(32)}px ${F}`; ctx.fillText(e.lien, px(76), ly);
      const lw = ctx.measureText(e.lien).width; ctx.fillRect(px(76), ly + px(8), lw, px(3));
      HOT.lien = { x: px(76) / W, y: (ly - px(20)) / H, w: lw / W };
      const h = cl((k - (e.surligne_a ?? 0.45)) * 4) * (e.surligne === false ? 0 : 1);
      if (h > 0 && e.surligne !== undefined) {
        ctx.strokeStyle = `rgba(255,77,77,${h})`; ctx.lineWidth = px(6); rr(ctx, px(62), ly - px(44), lw + px(28), px(64), px(18)); ctx.stroke();
        if (e.surligne) { ctx.fillStyle = `rgba(255,77,77,${h})`; ctx.font = `800 ${px(28)}px ${F}`; ctx.fillText(e.surligne, px(76), ly - px(62)); }
      }
    }
    if (e.reponse) {
      const y = px(260) + bh + px(40); ctx.font = `600 ${px(32)}px ${F}`;
      const rl = wrap(ctx, e.reponse, W - px(260)), rh = px(50) + rl.length * px(44);
      const a = eo((k - 0.5) * 4); ctx.globalAlpha = a;
      rr(ctx, W - px(40) - (W - px(200)), y, W - px(200), rh, px(36)); ctx.fillStyle = "#3D8BFF"; ctx.fill();
      ctx.fillStyle = "#fff"; rl.forEach((l, i) => ctx.fillText(l, W - (W - px(200)) - px(10), y + px(56) + i * px(44))); ctx.globalAlpha = 1;
    }
    if (e.bouton) {
      const y = H - px(330); rr(ctx, px(60), y, W - px(120), px(110), px(55)); ctx.fillStyle = e.bouton_couleur || "#FF8A3D"; ctx.fill();
      center(e.bouton, y + px(70), 36, 800); HOT.bouton = { x: 0.5, y: (y + px(55)) / H };
    }
  } else if (ty === "alerte" || ty === "ok") {
    const ok = ty === "ok";
    const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, ok ? "#123A7A" : "#5A1018"); g.addColorStop(1, ok ? "#071226" : "#14050A");
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    const a = eo(k * 3), cy = L ? H * 0.38 : H * 0.36, s = (L ? px(150) : px(200)) * (0.7 + 0.3 * a);
    ctx.globalAlpha = a;
    if (ok) { shield(ctx, W / 2, cy, s); ctx.fillStyle = "#3D8BFF"; ctx.fill(); ctx.strokeStyle = "#fff"; ctx.lineWidth = s * 0.14; ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.beginPath(); ctx.moveTo(W / 2 - s * 0.38, cy + s * 0.04); ctx.lineTo(W / 2 - s * 0.1, cy + s * 0.32); ctx.lineTo(W / 2 + s * 0.42, cy - s * 0.26); ctx.stroke(); }
    else { triangle(ctx, W / 2, cy, s); ctx.fillStyle = "#FF4D4D"; ctx.fill(); ctx.fillStyle = "#fff"; ctx.fillRect(W / 2 - s * 0.07, cy - s * 0.45, s * 0.14, s * 0.62); ctx.beginPath(); ctx.arc(W / 2, cy + s * 0.43, s * 0.09, 0, 7); ctx.fill(); }
    ctx.globalAlpha = 1;
    center(e.titre || (ok ? "Tout va bien" : "Attention"), cy + s + px(110), 46, 900);
    ctx.font = `600 ${px(32)}px ${F}`; wrap(ctx, e.texte || "", W - px(140)).slice(0, 3).forEach((l, i) => center(l, cy + s + px(170) + i * px(44), 32, 600, "#DCE6F5"));
  } else if (ty === "liste") {
    header(e.titre || "", e.sous_titre);
    (e.items || []).slice(0, 7).forEach((it, i) => {
      const a = eo((k - 0.08 - i * 0.07) * 5), y = px(250) + i * px(150);
      ctx.globalAlpha = a; rr(ctx, px(36), y + (1 - a) * px(30), W - px(72), px(124), px(30)); ctx.fillStyle = it.alerte ? "rgba(255,77,77,0.18)" : "#1A2335"; ctx.fill();
      ctx.fillStyle = "#fff"; ctx.font = `700 ${px(32)}px ${F}`; ctx.fillText(it.label || "", px(76), y + px(74) + (1 - a) * px(30));
      if (it.valeur) { ctx.textAlign = "right"; ctx.fillStyle = it.alerte ? "#FF7A7A" : "#7DBBFF"; ctx.fillText(it.valeur, W - px(76), y + px(74)); ctx.textAlign = "left"; }
      if (it.coche) { const c = cl((k - 0.5 - i * 0.08) * 5); ctx.strokeStyle = "#3D8BFF"; ctx.lineWidth = px(7); ctx.beginPath(); ctx.moveTo(W - px(130), y + px(62)); ctx.lineTo(W - px(110), y + px(62) + px(20) * c); ctx.lineTo(W - px(110) + px(36) * c, y + px(82) - px(44) * c); ctx.stroke(); }
      ctx.globalAlpha = 1;
    });
  } else if (ty === "jauge") {
    header(e.titre || "", e.sous_titre);
    const v = cl((e.valeur ?? 80) / 100) * eo(k * 1.6), y = px(520);
    center(`${Math.round(v * 100)} %`, y - px(60), 120, 300);
    rr(ctx, px(70), y, W - px(140), px(60), px(30)); ctx.fillStyle = "#1A2335"; ctx.fill();
    rr(ctx, px(70), y, (W - px(140)) * Math.max(0.02, v), px(60), px(30)); ctx.fillStyle = v > 0.85 ? "#FF4D4D" : "#3D8BFF"; ctx.fill();
    center(e.label || "", y + px(140), 34, 600, "#C9D3E6");
  } else if (ty === "wifi") {
    header("Wi-Fi", "Réseaux disponibles");
    (e.reseaux || []).slice(0, 5).forEach((r, i) => {
      const a = eo((k - 0.05 - i * 0.08) * 5), y = px(280) + i * px(205);
      ctx.globalAlpha = a; rr(ctx, px(30), y, W - px(60), px(176), px(34)); ctx.fillStyle = r.alerte ? "rgba(255,77,77,0.22)" : "#1A2335"; ctx.fill();
      if (r.alerte) { ctx.strokeStyle = "#FF7A7A"; ctx.lineWidth = px(4); rr(ctx, px(30), y, W - px(60), px(176), px(34)); ctx.stroke(); }
      ctx.strokeStyle = r.alerte ? "#FF7A7A" : "#7DBBFF"; ctx.lineWidth = px(9); ctx.lineCap = "round";
      for (let j = 0; j < 3; j++) { ctx.beginPath(); ctx.arc(px(105), y + px(120), px(18 + j * 20), -Math.PI * 0.78, -Math.PI * 0.22); ctx.stroke(); }
      ctx.fillStyle = "#fff"; ctx.font = `800 ${px(46)}px ${F}`; ctx.fillText(r.nom || "", px(185), y + px(82));
      ctx.fillStyle = r.alerte ? "#FF9A9A" : "#8A94A8"; ctx.font = `600 ${px(32)}px ${F}`; ctx.fillText(r.info || (r.securise ? "Sécurisé" : "Ouvert"), px(185), y + px(130));
      if (r.securise) { const lx = W - px(100), ly = y + px(72); ctx.strokeStyle = "#8A94A8"; ctx.lineWidth = px(6);
        ctx.beginPath(); ctx.arc(lx, ly, px(14), Math.PI, 0); ctx.stroke(); ctx.fillStyle = "#8A94A8"; rr(ctx, lx - px(22), ly, px(44), px(34), px(6)); ctx.fill(); }
      ctx.globalAlpha = 1;
    });
  } else if (ty === "cours") {          // appli de marché générique : le prix dégringole en direct
    ctx.fillStyle = flat; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = "#F7931A"; ctx.beginPath(); ctx.arc(px(110), px(150), px(44), 0, 7); ctx.fill();
    ctx.fillStyle = "#fff"; ctx.font = `900 ${px(52)}px ${F}`; ctx.textAlign = "center"; ctx.fillText("B", px(110), px(169)); ctx.textAlign = "left";
    [-9, 5].forEach(dx => { ctx.fillRect(px(110 + dx), px(116), px(5), px(12)); ctx.fillRect(px(110 + dx), px(168), px(5), px(12)); });   // les deux barres du symbole bitcoin
    ctx.fillStyle = "#fff"; ctx.font = `800 ${px(40)}px ${F}`; ctx.fillText(e.titre || "Bitcoin", px(176), px(140));
    ctx.fillStyle = "#8A94A8"; ctx.font = `600 ${px(26)}px ${F}`; ctx.fillText(e.sous_titre || "BTC · USD", px(176), px(182));
    // la chute est déjà entamée à la première image (accroche), puis le prix tremble en descendant
    const a = e.de ?? 52200, b = e.a ?? 41980, q = eo(cl((k + (e.avance ?? 0.1)) / 0.65)), j = q < 1 ? -Math.abs(Math.sin(t * 37)) * 0.004 * (1 - q) : 0;
    const prix = Math.min(a, (a + (b - a) * q) * (1 + j)), pct = ((prix - a) / a) * 100;
    ctx.fillStyle = q > 0.02 ? "#FF5A5A" : "#fff"; ctx.font = `900 ${px(110)}px ${F}`;
    ctx.fillText(Math.round(prix).toLocaleString("fr-FR").replace(/ | /g, " ") + " $", px(60), px(390));
    const lab = (pct < 0 ? "−" : "") + Math.abs(pct).toFixed(1).replace(".", ",") + " %";
    ctx.font = `900 ${px(44)}px ${F}`; const lw = ctx.measureText(lab).width + px(60);
    rr(ctx, px(60), px(436), lw, px(76), px(38)); ctx.fillStyle = "rgba(255,77,77,0.2)"; ctx.fill();
    ctx.fillStyle = "#FF6B6B"; ctx.fillText(lab, px(90), px(490));
    ctx.fillStyle = "#8A94A8"; ctx.font = `600 ${px(30)}px ${F}`; ctx.fillText(e.periode || "en 10 heures", px(80) + lw, px(488));
    // courbe : quelques soubresauts puis la chute, tracée au fil du prix
    const gx = px(40), gw = W - px(80), gy = px(640), gh = px(560), n = 60;
    const pts = Array.from({ length: n + 1 }, (_, i) => { const f = i / n, base = f < 0.18 ? 0.06 * Math.sin(f * 40) : (f - 0.18) / 0.82;
      return [gx + gw * f, gy + gh * (0.08 + 0.84 * Math.min(1, Math.max(0, base * (1 + 0.12 * Math.sin(i * 1.9)) + 0.03 * Math.sin(i * 2.7))))]; });
    const m = Math.max(1, Math.round(n * q));
    const gr = ctx.createLinearGradient(0, gy, 0, gy + gh); gr.addColorStop(0, "rgba(255,77,77,0.35)"); gr.addColorStop(1, "rgba(255,77,77,0)");
    ctx.beginPath(); ctx.moveTo(pts[0][0], gy + gh); for (let i = 0; i <= m; i++) ctx.lineTo(pts[i][0], pts[i][1]); ctx.lineTo(pts[m][0], gy + gh); ctx.closePath(); ctx.fillStyle = gr; ctx.fill();
    ctx.beginPath(); for (let i = 0; i <= m; i++) i ? ctx.lineTo(pts[i][0], pts[i][1]) : ctx.moveTo(pts[i][0], pts[i][1]);
    ctx.strokeStyle = "#FF4D4D"; ctx.lineWidth = px(9); ctx.lineJoin = "round"; ctx.lineCap = "round"; ctx.stroke();
    ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(pts[m][0], pts[m][1], px(13), 0, 7); ctx.fill();
    ctx.fillStyle = "#5C6780"; ctx.font = `600 ${px(26)}px ${F}`; (e.heures || []).forEach((h, i, arr) => { ctx.textAlign = i === 0 ? "left" : i === arr.length - 1 ? "right" : "center"; ctx.fillText(h, gx + gw * i / Math.max(1, arr.length - 1), gy + gh + px(56)); }); ctx.textAlign = "left";
    // plus haut / plus bas de la période (cartes neutres, sans bouton d'achat ou de vente)
    const fmt = v => Math.round(v).toLocaleString("fr-FR").replace(/ | /g, " ") + " $";
    [["Plus haut", fmt(a), "#C9D3E6"], ["Plus bas", q > 0.98 ? fmt(b) : "…", "#FF7A7A"]].forEach(([s, v, c], i) => { const x = px(40) + i * (W / 2 - px(20)); rr(ctx, x, H - px(260), W / 2 - px(60), px(150), px(36)); ctx.fillStyle = "#1A2335"; ctx.fill();
      ctx.fillStyle = "#8A94A8"; ctx.font = `600 ${px(28)}px ${F}`; ctx.fillText(s, x + px(30), H - px(205)); ctx.fillStyle = c; ctx.font = `800 ${px(40)}px ${F}`; ctx.fillText(v, x + px(30), H - px(145)); });
  } else if (ty === "appel") {
    ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
    center("Appel entrant", px(260), 30, 600, "#C9D3E6"); center(e.nom || "Inconnu", px(360), 56, 800); center(e.numero || "", px(420), 32, 500, "#C9D3E6");
    const p = 1 + 0.08 * Math.sin(t * 6);
    ctx.fillStyle = "#FF4D4D"; ctx.beginPath(); ctx.arc(px(200), H - px(260), px(70), 0, 7); ctx.fill();
    ctx.fillStyle = "#22C55E"; ctx.beginPath(); ctx.arc(W - px(200), H - px(260), px(70) * p, 0, 7); ctx.fill();
  }
  ctx.restore();
}
