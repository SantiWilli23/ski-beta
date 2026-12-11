const { chromium } = require('playwright'); const fs=require('fs'), path=require('path');
const H=process.env.SKI_DEPS||__dirname, REPO='/home/user/ski-beta';
const mime={'.js':'text/javascript','.html':'text/html','.wasm':'application/wasm','.glb':'model/gltf-binary','.json':'application/json'};
exports.open = async function(mode){
  const b = await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']});
  const pg = await b.newPage({viewport:{width:640,height:360}});
  pg.on('console',m=>{if(m.type()==='error')console.log('CON',m.text().slice(0,150))});pg.on('pageerror',e=>console.log('PAGEERR',e.message.slice(0,200)));
  await pg.route('**/*', async r=>{ const u=new URL(r.request().url());
    if(u.hostname==='cdnjs.cloudflare.com'&&/three\.min/.test(u.pathname)) return r.fulfill({path:H+'/three/package/build/three.min.js',contentType:'text/javascript'});
    if(u.hostname==='cdn.jsdelivr.net'){ const m=u.pathname.match(/three@0\.128\.0\/(.*)/); if(m&&fs.existsSync(H+'/three/package/'+m[1])) return r.fulfill({path:H+'/three/package/'+m[1],contentType:'text/javascript'});
      const q=u.pathname.match(/meshoptimizer@1\.3\.0\/(.*)/); if(q&&fs.existsSync(H+'/mo/package/'+q[1])) return r.fulfill({path:H+'/mo/package/'+q[1],contentType:'text/javascript'}); return r.abort(); }
    if(u.hostname==='localhost'){ let f=path.join(REPO,decodeURIComponent(u.pathname)); if(u.pathname==='/')f=REPO+'/index.html'; if(fs.existsSync(f)&&fs.statSync(f).isFile()) return r.fulfill({path:f,contentType:mime[path.extname(f)]||'application/octet-stream'}); return r.abort(); }
    return r.abort(); });
  await pg.goto('http://localhost:8791/'); await pg.waitForFunction(()=>window.__ski,null,{timeout:90000});
  return {b,pg};
};
