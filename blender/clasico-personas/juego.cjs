// node juego.cjs <a|b|c|actual> "toma:expr,..." -> j/<id>_<toma>_<expr>.png  (nada se sube: la ropa sin cara y la cabeza se inyectan solo aquí)
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const REPO = process.env.REPO || require('path').resolve(__dirname, '../..'), DEPS = process.env.HOME + '/.cache/ski-bench', [id, tomas] = process.argv.slice(2), HOY = __dirname;
const mime = { '.js': 'text/javascript', '.html': 'text/html', '.wasm': 'application/wasm', '.glb': 'model/gltf-binary', '.json': 'application/json' };
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] });
  const pg = await b.newPage({ viewport: { width: +(process.env.W || 720), height: +(process.env.H || 800) } });
  pg.on('pageerror', e => console.log(id, 'ERR', e.message.slice(0, 200))); pg.on('console', m => /^>>|Nico|nico/.test(m.text()) && console.log(id, m.text()));
  await pg.route('**/*', async r => { const u = new URL(r.request().url());
    if (u.hostname === 'cdnjs.cloudflare.com' && /three\.min/.test(u.pathname)) return r.fulfill({ path: DEPS + '/three/package/build/three.min.js', contentType: 'text/javascript' });
    if (u.hostname === 'cdn.jsdelivr.net') { let m = u.pathname.match(/three@0\.128\.0\/(.*)/), f = m && DEPS + '/three/package/' + m[1]; if (!f) { m = u.pathname.match(/meshoptimizer@1\.3\.0\/(.*)/); f = m && DEPS + '/mo/package/' + m[1]; } if (f && fs.existsSync(f)) return r.fulfill({ path: f, contentType: 'text/javascript' }); return r.abort(); }
    if (u.hostname === 'localhost') { if (/^\/__p\//.test(u.pathname)) return r.fulfill({ path: HOY + '/glb/' + path.basename(u.pathname), contentType: mime['.glb'] });
      if (!/^actual/.test(id) && !/^real/.test(id) && /skier_v5u?\.wasm$/.test(u.pathname)) return r.fulfill({ path: HOY + '/glb/ropa.glb', contentType: mime['.wasm'] });
      if (!/^real/.test(id) && /nico_v1/.test(u.pathname)) return r.abort();
      let f = path.join(REPO, decodeURIComponent(u.pathname)); if (u.pathname === '/') f = REPO + '/index.html'; if (f.startsWith(REPO) && fs.existsSync(f) && fs.statSync(f).isFile()) return r.fulfill({ path: f, contentType: mime[path.extname(f)] || 'application/octet-stream' }); return r.abort(); }
    return r.abort(); });
  await pg.goto('http://localhost:8791/?guest=1&prol=0'); await pg.waitForFunction(() => window.__ski, null, { timeout: 120000 });
  await pg.addStyleTag({ content: 'body>*:not(canvas){display:none!important}' });
  await pg.evaluate(async id => {
    const S = window.__ski; S.applyMode('real', false); S.setQuality(/b$/.test(id) && id.length > 3 ? '2' : '3', false); S.startDomain(true); await new Promise(r => setTimeout(r, 2500)); window.__skiFreeze = true;
    for (let i = 0; i < 50; i++) S.domainStep(1 / 60);
    let ref = null; S.scene.traverse(o => { if (o.isSkinnedMesh && o.name === 'V3_Shirt' && o.visible && !ref) ref = o; }); window.__ref = ref; if (!ref) { console.log('>> sin V3_Shirt'); return; }
    window.__hb = ref.skeleton.bones.find(b => b.name === 'Head'); window.__morf = [];
    if (/^actual/.test(id) || /^real/.test(id)) return;
    const g = await new Promise((ok, no) => new THREE.GLTFLoader().load('/__p/' + id + '.glb', ok, undefined, no)); const L = []; g.scene.traverse(o => { if (o.isMesh) L.push(o); });
    const IH = ref.skeleton.bones.findIndex(b => b.name === 'Head'), IC = ref.skeleton.bones.findIndex(b => b.name === 'Chest'), SRGB = THREE.sRGBEncoding;
    for (const o of L) {
      const nm = o.material.name.replace(/\W?\d+$/, ''), geo = o.geometry, n = geo.attributes.position.count, si = new Uint16Array(n * 4), sw = new Float32Array(n * 4), P = geo.attributes.position;
      for (let i = 0; i < n; i++) { const k = Math.min(1, Math.max(0, (P.getY(i) - 1.185) / .055)); si[i * 4] = IH; si[i * 4 + 1] = IC; sw[i * 4] = k; sw[i * 4 + 1] = 1 - k; }
      geo.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); geo.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4));
      const m0 = o.material, mo = !!geo.morphAttributes.position, m = new THREE.MeshPhysicalMaterial({ map: m0.map, normalMap: m0.normalMap, color: m0.color.clone(), roughness: m0.roughness, skinning: true, morphTargets: mo, morphNormals: mo, vertexColors: nm === 'Pelo' });
      m.envMapIntensity = .35; if (nm === 'Cara') { m.side = THREE.DoubleSide; m.color.setRGB(.80, .76, .74); m.roughness = .56; m.normalScale.set(.6, .6); m.envMapIntensity = .3; }
      if (nm === 'Ojo') { m.envMapIntensity = .05; m.roughness = .5; m.color.setScalar(.74); } if (nm === 'Dientes') { m.color.setRGB(1, .97, .92); m.emissive.setRGB(.10, .095, .085); m.emissiveMap = m.map; m.roughness = .7; m.envMapIntensity = .03; }
      if (nm === 'Boca') { m.side = THREE.DoubleSide; m.envMapIntensity = 0; m.roughness = 1; m.reflectivity = 0; } if (nm === 'Lengua') { m.reflectivity = 0; m.envMapIntensity = 0; m.roughness = .9; } if (nm === 'Pestana' || nm === 'Pelo') m.side = THREE.DoubleSide; if (nm === 'Barba') { const k = +(o.material.name.match(/\d+$/) || [0])[0]; m.alphaTest = .22 + .55 * (k + 1) / 7; m.color.setScalar(1); }
      const sm = new THREE.SkinnedMesh(geo, m); sm.name = 'N_' + nm; sm.morphTargetDictionary = o.morphTargetDictionary; sm.morphTargetInfluences = mo ? geo.morphAttributes.position.map(() => 0) : undefined; sm.bind(ref.skeleton, ref.bindMatrix); sm.frustumCulled = false; sm.castShadow = nm === 'Cara' || nm === 'Pelo'; sm.receiveShadow = true; ref.parent.add(sm); if (mo) window.__morf.push(sm);
    }
    console.log('>> piezas', L.length, L.map(o => o.material.name).join(' '));
  }, id);
  for (const t of tomas.split(',')) { const [toma, ex, traje] = t.split(':'); if (traje) { await pg.evaluate(x => window.__ski.applySkin(x, false, true), traje); await pg.waitForTimeout(/pro|condor|copa|yeti/.test(traje) ? 6000 : 600); }
    await pg.evaluate(([toma, ex]) => { const S = window.__ski, cam = S.camera, p = S.DOM.p, V = cam.position.constructor, h = p.h || 0;
      window.__nicoCara = ex; if (S.scene) { let n = 0; S.scene.traverse(o => { if (o.userData && o.userData.nk && o.morphTargetInfluences) { n++; for (const k in o.morphTargetDictionary) o.morphTargetInfluences[o.morphTargetDictionary[k]] = k === ex ? 1 : 0; } }); }
      for (const m of window.__morf) for (const k in m.morphTargetDictionary) m.morphTargetInfluences[m.morphTargetDictionary[k]] = k === ex ? 1 : 0;
      const T = { cara: [1.42, .36, -.02, 26, -.02], cara0: [1.42, .0, -.02, 26, -.02], cuerpo: [4.6, .55, .05, 33, -.78], medio: [2.6, .5, 0, 30, -.30], atras: [4.4, 2.75, 1.0, 36, -.75], menu: [3.4, .35, .1, 33, -.55] }[toma] || (/^c-?\d/.test(toma) ? [1.15, +toma.slice(1).split('y')[0] * Math.PI / 180, +(toma.split('y')[1] || 10) / 100, 24, .03] : [1.5, .4, 0, 26, 0]);   // c135y30 = cabeza de cerca, a 135 grados y 30 cm más arriba
      const H = window.__hb.getWorldPosition(new V()); H.y += .10 + T[4]; const fx = Math.sin(h), fz = -Math.cos(h), a = T[1], dx = fx * Math.cos(a) - fz * Math.sin(a), dz = fz * Math.cos(a) + fx * Math.sin(a);
      cam.fov = T[3]; cam.updateProjectionMatrix(); const c = new V(H.x + dx * T[0], H.y + T[2], H.z + dz * T[0]); cam.position.copy(cam.parent ? cam.parent.worldToLocal(c.clone()) : c); cam.lookAt(H.x, H.y, H.z); cam.updateMatrixWorld(true); window.__skiHold = true; S.renderFull(); }, [toma, ex]);
    if (process.env.DBG === '1') console.log(await pg.evaluate(() => { const S = window.__ski, L = []; S.scene.traverse(o => { if (o.userData && o.userData.nk) { const g = o.geometry, sk = o.skeleton, i = o.userData.ih; L.push([o.name, o.visible, o.userData.on, o.userData.lv, JSON.stringify(g.drawRange), o.morphTargetInfluences && o.morphTargetInfluences.join(), JSON.stringify(o.morphTargetDictionary), g.morphAttributes.position.length, Math.max(...g.morphAttributes.position[1].array).toFixed(4), i, sk.bones[i].name, o.bindMatrix.elements.map(x => +x.toFixed(3)).join(' '), S.camera.position.toArray().join(), o.material.morphTargets].join(' | ')); } }); return L.join('\n'); }));
    await pg.waitForTimeout(500); await pg.evaluate(() => window.__ski.renderFull()); await pg.waitForTimeout(250); if (process.env.MIDE) console.log(id, t, await pg.evaluate(() => { const S = window.__ski, i = S.renderer && S.renderer.info; if (!i) return 'sin info'; i.reset(); S.renderFull(); return JSON.stringify({ llamadas: i.render.calls, tris: i.render.triangles }); })); await pg.screenshot({ path: `j/${id}_${toma}_${ex}${traje ? '_' + traje : ''}.png` }); }
  await b.close();
})();
