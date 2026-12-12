// Aceleración en plano y velocidad alcanzada. cp a .cjs: NODE_PATH=$(npm root -g) SKI_DEPS=/tmp/deps node t11.cjs (en tools/fisica)
const {open}=require('./boot.js'); const fs=require('fs');
(async()=>{ const {b,pg}=await open();
 await pg.evaluate(async()=>{ const S=window.__ski; S.applyMode('normal'); S.startDomain(true); await new Promise(r=>setTimeout(r,3000)); window.__skiFreeze=true; });
 await pg.evaluate(fs.readFileSync(__dirname+'/sim.js','utf8')+';window.SIMSETUP()');
 const R=async(l,c)=>{ const r=await pg.evaluate(c=>{ c.keys=()=>c.k; const o=window.SIM(Object.assign({rec:1,T:c.T},c)); return {o:[2,5,10,15,20].map(s=>(o.out.find(q=>q.t>=s)||o.out[o.out.length-1]).v),vmax:o.vmax,fell:o.fell}; },c); console.log(l.padEnd(38),'v(2,5,10,15,20 s)',JSON.stringify(r.o),'max',r.vmax,r.fell?'caída':''); };
 const W=['KeyW'];
 for (const al of [0,0.02,0.05]) await R('plano '+al+' W (bastones)',{along:al,T:20,k:W});
 for (const al of [0.1,0.15,0.25,0.4]) for (const d of ['intermediate','advanced']) await R('pendiente '+al+' '+d+' W',{along:al,d,T:20,k:W});
 for (const al of [0.1,0.25]) await R('pendiente '+al+' sin W',{along:al,T:20,k:[]});
 await b.close(); })();
