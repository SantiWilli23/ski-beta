// node liviano.mjs triangulos in(P,N,UV f32 + I u32) → out.u32 : baja triángulos conservando forma, costuras y normales
import fs from 'node:fs'; const MO=process.env.MO||'./meshoptimizer'; const {MeshoptSimplifier:M}=await import(MO+'/meshopt_simplifier.js'); await M.ready;
const f=k=>{const b=fs.readFileSync('/tmp/liv_'+k);return b.buffer.slice(b.byteOffset,b.byteOffset+b.length)}; const P=new Float32Array(f('P')),A=new Float32Array(f('A')),I=new Uint32Array(f('I'));
const [o,e]=M.simplifyWithAttributes(I,P,3,A,5,[.5,.5,.5,1.5,1.5],null,+process.argv[2]*3,.02,[]); fs.writeFileSync('/tmp/liv_O',Buffer.from(o.buffer,o.byteOffset,o.byteLength)); console.log('simplificado',I.length/3,'->',o.length/3,'error',e);
