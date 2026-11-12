(() => {
const S = window.__ski, D = S.DOM, p = D.p, dH = S.dH, K = S.keys;
window.__audit = function (N, seed, mode, only) {
  let rs = seed; const rnd = () => { rs = (rs * 1664525 + 1013904223) % 4294967296; return rs / 4294967296; };
  const res = {};
  const add = (k, cl, pos) => { const r = res[k] || (res[k] = { n: 0, pen: 0, penAfter: 0, min: 9, minAfter: 9, who: '', at: null, ik: 0 }); r.n++; if (cl.min < -0.01) r.pen++; if (cl.after < -0.01) r.penAfter++;
    if (cl.min < r.min) { r.min = +cl.min.toFixed(3); r.who = cl.who; r.at = pos; } if (cl.after < r.minAfter) { r.minAfter = +cl.after.toFixed(3); r.whoAfter = cl.whoAfter; } r.ik += cl.ik || 0; };
  for (let i = 0; i < N; i++) {
    const run = D.runs[Math.floor(rnd() * D.runs.length)]; const j = Math.floor(rnd() * (run.N - 2));
    const off = mode === 'off' ? (25 + rnd() * 120) * (rnd() < 0.5 ? -1 : 1) : (rnd() - 0.5) * run.hw;
    const x = run.xs[j] + run.tz[j] * off, z = run.zs[j] - run.tx[j] * off;
    const gx = (dH(x + 1, z) - dH(x - 1, z)) / 2, gz = (dH(x, z + 1) - dH(x, z - 1)) / 2; const hdn = Math.atan2(-gx, gz);
    const pos = [Math.round(x), Math.round(z), +Math.hypot(gx, gz).toFixed(2)];
    const base = (v, hOff) => { Object.assign(p, { x, z, h: hdn + hOff, v, air: false, vy: 0, yy: dH(x, z), fallT: 0, lean: 0, pivot: 0, wedge: 0, skid: 0, tuck: 0, spin: 0, jumpReq: 0, sink: 0 }); for (const k of ['KeyW', 'KeyA', 'KeyD', 'KeyS', 'KeyQ', 'Space']) K[k] = false; };
    const run3 = (tag, n) => { if (only && !only.includes(tag)) return; for (let s = 0; s < n; s++) { S.domainStep(0.03); const f=S.domClear(p.fallT>0||p.air?0:(p.sink||0), Math.min(1,Math.hypot((dH(p.x+1,p.z)-dH(p.x-1,p.z))/2,(dH(p.x,p.z+1)-dH(p.x,p.z-1))/2)), false); const cl=Object.assign({},D.cl,{after:f.min,whoAfter:f.who}); add(tag, cl, pos); } };
    base(14, 0); run3('ski', 3);
    base(20, 0); K.KeyW = true; run3('tuck', 6);
    base(12, 0.9); K.KeyD = true; run3('turnR', 8); K.KeyD = false;
    base(12, -0.9); K.KeyA = true; run3('turnL', 8); K.KeyA = false;
    base(10, 1.4); K.KeyS = true; run3('skid', 8); K.KeyS = false;
    base(14, 0.4); p.fallT = 2.8; run3('fall', 55);
    base(6, 2.5); p.fallT = 2.8; run3('fallCross', 55);
    base(14, 0); p.air = true; p.yy = dH(x, z) + 0.6; p.vy = -2; run3('air', 6);
    base(14, 0); p.air = true; p.yy = dH(x, z) + 0.3; p.vy = -1; p.spin = 1.5; K.KeyD = true; run3('airSpin', 4); K.KeyD = false;
  }
  return res;
};
return 'audit ready';
})()
