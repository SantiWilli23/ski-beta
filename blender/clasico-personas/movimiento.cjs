// node movimiento.cjs <real|realb> -> j/m_<id>_<n>.png : la cabeza de cerca girando, saltando, cayendo y levantándose (para ver que nada atraviesa el casco)
const fs = require('fs'), path = require('path'), Module = require('module'); let s = fs.readFileSync(__dirname + '/juego.cjs', 'utf8'); const i = s.indexOf("  for (const t of tomas.split(','))");
s = s.slice(0, i) + `
  const C = [['giro', { v: 18, turn: 1 }, 1, 150], ['salto', { v: 20, air: 1 }, .7, 120], ['caida1', { fall: 1 }, .35, 180], ['caida2', { fall: 1 }, .9, 110], ['caida3', { fall: 1 }, 1.5, 200], ['levanta', { fall: 1 }, 2.4, 140]];
  for (const [n, o, t, a] of C) {
    await pg.evaluate(([o, t, a]) => { const S = window.__ski, p = S.DOM.p, cam = S.camera, V = cam.position.constructor; p.fallT = 0; p.air = false; p.v = 12; for (let i = 0; i < 30; i++) S.domainStep(1 / 60);
      if (o.fall) { p.fallT = 2.8; p.fallWhy = 'rock'; p.vPre = p.v; } if (o.air) { p.air = true; p.y += 6; p.vy = 5; p.v = o.v; }
      for (let i = 0; i < t * 60; i++) { if (o.turn) { p.v = o.v; p.h += .012; } S.domainStep(1 / 60); }
      const H = window.__hb.getWorldPosition(new V()), Y = window.__hb.localToWorld(new V(0, .1, 0)); H.lerp(Y, .9); const h = p.h || 0, fx = Math.sin(h), fz = -Math.cos(h), g = a * Math.PI / 180, c = new V(H.x + (fx * Math.cos(g) - fz * Math.sin(g)) * 1.25, H.y + .45, H.z + (fz * Math.cos(g) + fx * Math.sin(g)) * 1.25);
      cam.fov = 28; cam.updateProjectionMatrix(); cam.position.copy(cam.parent ? cam.parent.worldToLocal(c.clone()) : c); cam.lookAt(H.x, H.y, H.z); cam.updateMatrixWorld(true); window.__skiHold = true; S.renderFull(); }, [o, t, a]);
    await pg.waitForTimeout(250); await pg.evaluate(() => window.__ski.renderFull()); await pg.waitForTimeout(150); await pg.screenshot({ path: 'j/m_' + id + '_' + n + '.png' }); }
  await b.close();
})();`; module.paths.push(process.env.NODE_PATH || ''); process.argv[3] = ''; module._compile(s, __dirname + '/x.cjs');
