// THE SONG — voiceover + a quiet plucked bed + sound effects, all from score.js -> out/music.wav
//   node song.js            (STEMS=1 writes out/stem-*.wav, LUFS=-14 masters to that loudness)
const path = require('path');
const { SR, Bus, reverb } = require('./engine/audio/dsp');
const I = require('./engine/audio/instruments');
const MIX = require('./engine/audio/mix');
const sc = require('./score');
const { DURATION, ev } = sc;

const N = Math.ceil(DURATION * SR);
const bus = () => new Bus(N);
const keys = bus(), pad = bus(), fx = bus(), hits = bus(), verb = bus();

// ---------- the narration (already sped up and offset by tools/prep_vo.js) ----------
const voice = MIX.loadAudio(path.join(__dirname, 'assets/vo.wav'), { at: 0, gain: 1, length: DURATION });

// ---------- plucked bed: a zither-like Karplus-Strong string on the pentatonic ----------
for (const n of sc.plucks) {
  if (n.t > sc.voEnd + 1.5) continue;
  const g = I.guitar(n.midi, 2.2, { bright: 0.55, sustain: 0.5, seed: Math.round(n.t * 100) });
  const pan = ((n.midi % 7) / 7 - 0.5) * 0.8;
  keys.addMono(g, n.t, 0.22 * n.v, pan);
  verb.addMono(g, n.t, 0.12 * n.v);
}
// a final cadence after the last word
[['D4', 0], ['A4', 0.35], ['D5', 0.7], ['F#5', 1.05]].forEach(([nn, d]) => {
  const g = I.guitar(sc.m(nn), 3, { bright: 0.6, sustain: 0.7, seed: 7 });
  keys.addMono(g, sc.voEnd + 0.4 + d, 0.3); verb.addMono(g, sc.voEnd + 0.4 + d, 0.18);
});
for (const d of sc.drone) {
  const { L, R } = I.padNote(d.midi, d.dur, { cutoff: 700, attack: 3, release: 3 });
  pad.addStereo(L, R, d.t, 0.05);
}

// ---------- effects, each tied to an event in the score ----------
for (const s of sc.stamps) {
  hits.addMono(I.thud(70, 0.12), s.t, 0.55);
  hits.addMono(I.woodTick(0.8), s.t, 0.35);
  verb.addMono(I.woodTick(0.8), s.t, 0.15);
}
for (const t of sc.cuts) fx.addMono(I.paperFwip(0.8 + (Math.round(t * 10) % 3) * 0.1, Math.round(t * 10)), t - 0.05, 0.22);
for (const a of sc.arrows) fx.addMono(I.scribble(a.t1 - a.t0, Math.round(a.t0 * 7)), a.t0, 0.18);
for (const p of sc.pieces) fx.addMono(I.noiseSweep(0.35, 900, 300, { q: 0.8, pink: true }), p.t - 0.05, 0.16);
fx.addMono(I.bell(392, 1.6), ev.merge, 0.12); // the county snaps together
for (const t of sc.towerRise) hits.addMono(I.tom(90, 0.25), t, 0.3);
fx.addMono(I.bell(587, 2.5), ev.heritage + 0.02, 0.1);

// ---------- mix ----------
const stems = { voice, keys, pad, fx, hits, verb: reverb(verb, { room: 0.8, damp: 0.4 }) };
MIX.duck([keys, pad], voice, { depth: 0.55, attack: 0.05, release: 0.5 });
const GAIN = { voice: 1.0, keys: 14, pad: 3, fx: 0.9, hits: 0.6, verb: 2.5 };
const out = path.join(__dirname, 'out');
const mix = MIX.mixdown(stems, GAIN, { stemDir: process.env.STEMS ? out : null });
MIX.highpass(mix, 40);
MIX.fadeOut(mix, DURATION - 1.6, DURATION);
const M = MIX.master(mix, parseFloat(process.env.DRIVE || '0.8'), undefined, { lufs: process.env.LUFS ? parseFloat(process.env.LUFS) : -14 });
MIX.writeWav(path.join(out, 'music.wav'), mix);
console.log(`wrote out/music.wav (${DURATION.toFixed(2)}s${M.lufs !== undefined ? `, ${M.lufs.toFixed(1)} LUFS at drive ${M.drive.toFixed(2)}` : ''})`);
