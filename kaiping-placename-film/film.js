// THE FILM — draws frame t. Every visual is a pure function of t, timed from score.js.
(function () {
  const U = globalThis.U, G = globalThis.G, S = globalThis.SCORE, Studio = globalThis.Studio, Shots = globalThis.Shots, A = globalThis.ART;
  const { ev } = S;
  const ST = Object.fromEntries(S.stamps.map((x) => [x.id, x.t])); // stamp times (a hair ahead of the transcript where the syllable starts early)
  const { clamp, lerp, ease } = U;
  const W = G.W, H = G.H, SAFE = S.SAFE;
  const P = A.P, CAL = A.CAL, SERIF = A.SERIF;
  const CX = W / 2;
  const STAMP_Y = SAFE.y + 360; // where the big calligraphy lands (upper-middle, clear of the platform UI)

  // ---------- the clay dioramas (rendered in Blender, clay/scenes.py) ----------
  const IMG = {};
  const CLAY = ['hook', 'tunfield', 'edict', 'cangcheng', 'chikan', 'sanbu', 'y1993', 'towers'];
  function bg(ctx, k) {
    ctx.drawImage(IMG[k], 0, 0, W, H);
    // a warm afternoon wash over the sky (the renders come out a little grey up top)
    if (k === 'sanbu') return;
    ctx.save(); ctx.globalCompositeOperation = 'soft-light';
    const g = ctx.createLinearGradient(0, 0, 0, H * 0.6);
    g.addColorStop(0, 'rgba(236,150,80,0.85)'); g.addColorStop(1, 'rgba(250,215,160,0)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H * 0.6); ctx.restore();
  }
  // a cover-fit crop of a diorama into a cw x ch box, centred on (fx, fy) of the image, zoomed z
  function crop(c, k, cw, ch, fx = 0.5, fy = 0.5, z = 1) {
    const img = IMG[k], s = Math.max(cw / img.width, ch / img.height) * z;
    const w = img.width * s, h = img.height * s;
    c.drawImage(img, clamp(cw / 2 - fx * w, cw - w, 0), clamp(ch / 2 - fy * h, ch - h, 0), w, h);
  }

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
    bg(ctx, 'hook');
    // series title until the stamp
    const a = clamp((t - 0.3) / 0.5) * clamp((ev.tun - t) / 0.3);
    if (a > 0) G.text(ctx, '开平 · 地名溯源', CX, SAFE.y + 70, { size: 64, fam: SERIF, weight: 700, color: P.ink, align: 'center', alpha: a, stroke: 'rgba(248,236,212,0.9)', strokeW: 10, boil: 0.1 });
    A.stamp(ctx, '屯', CX, STAMP_Y - 10, t, ST.tun, { size: 380, seal: '开平' });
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
    bg(ctx, 'tunfield');
    A.stamp(ctx, '开平屯', CX, STAMP_Y + 60, t, ST.kpTun, { size: 230, sub: '明 · 万历年间', seal: '屯' });
  }


  function edict(ctx, t, s) {
    bg(ctx, 'edict');
    A.stamp(ctx, '顺治六年', CX, STAMP_Y + 20, t, ST.shunzhi, { size: 190, sub: '清 · 公元 1649 年', subSize: 58, seal: '立县' });
    G.text(ctx, '七十多年后', CX, SAFE.y + 80, { size: 60, fam: CAL, weight: 400, color: P.ink2, align: 'center', alpha: clamp((t - ev.qing) / 0.4) * clamp((ev.shunzhi - t) / 0.3 + 1), stroke: 'rgba(248,236,212,0.9)', strokeW: 10, boil: 0.1 });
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
    A.stamp(ctx, '开平县', CX, STAMP_Y + 40, t, ST.kpCounty, { size: 240, sub: '县城设在开平屯', seal: '开平' });
  }

  function movesMap(ctx, t, s) {
    A.mapBase(ctx, t, { county: 1 });
    const pts = [['苍城', A.M.cangcheng, ev.twice - 0.2, -46], ['赤坎', A.M.chikan, ev.twice + 0.15, 70], ['三埠', A.M.sanbu, ev.twice + 0.5, -46]];
    pts.forEach(([name, p, t0, dy], i) => A.mapPoint(ctx, p[0], p[1], `${'①②③'[i]} ${name}`, t, t0, { size: 50, dy }));
    G.text(ctx, '县城搬过两次家', CX, SAFE.y + 80, { size: 64, fam: CAL, weight: 400, color: P.redDark, align: 'center', alpha: clamp((t - ev.move) / 0.4), boil: 0.1 });
  }

  function cangcheng(ctx, t, s) {
    bg(ctx, 'cangcheng');
    const yearsK = clamp((t - ev.y300) / 1.3);
    const yr = Math.round(lerp(1649, 1949, ease.inOutCubic(yearsK)));
    A.stamp(ctx, '苍城', CX, STAMP_Y, t, ST.cangcheng, { size: 240, sub: yearsK > 0 ? `1649 → ${yr}` : '第一个县城', subSize: 60 });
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
    bg(ctx, 'chikan');
    // 「红土」: the bank flushes redder and gets its label
    const redK = clamp((t - ev.red) / 0.4);
    if (redK > 0) {
      ctx.save(); ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = `rgba(220,120,95,${0.35 * redK})`; ctx.fillRect(0, 1240, W, 330); ctx.restore();
      G.text(ctx, '红土', 830, 1310, { size: 72, fam: CAL, weight: 400, color: P.white, align: 'center', alpha: redK, stroke: P.redDark, strokeW: 9, boil: 0.1 });
    }
    const tuK = clamp((t - ev.tu) / 0.3);
    A.stamp(ctx, '赤墈', CX, STAMP_Y, t, ST.kan, { size: 250, sub: tuK > 0 ? '墈 ＝ 土坎' : '赤坎 · 原来的写法', subSize: tuK > 0 ? 70 : 56, seal: '原名' });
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
    A.stamp(ctx, '三埠', CX, STAMP_Y + 20, t, ST.sanbu, { size: 240, sub: '县城迁到这里', seal: '县城' });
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
    bg(ctx, 'sanbu');
    REGIONS.forEach((r) => {
      const lit = clamp((t - ev[r.at]) / 0.3) * clamp((ev[r.at] + 1.2 - t) / 0.5 + 0.35);
      if (lit > 0) { ctx.fillStyle = `rgba(240,196,90,${0.3 * lit})`; ctx.fillRect(...r.box); }
    });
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
    A.stamp(ctx, '小武汉', CX, STAMP_Y - 70, t, ST.wuhan, { size: 210, sub: '像武汉三镇一样', seal: '三埠' });
  }

  function y1993(ctx, t, s) {
    bg(ctx, 'y1993');
    A.stamp(ctx, '1993', CX, STAMP_Y + 40, t, ST.y1993, { size: 260, sub: t >= ev.city ? '撤县设市' : ' ', subSize: 90 });
  }


  const TOWERS = [[170, 1250, 430, 2], [400, 1210, 520, 3], [640, 1240, 470, 4], [860, 1220, 400, 5], [980, 1300, 330, 6]];
  function towersScene(ctx, t, s, { dim = 0 } = {}) {
    bg(ctx, 'towers');
    // 「一座座」: a warm glow passes over the towers one by one
    S.towerRise.forEach((t0, i) => {
      const k = clamp((t - t0) / 0.25) * clamp((t0 + 0.9 - t) / 0.6);
      if (k <= 0) return;
      const x = [135, 450, 765, 990, 600][i];
      const g = ctx.createRadialGradient(x, 820, 0, x, 820, 280);
      g.addColorStop(0, `rgba(255,225,160,${0.45 * k})`); g.addColorStop(1, 'rgba(255,225,160,0)');
      ctx.fillStyle = g; ctx.fillRect(x - 260, 300, 520, 900);
    });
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
    A.stamp(ctx, '世界文化遗产', CX, STAMP_Y + 60, t, ST.heritage, { size: 130, color: P.white, sub: '开平碉楼与村落', subSize: 62, subColor: P.goldLight, splash: 'dark' });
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
    card(ctx, x0, y0, w, h, t, ev.r1, '一个屯', (c, cw, ch) => crop(c, 'hook', cw, ch, 0.42, 0.55, 1.5));
    card(ctx, x1, y0, w, h, t, ev.r2, '三个县城', (c, cw, ch) => {
      c.fillStyle = '#E6D3AE'; c.fillRect(0, 0, cw, ch);
      ['苍城', '赤坎', '三埠'].forEach((n, i) => { const px = 70 + i * 135, py = 250 - (i % 2) * 40; c.fillStyle = P.red; c.beginPath(); c.arc(px, py, 18, 0, Math.PI * 2); c.fill(); G.text(c, n, px, py - 34, { size: 44, fam: CAL, weight: 400, color: P.ink, align: 'center', boil: 0.1 }); });
      A.mapArrow(c, [[70, 250], [205, 210], [340, 250]], 1, { lw: 6 });
    });
    card(ctx, x0, y1, w, h, t, ev.r3, '三个埠头', (c, cw, ch) => crop(c, 'sanbu', cw, ch, 0.5, 0.52, 1.6));
    card(ctx, x1, y1, w, h, t, ev.r4, '上千座碉楼', (c, cw, ch) => crop(c, 'towers', cw, ch, 0.55, 0.4, 1.5));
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
      for (const k of CLAY) IMG[k] = await Studio.loadImage(`assets/clay/${k}.png`);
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
    post: { paper: 0.22, vignette: 0.35, grain: 0.05 },
  });
})();
