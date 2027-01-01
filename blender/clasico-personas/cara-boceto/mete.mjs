// node mete.mjs: pone en las cabezas decodificadas las posiciones, normales, colores y textura nuevas -> juego/nico_u.glb y nico_b.glb
import { createRequire } from 'module'; import fs from 'fs';
const req = createRequire(new URL('./node/', import.meta.url)); const imp = async n => import(req.resolve(n));
const { NodeIO } = await imp('@gltf-transform/core'), { ALL_EXTENSIONS } = await imp('@gltf-transform/extensions'), F = await imp('@gltf-transform/functions'), sharp = req('sharp');
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
fs.mkdirSync('juego', { recursive: true });
for (const [src, lv] of [['nico_v1', 'u'], ['nico_v1b', 'b']]) {
  const d = await io.read(`orig/${src}.wasm`); await d.transform(F.dequantize());
  for (const n of d.getRoot().listNodes()) { const m = n.getMesh(); if (!m) continue; const p = m.listPrimitives()[0];
    for (const s of ['POSITION', 'NORMAL', 'COLOR_0', '_MASC']) { const f = `w/${lv}_${m.getName()}_${s}_n.f32`; if (!fs.existsSync(f)) continue; const b = fs.readFileSync(f), v = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), old = p.getAttribute(s);
      const a = d.createAccessor().setType(old.getType()).setArray(v).setNormalized(false).setBuffer(d.getRoot().listBuffers()[0]); if (v.length !== old.getCount() * old.getElementSize()) throw new Error('largo ' + s + ' ' + m.getName()); p.setAttribute(s, a); } }
  for (const n of d.getRoot().listNodes()) { const g = n.getMesh(); if (!g || g.getName() !== 'cuerpo') continue; g.listPrimitives()[0].listTargets().forEach((t, j) => { const b = fs.readFileSync(`w/${lv}_cuerpo_m${j}_n.f32`), v = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); t.setAttribute('POSITION', d.createAccessor().setType('VEC3').setArray(v).setBuffer(d.getRoot().listBuffers()[0])); }); }   // gestos: parpado que cierra del todo y pestañas
  const t = d.getRoot().listTextures()[0]; t.setImage(await sharp(`w/${lv}_tex0_nuevo.png`).png().toBuffer()).setMimeType('image/png');
  await d.transform(F.prune()); await io.write(`juego/nico_${lv}.glb`, d);
}
