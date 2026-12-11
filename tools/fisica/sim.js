// se inyecta en la página: window.SIM(cfg)
window.SIMSETUP = function(){
  const S=window.__ski, D=S.DOM, dH=S.dH; const PHq=S.XP;
  const run = D.runs.find(r=>r.n && !r.conn && r.d!=='connection' && r.N>60 && r.hw>10) || D.runs[0];
  const j=Math.floor(run.N*0.4);
  window.SIMPOS={x:run.xs[j],z:run.zs[j],h:Math.atan2(run.xs[j+3]-run.xs[j],-(run.zs[j+3]-run.zs[j]))};
  window.SIM=function(c){
    const p=D.p, K=S.keys; for(const k in K) delete K[k];
    S.setDiff(c.diff||'normal'); p.hardReset&&0;
    const P0=window.SIMPOS; const dt=c.dt||1/30, T=c.T||10, out=[]; PHq.dbg.along=c.along; PHq.dbg.surf=c.surf||'groomed'; PHq.dbg.d=c.d||'intermediate'; PHq.dbg.depth=c.depth||0.3;
    Object.assign(p,{x:P0.x,z:P0.z,h:P0.h,v:c.v0||0,air:false,vy:0,yy:dH(P0.x,P0.z),fallT:0,lean:0,pivot:0,wedge:0,skid:0,tuck:0,spin:0,flip:0,roll:0,jumpReq:0,sink:0,cL:0,cR:0,body:0,unb:0,xpSafe:0,xTipT:0,unst:0,ride:0});
    D.ride=null; D.big=false; D.shop=false; S.__lastFell=0;
    let fell=null, hmax=0, dist=0, vmax=0, h0=p.h, tf=null;
    for(let i=0;i<T/dt;i++){ const t=i*dt; for(const k in K) delete K[k]; for(const k of (c.keys?c.keys(t,p):[])) K[k]=true;
      const h1=p.h, v1=p.v; S.domainStep(dt); const om=(p.h-h1)/dt; dist+=p.v*dt; vmax=Math.max(vmax,p.v);
      if(p.fallT>0 && fell===null){ fell=+t.toFixed(2); tf=p.fellBy||p.fallWhy; }
      if(c.rec) out.push({t:+t.toFixed(2),v:+(p.v*3.6).toFixed(1),om:+om.toFixed(3),unb:+(p.unb||0).toFixed(2),bal:+(p.bal||0).toFixed(2),tip:+(p.tipGap||0).toFixed(2),tail:+(p.tailGap||0).toFixed(2)});
      const lh=p.h; p.x=P0.x; p.z=P0.z; p.yy=dH(P0.x,P0.z); if(!p.air){p.vy=0;} p.air=false; if(p.fallT>0 && c.noFall){p.fallT=0;}
      if(p.fallT>0 && c.stopOnFall) break; }
    for(const k in K) delete K[k];
    return {vEnd:+(p.v*3.6).toFixed(1), vmax:+(vmax*3.6).toFixed(1), fell, why:tf, dh:+(p.h-h0).toFixed(2), dist:Math.round(dist), out};
  };
  return {run:run.n,d:run.d,hw:run.hw};
};
