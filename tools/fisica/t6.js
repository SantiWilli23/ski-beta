const {open}=require('./boot.js'); const fs=require('fs');
(async()=>{ const {b,pg}=await open();
 await pg.evaluate(async()=>{ const S=window.__ski; S.applyMode('real'); S.startDomain(true); await new Promise(r=>setTimeout(r,3000)); window.__skiFreeze=true; });
 await pg.evaluate(fs.readFileSync('sim.js','utf8')+';window.SIMSETUP()');
 for (const type of ['todo','carving','freeride','park']) for (const len of [140,170,190]) {
  const r=await pg.evaluate(([type,len])=>{ __ski.SKI.type=type; __ski.SKI.len=len; const g=(diff,v0,keys,sl=0.25,surf)=>{const x=SIM({diff,along:sl,d:'intermediate',v0,T:3,rec:true,surf,keys:()=>keys}); const a=x.out.filter(e=>e.t>=.5); return +(a.reduce((s,e)=>s+Math.abs(e.om),0)/a.length).toFixed(2);};
   const top=SIM({diff:'normal',along:.3,d:'advanced',v0:3,T:50,keys:()=>['KeyW']}).vmax; const sb=SIM({diff:'normal',along:.25,d:'intermediate',v0:22,T:3,keys:()=>['KeyS']}).vEnd; const f=SIM({diff:'real',along:.3,d:'advanced',v0:22,T:15,keys:t=>['KeyD','ArrowRight',...(Math.sin(t*2)>0?['KeyA']:[])]}).fell;
   return {topW:top, omN36:g('normal',10,['KeyA']), omN80:g('normal',22,['KeyA']), omE_par36:g('real',10,['KeyA','ArrowLeft']), omE_off:g('real',8,['KeyA','ArrowLeft'],.3,'powder'), brakeS80:sb, fall:f};},[type,len]); console.log(type,len,JSON.stringify(r)); }
 await b.close(); })();
