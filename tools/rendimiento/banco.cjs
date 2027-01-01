// Banco de llamadas de dibujo y tiempo de CPU en escenas fijas.
// Uso: node tools/rendimiento/banco.cjs [--base] [--rapido] [--sin-doc]   (primero: tools/rendimiento/preparar.sh)
//  Salida: tools/rendimiento/ultimo.json, y compara con tools/rendimiento/base.json (--base lo reemplaza).
// En SwiftShader (nube) lo exacto son llamadas y triángulos; los ms son SOLO CPU del hilo de JS (relativos, no fps).
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path'), http = require('http');
const REPO = process.env.SKI_REPO || path.resolve(__dirname, '../..'), DEPS = process.env.SKI_DEPS || path.join(process.env.HOME, '.cache/ski-bench');
const args = process.argv.slice(2), SOLO = (args.find(a => a.startsWith('--solo=')) || '').slice(7), FAST = args.includes('--rapido'), MINI = args.includes('--mini');   // --mini: solo hiperrealista + Baja, primer punto (para recorrer commits)
const mime = { '.js': 'text/javascript', '.html': 'text/html', '.wasm': 'application/wasm', '.glb': 'model/gltf-binary', '.json': 'application/json' };
const SCENES = [
  { id: 'suelta', url: '/?guest=1#vn=sol', pts: ['salida', 'tras 8 s'] },
  { id: 'dominio', url: '/?guest=1&modo=tec', pts: ['base', 'tras 8 s'] },
  { id: 'dividida', url: '/?guest=1#vn=sol&split', pts: ['salida'] },
];
const STYLES = [['real', 'hiperrealista']], QS = [['2', 'Baja'], ['3', 'Ultra']];
const med = a => { const s = [...a].sort((x, y) => x - y); return s[s.length >> 1]; };
async function openScene(b, sc) {
  const pg = await b.newPage({ viewport: { width: 640, height: 360 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message.slice(0, 120)));
  await pg.route('**/*', async r => { const u = new URL(r.request().url());
    if (u.hostname === 'cdnjs.cloudflare.com' && /three\.min/.test(u.pathname)) return r.fulfill({ path: DEPS + '/three/package/build/three.min.js', contentType: 'text/javascript' });
    if (u.hostname === 'cdn.jsdelivr.net') { let m = u.pathname.match(/three@0\.128\.0\/(.*)/), f = m && DEPS + '/three/package/' + m[1]; if (!f) { m = u.pathname.match(/meshoptimizer@1\.3\.0\/(.*)/); f = m && DEPS + '/mo/package/' + m[1]; } if (f && fs.existsSync(f)) return r.fulfill({ path: f, contentType: 'text/javascript' }); return r.abort(); }
    if (u.hostname === 'localhost') { let f = path.join(REPO, decodeURIComponent(u.pathname)); if (u.pathname === '/') f = REPO + '/index.html'; if (f.startsWith(REPO) && fs.existsSync(f) && fs.statSync(f).isFile()) return r.fulfill({ path: f, contentType: mime[path.extname(f)] || 'application/octet-stream' }); return r.abort(); }
    return r.abort(); });
  await pg.addInitScript(() => { const r = window.requestAnimationFrame.bind(window); window.requestAnimationFrame = cb => { window.__loopCb = cb; return r(cb); }; });
  await pg.goto('http://localhost:8791' + sc.url);
  await pg.waitForFunction(() => window.__ski, null, { timeout: 120000 });
  await pg.evaluate(async ([id, LOOP]) => {
    const S = window.__ski; if (id === 'dominio') { S.startDomain(true); }
    if (id === 'dividida') await new Promise(r => { const t = setInterval(() => { if (window.__split.on) { clearInterval(t); r(); return; } if (window.__lg) { window.__lg.PROG.d.sx = 99; window.__split.start('clasico', 'clasico'); } }, 200); });   // el invitado parte con la pantalla dividida bloqueada hasta terminar la historia
    await new Promise(r => setTimeout(r, 2500));
    window.requestAnimationFrame = () => 0; window.__lt = performance.now(); if (!LOOP) window.__skiFreeze = true;   // se para el bucle del juego; el banco avanza y dibuja a mano
    S.renderer.info.autoReset = false;
  }, [sc.id, MINI]);
  await pg.waitForTimeout(500);
  return { pg, errs };
}
async function measure(pg, id, n) {
  return pg.evaluate(([id, n, LOOP]) => {
    const S = window.__ski, info = S.renderer.info, SP = window.__split;
    const draw = () => { if (LOOP) { window.__lt += 16.7; window.__loopCb(window.__lt); } else if (id === 'dividida') SP.frame(1 / 60, true); else S.renderFull(); };
    const adv = () => { if (LOOP) return; if (id === 'dominio') S.domainStep(1 / 60); else if (id === 'suelta') S.step(1 / 60); };
    const one = () => { const t0 = performance.now(); adv(); const t1 = performance.now(); info.reset(); draw(); const t2 = performance.now(); return [t1 - t0, t2 - t1, info.render.calls, info.render.triangles]; };
    for (let i = 0; i < 2; i++) one();
    const R = []; for (let i = 0; i < n; i++) R.push(one());
    const m = k => { const s = R.map(r => r[k]).sort((a, b) => a - b); return s[s.length >> 1]; };
    return { calls: Math.round(m(2)), tris: Math.round(m(3)), msStep: +m(0).toFixed(2), msDraw: +m(1).toFixed(2) };
  }, [id, n, MINI]);
}
(async () => {
  const srv = null; // los archivos se sirven por page.route; no hace falta servidor
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] });
  const out = { commit: require('child_process').execSync('git rev-parse --short HEAD', { cwd: REPO }).toString().trim(), fecha: new Date().toISOString().slice(0, 10), motor: 'Chromium+SwiftShader', filas: {}, errores: [] };
  const n = FAST ? 3 : 8;   // en SwiftShader cada cuadro tarda segundos; las llamadas no varían, los ms son la mediana
  for (const sc of SCENES.filter(x => !SOLO || x.id === SOLO)) {
    const { pg, errs } = await openScene(b, sc);
    for (const [m, mn] of STYLES) for (const [q, qn] of QS) {
      if (MINI && (m !== 'real' || q !== '2')) continue;
      if (sc.id === 'dividida' && q === '3') continue;   // la dividida fuerza Baja real; setQuality la desarma (daba 246 en vez de ~150)
      await pg.evaluate(([m, q, id]) => { const S = window.__ski; S.applyMode(m, false); if (id !== 'dividida') S.setQuality(q, false); }, [m, q, sc.id]);
      for (let pi = 0; pi < (MINI ? 1 : sc.pts.length); pi++) {
        if (pi === 1) await pg.evaluate(async id => { const S = window.__ski; for (let i = 0; i < 480; i++) { if (id === 'dominio') S.domainStep(1 / 60); else if (id === 'suelta') S.step(1 / 60); else window.__split.frame(1 / 60, true); } }, sc.id);
        const r = await measure(pg, sc.id, n);
        out.filas[`${sc.id} · ${sc.pts[pi]} · ${mn} · ${qn}`] = r;
        console.log(`${sc.id} · ${sc.pts[pi]} · ${mn} · ${qn}`.padEnd(52), JSON.stringify(r));
      }
    }
    out.errores.push(...errs.map(e => sc.id + ': ' + e)); await pg.close();
  }
  await b.close();
  const put = (f, o) => { const q = path.join(__dirname, f); let prev = SOLO && fs.existsSync(q) ? JSON.parse(fs.readFileSync(q)) : null; if (prev) { for (const k of Object.keys(prev.filas)) if (k.startsWith(SOLO + ' ·')) delete prev.filas[k]; o = Object.assign({}, prev, { filas: Object.assign(prev.filas, o.filas), errores: o.errores }); } fs.writeFileSync(q, JSON.stringify(o, null, 1)); };
  if (process.env.SKI_OUT) { fs.writeFileSync(process.env.SKI_OUT, JSON.stringify(out, null, 1)); process.exit(0); }
  put('ultimo.json', out); if (args.includes('--base')) put('base.json', out);
  require('./comparar.cjs');
})();
