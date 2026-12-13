// Rampa de Candonga y saltos Normal vs Experta (MAIN=módulo con jump(label,opts)). Copiar a .cjs; ver memoria fisica-salto-poses
const {open}=require('./boot.js');
(async()=>{ const {b,pg}=await open();
 await pg.evaluate(async()=>{ const S=window.__ski; S.applyMode('normal'); S.startDomain(true); for(let i=0;i<120&&!(S.DOM.line);i++) await new Promise(r=>setTimeout(r,1000)); window.__skiFreeze=true; });
 const info=await pg.evaluate(()=>{const D=__ski.DOM; return D.line? D.line.kicks.map(k=>({h:k.h,L:+k.L.toFixed(1),T:+k.T.toFixed(1),D:+k.D.toFixed(1),ang:+(k.ang*57.3).toFixed(1)})):null}); console.log(JSON.stringify(info));
 globalThis.jump=async(label,o)=>{ const r=await pg.evaluate((o)=>{ const S=__ski,D=S.DOM,p=D.p,K=S.keys,dH=S.dH; for(const k in K) delete K[k]; S.setDiff(o.diff||'normal'); S.XP.dbg.along=null;S.XP.dbg.surf=null;S.XP.dbg.d=null;
   const k=D.line.kicks[o.i||0]; const x0=k.x-k.ux*(o.back||14), z0=k.z-k.uz*(o.back||14);
   Object.assign(p,{x:x0,z:z0,h:Math.atan2(k.ux,-k.uz),v:o.v,air:false,vy:0,yy:dH(x0,z0),fallT:0,spin:0,flip:0,roll:0,spinV:0,flipV:0,rollV:0,lean:0,pivot:0,wedge:0,skid:0,tuck:0,cL:0,cR:0,body:0,xpSafe:0,sink:0,kick:null,airT:0,combo:0,grabKinds:{},poseKinds:{},grabT:0,popArm:0,chg:false}); D.ride=null;
   let vLip=null,airAt=null,maxRot=0,res=null,vMin=1e9,dt=1/30,out={}; if(o.vy0){}
   for(let i=0;i<300;i++){ for(const q in K) delete K[q]; if(o.hold)(o.hold).forEach(q=>K[q]=true); if(p.air){ const ta=p.airT; (o.keys?eval(o.keys)(ta):[]).forEach(q=>K[q]=true); }
     const was=p.air; S.domainStep(dt); if(!p.air) vMin=Math.min(vMin,p.v); if(!was&&p.air){ vLip=+(p.v*3.6).toFixed(1); airAt=i*dt; }
     if(p.air) maxRot=Math.max(maxRot,Math.abs(p.flip||0),Math.abs(p.spin||0),Math.abs(p.roll||0));
     if(was&&!p.air){ res={fell:p.fallT>0?p.fallWhy:null, airT:+(i*dt-airAt).toFixed(2), vLand:+(p.v*3.6).toFixed(1)}; break; } }
   for(const q in K) delete K[q]; return Object.assign({vIn:+(o.v*3.6).toFixed(0),vMinRamp:+(vMin*3.6).toFixed(1),vLip,rot:+(maxRot*180/Math.PI).toFixed(0)},res); },o); console.log(label.padEnd(30),JSON.stringify(r)); };
 if(process.env.MAIN) await require(process.env.MAIN)(jump,pg);
 await b.close(); })();
