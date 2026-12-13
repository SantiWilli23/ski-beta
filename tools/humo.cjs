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
(async () => {
  const b = await chromium.launch();
  for (const [nombre, url] of [['pista suelta', '/?guest=1#vn=sol'], ['dominio', '/?guest=1']]) {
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
    }
    await pg.close();
  }
  await b.close(); console.log(fails ? `\n${fails} falla(s)` : '\nTodo en orden'); process.exit(fails ? 1 : 0);
})();
