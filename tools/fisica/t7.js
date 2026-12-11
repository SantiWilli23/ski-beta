// Rampa de salto (frenado en la subida) y mortales 100 % manuales. NODE_PATH=$(npm root -g) SKI_DEPS=/tmp/deps node tools/fisica/t7.js
const {open}=require('./boot.js'); const fs=require('fs');
(async()=>{ const {b,pg}=await open();
 await pg.evaluate(async()=>{ const S=window.__ski; S.applyMode('real'); S.startDomain(true); await new Promise(r=>setTimeout(r,3000)); window.__skiFreeze=true; });
 const jump=async(label,o)=>{ const r=await pg.evaluate((o)=>{ const S=__ski,D=S.DOM,p=D.p,K=S.keys,dH=S.dH; for(const k in K) delete K[k]; S.setDiff(o.diff||'real'); S.XP.dbg.along=null;S.XP.dbg.surf=null;S.XP.dbg.d=null;
   const k=D.line.kicks[o.i||0]; const x0=k.x-k.ux*(o.back||14), z0=k.z-k.uz*(o.back||14);
   Object.assign(p,{x:x0,z:z0,h:Math.atan2(k.ux,-k.uz),v:o.v,air:false,vy:0,yy:dH(x0,z0),fallT:0,spin:0,flip:0,roll:0,spinV:0,flipV:0,rollV:0,lean:0,pivot:0,wedge:0,skid:0,tuck:0,cL:0,cR:0,body:0,xpSafe:0,sink:0,kick:null,airT:0,combo:0,grabKinds:{},poseKinds:{},grabT:0,popArm:0,chg:false}); D.ride=null;
   let vLip=null,airAt=null,maxFlip=0,res=null,tA=0,vLipK=null; const dt=1/30;
   for(let i=0;i<260;i++){ const t=i*dt; for(const q in K) delete K[q]; if(p.air){ const ta=p.airT; (o.keys?eval(o.keys)(ta):[]).forEach(q=>K[q]=true); }
     const was=p.air; S.domainStep(dt); if(!was&&p.air){ vLip=+(p.v*3.6).toFixed(1); airAt=t; }
     if(p.air) maxFlip=Math.max(maxFlip,Math.abs(p.flip||0),Math.abs(p.spin||0),Math.abs(p.roll||0));
     if(was&&!p.air){ res={fell:p.fallT>0?p.fallWhy:null, airT:+(i*dt-airAt).toFixed(2)}; break; } }
   for(const q in K) delete K[q]; return Object.assign({vLip,maxRot:+(maxFlip*180/Math.PI).toFixed(0)},res); },o); console.log(label.padEnd(36),JSON.stringify(r)); };
 console.log('--- rampa: velocidad al despegar (km/h) según velocidad de entrada (14 m antes del labio)');
 for (const v of [12,16,20]) for (const i of [0,2,4]) await jump('v '+Math.round(v*3.6)+' km/h salto '+i,{v,i,diff:'normal'});
 console.log('--- mortales: ↑ por T s en el aire, luego suelta');
 for (const T of [0.3,0.5,0.6,0.7,0.8,0.85,0.9,1.0,1.1,1.2,1.6,1.7]) await jump('↑ '+T+' s (salto 2)',{v:18,i:2,keys:`ta=>ta>0.12&&ta<${T+0.12}?['ArrowUp']:[]`});
 console.log('--- giro lateral: D por T s');
 for (const T of [0.2,0.4,0.42,0.6,0.8]) await jump('D '+T+' s',{v:18,i:2,keys:`ta=>ta>0.12&&ta<${T+0.12}?['KeyD']:[]`});
 await b.close(); })();
