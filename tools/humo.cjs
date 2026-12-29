// Prueba de humo: abre el juego (pista suelta y dominio), avanza la simulación y falla si hay errores de JS o el guardado no se recupera.
// Uso: tools/rendimiento/preparar.sh (una vez) y luego: node tools/humo.cjs   (~1-2 min en la nube; sale con código 1 si algo falla)
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const REPO = path.resolve(__dirname, '..'), DEPS = process.env.SKI_DEPS || path.join(process.env.HOME, '.cache/ski-bench');
const mime = { '.js': 'text/javascript', '.html': 'text/html', '.wasm': 'application/wasm', '.glb': 'model/gltf-binary', '.json': 'application/json' };
let fails = 0; const ok = m => console.log('  ok    ' + m), bad = m => { fails++; console.log('  FALLA ' + m); };
async function abrir(b, url, errs) {
  const pg = await b.newPage({ viewport: { width: 640, height: 360 } });
  pg.on('pageerror', e => errs.push(e.message.slice(0, 160)));
  await pg.route('**/*', async r => { const u = new URL(r.request().url());
    if (u.hostname === 'cdnjs.cloudflare.com' && /three\.min/.test(u.pathname)) return r.fulfill({ path: DEPS + '/three/package/build/three.min.js', contentType: 'text/javascript' });
    if (u.hostname === 'cdn.jsdelivr.net') { let m = u.pathname.match(/three@0\.128\.0\/(.*)/), f = m && DEPS + '/three/package/' + m[1]; if (!f) { m = u.pathname.match(/meshoptimizer@1\.3\.0\/(.*)/); f = m && DEPS + '/mo/package/' + m[1]; } if (f && fs.existsSync(f)) return r.fulfill({ path: f, contentType: 'text/javascript' }); return r.abort(); }
    if (u.hostname === 'localhost') { let f = path.join(REPO, decodeURIComponent(u.pathname)); if (u.pathname === '/') f = REPO + '/index.html'; if (f.startsWith(REPO) && fs.existsSync(f) && fs.statSync(f).isFile()) return r.fulfill({ path: f, contentType: mime[path.extname(f)] || 'application/octet-stream' }); return r.abort(); }
    return r.abort(); });
  await pg.goto('http://localhost:8791' + url);
  await pg.waitForFunction(() => window.__ski, null, { timeout: 150000 });
  return pg;
}
// se puede subir a los 17 andariveles: pone al esquiador frente a cada marca de embarque y avanza hasta que la silla (o la percha) se lo lleva
async function andariveles(pg) {
  const nombres = await pg.evaluate(() => { const S = window.__ski; window.__skiFreeze = true; S.applyMode('normal'); Object.assign(window.__lg.PROG.d, { cs: { intro: 1, prol: 1, tom: 1, c1: 1, c2: 1, c3: 1 }, sx: 6 }); S.startDomain(true); if (window.__prolOn) window.__lg.PROL.end(); return S.DOM.lifts.map(L => L.l.n); });
  nombres.length >= 17 ? ok(nombres.length + ' andariveles en el mapa') : bad('solo hay ' + nombres.length + ' andariveles (debían ser 17)');
  const no = [];
  for (let i = 0; i < nombres.length; i += 3) no.push(...await pg.evaluate(grupo => { const S = window.__ski, D = S.DOM, p = D.p, K = S.keys, mal = [];
    for (const n of grupo) { const L = D.lifts.find(q => q.l.n === n), sube = L.p0;
      D.ride = null; D.noAuto = null; D.bd = null;
      Object.assign(p, { x: L.A0.x - sube.ux * 10, z: L.A0.z - sube.uz * 10, h: Math.atan2(sube.ux, -sube.uz), v: 0, fallT: 0, air: false, cam: null }); S.domainStep(1 / 30);
      const M = L.bdS; if (!M) { mal.push(n + ' (sin marca de embarque)'); continue; }
      Object.assign(p, { x: M.x - M.ux * 13, z: M.z - M.uz * 13, h: Math.atan2(M.ux, -M.uz), v: 0, cam: null, yy: undefined, fallT: 0 });
      for (let f = 0; f < 2400 && !D.ride; f++) { const al = (p.x - M.x) * M.ux + (p.z - M.z) * M.uz; K.KeyW = L.type === 'percha' && al < -1.2 && p.v < 2.5; S.domainStep(1 / 30); if (L.type === 'percha' && al > -0.8) p.v = 0; }   // en el arrastre hay que entrar con W hasta la marca; en la silla la fila avanza sola
      K.KeyW = false; if (!D.ride) mal.push(n); D.ride = null; document.body.classList.remove('riding'); }
    return mal; }, nombres.slice(i, i + 3)));
  no.length ? bad('no se puede subir a: ' + no.join(', ')) : ok('se puede subir a todos');
}
(async () => {
  const b = await chromium.launch();
  for (const [nombre, url] of [['pista suelta', '/?guest=1#vn=sol'], ['dominio', '/?guest=1&modo=tec']]) {
    const errs = []; console.log(nombre);
    const pg = await abrir(b, url, errs);
    await pg.waitForTimeout(2500);
    const r = await pg.evaluate(() => { const S = window.__ski; if (location.hash === '' ) { try { S.startDomain && S.startDomain(true); } catch (e) { return 'startDomain: ' + e.message; } } try { for (let i = 0; i < 600; i++) S.step(1 / 60); S.renderFull(); } catch (e) { return 'step: ' + e.message; } const p = S.P; return Number.isFinite(p.x) && Number.isFinite(p.z) ? 'ok' : 'posición NaN'; });
    r === 'ok' ? ok('600 pasos de simulación sin excepciones') : bad(r);
    errs.length ? errs.forEach(e => bad('error de página: ' + e)) : ok('sin errores de página');
    const log = await pg.evaluate(() => (window.__errReport ? window.__errReport() : null));
    if (!log) bad('falta el registro de errores'); else /Sin errores/.test(log) ? ok('registro de errores vacío') : bad('registro: ' + log.split('\n').slice(2).join(' | '));
    if (nombre === 'dominio') {   // el guardado ilegible se restaura desde la copia
      const g = await pg.evaluate(() => { localStorage.setItem('skiRunT', '{"a":1}'); localStorage.setItem('skiRunT', '{"a":2}'); Storage.prototype.setItem.call(localStorage, 'skiRunT', '{rota'); return localStorage.getItem('skiRunT'); });
      g === '{"a":2}' ? ok('guardado ilegible restaurado desde la copia') : bad('restauración devolvió ' + g);
      await andariveles(pg);
      errs.forEach(e => bad('error de página al subir: ' + e));
    }
    await pg.close();
  }
  await b.close(); console.log(fails ? `\n${fails} falla(s)` : '\nTodo en orden'); process.exit(fails ? 1 : 0);
})();
