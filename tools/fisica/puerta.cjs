// Puerta de física (2026-12-20): mide escenarios fijos con el simulador y los compara con docs/fisica-baseline.json (±tolerancia).
// Uso: node tools/fisica/puerta.cjs            → falla (código 1) si algo se movió más de lo permitido
//      node tools/fisica/puerta.cjs --guardar  → escribe la línea base nueva (hazlo solo cuando el cambio de física es a propósito)
// Necesita el servidor (npm run serve) y las dependencias (bash tools/rendimiento/preparar.sh).
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const REPO = path.resolve(__dirname, '../..'), DEPS = process.env.SKI_DEPS || path.join(process.env.HOME, '.cache/ski-bench'), BASE = path.join(REPO, 'docs/fisica-baseline.json');
const SAVE = process.argv.includes('--guardar');
(async () => {
  const b = await chromium.launch(), pg = await b.newPage({ viewport: { width: 640, height: 360 } }), errs = []; pg.on('pageerror', e => errs.push(e.message.slice(0, 160)));
  await pg.route('**/*', async r => { const u = new URL(r.request().url());
    if (u.hostname === 'cdnjs.cloudflare.com' && /three\.min/.test(u.pathname)) return r.fulfill({ path: DEPS + '/three/package/build/three.min.js', contentType: 'text/javascript' });
    if (u.hostname === 'cdn.jsdelivr.net') { let m = u.pathname.match(/three@0\.128\.0\/(.*)/), f = m && DEPS + '/three/package/' + m[1]; if (!f) { m = u.pathname.match(/meshoptimizer@1\.3\.0\/(.*)/); f = m && DEPS + '/mo/package/' + m[1]; } if (f && fs.existsSync(f)) return r.fulfill({ path: f, contentType: 'text/javascript' }); return r.abort(); }
    if (u.hostname === 'localhost') return r.continue(); return r.abort(); });
  await pg.goto('http://localhost:8791/?guest=1&modo=tec&parte=pisada'); await pg.waitForFunction(() => window.__ski && window.__physHook, null, { timeout: 150000 }); await pg.waitForTimeout(2500);
  await pg.waitForFunction(() => window.__prolOn, null, { timeout: 45000 }).then(() => pg.evaluate(() => window.__lg.PROL.end())).catch(() => {});   // el prólogo de Rafa parte solo en una partida nueva y mueve al esquiador
  await pg.evaluate(() => { window.__skiFreeze = true; const h = window.__physHook(); for (const k in h) if (!(k in window.__ski)) window.__ski[k] = h[k]; });
  await pg.evaluate(fs.readFileSync(path.join(__dirname, 'sim.js'), 'utf8') + ';window.SIMSETUP()');
  const sc = [   // [nombre, config, teclas, métrica, tolerancia relativa]
    ['Normal W desde 0, 20 s: velocidad final', { diff: 'normal', along: 0.25, d: 'intermediate', v0: 0, T: 20 }, ['KeyW'], 'vEnd', 0.15],
    ['Experta W desde 10 m/s, 20 s: velocidad final', { diff: 'real', along: 0.25, d: 'intermediate', v0: 10, T: 20 }, ['KeyW'], 'vEnd', 0.15],
    ['Normal A a 36 km/h, 3 s: giro medio (rad/s)', { diff: 'normal', along: 0.25, d: 'intermediate', v0: 10, T: 3 }, ['KeyA'], 'om', 0.2],
    ['Experta A+← a 36 km/h, 3 s: giro medio', { diff: 'real', along: 0.25, d: 'intermediate', v0: 10, T: 3 }, ['KeyA', 'ArrowLeft'], 'om', 0.25],
    ['Normal S desde 50 km/h, 3 s: velocidad final', { diff: 'normal', along: 0.25, d: 'intermediate', v0: 14, T: 3 }, ['KeyS'], 'vEnd', 0.25],
    ['Normal cuña (C) desde 50 km/h, 3 s: velocidad final', { diff: 'normal', along: 0.25, d: 'intermediate', v0: 14, T: 3 }, ['KeyC'], 'vEnd', 0.25],
    ['Normal sin teclas desde 70 km/h, 6 s: velocidad final', { diff: 'normal', along: 0.25, d: 'intermediate', v0: 20, T: 6 }, [], 'vEnd', 0.2],
    ['Pista fácil W 20 s: velocidad final', { diff: 'normal', along: 0.19, d: 'easy', v0: 0, T: 20 }, ['KeyW'], 'vEnd', 0.15],
  ];
  const res = {}; let rnd = 12345; const R = () => (rnd = (rnd * 16807) % 2147483647) / 2147483647;
  for (const [n, cfg, keys, met] of sc) { const o = await pg.evaluate(([cfg, keys]) => { const x = SIM(Object.assign({}, cfg, { keys: () => keys, rec: true })); const a = x.out.filter(e => e.t >= 0.5), om = a.reduce((s, e) => s + Math.abs(e.om), 0) / Math.max(1, a.length); return { vEnd: x.vEnd, om: +om.toFixed(3), fell: x.fell }; }, [cfg, keys]); res[n] = o; }
  let falls = 0; const KS = ['KeyW', 'KeyA', 'KeyD', 'KeyS', 'KeyE', 'ArrowLeft', 'ArrowRight'];
  for (let i = 0; i < 20; i++) { const plan = []; for (let t = 0; t < 8; t++) plan.push(KS.filter(() => R() < 0.3)); const o = await pg.evaluate(([plan]) => { const x = SIM({ diff: 'normal', along: 0.25, d: 'intermediate', v0: 8, T: 8, keys: t => plan[Math.min(plan.length - 1, Math.floor(t))] }); return { fell: x.fell }; }, [plan]); if (o.fell != null) falls++; }
  res['Teclas al azar (20 corridas de 8 s, Normal): caídas'] = { falls };
  const old = fs.existsSync(BASE) ? JSON.parse(fs.readFileSync(BASE, 'utf8')) : null; let fails = 0;
  if (SAVE || !old) { fs.writeFileSync(BASE, JSON.stringify(res, null, 1) + '\n'); console.log('línea base escrita en docs/fisica-baseline.json'); for (const k in res) console.log('  ', k, JSON.stringify(res[k])); await b.close(); return; }
  for (const [n, , , met, tol] of sc) { const a = res[n][met], e = old[n] && old[n][met]; if (e == null) { console.log('  FALLA (sin base) ' + n); fails++; continue; } const d = Math.abs(a - e) / Math.max(Math.abs(e), 0.05); (d > tol ? (fails++, console.log('  FALLA ' + n + ': ' + a + ' vs base ' + e + ' (' + Math.round(d * 100) + ' % > ' + Math.round(tol * 100) + ' %)')) : console.log('  ok    ' + n + ': ' + a + ' (base ' + e + ')')); }
  const fa = res['Teclas al azar (20 corridas de 8 s, Normal): caídas'].falls, fb = old['Teclas al azar (20 corridas de 8 s, Normal): caídas'].falls; (fa > fb + 2 ? (fails++, console.log('  FALLA caídas al azar: ' + fa + ' vs base ' + fb)) : console.log('  ok    caídas al azar: ' + fa + ' (base ' + fb + ')'));
  if (errs.length) { fails++; console.log('  FALLA errores de página: ' + errs.join(' | ')); }
  await b.close(); console.log(fails ? '\n' + fails + ' falla(s) de física' : '\nFísica dentro de lo esperado'); process.exit(fails ? 1 : 0);
})();
