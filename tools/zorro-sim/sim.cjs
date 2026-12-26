// simulador: corre TRAMA + ZOR reales del index.html con montaña y física de mentira (no hay navegador). node tools/zorro-sim/sim.cjs (las 5 partes) · mias.cjs (tus misiones) · bordes.cjs (fallar, saltar, partidas guardadas)
const fs = require('fs'), src = fs.readFileSync(process.env.IDX || require('path').join(__dirname, '../../index.html'), 'utf8');
const cutS = (a, b) => { const i = src.indexOf(a), j = src.indexOf(b, i); if (i < 0 || j < 0) throw new Error('no encuentro ' + a); return src.slice(i, j); };
const code = cutS('  const TRAMA = (() => {', '  window.__zor = ZOR;') + '\n window.__zor = ZOR; return {TRAMA, ZOR};';
const nada = () => new Proxy(function () {}, { get: (t, k) => k === Symbol.toPrimitive ? () => 0 : k === Symbol.iterator ? function* () {} : k in t ? t[k] : (t[k] = nada()), set: (t, k, v) => (t[k] = v, true), apply: () => nada(), construct: () => nada() });
class V { constructor() { this.x = this.y = this.z = 0; } set(x, y, z) { this.x = x; this.y = y; this.z = z; return this; } setScalar(s) { return this.set(s, s, s); } multiplyScalar(s) { this.x *= s; return this; } copy(o) { return this.set(o.x, o.y, o.z); } }
class O { constructor() { this.position = new V(); this.rotation = new V(); this.scale = new V().setScalar(1); this.children = []; this.visible = true; this.userData = {}; this.material = nada(); this.geometry = nada(); } add(...a) { for (const o of a) { this.children.push(o); o.parent = this; } } remove(o) { const i = this.children.indexOf(o); if (i >= 0) this.children.splice(i, 1); o.parent = null; } traverse(f) { f(this); this.children.forEach(c => c.traverse && c.traverse(f)); } }
const THREE = new Proxy({ Group: O, Mesh: O, Object3D: O }, { get: (t, k) => t[k] || class { constructor() { return nada(); } } });
const el = () => { const e = { get firstChild() { return this._f || (this._f = el()); }, style: {}, dataset: {}, listeners: {}, classList: { s: new Set(), add(c) { this.s.add(c); }, remove(c) { this.s.delete(c); }, toggle(c, b) { b ? this.s.add(c) : this.s.delete(c); }, contains(c) { return this.s.has(c); } }, appendChild() {}, append() {}, addEventListener(k, f) { this.listeners[k] = f; }, querySelector: () => el(), querySelectorAll: () => [], blur() {}, getContext: () => nada(), click() { this.listeners.click && this.listeners.click(); }, setAttribute() {}, innerHTML: '', textContent: '' }; return e; };
let T = 0; const timers = []; const setTimeout_ = (f, ms) => { timers.push({ t: T + (ms || 0) / 1000, f }); }, G = {};
const dH = (x, z) => 1000 + z * 0.3;   // baja hacia -z
const mkrun = (n, x0, z0, len) => { const r = { n, xs: [], zs: [], tx: [], tz: [], cum: [], ys: [], hws: [], N: Math.round(len / 5) }; for (let i = 0; i <= r.N; i++) { const s = i * 5; r.xs.push(x0 + Math.sin(s / 90) * 14); r.zs.push(z0 - s); r.cum.push(s); r.hws.push(13); } for (let i = 0; i <= r.N; i++) { const a = Math.max(0, i - 1), b = Math.min(r.N, i + 1), dx = r.xs[b] - r.xs[a], dz = r.zs[b] - r.zs[a], l = Math.hypot(dx, dz); r.tx.push(dx / l); r.tz.push(dz / l); r.ys.push(dH(r.xs[i], r.zs[i])); } let c = 0; r.cum = r.xs.map((x, i) => i ? (c += Math.hypot(x - r.xs[i - 1], r.zs[i] - r.zs[i - 1])) : 0); r.tot = r.cum[r.N]; return r; };
const p = { x: 0, z: 0, h: 0, v: 0, fallT: 0, air: false, yy: 0, vy: 0, flip: 0, flipV: 0, ramp: 0, jumpReq: 0 };
const kick = { x: 900, z: -900, ux: 0, uz: -1, h: 2.4, L: 9, w: 4 };
const DOM = { on: true, p, runs: [mkrun('Vals', 0, 0, 2400), mkrun('Retorno Medio', 300, 0, 1300), mkrun('Momia', 600, 0, 1200), mkrun('Cuando', 1200, 500, 1500)], kick: [kick], group: new O(), rec: { trick: 5, jump: 1 }, rw: { a: [] }, trauma: 0 };
const PROG = { all: false, d: { sx: 0, ri: {}, cs: {}, ms: {} }, save() {} }, keys = {}, STORY = Array(16).fill(0).map(() => ({}));
const VZ = { q: [], log: [], say(w, t, o) { if (o && o.cut) this.q = []; this.q.push({ w, t, d: Math.max(2.8, 1.2 + t.length * 0.07) }); if (o === undefined || !o.cut) {} this.log.push([+T.toFixed(1), w, t]); if (process.env.V) console.log(String(T.toFixed(1)).padStart(7), w + ':', t); }, drop() { this.q = []; }, convN() { return Math.max(0, this.q.length - 1); }, conv() { return this.q.length > 0; }, tick(dt) { if (this.q[0] && (this.q[0].d -= dt) <= 0) this.q.shift(); } };
const skins = []; const SK = { id: 'nevado' }, skier = new O();
const DEC = { m: {}, set(k, v) { this.m[k] = v; }, is(k, v) { return this.m[k] === v; } };
const CUT = { on: false, S: { pend: [] }, P0: {}, GEST: new Proxy({}, { get: () => () => ({}) }), applyPose() {}, mkTomas: () => ({ g: new O() }), queue() {}, zorroEtapa() {} };
const body = el(), doc = { createElement: el, body, head: el(), getElementById: () => null, addEventListener() {}, querySelector: () => null, documentElement: el() };
const PROLr = mkrun('PL', -500, 0, 1500);
const base = { THREE, DOM, PROG, STORY, keys, VZ, DEC, CUT, skier, document: doc, window: G, paused: false, clamp: (v, a, b) => Math.max(a, Math.min(b, v)), dH, dCell: () => 1, domNearRun: () => null, runKey() {}, PROL: { S: {}, vals: () => DOM.runs[0], mkRoute: () => PROLr, arrows() {} }, applySkin(id) { SK.id = id; skins.push(id); }, get SKIN() { return SK; }, domRec: () => DOM.rec, XPL: { boost(b) { base.B = b; } }, ENDG: { cur: () => R && R.TRAMA.cur() }, LGR: { check() {}, goalRefresh() {} }, setTimeout: setTimeout_, setInterval() {}, addEventListener() {}, console, Math, Object, Array, Number, String, Date, JSON, Set, Map, Symbol, Error, RegExp, isNaN, parseFloat, parseInt, Infinity, NaN, undefined, performance: { now: () => T * 1000 }, snapCam: false, skiActor() {}, emitSpray() {}, WHO: { name: 'Willy' } };
const wr = new Set(), sc = new Proxy(base, { has: (t, k) => typeof k === 'string', get: (t, k) => k === Symbol.unscopables ? undefined : k in t ? t[k] : (wr.add(k), t[k] = nada()), set: (t, k, v) => (t[k] = v, true) });
let R = null; R = new Function('S', 'with(S){' + code + '}')(sc); const { TRAMA, ZOR } = R; const E = ZOR.E;
// física: W acelera, S frena, A/D giran; en la rampa vuela 1,15 s
const D = 1 / 30; let fallas = 0, air = 0;
function paso(ai) {
  T += D; for (let i = timers.length - 1; i >= 0; i--) if (timers[i].t <= T) timers.splice(i, 1)[0].f();
  for (const k in keys) delete keys[k]; ai && ai(); VZ.tick(D); ZOR.tick(D, DOM.p); if (!G.__prolOn) TRAMA.tick(D, DOM.p);
  const q = DOM.p, dt = D * (E.on ? E.k : 1); if (q.fallT > 0) { q.fallT -= dt; q.v = 0; }
  if (!Number.isFinite(q.x + q.z + q.v + q.h)) throw new Error('NaN en ' + E.id + ' ' + JSON.stringify(E.st).slice(0, 200));
  if (q.air) { air -= dt; q.flipV = keys.KeyW ? 7.4 * (sim.flip || 1) : Math.max(0, q.flipV - 28 * dt); q.flip += q.flipV * dt; q.tLand = air; if (air <= 0) { q.air = false; const e = Math.abs(q.flip / (2 * Math.PI) - Math.round(q.flip / (2 * Math.PI))); if (e > 0.2) q.fallT = 2; q.flip = 0; q.flipV = 0; } }
  else if (q.fallT <= 0) { q.v += ((keys.KeyW ? 17 : 9) - q.v) * dt * 0.35; if (keys.KeyS) q.v = Math.max(0, q.v - 11 * dt); q.h += ((keys.KeyD ? 1 : 0) - (keys.KeyA ? 1 : 0)) * 1.5 * dt; const b = q.x * kick.ux + q.z * kick.uz - (kick.x * kick.ux + kick.z * kick.uz); if (Math.abs(q.x - kick.x) < 4 && b > 0 && b < 1 && q.v > 6) { q.air = true; air = 1.15; q.flip = 0; } }
  const st = q.v * dt; q.x += Math.sin(q.h) * st; q.z -= Math.cos(q.h) * st;
}
const sim = { flip: 1 };
const gira = (tx, tz) => { const q = DOM.p, a = Math.atan2(tx - q.x, -(tz - q.z)) - q.h, d = Math.atan2(Math.sin(a), Math.cos(a)); if (d > 0.05) keys.KeyD = 1; else if (d < -0.05) keys.KeyA = 1; };
const cercaR = r => { let b = 0, bd = 1e9; r.xs.forEach((x, i) => { const d = Math.hypot(x - DOM.p.x, r.zs[i] - DOM.p.z); if (d < bd) { bd = d; b = i; } }); return b; };
let osc = 0; const ia = nada_ => () => {   // piloto
  const q = DOM.p, st = E.st; osc++; if (E.pr) { if ((nada_.w = (nada_.w || 0) + D) > (nada_.espera || 0.6) && osc % 6 < 3) keys[E.pr.keys[0]] = 1; return; } if (!E.on || E.end || E.cargando > 0) return;
  if (E.id === 2) { if (q.air) { if (Math.abs(q.flip) < (nada_.malo ? 3 : 5.2)) keys.KeyW = 1; } else keys.KeyW = 1; return; }
  const r = E.id === 4 ? st.R : st.gr && st.fase === 'glaciar' ? st.gr : st.r; if (!r) return; const i = Math.min(r.N, cercaR(r) + 4); let off = 0;
  if (st.fase === 'glaciar') { if (st.gf === 'baja' && E.st.gs - r.cum[cercaR(r)] < 20 && q.v > 4) keys.KeyS = 1; else keys.KeyW = 1; gira(r.xs[i], r.zs[i]); return; }
  const Rv = st.R && st.R.k ? st.R : null; keys.KeyW = 1;
  if (Rv && Rv.st === 'baja' && st.fase === 'caza') { const me = r.cum[cercaR(r)], gap = Rv.s - me, lat = (q.x - r.xs[i - 4]) * -r.tz[i - 4] + (q.z - r.zs[i - 4]) * r.tx[i - 4]; off = Rv.off - Math.sign(Rv.off - lat || 1) * 1.7; if (gap < -3) { delete keys.KeyW; keys.KeyS = 1; } if (nada_.pasa && st.i === 2) { off = -Rv.off; keys.KeyW = 1; delete keys.KeyS; } else if (Math.abs(gap) < 3 && Math.abs(Rv.off - lat) < 2.5) { keys[Rv.off > lat ? 'KeyD' : 'KeyA'] = 1; return; } }
  gira(r.xs[i] - r.tz[i] * off, r.zs[i] + r.tx[i] * off);
};
const ok = (c, m) => { console.log((c ? '  ok    ' : '  FALLA ') + m); if (!c) fallas++; };
function hasta(f, seg, ai) { const t0 = T; while (T - t0 < seg) { paso(ai); if (f()) return T - t0; } return 0; }
const pon = (sx, r, c) => { PROG.d.sx = sx; PROG.d.ri = Object.assign({}, r); PROG.d.cs = Object.assign({}, c); VZ.q = []; VZ.log.length = 0; TRAMA.dbg().HU.st = 'idle'; const f_ = !G.__prolOn && PROG.d.sx; PROG.d.sx = 3; for (let i = 0; i < 900; i++) paso(null); PROG.d.sx = f_; VZ.log.length = 0; VZ.q = []; Object.assign(DOM.p, { x: 0, z: -50, h: 0, v: 3, air: false, fallT: 0 }); DOM.rec.trick = 5; };
const B = { r1: 1, yt: 1, rv: 1, clb: 2, zh1: 1, eu: 1, cn: 1, prm: 1 }, CC = { c2: 1 }, FIN = Object.assign({}, B, { gr: 1, zm: 1, zm0: 1, z1: 1, z2: 1, z3: 1, dor: 1, tl: 1, pl: 1, dia: 4, r2: 1, ins: 1, os: 2, hl: 1 });
const EST = { 1: [7, B, CC], 2: [11, Object.assign({}, B, { z1: 1, gr: 1 }), CC], 3: [13, Object.assign({}, B, { z1: 1, z2: 1, gr: 1, zm: 1, tl: 1 }), CC], 4: [16, FIN, { epi: 1, hel0: 1 }], 5: [16, Object.assign({}, FIN, { z4: 1 }), { epi: 1, hel0: 1 }] };
function parte(n, o) { pon(...EST[n]); const z0 = ZOR.M.zorro, a = hasta(() => E.on, 8, null); ok(!!a, 'parte ' + n + ' parte sola a los ' + a.toFixed(1) + ' s'); const back = Object.assign({}, E.back); DOM.rec.trick = 5; const t = hasta(() => !E.on, 400, ia(o || {}));
  ok(!!t, 'parte ' + n + ' termina en ' + t.toFixed(0) + ' s, con control ' + (ZOR.M.zorro - z0).toFixed(0) + ' s' + (t ? '' : ' · atascada en ' + E.st.fase)); if (!t) { ZOR.finish(); hasta(() => !E.on, 5); }
  ok(PROG.d.ri['z' + n] === 1 && SK.id === 'nevado' && !G.__prolOn && base.B === false && Math.abs(DOM.p.x - back.x) < 12, '   quedas como estabas (traje, lugar, sin modo aparte)'); ok(DOM.rec.trick === 5, '   tus récords no cambian'); return { t, c: ZOR.M.zorro - z0 }; }
module.exports = { setAir: a => { air = a; }, parte, hasta, ia, pon, EST, ok, ZOR, TRAMA, VZ, PROG, DOM, keys, B, CC, FIN, E, sim, paso, wr, gira, cercaR, DEC, base, G, fin: () => { console.log(fallas ? fallas + ' FALLAS' : 'Todo bien'); process.exit(fallas ? 1 : 0); } };
if (require.main === module) { let tot = 0, c = 0; for (const n of [1, 2, 3, 4, 5]) { const r = parte(n, {}); tot += r.t; c += r.c; } console.log('total', tot.toFixed(0), 's · con control', c.toFixed(0), 's'); console.log('segundos', JSON.stringify(ZOR.M)); module.exports.fin(); }
