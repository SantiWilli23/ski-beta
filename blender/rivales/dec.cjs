// node dec.cjs modelo.wasm salida/   saca el cuerpo de Tomás (Draco) a binarios
const fs=require('fs'),DD=require((process.env.THREE_DIR||'/home/claude/lib/three')+'/examples/js/libs/draco/gltf/draco_decoder.js');
const [F,O]=process.argv.slice(2);fs.mkdirSync(O,{recursive:true});
(async()=>{const m=await new Promise(r=>{const x=DD({});x.then?x.then(y=>{delete y.then;r(y)}):r(x)});const b=fs.readFileSync(F),n=b.readUInt32LE(12),j=JSON.parse(b.slice(20,20+n)),bin=b.slice(28+n);
const meta={};for(const [mi,me] of j.meshes.entries()){const e=me.primitives[0].extensions.KHR_draco_mesh_compression,bv=j.bufferViews[e.bufferView],d=bin.slice(bv.byteOffset||0,(bv.byteOffset||0)+bv.byteLength);const buf=new m.DecoderBuffer();buf.Init(new Int8Array(d),d.length);const D=new m.Decoder(),g=new m.Mesh();D.DecodeBufferToMesh(buf,g);const nv=g.num_points(),nf=g.num_faces();
const idx=new Uint32Array(nf*3),ia=new m.DracoInt32Array();for(let i=0;i<nf;i++){D.GetFaceFromMesh(g,i,ia);for(let k=0;k<3;k++)idx[i*3+k]=ia.GetValue(k)}fs.writeFileSync(`${O}/${me.name}_T.bin`,Buffer.from(idx.buffer));const q={};
for(const [k,id] of Object.entries(e.attributes)){const a=D.GetAttributeByUniqueId(g,id),nc=a.num_components(),fa=new m.DracoFloat32Array();D.GetAttributeFloatForAllPoints(g,a,fa);const o=new Float32Array(nv*nc);for(let i=0;i<o.length;i++)o[i]=fa.GetValue(i);fs.writeFileSync(`${O}/${me.name}_${k}.bin`,Buffer.from(o.buffer));q[k]=nc}meta[me.name]={nv,nf,q}}
j.images.forEach((im,i)=>{const bv=j.bufferViews[im.bufferView];fs.writeFileSync(`${O}/img${i}.webp`,bin.slice(bv.byteOffset||0,(bv.byteOffset||0)+bv.byteLength))});
fs.writeFileSync(O+'/gltf.json',JSON.stringify(j));console.log(JSON.stringify(meta))})()
