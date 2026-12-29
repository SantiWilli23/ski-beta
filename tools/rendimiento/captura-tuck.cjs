// Capturas del dominio en la nube (SwiftShader). Uso: node tools/rendimiento/captura.cjs <salida.png> [modo=real] [escena=recto|frenando|lado|dorada|giro|freno (giro y freno fuerzan 15 m/s y sueltan spray)] [pasos=240]
// Pone el juego en el dominio, lo avanza a mano con __skiFreeze y dibuja con renderFull. Requiere tools/rendimiento/preparar.sh.
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const REPO = process.env.SKI_REPO || path.resolve(__dirname, '../..'), DEPS = process.env.SKI_DEPS || path.join(process.env.HOME, '.cache/ski-bench');
const [out, mode = 'real', escena = 'recto', pasos = '240'] = process.argv.slice(2);
const mime = { '.js': 'text/javascript', '.html': 'text/html', '.wasm': 'application/wasm', '.glb': 'model/gltf-binary', '.json': 'application/json' };
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] });
  const pg = await b.newPage({ viewport: { width: 1280, height: 720 } });
  pg.on('pageerror', e => console.log('ERR', e.message.slice(0, 160)));
  await pg.route('**/*', async r => { const u = new URL(r.request().url());
    if (u.hostname === 'cdnjs.cloudflare.com' && /three\.min/.test(u.pathname)) return r.fulfill({ path: DEPS + '/three/package/build/three.min.js', contentType: 'text/javascript' });
    if (u.hostname === 'cdn.jsdelivr.net') { let m = u.pathname.match(/three@0\.128\.0\/(.*)/), f = m && DEPS + '/three/package/' + m[1]; if (!f) { m = u.pathname.match(/meshoptimizer@1\.3\.0\/(.*)/); f = m && DEPS + '/mo/package/' + m[1]; } if (f && fs.existsSync(f)) return r.fulfill({ path: f, contentType: 'text/javascript' }); return r.abort(); }
    if (u.hostname === 'localhost') { let f = path.join(REPO, decodeURIComponent(u.pathname)); if (u.pathname === '/') f = REPO + '/index.html'; if (f.startsWith(REPO) && fs.existsSync(f) && fs.statSync(f).isFile()) return r.fulfill({ path: f, contentType: mime[path.extname(f)] || 'application/octet-stream' }); return r.abort(); }
    return r.abort(); });
  await pg.goto('http://localhost:8791/?guest=1&modo=tec');
  await pg.waitForFunction(() => window.__ski, null, { timeout: 120000 });
  await pg.addStyleTag({ content: 'body>*:not(canvas){display:none!important}' });
  await pg.evaluate(async ([mode, escena, pasos]) => {
    const S = window.__ski; S.applyMode(mode, false); S.setQuality('3', false); S.startDomain(true);
    await new Promise(r => setTimeout(r, 2500)); window.__skiFreeze = true;
    const K = S.keys; const dt = 1 / 60;
    for (let i = 0; i < +pasos; i++) { K.KeyW = true; if (escena === 'tuck') S.DOM.p.v = Math.max(S.DOM.p.v, 16); if (escena === 'frenando' && i > pasos - 40) K.KeyS = true; if (escena === 'giro' || escena === 'freno') { if (i > pasos - 70) { S.DOM.p.v = Math.max(S.DOM.p.v, 15); if (escena === 'giro') K.KeyA = true; else K.KeyS = true; } } S.domainStep(dt); }
    if (escena === 'lado' || escena === 'tuck' || escena === 'dorada' || escena === 'giro' || escena === 'freno') {   // cámara al costado del esquiador (adelante = (sin h, -cos h), derecha = (cos h, sin h))
      if (escena === 'dorada') window.__setTOD('dorada');
      const p = S.DOM.p, cam = S.camera, W = S.THREE_ ? null : null; const h = p.h || 0, fx = Math.sin(h), fz = -Math.cos(h), rx = Math.cos(h), rz = Math.sin(h);
      const gy = S.dH(p.x, p.z), V = cam.position.constructor;
      const at = (dx, dy, dz) => new V(p.x + rx * dx + fx * dz, gy + dy, p.z + rz * dx + fz * dz);
      const c = cam.parent.worldToLocal(at(3.4, 1.1, 0.6)); cam.position.copy(c); cam.lookAt(cam.parent.worldToLocal(at(0, 0.95, 0))); cam.updateMatrixWorld(true);
    }
    window.__skiHold = true; S.renderFull();
  }, [mode, escena, pasos]);
  await pg.waitForTimeout(3000);
  await pg.evaluate(() => window.__ski.renderFull());
  await pg.waitForTimeout(1500);
  await pg.screenshot({ path: out });
  await b.close();
})();
