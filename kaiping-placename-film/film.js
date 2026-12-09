// THE FILM — draws frame t. Every visual is a pure function of t, timed from score.js.
(function () {
  const U = globalThis.U, G = globalThis.G, S = globalThis.SCORE, Studio = globalThis.Studio, Shots = globalThis.Shots, A = globalThis.ART;
  const { ev } = S;
  const { clamp, lerp, ease } = U;
  const W = G.W, H = G.H, SAFE = S.SAFE;
  const P = A.P, CAL = A.CAL, SERIF = A.SERIF;
  const CX = W / 2;
  const STAMP_Y = SAFE.y + 360; // where the big calligraphy lands (upper-middle, clear of the platform UI)

  // ---------- scenery shared by several shots ----------
  function dawn(ctx, t, { sunY = 640, tone = 0 } = {}) {
    A.paper(ctx, tone);
    const g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, 'rgba(214,170,120,0.35)'); g.addColorStop(0.5, 'rgba(233,219,187,0)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    A.sun(ctx, 760, sunY, 70);
    A.ridge(ctx, 900, 260, 3, { alpha: 0.18, freq: 0.003 });
    A.ridge(ctx, 1000, 200, 8, { alpha: 0.28 });
    A.mist(ctx, t, 960, 2, 0.55);
    A.ridge(ctx, 1110, 140, 13, { alpha: 0.42, freq: 0.005 });
  }
  function ground(ctx, y, color = '#B79E74') {
    const g = ctx.createLinearGradient(0, y, 0, H);
    g.addColorStop(0, color); g.addColorStop(1, G.tint(color, -0.25));
    ctx.fillStyle = g; ctx.fillRect(0, y, W, H - y);
  }

  // ---------- shots ----------
  function hook(ctx, t, s) {
    dawn(ctx, t);
    ground(ctx, 1240);
    A.stockade(ctx, CX, 1260, 1.15, t);
    A.mist(ctx, t * 1.5, 1250, 5, 0.45);
    // series title until the stamp
    const a = clamp((t - 0.3) / 0.5) * clamp((ev.tun - t) / 0.3);
    if (a > 0) G.text(ctx, '开平 · 地名溯源', CX, SAFE.y + 70, { size: 64, fam: SERIF, weight: 700, color: P.ink, align: 'center', alpha: a, boil: 0.1 });
    A.stamp(ctx, '屯', CX, STAMP_Y - 10, t, ev.tun, { size: 380, seal: '开平' });
  }

  function mapIntro(ctx, t, s) {
    A.mapBase(ctx, t, { county: 0 });
    // the paper unfolds: a fold line sweeping open in the first half second
    const k = ease.outCubic(clamp((t - ev.q) / 0.6));
    if (k < 1) { ctx.fillStyle = P.paperDark; ctx.fillRect(lerp(0, W, k), 0, W, H); }
    // 恩平 glows, then the pin appears to its north-east
    const e = clamp((t - ev.enping0) / 0.4);
    if (e > 0) {
      ctx.save(); ctx.globalAlpha = 0.5 * e;
      const g = ctx.createRadialGradient(170, 1410, 0, 170, 1410, 200); g.addColorStop(0, 'rgba(201,154,59,0.9)'); g.addColorStop(1, 'rgba(201,154,59,0)');
      ctx.fillStyle = g; ctx.fillRect(0, 1200, 400, 420); ctx.restore();
      A.mapArrow(ctx, [[220, 1360], [270, 1130], [330, 930]], clamp((t - ev.enping0 - 0.4) / 0.9), { color: P.redDark, lw: 7 });
    }
    A.mapPoint(ctx, ...A.M.cangcheng, '恩平东北', t, ev.enping0 + 1.3, { size: 52, dy: -46 });
    G.text(ctx, '明 · 万历年间', CX, SAFE.y + 80, { size: 64, fam: CAL, weight: 400, color: P.redDark, align: 'center', alpha: clamp((t - ev.wanli) / 0.4), boil: 0.1 });
  }

  function tunField(ctx, t, s) {
    dawn(ctx, t, { sunY: 560 });
    // the stockade far off on the hill
    A.stockade(ctx, 760, 1010, 0.42, t, { flag: '屯', people: false });
    A.paddies(ctx, 1020, H, t);
    // farmers and a patrol
    A.person(ctx, 210, 1300, 1.15, { pose: 'bend', t, seed: 1 });
    A.person(ctx, 470, 1380, 1.25, { pose: 'bend', t, seed: 2, face: -1 });
    A.person(ctx, 880, 1290, 1.1, { pose: 'bend', t, seed: 3 });
    const walk = (t - ev.tunfield) * 40;
    A.person(ctx, 120 + walk, 1140, 0.8, { pose: 'spear', t, seed: 4 });
    A.person(ctx, 60 + walk, 1145, 0.8, { pose: 'spear', t, seed: 5 });
    A.stamp(ctx, '开平屯', CX, STAMP_Y + 60, t, ev.kpTun, { size: 230, sub: '明 · 万历年间', seal: '屯' });
  }

  function edict(ctx, t, s) {
    A.paper(ctx, -0.08);
    A.ridge(ctx, 1500, 300, 21, { alpha: 0.12 });
    // a scroll unrolling from the centre
    const k = ease.inOutCubic(clamp((t - ev.qing) / 1.0));
    const w = lerp(60, 920, k), h = 1000, y = 420;
    ctx.save();
    ctx.shadowColor = 'rgba(40,30,20,0.35)'; ctx.shadowBlur = 30;
    ctx.fillStyle = '#EFE2C2'; ctx.fillRect(CX - w / 2, y, w, h);
    ctx.restore();
    ctx.fillStyle = '#C9A45E'; ctx.fillRect(CX - w / 2, y + 30, w, 14); ctx.fillRect(CX - w / 2, y + h - 44, w, 14);
    // faint columns of writing
    ctx.save(); ctx.beginPath(); ctx.rect(CX - w / 2, y, w, h); ctx.clip();
    ctx.strokeStyle = 'rgba(60,44,30,0.28)'; ctx.lineWidth = 7; ctx.lineCap = 'round';
    for (let c = 0; c < 14; c++) {
      const x = CX + 380 - c * 58;
      for (let r = 0; r < 12; r++) { if (U.hash(c, r) < 0.18) continue; const yy = y + 90 + r * 70; ctx.beginPath(); ctx.moveTo(x - 14, yy); ctx.lineTo(x + 12 * U.hash(c, r, 1), yy + 30); ctx.stroke(); }
    }
    ctx.restore();
    for (const sx of [-1, 1]) { ctx.fillStyle = '#5A3A22'; ctx.fillRect(CX + sx * w / 2 - 20, y - 30, 40, h + 60); ctx.fillStyle = P.gold; ctx.fillRect(CX + sx * w / 2 - 26, y - 44, 52, 22); ctx.fillRect(CX + sx * w / 2 - 26, y + h + 22, 52, 22); }
    A.stamp(ctx, '顺治六年', CX, 940, t, ev.shunzhi, { size: 190, sub: '清 · 公元 1649 年', subSize: 58, seal: '立县' });
    G.text(ctx, '七十多年后', CX, SAFE.y + 80, { size: 60, fam: CAL, weight: 400, color: P.ink2, align: 'center', alpha: clamp((t - ev.qing) / 0.4) * clamp((ev.shunzhi - t) / 0.3 + 1), boil: 0.1 });
  }

  function piecesMap(ctx, t, s) {
    const merged = clamp((t - ev.merge) / 0.5);
    A.mapBase(ctx, t, { county: 0.25 * merged * 4, labels: { neighbours: false } });
    const names = { xinhui: '新会', xinxing: '新兴', enping: '恩平' };
    for (const p of S.pieces) {
      const def = A.M.pieces[p.id];
      const a = t - p.t;
      if (a < 0) continue;
      const k = ease.outBack(clamp(a / 0.6), 1.4);
      const off = (1 - k) * 700;
      const pts = A.piecePts(def).map(([x, y]) => [x + def.dir[0] * off, y + def.dir[1] * off]);
      G.shape(ctx, pts, { fill: merged > 0 ? G.tint(def.color, 0.15 * (1 - merged)) : def.color, stroke: P.ink2, lw: 4, seed: 30 + def.from, closed: true, alpha: 0.9 });
      const c = pts.reduce((m, q) => [m[0] + q[0] / pts.length, m[1] + q[1] / pts.length], [0, 0]);
      G.text(ctx, names[p.id], c[0], c[1] + 20, { size: 70, fam: CAL, weight: 400, color: P.ink, align: 'center', alpha: clamp(a / 0.3) * (1 - merged), boil: 0.15 });
    }
    if (merged > 0) {
      const f = Math.exp(-(t - ev.merge) * 4);
      G.shape(ctx, A.M.county, { stroke: P.red, lw: 8 + 10 * f, seed: 5, closed: true });
      G.text(ctx, '新县', A.M.centre[0], A.M.centre[1] + 30, { size: 130, fam: CAL, weight: 400, color: P.red, align: 'center', alpha: merged, boil: 0.15 });
    }
    G.text(ctx, '三县各划一块地', CX, SAFE.y + 80, { size: 60, fam: CAL, weight: 400, color: P.ink2, align: 'center', alpha: clamp((t - ev.xinhui) / 0.4), boil: 0.1 });
  }

  function countyTitle(ctx, t, s) {
    A.mapBase(ctx, t, { county: 1, labels: { neighbours: true } });
    A.mapPoint(ctx, ...A.M.cangcheng, '开平屯', t, ev.seat + 0.3, { size: 52, dy: -46 });
    A.stamp(ctx, '开平县', CX, STAMP_Y + 40, t, ev.kpCounty, { size: 240, sub: '县城设在开平屯', seal: '开平' });
  }

  function movesMap(ctx, t, s) {
    A.mapBase(ctx, t, { county: 1 });
    const pts = [['苍城', A.M.cangcheng, ev.twice - 0.2, -46], ['赤坎', A.M.chikan, ev.twice + 0.15, 70], ['三埠', A.M.sanbu, ev.twice + 0.5, -46]];
    pts.forEach(([name, p, t0, dy], i) => A.mapPoint(ctx, p[0], p[1], `${'①②③'[i]} ${name}`, t, t0, { size: 50, dy }));
    G.text(ctx, '县城搬过两次家', CX, SAFE.y + 80, { size: 64, fam: CAL, weight: 400, color: P.redDark, align: 'center', alpha: clamp((t - ev.move) / 0.4), boil: 0.1 });
  }

  function cangcheng(ctx, t, s) {
    dawn(ctx, t, { sunY: 700, tone: -0.02 });
    ground(ctx, 1200, '#A99068');
    A.walledTown(ctx, CX, 980, 1000, 240, t, { label: '苍城' });
    // trees
    for (const [x, y, r] of [[80, 1230, 90], [990, 1240, 100], [180, 1290, 70]]) {
      ctx.fillStyle = 'rgba(60,80,55,0.85)'; ctx.beginPath(); ctx.arc(x, y - r, r, 0, Math.PI * 2); ctx.arc(x + r * 0.6, y - r * 0.6, r * 0.7, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = P.ink2; ctx.fillRect(x - 8, y - r * 0.4, 16, r * 0.5);
    }
    const yearsK = clamp((t - ev.y300) / 1.3);
    const yr = Math.round(lerp(1649, 1949, ease.inOutCubic(yearsK)));
    A.stamp(ctx, '苍城', CX, STAMP_Y, t, ev.cangcheng, { size: 240, sub: yearsK > 0 ? `1649 → ${yr}` : '第一个县城', subSize: 60 });
  }

  function eastMap(ctx, t, s) {
    A.mapBase(ctx, t, { county: 1 });
    A.mapPoint(ctx, ...A.M.cangcheng, '苍城', t, ev.east - 1, { size: 50, dy: -46 });
    const a = S.arrows[0];
    A.mapArrow(ctx, [A.M.cangcheng, [400, 1000], [470, 1080], A.M.chikan], (t - a.t0) / (a.t1 - a.t0));
    G.text(ctx, '往东', 470, 960, { size: 72, fam: CAL, weight: 400, color: P.red, align: 'center', alpha: clamp((t - ev.eastWord) / 0.3), stroke: 'rgba(242,231,204,0.9)', strokeW: 8, boil: 0.1 });
    A.mapPoint(ctx, ...A.M.chikan, '赤坎', t, ev.toChikan, { size: 54, dy: 76 });
    G.text(ctx, '第一次搬家', CX, SAFE.y + 80, { size: 64, fam: CAL, weight: 400, color: P.redDark, align: 'center', alpha: clamp((t - ev.east) / 0.4), boil: 0.1 });
  }

  function chikanScene(ctx, t, s) {
    A.paper(ctx, -0.02);
    A.sun(ctx, 260, 620, 60, 'rgba(200,110,70,0.5)');
    A.ridge(ctx, 960, 220, 31, { alpha: 0.2 });
    // the red earth bank, flushing redder on 「红土」
    const redK = clamp((t - ev.red) / 0.4);
    const bank = G.tint(P.earth, 0.12 - 0.12 * redK);
    ctx.fillStyle = bank;
    ctx.beginPath(); ctx.moveTo(0, 1170); for (let x = 0; x <= W; x += 30) ctx.lineTo(x, 1170 + 14 * U.noise1(x * 0.02, 3)); ctx.lineTo(W, 1300); ctx.lineTo(0, 1300); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = 'rgba(80,30,20,0.35)'; ctx.lineWidth = 2;
    for (let i = 0; i < 30; i++) { const x = U.hash(41, i) * W, y = 1190 + U.hash(42, i) * 90; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + 30, y + 4); ctx.stroke(); }
    A.qilouRow(ctx, -40, 1175, 7, t, { seed: 5, s: 1 });
    A.water(ctx, 1290, H - 1290, t, { seed: 4 });
    A.boat(ctx, 300, 1390, 1.2, t, 1);
    A.boat(ctx, 820, 1470, 0.9, t, 2);
    if (redK > 0) G.text(ctx, '红土', 860, 1255, { size: 62, fam: CAL, weight: 400, color: P.white, align: 'center', alpha: redK, stroke: P.redDark, strokeW: 8, boil: 0.1 });
    // 墈 explained: 「墈，就是土坎」
    const tuK = clamp((t - ev.tu) / 0.3);
    A.stamp(ctx, '赤墈', CX, STAMP_Y, t, ev.kan, { size: 250, sub: tuK > 0 ? '墈 ＝ 土坎' : '赤坎 · 原来的写法', subSize: tuK > 0 ? 70 : 56, seal: '原名' });
  }

  function downMap(ctx, t, s) {
    A.mapBase(ctx, t, { county: 1 });
    A.mapPoint(ctx, ...A.M.cangcheng, '苍城', t, ev.down - 1, { size: 46, dy: -46 });
    A.mapPoint(ctx, ...A.M.chikan, '赤坎', t, ev.down - 1, { size: 50, dy: 76 });
    const a = S.arrows[1];
    A.mapArrow(ctx, [A.M.chikan, [620, 1080], [700, 1098], [780, 1110], A.M.sanbu], (t - a.t0) / (a.t1 - a.t0));
    G.text(ctx, '顺江而下', 690, 1215, { size: 64, fam: CAL, weight: 400, color: P.red, align: 'center', alpha: clamp((t - ev.downWord) / 0.3), stroke: 'rgba(242,231,204,0.9)', strokeW: 8, boil: 0.1 });
    A.mapPoint(ctx, ...A.M.sanbu, '', t, ev.sanbu);
    G.text(ctx, '第二次搬家', CX, SAFE.y + 80, { size: 64, fam: CAL, weight: 400, color: P.redDark, align: 'center', alpha: clamp((t - ev.down) / 0.4), boil: 0.1 });
    A.stamp(ctx, '三埠', CX, STAMP_Y + 20, t, ev.sanbu, { size: 240, sub: '县城迁到这里', seal: '县城' });
  }

  // 三埠 from above: the 潭江 and a tributary cut the town into three
  const RIVER_MAIN = [[-60, 900], [200, 940], [420, 900], [560, 930], [760, 960], [1140, 920]];
  const RIVER_TRIB = [[560, 930], [600, 1080], [540, 1240], [600, 1400], [580, 1600]];
  const REGIONS = [
    { name: '长沙', at: 'changsha', x: 520, y: 790, box: [80, 360, 960, 480] },
    { name: '新昌', at: 'xinchang', x: 270, y: 1240, box: [60, 1000, 440, 480] },
    { name: '荻海', at: 'dihai', x: 830, y: 1240, box: [640, 1020, 380, 460] },
  ];
  function sanbuAerial(ctx, t, s) {
    A.paper(ctx, -0.04);
    ctx.fillStyle = 'rgba(110,139,107,0.22)'; ctx.fillRect(0, 0, W, H);
    // rooftop clusters in each region
    REGIONS.forEach((r, ri) => {
      const lit = clamp((t - ev[r.at]) / 0.3) * clamp((ev[r.at] + 1.2 - t) / 0.5 + 0.35);
      if (lit > 0) { ctx.fillStyle = `rgba(201,154,59,${0.35 * lit})`; ctx.fillRect(...r.box); }
      for (let i = 0; i < 26; i++) {
        const x = r.box[0] + 30 + U.hash(ri, i) * (r.box[2] - 90), y = r.box[1] + 30 + U.hash(ri, i, 1) * (r.box[3] - 80);
        const w = 40 + U.hash(ri, i, 2) * 40, h = 26 + U.hash(ri, i, 3) * 24;
        ctx.fillStyle = U.hash(ri, i, 4) > 0.5 ? '#8E7A63' : '#7A6550'; ctx.fillRect(x, y, w, h);
        ctx.fillStyle = 'rgba(40,30,20,0.35)'; ctx.fillRect(x, y + h * 0.45, w, 3);
      }
    });
    A.riverPath(ctx, RIVER_MAIN, 120, P.waterDark); A.riverPath(ctx, RIVER_MAIN, 90, P.water);
    A.riverPath(ctx, RIVER_TRIB, 70, P.waterDark); A.riverPath(ctx, RIVER_TRIB, 50, P.water);
    // ferries
    for (const [x0, y0, x1, y1, sd] of [[300, 870, 330, 990, 1], [760, 900, 780, 1020, 2], [480, 1150, 640, 1170, 3]]) {
      const u = 0.5 + 0.5 * Math.sin(t * 0.6 + sd * 2);
      A.boat(ctx, lerp(x0, x1, u), lerp(y0, y1, u), 0.35, t, sd);
    }
    G.text(ctx, '潭江', 950, 900, { size: 46, fam: SERIF, weight: 700, color: P.white, align: 'center', stroke: P.waterDark, strokeW: 6, boil: 0.1 });
    for (const r of REGIONS) {
      const a = t - ev[r.at];
      if (a < 0) continue;
      const k = ease.outBack(clamp(a / 0.3), 2);
      ctx.save(); ctx.translate(r.x, r.y); ctx.scale(k, k);
      G.text(ctx, r.name, 0, 0, { size: 110, fam: CAL, weight: 400, color: P.ink, align: 'center', stroke: 'rgba(242,231,204,0.95)', strokeW: 14, boil: 0.15 });
      ctx.restore();
    }
    G.text(ctx, '潭江把三埠一分为三', CX, SAFE.y + 80, { size: 60, fam: CAL, weight: 400, color: P.ink2, align: 'center', alpha: clamp((t - ev.split) / 0.4) * clamp((ev.wuhan - t) / 0.3), boil: 0.1 });
    A.stamp(ctx, '小武汉', CX, STAMP_Y - 70, t, ev.wuhan, { size: 210, sub: '像武汉三镇一样', seal: '三埠' });
  }

  function y1993(ctx, t, s) {
    A.paper(ctx, -0.03);
    // a modern skyline in ink, with the river and a bridge
    for (let i = 0; i < 16; i++) {
      const x = -40 + i * 75, h = 180 + U.hash(i, 77) * 420, w = 60 + U.hash(i, 78) * 40;
      ctx.fillStyle = `rgba(70,62,52,${0.35 + 0.35 * U.hash(i, 79)})`; ctx.fillRect(x, 1180 - h, w, h);
      ctx.fillStyle = 'rgba(242,231,204,0.35)';
      for (let f = 0; f < h / 40 - 1; f++) for (let k = 0; k < 3; k++) if (U.hash(i, f, k) > 0.45) ctx.fillRect(x + 8 + k * (w - 16) / 3, 1180 - h + 16 + f * 40, (w - 16) / 3 - 8, 16);
    }
    A.qilouRow(ctx, -20, 1190, 8, t, { seed: 9, s: 0.7 });
    A.water(ctx, 1190, H - 1190, t, { seed: 7 });
    ctx.strokeStyle = P.ink2; ctx.lineWidth = 10; ctx.beginPath(); ctx.moveTo(0, 1290); ctx.quadraticCurveTo(CX, 1200, W, 1290); ctx.stroke();
    for (let x = 60; x < W; x += 120) { ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(x, 1290 - 90 * Math.sin(Math.PI * x / W) + 10); ctx.lineTo(x, 1380); ctx.stroke(); }
    A.stamp(ctx, '1993', CX, STAMP_Y + 40, t, ev.y1993, { size: 260, sub: t >= ev.city ? '撤县设市' : ' ', subSize: 90 });
  }

  const TOWERS = [[170, 1250, 430, 2], [400, 1210, 520, 3], [640, 1240, 470, 4], [860, 1220, 400, 5], [980, 1300, 330, 6]];
  function towersScene(ctx, t, s, { dim = 0 } = {}) {
    A.paper(ctx, -0.02);
    const g = ctx.createLinearGradient(0, 0, 0, 1200);
    g.addColorStop(0, 'rgba(212,150,110,0.45)'); g.addColorStop(1, 'rgba(233,219,187,0)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, 1200);
    A.sun(ctx, 820, 760, 80, 'rgba(210,110,70,0.55)');
    A.ridge(ctx, 1080, 240, 51, { alpha: 0.2 });
    A.ridge(ctx, 1180, 160, 52, { alpha: 0.32 });
    A.mist(ctx, t, 1150, 9, 0.5);
    // the towers rise one by one on 「一座座」
    TOWERS.forEach(([x, y, h, sd], i) => {
      const t0 = S.towerRise[i];
      const k = t < ev.qiao + 0.01 ? 0 : t >= ev.y2007 ? 1 : ease.outBack(clamp((t - t0) / 0.45), 1.2);
      // a village of low houses at each foot
      for (let j = -1; j <= 1; j++) { ctx.fillStyle = 'rgba(80,70,58,0.8)'; ctx.fillRect(x + j * 70 - 30, y - 50, 60, 50); A.roof(ctx, x + j * 70, y - 50, 90, 26, { color: P.ink2 }); }
      A.diaolou(ctx, x, y, h, { seed: sd, grow: k });
    });
    A.paddies(ctx, 1260, H, t, { seed: 8 });
    if (dim > 0) { ctx.fillStyle = `rgba(30,24,18,${0.45 * dim})`; ctx.fillRect(0, 0, W, H); }
  }
  function qiaoxiang(ctx, t, s) {
    towersScene(ctx, t, s);
    A.stamp(ctx, '侨乡', CX, STAMP_Y - 40, t, ev.qiao + 0.5, { size: 220, sub: '华侨回乡盖碉楼', out: ev.towers - 0.1 });
  }
  function heritage(ctx, t, s) {
    towersScene(ctx, t, s, { dim: 1.6 * clamp((t - ev.y2007) / 0.6) });
    const a = clamp((t - ev.y2007) / 0.3);
    G.text(ctx, '2007', CX, STAMP_Y - 130, { size: 200, fam: CAL, weight: 400, color: P.goldLight, align: 'center', alpha: a, boil: 0.1 });
    A.stamp(ctx, '世界文化遗产', CX, STAMP_Y + 60, t, ev.heritage, { size: 130, color: P.white, sub: '开平碉楼与村落', subSize: 62, subColor: P.goldLight, splash: 'dark' });
  }

  // ---------- recap: four cards ----------
  function card(ctx, x, y, w, h, t, t0, label, drawMini) {
    const a = t - t0;
    if (a < 0) return;
    const k = ease.outBack(clamp(a / 0.35), 1.8);
    ctx.save(); ctx.translate(x + w / 2, y + h / 2); ctx.scale(k, k); ctx.rotate((U.hash(x, y) - 0.5) * 0.06); ctx.translate(-w / 2, -h / 2);
    ctx.shadowColor = 'rgba(40,30,20,0.35)'; ctx.shadowBlur = 24; ctx.fillStyle = P.paperLight; ctx.fillRect(0, 0, w, h); ctx.shadowBlur = 0;
    ctx.strokeStyle = P.ink2; ctx.lineWidth = 3; ctx.strokeRect(10, 10, w - 20, h - 20);
    ctx.save(); ctx.beginPath(); ctx.rect(14, 14, w - 28, h - 110); ctx.clip(); drawMini(ctx, w, h - 110); ctx.restore();
    G.text(ctx, label, w / 2, h - 34, { size: 62, fam: CAL, weight: 400, color: P.redDark, align: 'center', boil: 0.1 });
    ctx.restore();
  }
  function recap(ctx, t, s) {
    A.paper(ctx, -0.05);
    A.ridge(ctx, 1500, 260, 61, { alpha: 0.14 });
    const w = 410, h = 470, x0 = CX - w - 20, x1 = CX + 20, y0 = SAFE.y + 60, y1 = y0 + h + 40;
    card(ctx, x0, y0, w, h, t, ev.r1, '一个屯', (c, cw, ch) => { c.fillStyle = '#E6D3AE'; c.fillRect(0, 0, cw, ch); A.stockade(c, cw / 2, ch - 10, 0.5, t, { flag: '屯', people: false }); });
    card(ctx, x1, y0, w, h, t, ev.r2, '三个县城', (c, cw, ch) => {
      c.fillStyle = '#E6D3AE'; c.fillRect(0, 0, cw, ch);
      ['苍城', '赤坎', '三埠'].forEach((n, i) => { const px = 70 + i * 135, py = 250 - (i % 2) * 40; c.fillStyle = P.red; c.beginPath(); c.arc(px, py, 18, 0, Math.PI * 2); c.fill(); G.text(c, n, px, py - 34, { size: 44, fam: CAL, weight: 400, color: P.ink, align: 'center', boil: 0.1 }); });
      A.mapArrow(c, [[70, 250], [205, 210], [340, 250]], 1, { lw: 6 });
    });
    card(ctx, x0, y1, w, h, t, ev.r3, '三个埠头', (c, cw, ch) => {
      c.fillStyle = 'rgba(110,139,107,0.4)'; c.fillRect(0, 0, cw, ch);
      A.riverPath(c, [[-20, 150], [120, 170], [205, 160], [300, 180], [440, 150]], 46, P.water);
      A.riverPath(c, [[205, 160], [215, 260], [200, 380]], 30, P.water);
      [['长沙', 205, 90], ['新昌', 95, 300], ['荻海', 310, 300]].forEach(([n, x, y]) => G.text(c, n, x, y, { size: 46, fam: CAL, weight: 400, color: P.ink, align: 'center', boil: 0.1 }));
    });
    card(ctx, x1, y1, w, h, t, ev.r4, '上千座碉楼', (c, cw, ch) => {
      c.fillStyle = '#E8CDAA'; c.fillRect(0, 0, cw, ch);
      A.diaolou(c, 110, ch, 250, { seed: 2 }); A.diaolou(c, 220, ch, 310, { seed: 3 }); A.diaolou(c, 320, ch, 230, { seed: 4 });
    });
  }

  function ending(ctx, t, s) {
    A.mapBase(ctx, t, { county: 1 });
    ctx.fillStyle = 'rgba(242,231,204,0.72)'; ctx.fillRect(0, 0, W, H);
    const a = clamp((t - ev.ask) / 0.4);
    G.text(ctx, '你家那边', CX, SAFE.y + 330, { size: 150, fam: CAL, weight: 400, color: P.ink, align: 'center', alpha: a, boil: 0.15 });
    G.text(ctx, '有什么老地名？', CX, SAFE.y + 520, { size: 130, fam: CAL, weight: 400, color: P.ink, align: 'center', alpha: clamp((t - ev.ask - 0.6) / 0.4), boil: 0.15 });
    A.stamp(ctx, '评论区聊聊', CX, SAFE.y + 760, t, ev.comment, { size: 110, color: P.red });
    G.text(ctx, '资料：开平市政府网、维基百科、《嘉庆一统志》', CX, SAFE.y + SAFE.h - 170, { size: 30, fam: SERIF, weight: 400, color: P.ink3, align: 'center', alpha: clamp((t - ev.ask - 1) / 0.5), boil: 0 });
  }

  // ---------- captions: one line at the bottom, keywords in gold ----------
  const keyMask = (text) => {
    const mask = new Array(text.length).fill(false);
    for (const k of S.KEYWORDS) { let i = text.indexOf(k); while (i >= 0) { for (let j = 0; j < k.length; j++) mask[i + j] = true; i = text.indexOf(k, i + 1); } }
    return mask;
  };
  function captions(ctx, t) {
    const c = S.captions.find((x) => t >= x.t - 0.05 && t < x.end + 0.15);
    if (!c) return;
    const chars = [...c.text], mask = keyMask(c.text);
    let size = 62;
    const maxW = SAFE.w - 20;
    const measure = () => G.measure(ctx, c.text, size, SERIF, 700);
    while (measure() > maxW && size > 40) size -= 2;
    const total = measure();
    let x = CX - total / 2;
    const y = SAFE.y + SAFE.h - 50;
    ctx.save();
    ctx.fillStyle = 'rgba(30,22,16,0.42)';
    ctx.fillRect(CX - total / 2 - 26, y - size - 6, total + 52, size + 30);
    ctx.restore();
    chars.forEach((ch, i) => {
      const w = G.measure(ctx, ch, size, SERIF, 700);
      const spoken = c.chars.find((q) => q.i === i);
      const on = !spoken || t >= spoken.t - 0.02;
      G.text(ctx, ch, x, y, { size, fam: SERIF, weight: 700, color: mask[i] ? '#F5C95A' : '#FFF8EA', alpha: on ? 1 : 0.55, stroke: 'rgba(25,18,12,0.85)', strokeW: 7, boil: 0 });
      x += w;
    });
  }

  // ---------- the shot list ----------
  const push = (z) => Shots.push(1, z);
  const film = Shots.film([
    { at: 0, draw: hook, cam: push(1.08) },
    { at: ev.q, draw: mapIntro, in: { type: 'paper', dur: 0.5 }, cam: (s) => ({ x: 0, y: 0, zoom: lerp(1, 1.12, ease.inOutCubic(s.u)), rot: 0 }) },
    { at: ev.tunfield, draw: tunField, in: { type: 'fade', dur: 0.4 }, cam: push(1.06) },
    { at: ev.qing, draw: edict, in: { type: 'paper', dur: 0.5 } },
    { at: ev.xinhui - 0.35, draw: piecesMap, in: { type: 'fade', dur: 0.3 } },
    { at: ev.seat, draw: countyTitle, in: { type: 'fade', dur: 0.3 }, cam: push(1.05) },
    { at: ev.move, draw: movesMap, in: { type: 'fade', dur: 0.3 } },
    { at: ev.cangcheng - 0.35, draw: cangcheng, in: { type: 'fade', dur: 0.35 }, cam: push(1.07) },
    { at: ev.east, draw: eastMap, in: { type: 'paper', dur: 0.5 } },
    { at: ev.chikan, draw: chikanScene, in: { type: 'fade', dur: 0.35 }, cam: push(1.06) },
    { at: ev.down, draw: downMap, in: { type: 'paper', dur: 0.5 } },
    { at: ev.split, draw: sanbuAerial, in: { type: 'fade', dur: 0.4 }, cam: (s) => ({ x: 0, y: 0, zoom: lerp(1.12, 1, ease.outCubic(s.u)), rot: 0 }) },
    { at: ev.y1993 - 0.12, draw: y1993, in: 'cut', cam: push(1.05) },
    { at: ev.qiao, draw: qiaoxiang, in: { type: 'fade', dur: 0.4 } },
    { at: ev.y2007, draw: heritage, in: 'cut', cam: push(1.08) },
    { at: ev.recap, draw: recap, in: { type: 'paper', dur: 0.5 } },
    { at: ev.ask, draw: ending, in: { type: 'fade', dur: 0.4 } },
  ], { end: S.DURATION });

  Studio.film({
    async init() {
      await Studio.loadFont('MaShanZheng', 'assets/fonts/MaShanZheng.woff2', '400');
      await Studio.loadFont('NotoSerifSC', 'assets/fonts/NotoSerifSC-700.woff2', '700');
      await Studio.loadFont('NotoSerifSC', 'assets/fonts/NotoSerifSC-400.woff2', '400');
    },
    draw(ctx, t) {
      film(ctx, t);
      // a stamp flash: a short warm flash on each stamp, so the hit reads in the picture too
      for (const st of S.stamps) {
        const a = t - st.t;
        if (a >= 0 && a < 0.25) { ctx.fillStyle = `rgba(255,244,220,${0.35 * (1 - a / 0.25)})`; ctx.fillRect(0, 0, W, H); }
      }
      captions(ctx, t);
    },
    post: { paper: 0.55, vignette: 0.4, grain: 0.07 },
  });
})();
