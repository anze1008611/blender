// THE SCORE — the single source of truth for music AND picture.
// The voiceover leads this film: every scene and every stamp is timed from the narration's
// per-character timestamps (vo.js, made by tools/prep_vo.js), so picture, sound effects and
// captions all hang off the same clock.
(function () {
  const node = typeof require !== 'undefined';
  const U = node ? require('./engine/util') : globalThis.U;
  const MU = node ? require('./engine/music') : globalThis.MUSIC;
  const VO = node ? require('./vo') : globalThis.VO;
  const { m, makeClock } = MU;

  const FPS = 30;
  const FORMAT = U.pickFormat('9:16');
  const [W, H] = U.formatSize(FORMAT);
  const SAFE = U.safeArea(W, H);
  const WIDE = W / H > 1.2;
  const STYLE = 'paper';
  const clock = makeClock({ bpm: 72, offset: 0 }); // only for the soft plucked bed under the voice
  const { T, BEAT } = clock;

  // ---------- timing helpers from the narration ----------
  const cap = (key) => {
    const c = VO.captions.find((x) => x.text.includes(key));
    if (!c) throw new Error('no caption contains ' + key);
    return c;
  };
  // time the first character of `sub` is spoken, inside the caption that contains `key`
  const at = (key, sub = key) => {
    const c = cap(key);
    const i = c.text.indexOf(sub);
    const ch = c.chars.find((x) => x.i === i) || c.chars.find((x) => x.i > i);
    return ch.t;
  };

  const ev = {
    tun: at('而是一个', '屯'),
    q: cap('这从何说起').t,
    wanli: cap('明朝万历').t,
    enping0: at('官府在恩平', '恩平'),
    tunfield: cap('设了一处屯').t,
    kpTun: at('取名开平屯', '开平屯'),
    qing: cap('过了七十多年').t,
    shunzhi: at('到了清朝', '顺治'),
    xinhui: at('朝廷从新会', '新会'),
    xinxing: at('新兴、恩平', '新兴'),
    enping: at('新兴、恩平', '恩平'),
    merge: cap('拼成一个新县').t,
    seat: cap('县城就设在').t,
    kpCounty: at('于是叫开平县', '开平县'),
    move: cap('开平的县城').t,
    twice: at('前后搬过两次家', '两次'),
    cangcheng: at('头一个县城在苍城', '苍城'),
    y300: at('一待就是三百年', '三百年'),
    east: cap('新中国成立').t,
    toChikan: at('县城往东', '赤坎'),
    eastWord: at('县城往东', '往东'),
    chikan: cap('赤坎原来写作').t,
    kan: at('赤坎原来写作', '赤墈'),
    tu: at('墈，就是土坎', '土坎'),
    red: at('这一带红土多', '红土'),
    down: cap('没过几年').t,
    downWord: at('没过几年', '下游'),
    sanbu: at('搬到了三埠', '三埠'),
    split: cap('潭江把三埠').t,
    changsha: at('长沙、新昌', '长沙'),
    xinchang: at('长沙、新昌', '新昌'),
    dihai: at('长沙、新昌', '荻海'),
    wuhan: at('所以三埠又叫', '小武汉'),
    y1993: cap('一九九三年').t,
    city: at('开平撤县设市', '撤县设市'),
    qiao: cap('开平还是有名').t,
    huaqiao: at('早年出洋', '华侨'),
    towers: at('回乡盖起了', '一座座'),
    y2007: cap('二零零七年').t,
    heritage: at('列入世界文化遗产', '世界'),
    recap: cap('一个屯').t,
    r1: at('一个屯', '屯'),
    r2: at('一个屯', '三个县城'),
    r3: at('三个埠头', '三个埠头'),
    r4: at('三个埠头', '上千座'),
    ask: cap('你家那边').t,
    comment: at('评论区聊聊', '评论区'),
  };
  const voEnd = VO.captions[VO.captions.length - 1].end;
  const DURATION = Math.ceil((voEnd + 3) * FPS) / FPS;

  // ---------- sections (for levels.js) ----------
  const S = {
    hook: [0, ev.q], tun: [ev.q, ev.qing], county: [ev.qing, ev.move], seats: [ev.move, ev.split],
    sanbu: [ev.split, ev.y1993], modern: [ev.y1993, ev.recap], end: [ev.recap, DURATION],
  };

  // ---------- the stamps: big calligraphy pressed onto the screen on the spoken word ----------
  // each one gets a thud + wood tick in song.js and a pop + ink splash in film.js
  const stamps = [
    { id: 'tun', t: ev.tun - 0.04 }, // the spoken syllable starts 40 ms before its transcript time
    { id: 'kpTun', t: ev.kpTun },
    { id: 'shunzhi', t: ev.shunzhi },
    { id: 'kpCounty', t: ev.kpCounty },
    { id: 'cangcheng', t: ev.cangcheng - 0.03 }, // the spoken syllable starts 30 ms before its transcript time
    { id: 'kan', t: ev.kan - 0.035 }, // the spoken syllable starts 35 ms before its transcript time
    { id: 'sanbu', t: ev.sanbu - 0.025 }, // the spoken syllable starts 25 ms before its transcript time
    { id: 'wuhan', t: ev.wuhan },
    { id: 'y1993', t: ev.y1993 - 0.06 }, // the spoken syllable starts 60 ms before its transcript time
    { id: 'heritage', t: ev.heritage },
  ];
  // map arrows: a pen-scratch while the route draws itself
  const arrows = [
    { id: 'toChikan', t0: ev.eastWord - 0.2, t1: ev.toChikan + 0.3 },
    { id: 'toSanbu', t0: ev.downWord - 0.9, t1: ev.sanbu },
  ];
  // the three county pieces sliding in, each on its name
  const pieces = [{ id: 'xinhui', t: ev.xinhui }, { id: 'xinxing', t: ev.xinxing }, { id: 'enping', t: ev.enping }];
  // watchtowers rising out of the paddies, one by one
  const towerRise = [0, 1, 2, 3, 4].map((i) => ev.towers + i * 0.32);
  // scene changes (a paper rustle each)
  const cuts = [ev.q, ev.tunfield, ev.qing, ev.xinhui - 0.35, ev.seat, ev.move, ev.cangcheng - 0.35, ev.east, ev.chikan, ev.down, ev.split, ev.y1993 - 0.12, ev.qiao, ev.y2007, ev.recap, ev.ask];

  const markers = {};
  for (const s of stamps) markers[s.id] = { t: s.t, sync: 'av' };
  markers.ask = ev.ask;

  // highlighted words in the captions
  const KEYWORDS = ['开平屯', '开平县', '开平', '屯', '万历', '顺治六年', '新会', '新兴', '恩平', '苍城', '三百年', '赤坎', '赤墈', '墈', '土坎', '红土', '潭江', '三埠', '长沙', '新昌', '荻海', '小武汉', '一九九三年', '撤县设市', '侨乡', '碉楼', '二零零七年', '世界文化遗产'];

  // ---------- music bed: D major pentatonic, plucked like a zither, very quiet ----------
  const rng = U.mulberry32(1649);
  const PENTA = ['D4', 'E4', 'F#4', 'A4', 'B4', 'D5', 'E5', 'F#5', 'A5'].map(m);
  const plucks = [];
  const bars = Math.floor(DURATION / clock.BAR);
  for (let b = 0; b < bars; b++) {
    for (let k = 0; k < 4; k++) {
      if (rng() < 0.45) continue;
      const tt = T(b, k) + (rng() < 0.3 ? BEAT / 2 : 0);
      if (tt > DURATION - 2) continue;
      plucks.push({ t: tt, midi: PENTA[Math.floor(rng() * PENTA.length)], v: 0.5 + rng() * 0.5 });
    }
  }
  const drone = [{ t: 0, dur: DURATION, midi: m('D3') }, { t: 0, dur: DURATION, midi: m('A3') }];

  const SCORE = { FPS, FORMAT, W, H, SAFE, WIDE, STYLE, DURATION, clock, T, BEAT, S, m, ev, VO, captions: VO.captions, stamps, arrows, pieces, towerRise, cuts, markers, KEYWORDS, plucks, drone, voEnd };
  if (node) module.exports = SCORE; else globalThis.SCORE = SCORE;
})();
