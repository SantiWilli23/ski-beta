// Capturas de la señalización de pistas (entradas, metas y balizas de borde) en el dominio, en la nube (SwiftShader).
// Uso: node tools/senalizacion/captura.cjs <carpeta salida> [prefijo=a] [calidad=3]   (antes: tools/rendimiento/preparar.sh)
// Toma 4 pistas por tipo; para cada pista pone la cámara delante del pórtico mirando hacia él (como lo ve el jugador al bajar) y imprime las llamadas de dibujo del dominio.
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const REPO = process.env.SKI_REPO || path.resolve(__dirname, '../..'), DEPS = process.env.SKI_DEPS || path.join(process.env.HOME, '.cache/ski-bench');
const [outDir, pre = 'a', Q = '3'] = process.argv.slice(2);
const NAMES = (process.env.PISTAS || 'Cuando,Polka,Momia,Tango 1,Sol').split(',');
const mime = { '.js': 'text/javascript', '.html': 'text/html', '.wasm': 'application/wasm', '.glb': 'model/gltf-binary', '.json': 'application/json' };
(async () => {
  fs.mkdirSync(outDir, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] });
  const pg = await b.newPage({ viewport: { width: 1280, height: 720 } });
  pg.on('pageerror', e => console.log('ERR', e.message.slice(0, 200)));
  await pg.route('**/*', async r => { const u = new URL(r.request().url());
    if (u.hostname === 'cdnjs.cloudflare.com' && /three\.min/.test(u.pathname)) return r.fulfill({ path: DEPS + '/three/package/build/three.min.js', contentType: 'text/javascript' });
    if (u.hostname === 'cdn.jsdelivr.net') { let m = u.pathname.match(/three@0\.128\.0\/(.*)/), f = m && DEPS + '/three/package/' + m[1]; if (!f) { m = u.pathname.match(/meshoptimizer@1\.3\.0\/(.*)/); f = m && DEPS + '/mo/package/' + m[1]; } if (f && fs.existsSync(f)) return r.fulfill({ path: f, contentType: 'text/javascript' }); return r.abort(); }
    if (u.hostname === 'localhost') { let f = path.join(REPO, decodeURIComponent(u.pathname)); if (u.pathname === '/') f = REPO + '/index.html'; if (f.startsWith(REPO) && fs.existsSync(f) && fs.statSync(f).isFile()) return r.fulfill({ path: f, contentType: mime[path.extname(f)] || 'application/octet-stream' }); }
    return r.abort(); });
  await pg.goto('http://localhost:8791/?guest=1&modo=tec');
  await pg.waitForFunction(() => window.__ski, null, { timeout: 120000 });
  await pg.addStyleTag({ content: 'body>*:not(canvas){display:none!important}' });
  await pg.evaluate(async Q => { const S = window.__ski; S.applyMode('real', false); S.setQuality(Q, false); S.startDomain(true); await new Promise(r => setTimeout(r, 2500)); window.__skiFreeze = true; S.renderer.info.autoReset = false; }, Q);
  // llamadas de dibujo del dominio (cuadro quieto en la base)
  const calls = await pg.evaluate(() => { const S = window.__ski, info = S.renderer.info; S.domainStep(1 / 60); info.reset(); S.renderFull(); return info.render.calls; });
  console.log('llamadas dominio (base):', calls);
  const kinds = ['entrada', 'meta', 'baliza'];
  for (const k of kinds) for (let n = 0; n < NAMES.length; n++) {
    const info = await pg.evaluate(([k, name]) => {
      const S = window.__ski, D = S.DOM; let G = null;
      if (k === 'entrada') G = (D.gates || []).find(g => g.ru.n === name); else if (k === 'meta') G = (D.finGates || []).find(g => g.ru.n === name);
      let ru, i, gx, gz, gy, dist;
      if (G) { ru = G.ru; gx = G.x; gz = G.z; gy = G.y; let bi = 0, bd = 1e9; for (let j = 0; j <= ru.N; j++) { const d = Math.hypot(ru.xs[j] - gx, ru.zs[j] - gz); if (d < bd) { bd = d; bi = j; } } i = bi; dist = 34; }
      else { if (k !== 'baliza') return null; ru = (D.gates || []).find(g => g.ru.n === name)?.ru; if (!ru) return null; i = Math.min(ru.N - 5, 60); gx = ru.xs[i]; gz = ru.zs[i]; gy = S.dH(gx, gz); dist = 22; }
      const j = Math.max(0, i - Math.round(dist / 4)), tx = ru.tx[i], tz = ru.tz[i];   // tangente (hacia abajo de la pista)
      const cx = ru.xs[j], cz = ru.zs[j], cam = S.camera, V = cam.position.constructor, wp = new V(cx - tz * 0, S.dH(cx, cz) + 2.4, cz);
      cam.position.copy(cam.parent.worldToLocal(wp)); cam.lookAt(cam.parent.worldToLocal(new V(gx + tx * (k === 'baliza' ? 14 : 0), gy + (k === 'baliza' ? 1.4 : 3.2), gz + tz * 0))); cam.updateMatrixWorld(true);
      for (const B of D.bboards || []) { const m = new cam.matrix.constructor(); B.pts.forEach(([x, y, z, w, h], q) => { m.makeScale(w, h, 1).setPosition(x, y, z); B.im.setMatrixAt(q, m); }); B.im.count = B.pts.length; B.im.instanceMatrix.needsUpdate = true; }
      window.__skiHold = true; S.renderer.info.reset(); S.renderFull(); return { calls: S.renderer.info.render.calls, d: ru.d };
    }, [k, NAMES[n]]);
    if (!info) { console.log('sin', k, NAMES[n]); continue; }
    await pg.waitForTimeout(1200); await pg.evaluate(() => window.__ski.renderFull()); await pg.waitForTimeout(600);
    const f = path.join(outDir, `${pre}-${k}-${NAMES[n].replace(/\W+/g, '_')}.png`); await pg.screenshot({ path: f }); console.log(k, NAMES[n], info.d, 'llamadas', info.calls, '->', f);
  }
  await b.close();
})();
