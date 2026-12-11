const {open}=require('./boot.js'); const fs=require('fs');
(async()=>{ const {b,pg}=await open();
 await pg.evaluate(async()=>{ const S=window.__ski; S.applyMode('real'); S.startDomain(true); await new Promise(r=>setTimeout(r,3000)); window.__skiFreeze=true; });
 await pg.evaluate(fs.readFileSync('sim.js','utf8')+';window.SIMSETUP()');
 // mashing: teclas al azar cada 0.25-0.6 s
 const mash=async(label,diff,v0,sl,pool,T,N)=>{ const r=await pg.evaluate(([diff,v0,sl,pool,T,N])=>{ let falls=0,tt=[],ms=[]; for(let s=0;s<N;s++){ let seed=s*7919+13; const rnd=()=>(seed=(seed*1664525+1013904223)%4294967296)/4294967296; let cur=[],next=0;
   const x=SIM({diff,along:sl,d:'intermediate',v0,T,stopOnFall:true,keys:(t)=>{ if(t>=next){ cur=pool.filter(()=>rnd()<0.35); next=t+0.25+rnd()*0.4;} return cur; }}); if(x.fell!==null){falls++;tt.push(x.fell);} ms.push(x.vmax);} return {falls,N,tfall:tt.slice(0,6),vmaxAvg:+(ms.reduce((a,b)=>a+b)/N).toFixed(0)}; },[diff,v0,sl,pool,T,N]); console.log(label.padEnd(36),JSON.stringify(r)); };
 const E=['KeyA','KeyD','ArrowLeft','ArrowRight','KeyC','KeyQ','KeyE','KeyS'];
 console.log('--- caídas por teclas al azar, 15 s');
 for (const v of [0.5,2,3,6,9,14]) await mash('Experta azar v0='+(v*3.6).toFixed(0)+'km/h pend .1',"real",v,0.1,E,15,20);
 for (const v of [3,9,14]) await mash('Experta azar v0='+(v*3.6).toFixed(0)+'km/h pend .25',"real",v,0.25,E,15,20);
 await mash('Normal azar pend .25',"normal",6,0.25,['KeyA','KeyD','ArrowLeft','ArrowRight','KeyE','KeyS'],15,20);
 console.log('--- Experta recto sin teclas / con W, 30 s (pend .3 avanzada)');
 for (const w of [0,1]) { const r=await pg.evaluate((w)=>{const x=SIM({diff:'real',along:0.3,d:'advanced',v0:3,T:40,rec:true,keys:()=>w?['KeyW']:[]}); const o=x.out; return {vmax:x.vmax,fell:x.fell,why:x.why,maxBal:Math.max(...o.map(e=>Math.abs(e.bal))),maxdh:x.dh,t45:(o.find(e=>e.v>=45)||{}).t,t80:(o.find(e=>e.v>=80)||{}).t,t30:(o.find(e=>e.v>=30)||{}).t,t10:(o.find(e=>e.v>=10)||{}).t,minGap:Math.min(...o.map(e=>Math.min(e.tip,e.tail)))};},w); console.log('recto W='+w,JSON.stringify(r)); }
 await b.close(); })();
