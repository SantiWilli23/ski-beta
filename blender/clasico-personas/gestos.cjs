// comprueba que cada situación del juego pone su cara (sin __nicoCara)
const fs = require('fs'); let s = fs.readFileSync(__dirname + '/juego.cjs', 'utf8'); const i = s.indexOf("  for (const t of tomas.split(','))");
s = s.slice(0, i) + `
  console.log(await pg.evaluate(async () => { const S = window.__ski, p = S.DOM.p, out = [], EX = ['sonrisa','risa','susto','concentrado','parpadeo']; let o = null; S.scene.traverse(q => { if (q.userData && q.userData.nk === 'b') o = q; });
    const lee = n => out.push(n + ': ' + EX.map(e => e + ' ' + o.morphTargetInfluences[o.morphTargetDictionary[e]].toFixed(2)).join(', '));
    const st = (n, f) => { for (let i = 0; i < n; i++) { if (f) f(); S.domainStep(1 / 60); } };
    st(30); lee('andando (v ' + p.v.toFixed(1) + ')');
    st(60, () => { p.v = 24; }); lee('a 24 m/s');
    st(90, () => { p.v = 0; }); lee('quieto'); let mx = 0; st(400, () => { p.v = 0; mx = Math.max(mx, o.morphTargetInfluences[4]); }); out.push('pestañeo máx ' + mx.toFixed(2));
    if (S.domRunFinish) { try { S.POSE; } catch (e) {} }
    const F = window.__skiAnim; const mk = (n, x) => { for (let i = 0; i < 60; i++) F.update(1 / 60, Object.assign({ turn: 0, speedK: 0, v: 5, brake: false, fall: 0, hrel: 0, squat: 0, fallPhase: '', prof: { flex: 1, arms: 1, bounce: 1, celebrate: 'brazos' }, phase: 'ski', pt: i / 60, fallStyle: '', skiL: 0, skiR: 0, wL: .5, wR: .5, lean: 0, tuck: 0, air: 0, grab: 0, bal: 0, fore: 0, slope: 0, skate: 0, deep: 0, bump: 0, comp: 0 }, x)); lee(n); };
    mk('meta oro', { phase: 'finish', fest: 'oro' }); mk('meta bronce', { phase: 'finish', fest: 'bronce' }); mk('meta con caída', { phase: 'finish', fest: 'caida' });
    mk('caída', { phase: 'fall', fallPhase: 'down' }); mk('levantándose', { phase: 'getup' }); mk('salto', { air: 1, tLand: 3 }); mk('salto mal', { air: 1, airErr: 1.5, tLand: .3 }); mk('rápido', { v: 24 }); mk('rápido2', { v: 24 }); mk('huevo', { tuck: 1, v: 15 }); 
    try { S.startFall && 0; p.fallT = 2.2; p.v = 5; st(20); lee('fallT real (fase ' + (p.fallT > 0) + ')'); } catch (e) { out.push(e.message); }
    return out.join('\\n'); }));
  await b.close();
})();`; s = s.replace("process.argv.slice(2)", "['real', '']"); module.paths.push(process.env.NODE_PATH); module._compile(s, __dirname + '/x.cjs');
