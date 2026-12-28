const s = require('./sim.cjs'), { ok, pon, hasta, ZOR, TRAMA, PROG, DOM, keys, B, CC, gira, cercaR, VZ, DEC, base } = s, H = TRAMA.dbg(); const G0 = TRAMA.glac();
// 1 huellas
pon(9, Object.assign({}, B, { zh1: undefined }), CC); delete PROG.d.ri.zh1; const R = base.PROL.mkRoute(); { let i = 0; while (R.cum[i] < R.tot * 0.4) i++; Object.assign(DOM.p, { x: R.xs[i], z: R.zs[i], h: 0, v: 0 }); }
let t = hasta(() => PROG.d.ri.zh1, 400, () => { const i = Math.min(R.N, cercaR(R) + 4); if (H.HU.st === 'go' && H.HU.zs - R.cum[cercaR(R)] > 32) keys.KeyW = 1; else if (H.HU.st === 'go' && H.HU.zs - R.cum[cercaR(R)] < 24) keys.KeyS = 1; if (H.HU.st === 'idle') keys.KeyW = 1; gira(R.xs[i], R.zs[i]); });
ok(!!t, 'huellas: ' + t.toFixed(0) + ' s · contados ' + ZOR.M.tu.toFixed(0)); console.log(VZ.log.map(l => l[1] + ': ' + l[2]).join('\n'));
t = hasta(() => s.E.on, 20, null); ok(!!t && s.E.id === 1, 'después de huellas eres Zorro (parte 1) a los ' + t.toFixed(1) + ' s'); ZOR.finish(); hasta(() => !s.E.on, 5);
// 2 mortal
let m0 = ZOR.M.tu; pon(11, Object.assign({}, B, { z1: 1, z2: 1, gr: 1 }), CC); hasta(() => false, 20, null); ok(PROG.d.ri.zm0 && !PROG.d.ri.zm, 'mortal: Zorro pasa y se ríe'); PROG.d.sx = 12; PROG.d.ri.tl = 1; hasta(() => false, 12, null); ok(PROG.d.ri.zm, 'mortal: cierra al avanzar el paso'); console.log(VZ.log.map(l => l[1] + ': ' + l[2]).join('\n'));
// 3 siete
for (const cual of [0, 1]) { m0 = ZOR.M.tu; pon(13, Object.assign({}, B, { z1: 1, z2: 1, z3: 1, gr: 1, zm: 1, tl: 1 }), CC); Object.assign(DOM.p, { x: G0.r.xs[2], z: G0.r.zs[2], h: 0, v: 0 }); let D = null, ch = 0;
  const de = base.document.createElement; let btns = []; base.document.createElement = k => { const e = de(k); if (k === 'button') btns.push(e); return e; };
  t = hasta(() => PROG.d.ri.dor, 200, () => { const st = H.DR.st; if (st === 'go') { D = G0.d; gira(D.x, D.z); const d = Math.hypot(D.x - DOM.p.x, D.z - DOM.p.z); if (d > 30) keys.KeyW = 1; else if (DOM.p.v > 5) keys.KeyS = 1; for (const c of H.DR.cr) { const e = Math.hypot(c.position.x - DOM.p.x, c.position.z - DOM.p.z); if (e < 6 && !DOM.p.air) { DOM.p.air = true; s.setAir(0.9); } } } if (st === 'found') { const b = btns.filter(b => b.onclick || b.listeners.click); if (b.length && ch++ > 60) { const e = b[Math.min(cual, b.length - 1)]; (e.onclick || e.listeners.click)({}); btns = []; } } });
  ok(!!t, 'siete (' + cual + '): ' + t.toFixed(0) + ' s · contados ' + (ZOR.M.tu - m0).toFixed(0) + ' · ' + JSON.stringify(DEC.m) + ' ' + H.DR.st); hasta(() => false, 4, null); console.log(VZ.log.map(l => l[1] + ': ' + l[2]).join('\n')); }
console.log(ZOR.M); s.fin();
