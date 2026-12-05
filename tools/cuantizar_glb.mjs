// Cuantiza un GLB de Blender sin dependencias: NORMAL -> BYTE normalizado (VEC3 con relleno a 4 bytes), COLOR_0 -> UNSIGNED_BYTE
// normalizado (VEC4). Posiciones, UV, índices e imágenes quedan igual. GLTFLoader r128 los lee sin extensiones.
// Uso: node tools/cuantizar_glb.mjs <entrada> <salida>
import fs from 'node:fs';
const [, , inp, out] = process.argv;
const b = fs.readFileSync(inp);
const jl = b.readUInt32LE(12), j = JSON.parse(b.slice(20, 20 + jl).toString());
const bo = 20 + jl + (4 - (jl % 4)) % 4, bin = b.slice(bo + 8, bo + 8 + b.readUInt32LE(bo));
const NC = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }, SZ = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 };
const parts = []; let off = 0;
const push = (buf, target) => { const pad = (4 - (off % 4)) % 4; if (pad) { parts.push(Buffer.alloc(pad)); off += pad; } parts.push(buf); const bv = { buffer: 0, byteOffset: off, byteLength: buf.length }; if (target) bv.target = target; off += buf.length; return bv; };
const bvs = [], attrOf = new Map();
for (const m of j.meshes) for (const p of m.primitives) for (const a in p.attributes) attrOf.set(p.attributes[a], a);
const idxAcc = new Set(); for (const m of j.meshes) for (const p of m.primitives) if (p.indices !== undefined) idxAcc.add(p.indices);
const imgBV = new Set((j.images || []).map(i => i.bufferView));
j.accessors.forEach((ac, ai) => {
  const bv = j.bufferViews[ac.bufferView], n = NC[ac.type], cs = SZ[ac.componentType], stride = bv.byteStride || n * cs, base = (bv.byteOffset || 0) + (ac.byteOffset || 0), name = attrOf.get(ai);
  const get = (i, c) => ac.componentType === 5126 ? bin.readFloatLE(base + i * stride + c * 4) : ac.componentType === 5123 ? bin.readUInt16LE(base + i * stride + c * 2) / 65535 : ac.componentType === 5121 ? bin.readUInt8(base + i * stride + c) / 255 : null;
  let nb, ncomp = ac.componentType, norm = ac.normalized, bstride;
  if (name === 'NORMAL' && ac.componentType === 5126) {
    nb = Buffer.alloc(ac.count * 4); for (let i = 0; i < ac.count; i++) for (let c = 0; c < 3; c++) nb.writeInt8(Math.max(-127, Math.min(127, Math.round(get(i, c) * 127))), i * 4 + c);
    ncomp = 5120; norm = true; bstride = 4; delete ac.min; delete ac.max;
  } else if (name === 'COLOR_0') {
    nb = Buffer.alloc(ac.count * 4); for (let i = 0; i < ac.count; i++) for (let c = 0; c < 4; c++) nb.writeUInt8(c < n ? Math.max(0, Math.min(255, Math.round(get(i, c) * 255))) : 255, i * 4 + c);
    ac.type = 'VEC4'; ncomp = 5121; norm = true; bstride = 4; delete ac.min; delete ac.max;
  } else {
    const rec = n * cs; nb = Buffer.alloc(ac.count * rec); for (let i = 0; i < ac.count; i++) bin.copy(nb, i * rec, base + i * stride, base + i * stride + rec);
    bstride = (name && rec % 4 === 0) ? undefined : undefined;
  }
  const nbv = push(nb, idxAcc.has(ai) ? 34963 : 34962); if (name === 'NORMAL' || name === 'COLOR_0') nbv.byteStride = 4;
  bvs.push(nbv); ac.bufferView = bvs.length - 1; ac.byteOffset = 0; ac.componentType = ncomp; if (norm) ac.normalized = true;
});
const old = j.bufferViews; for (const im of j.images || []) { const o = old[im.bufferView]; bvs.push(push(bin.slice(o.byteOffset || 0, (o.byteOffset || 0) + o.byteLength))); im.bufferView = bvs.length - 1; }
j.bufferViews = bvs; j.buffers = [{ byteLength: off }];
const jb = Buffer.from(JSON.stringify(j)), jp = Buffer.concat([jb, Buffer.alloc((4 - (jb.length % 4)) % 4, 0x20)]), bp = Buffer.concat([...parts, Buffer.alloc((4 - (off % 4)) % 4)]);
const h = Buffer.alloc(12); h.write('glTF', 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(12 + 8 + jp.length + 8 + bp.length, 8);
const c1 = Buffer.alloc(8); c1.writeUInt32LE(jp.length, 0); c1.write('JSON', 4); const c2 = Buffer.alloc(8); c2.writeUInt32LE(bp.length, 0); c2.write('BIN\0', 4);
fs.writeFileSync(out, Buffer.concat([h, c1, jp, c2, bp])); console.log('cuantizado', fs.statSync(inp).size, '->', fs.statSync(out).size);
