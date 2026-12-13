// Girar con W bajo 30 km/h no frena: comparar nada/A/W/W+A/W+D. cp a .cjs: NODE_PATH=$(npm root -g) SKI_DEPS=/tmp/deps node t13.cjs
const {open}=require('./boot.cjs'); const fs=require('fs');
(async()=>{ const {b,pg}=await open();
 await pg.evaluate(async()=>{ const S=window.__ski; S.applyMode('normal'); S.startDomain(true); await new Promise(r=>setTimeout(r,3000)); window.__skiFreeze=true; });
 await pg.evaluate(fs.readFileSync(__dirname+'/sim.js','utf8')+';window.SIMSETUP()');
 const R=async(c)=>await pg.evaluate(c=>{ const k=c.k; c.keys=()=>k; return window.SIM(Object.assign({T:1.5,along:c.al},c)).vEnd;},c);
 for (const al of [0.05,0.2]) for (const v of [10,20,28,35,50]) {
  const row=[]; for (const k of [[],['KeyA'],['KeyW'],['KeyW','KeyA'],['KeyW','KeyD']]) row.push(await R({v0:v/3.6,al,k}));
  console.log('along',al,'v0',v,'  nada,A,W,W+A,W+D:',row.join(' | ')); }
 await b.close(); })();
