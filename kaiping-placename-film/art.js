// ART — the drawing kit for this film: ink-wash paper, mountains, the old map, and every set piece
// (stockade, paddies, walled town, arcade street, the three-part town, watchtowers, seals).
// Pure functions of their arguments and t. Loaded after engine/video/boot.js, before film.js.
(function () {
  const U = globalThis.U, G = globalThis.G;
  const { clamp, lerp, ease } = U;
  const W = G.W, H = G.H;

  const P = {
    paper: '#E9DBBB', paperLight: '#F2E7CC', paperDark: '#D6C29A',
    ink: '#2E241C', ink2: '#5A4634', ink3: '#8A7258', wash: 'rgba(60,44,30,',
    red: '#A8322A', redDark: '#7E2119', gold: '#C99A3B', goldLight: '#E8C877',
    jade: '#6E8B6B', jadeDark: '#4D6A4E', water: '#8FA4A0', waterDark: '#5F7A78',
    earth: '#A4543A', earthLight: '#C27A56', stone: '#B9B2A2', stoneDark: '#8E8676', white: '#EFE8D8',
  };
  const CAL = '"MaShanZheng", "NotoSerifSC", serif'; // calligraphy (falls back to the serif for glyphs it lacks)
  const SERIF = '"NotoSerifSC", serif';

  // ---------- paper & atmosphere ----------
  function paper(ctx, tone = 0) {
    const g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, G.tint(P.paperLight, tone));
    g.addColorStop(1, G.tint(P.paper, tone - 0.05));
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, W, H);
  }
  function sun(ctx, x, y, r, color = 'rgba(200,120,70,0.55)') {
    const g = ctx.createRadialGradient(x, y, 0, x, y, r * 3);
    g.addColorStop(0, color); g.addColorStop(0.33, color.replace(/[\d.]+\)$/, '0.25)')); g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g; ctx.fillRect(x - r * 3, y - r * 3, r * 6, r * 6);
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fillStyle = color; ctx.fill();
  }
  // a soft ink-wash ridge: darker at the crest, fading downwards
  function ridge(ctx, y0, amp, seed, { color = P.wash, alpha = 0.35, freq = 0.004, x0 = -80, x1 = W + 80, fade = 260 } = {}) {
    const pts = [];
    for (let x = x0; x <= x1; x += 16) {
      const n = U.noise1(x * freq, seed) * 0.6 + U.noise1(x * freq * 2.7, seed + 7) * 0.3 + U.noise1(x * freq * 7, seed + 3) * 0.1;
      pts.push([x, y0 - amp * (0.5 + 0.5 * n)]);
    }
    const top = Math.min(...pts.map((p) => p[1]));
    const g = ctx.createLinearGradient(0, top, 0, y0 + fade);
    g.addColorStop(0, color + alpha + ')'); g.addColorStop(1, color + '0)');
    ctx.beginPath(); ctx.moveTo(x0, y0 + fade);
    for (const p of pts) ctx.lineTo(p[0], p[1]);
    ctx.lineTo(x1, y0 + fade); ctx.closePath();
    ctx.fillStyle = g; ctx.fill();
    ctx.strokeStyle = color + Math.min(0.9, alpha * 1.6) + ')'; ctx.lineWidth = 2.5;
    ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.stroke();
  }
  function mist(ctx, t, y, seed, alpha = 0.5) {
    for (let i = 0; i < 6; i++) {
      const x = ((U.hash(seed, i) * W * 1.6 + t * (12 + 10 * U.hash(seed, i, 2))) % (W * 1.6)) - W * 0.3;
      const yy = y + (U.hash(seed, i, 3) - 0.5) * 120;
      const r = 220 + U.hash(seed, i, 4) * 200;
      const g = ctx.createRadialGradient(x, yy, 0, x, yy, r);
      g.addColorStop(0, `rgba(245,238,222,${alpha})`); g.addColorStop(1, 'rgba(245,238,222,0)');
      ctx.fillStyle = g; ctx.save(); ctx.translate(x, yy); ctx.scale(1, 0.32); ctx.translate(-x, -yy);
      ctx.fillRect(x - r, yy - r, r * 2, r * 2); ctx.restore();
    }
  }
  function water(ctx, y, h, t, { color = P.water, seed = 1 } = {}) {
    const g = ctx.createLinearGradient(0, y, 0, y + h);
    g.addColorStop(0, G.tint(color, 0.12)); g.addColorStop(1, G.tint(color, -0.12));
    ctx.fillStyle = g; ctx.fillRect(0, y, W, h);
    ctx.strokeStyle = 'rgba(240,235,220,0.45)'; ctx.lineWidth = 2;
    for (let i = 0; i < 26; i++) {
      const yy = y + 12 + U.hash(seed, i) * (h - 20);
      const x = ((U.hash(seed, i, 1) * W + t * 18 * (0.5 + U.hash(seed, i, 2))) % (W + 200)) - 100;
      const len = 40 + U.hash(seed, i, 3) * 90;
      ctx.beginPath(); ctx.moveTo(x, yy); ctx.quadraticCurveTo(x + len / 2, yy - 4, x + len, yy); ctx.stroke();
    }
  }

  // ---------- figures ----------
  // a small ink figure in a bamboo hat. pose: 'stand' | 'bend' (farming) | 'spear' (guard)
  function person(ctx, x, y, s, { pose = 'stand', color = P.ink, t = 0, seed = 1, face = 1 } = {}) {
    ctx.save(); ctx.translate(x, y); ctx.scale(s * face, s);
    ctx.fillStyle = color; ctx.strokeStyle = color; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    const bob = Math.sin(t * 3 + seed) * 2;
    if (pose === 'bend') {
      ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(-10, 0); ctx.lineTo(-6, -40); ctx.moveTo(10, 0); ctx.lineTo(4, -40); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-10, -38); ctx.quadraticCurveTo(10, -78, 40, -62 + bob); ctx.lineTo(34, -44); ctx.quadraticCurveTo(10, -50, 8, -36); ctx.closePath(); ctx.fill();
      ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(30, -55 + bob); ctx.lineTo(44, -14 + bob); ctx.stroke(); // arm to the ground
      ctx.beginPath(); ctx.ellipse(48, -66 + bob, 30, 9, -0.35, 0, Math.PI * 2); ctx.fill(); // hat
      ctx.beginPath(); ctx.moveTo(30, -66 + bob); ctx.lineTo(52, -88 + bob); ctx.lineTo(70, -72 + bob); ctx.closePath(); ctx.fill();
    } else {
      ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(-9, 0); ctx.lineTo(-5, -42); ctx.moveTo(9, 0); ctx.lineTo(5, -42); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-16, -38); ctx.lineTo(-12, -92); ctx.lineTo(12, -92); ctx.lineTo(16, -38); ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.arc(0, -104, 11, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.moveTo(-28, -110); ctx.lineTo(0, -132); ctx.lineTo(28, -110); ctx.closePath(); ctx.fill(); // hat
      if (pose === 'spear') {
        ctx.lineWidth = 3.5; ctx.beginPath(); ctx.moveTo(22, 4); ctx.lineTo(22, -170); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(22, -188); ctx.lineTo(15, -168); ctx.lineTo(29, -168); ctx.closePath(); ctx.fill();
        ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(10, -84); ctx.lineTo(22, -70); ctx.stroke();
      } else {
        ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(-12, -86); ctx.lineTo(-20, -50); ctx.moveTo(12, -86); ctx.lineTo(20, -50); ctx.stroke();
      }
    }
    ctx.restore();
  }

  // ---------- architecture ----------
  // curved Chinese eave roof, centred at x, eave line at y
  function roof(ctx, x, y, w, h, { color = P.ink, lift = 0.35 } = {}) {
    ctx.beginPath();
    ctx.moveTo(x - w / 2 - w * 0.08, y - h * lift);
    ctx.quadraticCurveTo(x - w * 0.42, y + h * 0.05, x - w * 0.3, y - h * 0.05);
    ctx.lineTo(x - w * 0.18, y - h);
    ctx.lineTo(x + w * 0.18, y - h);
    ctx.lineTo(x + w * 0.3, y - h * 0.05);
    ctx.quadraticCurveTo(x + w * 0.42, y + h * 0.05, x + w / 2 + w * 0.08, y - h * lift);
    ctx.lineTo(x + w * 0.32, y + h * 0.12);
    ctx.lineTo(x - w * 0.32, y + h * 0.12);
    ctx.closePath();
    ctx.fillStyle = color; ctx.fill();
  }
  function stockade(ctx, cx, base, s, t, { flag = '屯', people = true } = {}) {
    ctx.save(); ctx.translate(cx, base); ctx.scale(s, s);
    // back fence
    for (let i = -11; i <= 11; i++) {
      const x = i * 34, h = 210 + U.hash(i, 3) * 40;
      if (Math.abs(x) < 70) continue;
      G.poly(ctx, [[x - 15, 0], [x - 15, -h], [x, -h - 30], [x + 15, -h], [x + 15, 0]], { fill: i % 2 ? '#7A5B3E' : '#6B4E35', lw: 3, seed: 40 + i, stroke: P.ink });
    }
    // gate towers
    for (const sx of [-1, 1]) {
      const x = sx * 95;
      G.poly(ctx, [[x - 30, 0], [x - 30, -330], [x + 30, -330], [x + 30, 0]], { fill: '#5E432D', lw: 4, seed: 60 + sx, stroke: P.ink });
      G.poly(ctx, [[x - 50, -330], [x - 50, -380], [x + 50, -380], [x + 50, -330]], { fill: '#6F5139', lw: 4, seed: 62 + sx, stroke: P.ink });
      roof(ctx, x, -380, 150, 60, { color: P.ink });
    }
    G.poly(ctx, [[-70, -250], [70, -250], [70, -225], [-70, -225]], { fill: '#4A3524', lw: 3, seed: 66, stroke: P.ink });
    // banner
    const wave = Math.sin(t * 3) * 8;
    ctx.strokeStyle = P.ink; ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(95, -380); ctx.lineTo(95, -560); ctx.stroke();
    G.shape(ctx, [[95, -555], [215, -545 + wave], [222, -460 + wave], [95, -470]], { fill: P.red, lw: 3, seed: 70, stroke: P.redDark });
    if (flag) G.text(ctx, flag, 158, -490 + wave * 0.6, { size: 70, fam: CAL, weight: 400, color: P.white, align: 'center', boil: 0.2 });
    if (people) {
      person(ctx, -150, 0, 1.0, { pose: 'spear', t, seed: 1 });
      person(ctx, 150, 0, 1.0, { pose: 'spear', t, seed: 2, face: -1 });
    }
    ctx.restore();
  }
  function paddies(ctx, y0, y1, t, { seed = 3, tint = P.jade } = {}) {
    // rows of paddies in perspective, with water glints
    const rows = 7;
    for (let r = 0; r < rows; r++) {
      const a = r / rows, b = (r + 1) / rows;
      const ya = lerp(y0, y1, a * a), yb = lerp(y0, y1, b * b);
      const cols = 3 + r;
      for (let c = 0; c < cols; c++) {
        const xa = lerp(-0.2 * W, 1.2 * W, c / cols) + (U.hash(seed, r, c) - 0.5) * 30, xb = lerp(-0.2 * W, 1.2 * W, (c + 1) / cols);
        const green = U.hash(seed, r, c, 1) > 0.35;
        ctx.fillStyle = green ? G.tint(tint, (U.hash(seed, r, c, 2) - 0.5) * 0.2) : G.tint(P.water, 0.1);
        ctx.beginPath(); ctx.moveTo(xa + 4, ya + 3); ctx.lineTo(xb - 4, ya + 3); ctx.lineTo(xb - 4, yb - 3); ctx.lineTo(xa + 4, yb - 3); ctx.closePath(); ctx.fill();
        if (green) {
          ctx.strokeStyle = 'rgba(40,60,40,0.35)'; ctx.lineWidth = 2;
          for (let k = 0; k < 6; k++) { const x = lerp(xa + 10, xb - 10, (k + 0.5) / 6); ctx.beginPath(); ctx.moveTo(x, yb - 6); ctx.lineTo(x + Math.sin(t * 2 + k + r) * 2, ya + 8); ctx.stroke(); }
        }
      }
      ctx.strokeStyle = 'rgba(90,70,50,0.5)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(0, yb); ctx.lineTo(W, yb); ctx.stroke();
    }
  }
  // city wall with a gatehouse, centred at cx, wall top at y
  function walledTown(ctx, cx, y, w, h, t, { label } = {}) {
    // houses behind the wall
    for (let i = 0; i < 9; i++) {
      const x = cx - w / 2 + 60 + i * (w - 120) / 8, hh = 60 + U.hash(i, 9) * 50;
      ctx.fillStyle = G.tint(P.stone, -0.1 * U.hash(i, 2)); ctx.fillRect(x - 45, y - hh, 90, hh);
      roof(ctx, x, y - hh, 130, 34, { color: P.ink2 });
    }
    // wall with merlons
    const g = ctx.createLinearGradient(0, y, 0, y + h);
    g.addColorStop(0, '#8C7F6A'); g.addColorStop(1, '#6A604F');
    ctx.fillStyle = g; ctx.fillRect(cx - w / 2, y, w, h);
    ctx.fillStyle = '#7B705C';
    for (let x = cx - w / 2; x < cx + w / 2; x += 44) ctx.fillRect(x, y - 26, 28, 26);
    ctx.strokeStyle = 'rgba(40,30,20,0.35)'; ctx.lineWidth = 2;
    for (let r = 1; r < 6; r++) { const yy = y + r * h / 6; ctx.beginPath(); ctx.moveTo(cx - w / 2, yy); ctx.lineTo(cx + w / 2, yy); ctx.stroke(); }
    for (let r = 0; r < 6; r++) for (let x = cx - w / 2 + (r % 2) * 40; x < cx + w / 2; x += 80) { ctx.beginPath(); ctx.moveTo(x, y + r * h / 6); ctx.lineTo(x, y + (r + 1) * h / 6); ctx.stroke(); }
    // gate arch
    ctx.fillStyle = '#2B221B';
    ctx.beginPath(); ctx.moveTo(cx - 70, y + h); ctx.lineTo(cx - 70, y + h * 0.45); ctx.arc(cx, y + h * 0.45, 70, Math.PI, 0); ctx.lineTo(cx + 70, y + h); ctx.closePath(); ctx.fill();
    // gatehouse
    ctx.fillStyle = '#9A3B2C'; ctx.fillRect(cx - 150, y - 140, 300, 140);
    ctx.fillStyle = '#6E2A20'; for (let k = -2; k <= 2; k++) ctx.fillRect(cx + k * 60 - 6, y - 140, 12, 140);
    roof(ctx, cx, y - 140, 420, 90, { color: P.ink });
    ctx.fillStyle = '#8F3628'; ctx.fillRect(cx - 110, y - 270, 220, 90);
    roof(ctx, cx, y - 270, 320, 80, { color: P.ink });
    if (label) {
      ctx.fillStyle = '#2E241C'; ctx.fillRect(cx - 70, y + 18, 140, 56);
      G.text(ctx, label, cx, y + 62, { size: 44, fam: CAL, weight: 400, color: P.goldLight, align: 'center', boil: 0.1 });
    }
  }
  // a row of qilou (arcade shophouses) standing on y
  function qilouRow(ctx, x0, y, n, t, { seed = 5, s = 1 } = {}) {
    const cols = ['#D9C49A', '#CDB083', '#E2D2AC', '#C9A77E', '#D8BE93'];
    let x = x0;
    for (let i = 0; i < n; i++) {
      const w = (150 + U.hash(seed, i) * 40) * s, floors = 2 + (U.hash(seed, i, 1) > 0.5 ? 1 : 0), fh = 105 * s;
      const top = y - fh * (floors + 1) - 40 * s;
      ctx.fillStyle = cols[(i + seed) % cols.length]; ctx.fillRect(x, top, w, y - top);
      // parapet gable
      ctx.beginPath(); ctx.moveTo(x, top); ctx.quadraticCurveTo(x + w / 2, top - 70 * s, x + w, top); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = P.ink2; ctx.lineWidth = 3; ctx.strokeRect(x, top, w, y - top);
      ctx.beginPath(); ctx.moveTo(x, top); ctx.quadraticCurveTo(x + w / 2, top - 70 * s, x + w, top); ctx.stroke();
      // arcade arches on the ground floor
      ctx.fillStyle = '#3B2E24';
      const aw = w / 2;
      for (let k = 0; k < 2; k++) {
        const ax = x + k * aw + aw * 0.14, awi = aw * 0.72;
        ctx.beginPath(); ctx.moveTo(ax, y); ctx.lineTo(ax, y - fh * 0.6); ctx.arc(ax + awi / 2, y - fh * 0.6, awi / 2, Math.PI, 0); ctx.lineTo(ax + awi, y); ctx.closePath(); ctx.fill();
      }
      // windows on upper floors
      for (let f = 1; f <= floors; f++) for (let k = 0; k < 3; k++) {
        const wx = x + w * (0.18 + k * 0.27), wy = y - fh * f - fh * 0.75;
        ctx.fillStyle = '#5B6E6A'; ctx.fillRect(wx, wy, w * 0.13, fh * 0.55);
        ctx.fillStyle = '#3B2E24'; ctx.beginPath(); ctx.arc(wx + w * 0.065, wy, w * 0.065, Math.PI, 0); ctx.fill();
      }
      x += w;
    }
    return x;
  }
  // one diaolou watchtower, base centre (x, y), height h. grow 0..1 raises it out of the ground
  function diaolou(ctx, x, y, h, { seed = 1, grow = 1, tint = 0 } = {}) {
    if (grow <= 0) return;
    ctx.save();
    ctx.beginPath(); ctx.rect(x - 200, y - h * 1.5, 400, h * 1.5); ctx.clip();
    ctx.translate(0, h * 1.25 * (1 - grow));
    const w = h * 0.3, body = G.tint('#D9D1BE', tint - U.hash(seed) * 0.08), shade = G.tint(body, -0.18);
    // shaft
    ctx.fillStyle = body; ctx.fillRect(x - w / 2, y - h, w, h);
    ctx.fillStyle = shade; ctx.fillRect(x + w * 0.18, y - h, w * 0.32, h);
    // small windows
    ctx.fillStyle = '#2E2A26';
    for (let f = 0; f < 4; f++) for (const k of [-1, 1]) ctx.fillRect(x + k * w * 0.2 - 6, y - h * (0.2 + f * 0.16), 12, 18);
    // overhanging top floor with corner turrets
    const tw = w * 1.35, ty = y - h, th = h * 0.16;
    ctx.fillStyle = G.tint(body, 0.05); ctx.fillRect(x - tw / 2, ty - th, tw, th);
    ctx.fillStyle = '#2E2A26'; for (let k = -1; k <= 1; k++) { ctx.beginPath(); ctx.arc(x + k * tw * 0.3, ty - th * 0.35, 9, Math.PI, 0); ctx.rect(x + k * tw * 0.3 - 9, ty - th * 0.35, 18, 14); ctx.fill(); }
    ctx.fillStyle = shade; ctx.fillRect(x - tw / 2 - 6, ty - 6, tw + 12, 10);
    for (const k of [-1, 1]) { ctx.fillStyle = body; ctx.fillRect(x + k * tw / 2 - 14, ty - th - 10, 28, th + 4); }
    // crown: a dome (seed even) or a pavilion roof (odd)
    if (seed % 2 === 0) {
      ctx.fillStyle = G.tint(body, 0.08); ctx.fillRect(x - w * 0.42, ty - th - 30, w * 0.84, 30);
      ctx.beginPath(); ctx.ellipse(x, ty - th - 30, w * 0.42, w * 0.42, 0, Math.PI, 0); ctx.fill();
      ctx.strokeStyle = shade; ctx.lineWidth = 2; ctx.stroke();
      ctx.fillStyle = P.ink2; ctx.fillRect(x - 2, ty - th - 30 - w * 0.42 - 22, 4, 22);
    } else {
      ctx.fillStyle = G.tint(body, 0.08); ctx.fillRect(x - w * 0.35, ty - th - 34, w * 0.7, 34);
      ctx.fillStyle = '#3A3A36'; for (let k = -1; k <= 1; k += 2) ctx.fillRect(x + k * w * 0.12 - 5, ty - th - 28, 10, 18);
      roof(ctx, x, ty - th - 34, w * 1.0, w * 0.32, { color: '#3B3631' });
    }
    ctx.strokeStyle = 'rgba(40,35,30,0.55)'; ctx.lineWidth = 2.5; ctx.strokeRect(x - w / 2, y - h, w, h);
    ctx.restore();
  }
  function boat(ctx, x, y, s, t, seed = 1) {
    ctx.save(); ctx.translate(x, y + Math.sin(t * 2 + seed) * 3); ctx.scale(s, s);
    ctx.fillStyle = '#4A3526'; ctx.beginPath(); ctx.moveTo(-90, -10); ctx.quadraticCurveTo(0, 30, 90, -14); ctx.lineTo(70, 6); ctx.quadraticCurveTo(0, 24, -70, 4); ctx.closePath(); ctx.fill();
    ctx.fillStyle = '#6B5A3F'; ctx.beginPath(); ctx.moveTo(-40, -6); ctx.quadraticCurveTo(-5, -50, 35, -8); ctx.closePath(); ctx.fill();
    ctx.restore();
  }

  // ---------- the old map ----------
  // positions on the 1080x1920 frame (a schematic, not to scale)
  const M = {
    river: [[-80, 1150], [120, 1120], [300, 1160], [460, 1105], [620, 1080], [780, 1110], [920, 1060], [1160, 1030]],
    cangcheng: [330, 905], chikan: [520, 1112], sanbu: [835, 1093],
    county: [], // filled below: the new county outline around the centre
    centre: [560, 1000],
  };
  for (let i = 0; i < 36; i++) {
    const a = (i / 36) * Math.PI * 2;
    const r = 330 + 60 * U.noise1(i * 0.9, 4) + 25 * U.noise1(i * 3.1, 9);
    M.county.push([M.centre[0] + Math.cos(a) * r * 1.05, M.centre[1] + Math.sin(a) * r * 0.95]);
  }
  // the three pieces: [angle from, angle to] in steps of the outline, with the direction they slide in from
  M.pieces = {
    xinxing: { from: 20, to: 33, dir: [0, -1], color: '#B59A6A' }, // north
    enping: { from: 8, to: 20, dir: [-1, 0.3], color: '#A98D62' }, // west / south-west
    xinhui: { from: 33, to: 44, dir: [1, 0.2], color: '#BDA476' }, // east (wraps)
  };
  function piecePts(p) {
    const pts = [M.centre];
    for (let i = p.from; i <= p.to; i++) pts.push(M.county[i % 36]);
    return pts;
  }
  function riverPath(ctx, pts, w, color) {
    ctx.strokeStyle = color; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length - 1; i++) { const mx = (pts[i][0] + pts[i + 1][0]) / 2, my = (pts[i][1] + pts[i + 1][1]) / 2; ctx.quadraticCurveTo(pts[i][0], pts[i][1], mx, my); }
    const L = pts[pts.length - 1]; ctx.lineTo(L[0], L[1]); ctx.stroke();
  }
  function hillGlyph(ctx, x, y, s, a = 0.6) {
    ctx.strokeStyle = `rgba(70,52,36,${a})`; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(x - 40 * s, y); ctx.quadraticCurveTo(x - 10 * s, y - 50 * s, x, y - 48 * s); ctx.quadraticCurveTo(x + 14 * s, y - 40 * s, x + 44 * s, y); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(x - 10 * s, y - 20 * s); ctx.quadraticCurveTo(x, y - 32 * s, x + 8 * s, y - 18 * s); ctx.stroke();
  }
  function mapBase(ctx, t, { county = 0.25, labels = {} } = {}) {
    // parchment
    paper(ctx, -0.03);
    ctx.fillStyle = 'rgba(120,90,50,0.08)';
    for (let i = 0; i < 40; i++) { const x = U.hash(11, i) * W, y = U.hash(12, i) * H, r = 30 + U.hash(13, i) * 120; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); }
    // frame lines
    ctx.strokeStyle = 'rgba(70,52,36,0.6)'; ctx.lineWidth = 4; ctx.strokeRect(40, 200, W - 80, H - 400);
    ctx.lineWidth = 1.5; ctx.strokeRect(54, 214, W - 108, H - 428);
    // hills
    for (let i = 0; i < 24; i++) {
      const x = 90 + U.hash(21, i) * (W - 180), y = 300 + U.hash(22, i) * (H - 640);
      if (Math.abs(y - 1100) < 110) continue;
      hillGlyph(ctx, x, y, 0.7 + U.hash(23, i) * 0.6, 0.45);
    }
    // county outline
    if (county > 0) {
      G.shape(ctx, M.county, { fill: `rgba(201,154,59,${0.12 * county / 0.25})`, stroke: `rgba(126,33,25,${Math.min(1, county * 2.4)})`, lw: 4, seed: 5, closed: true });
    }
    // the river
    riverPath(ctx, M.river, 30, 'rgba(95,122,120,0.55)');
    riverPath(ctx, M.river, 12, 'rgba(160,185,180,0.6)');
    G.text(ctx, '潭江', 980, 1015, { size: 40, fam: SERIF, weight: 700, color: 'rgba(60,82,80,0.9)', align: 'center', boil: 0.2 });
    // neighbouring county names around the edge
    const edge = (name, x, y, a = 0.7) => G.text(ctx, name, x, y, { size: 46, fam: SERIF, weight: 700, color: `rgba(70,52,36,${a})`, align: 'center', boil: 0.2 });
    if (labels.neighbours !== false) { edge('新兴', 540, 500); edge('恩平', 170, 1320); edge('新会', 950, 760); }
  }
  // a glowing point with a label
  function mapPoint(ctx, x, y, label, t, t0, { color = P.red, size = 50, dx = 0, dy = -40, align = 'center' } = {}) {
    const a = t - t0;
    if (a < 0) return;
    const pop = ease.outBack(clamp(a / 0.3), 2.5);
    const pulseR = 18 + 28 * ((a * 0.9) % 1);
    ctx.save();
    ctx.strokeStyle = `rgba(168,50,42,${0.6 * (1 - ((a * 0.9) % 1))})`; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.arc(x, y, pulseR, 0, Math.PI * 2); ctx.stroke();
    ctx.fillStyle = color; ctx.beginPath(); ctx.arc(x, y, 14 * pop, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = P.goldLight; ctx.beginPath(); ctx.arc(x, y, 6 * pop, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
    if (label) G.text(ctx, label, x + dx, y + dy, { size, fam: CAL, weight: 400, color: P.ink, align, alpha: clamp(a / 0.3), stroke: 'rgba(242,231,204,0.9)', strokeW: 8, boil: 0.2 });
  }
  // an arrow drawn along pts, progress k 0..1, with a moving glow at its head
  function mapArrow(ctx, pts, k, { color = P.red, lw = 10 } = {}) {
    if (k <= 0) return;
    // resample the polyline
    const seg = []; let total = 0;
    for (let i = 1; i < pts.length; i++) { const d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seg.push(d); total += d; }
    const L = total * clamp(k);
    const out = [pts[0]]; let acc = 0, head = pts[0], ang = 0;
    for (let i = 1; i < pts.length; i++) {
      if (acc + seg[i - 1] >= L) { const u = (L - acc) / seg[i - 1]; head = [lerp(pts[i - 1][0], pts[i][0], u), lerp(pts[i - 1][1], pts[i][1], u)]; out.push(head); ang = Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0]); break; }
      acc += seg[i - 1]; out.push(pts[i]); head = pts[i]; ang = Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0]);
    }
    ctx.save();
    ctx.setLineDash([22, 14]); ctx.lineDashOffset = 0;
    ctx.strokeStyle = color; ctx.lineWidth = lw; ctx.lineCap = 'round';
    ctx.beginPath(); out.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.stroke();
    ctx.setLineDash([]);
    ctx.translate(head[0], head[1]); ctx.rotate(ang);
    ctx.fillStyle = color; ctx.beginPath(); ctx.moveTo(26, 0); ctx.lineTo(-14, -20); ctx.lineTo(-6, 0); ctx.lineTo(-14, 20); ctx.closePath(); ctx.fill();
    const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 60); g.addColorStop(0, 'rgba(232,200,119,0.8)'); g.addColorStop(1, 'rgba(232,200,119,0)');
    ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = g; ctx.fillRect(-60, -60, 120, 120);
    ctx.restore();
  }

  // ---------- typography ----------
  // the big calligraphy stamp that presses onto the screen at t0
  function stamp(ctx, text, x, y, t, t0, { size = 260, color = P.ink, sub, subSize = 54, subColor = P.red, seal, out = Infinity, vertical = false, splash = 'light' } = {}) {
    const a = t - t0;
    if (a < 0 || t > out) return;
    const k = clamp(a / 0.14);
    const sc = a < 0.14 ? lerp(1.25, 1, ease.outCubic(k)) : 1 + 0.025 * Math.exp(-(a - 0.14) * 10) * Math.sin((a - 0.14) * 40);
    const fadeOut = out < Infinity ? clamp((out - t) / 0.25) : 1;
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc); ctx.globalAlpha *= fadeOut;
    // ink splash behind
    const g = ctx.createRadialGradient(0, -size * 0.3, 0, 0, -size * 0.3, size * 1.4);
    const sp = splash === 'dark' ? '30,22,16' : '242,231,204';
    g.addColorStop(0, `rgba(${sp},0.85)`); g.addColorStop(0.7, `rgba(${sp},0.45)`); g.addColorStop(1, `rgba(${sp},0)`);
    ctx.fillStyle = g; ctx.fillRect(-size * 2.4, -size * 1.8, size * 4.8, size * 3.2);
    if (vertical) {
      [...text].forEach((c, i) => G.text(ctx, c, 0, i * size * 0.95, { size, fam: CAL, weight: 400, color, align: 'center', boil: 0.15 }));
    } else if (text.includes('墈')) {
      calText(ctx, text, 0, 0, size, color);
    } else {
      G.text(ctx, text, 0, 0, { size, fam: CAL, weight: 400, color, align: 'center', boil: 0.15 });
    }
    if (sub) G.text(ctx, sub, 0, size * 0.45, { size: subSize, fam: SERIF, weight: 700, color: subColor, align: 'center', boil: 0.1 });
    if (seal) {
      const tw = G.measure(ctx, text, size, CAL, 400);
      sealBox(ctx, tw / 2 + 40, -size * 0.75, 86, seal);
    }
    ctx.restore();
  }
  // calligraphy that can write 墈, which no free brush font has: it is composed from 土 (left) + 勘 (right),
  // the way the character is built. Centred on x.
  function calText(ctx, text, x, y, size, color) {
    const cs = [...text], step = size * 0.98;
    let cx = x - (cs.length * step) / 2 + step / 2;
    for (const c of cs) {
      if (c === '墈') {
        ctx.save(); ctx.translate(cx - size * 0.27, y); ctx.scale(0.42, 0.95);
        G.text(ctx, '土', 0, 0, { size, fam: CAL, weight: 400, color, align: 'center', boil: 0.15 }); ctx.restore();
        ctx.save(); ctx.translate(cx + size * 0.17, y); ctx.scale(0.66, 1);
        G.text(ctx, '勘', 0, 0, { size, fam: CAL, weight: 400, color, align: 'center', boil: 0.15 }); ctx.restore();
      } else {
        G.text(ctx, c, cx, y, { size, fam: CAL, weight: 400, color, align: 'center', boil: 0.15 });
      }
      cx += step;
    }
  }
  function sealBox(ctx, x, y, s, text) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(0.05);
    ctx.fillStyle = P.red; ctx.fillRect(0, 0, s, s);
    ctx.strokeStyle = P.white; ctx.lineWidth = 3; ctx.strokeRect(6, 6, s - 12, s - 12);
    const cs = [...text];
    if (cs.length <= 1) G.text(ctx, text, s / 2, s * 0.74, { size: s * 0.62, fam: CAL, weight: 400, color: P.white, align: 'center', boil: 0 });
    else if (cs.length === 2) cs.forEach((c, i) => G.text(ctx, c, s / 2, s * (0.47 + i * 0.4), { size: s * 0.4, fam: CAL, weight: 400, color: P.white, align: 'center', boil: 0 }));
    else cs.slice(0, 4).forEach((c, i) => G.text(ctx, c, s * (0.72 - (i >> 1) * 0.44), s * (0.47 + (i & 1) * 0.4), { size: s * 0.38, fam: CAL, weight: 400, color: P.white, align: 'center', boil: 0 }));
    ctx.restore();
  }

  globalThis.ART = { P, CAL, SERIF, M, paper, sun, ridge, mist, water, person, roof, stockade, paddies, walledTown, qilouRow, diaolou, boat, mapBase, mapPoint, mapArrow, piecePts, riverPath, hillGlyph, stamp, sealBox, calText };
})();
