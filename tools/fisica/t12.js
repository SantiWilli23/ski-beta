// Aceleración desde parado, W, pendiente fija (along<0 = subida). cp a .cjs: NODE_PATH=$(npm root -g) SKI_DEPS=/tmp/deps node t12.cjs
(async()=>{ const {b,pg}=await open();
 await pg.evaluate(async()=>{ const S=window.__ski; S.applyMode('normal'); S.startDomain(true); await new Promise(r=>setTimeout(r,3000)); window.__skiFreeze=true; });
 await pg.evaluate(fs.readFileSync(__dirname+'/sim.cjs','utf8')+';window.SIMSETUP()');
 const R=async(l,c)=>{ const r=await pg.evaluate(c=>{ c.keys=()=>c.k; const o=window.SIM(Object.assign({rec:1,T:c.T},c)); return {o:[1,2,3,5,10].map(s=>(o.out.find(q=>q.t>=s)||o.out[o.out.length-1]).v),vmax:o.vmax,fell:o.fell}; },c); console.log(l.padEnd(28),'km/h a 1,2,3,5,10 s',JSON.stringify(r.o.map(v=>+v.toFixed(1))),r.fell?'caída':''); };
 const W=['KeyW'];
 for (const al of [0.05,0.02,0,-0.03,-0.06,-0.1,-0.15,-0.2,-0.3]) await R('along '+al+' W',{along:al,T:10,k:W});
 await b.close(); })();
