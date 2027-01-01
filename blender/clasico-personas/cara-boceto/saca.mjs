// node saca.mjs: decodifica las cabezas a glb sin comprimir y deja vertices y texturas en w/
import { createRequire } from 'module'; import fs from 'fs';
const req = createRequire(new URL('./node/', import.meta.url)); const imp = async n => import(req.resolve(n));
const { NodeIO } = await imp('@gltf-transform/core'), { ALL_EXTENSIONS } = await imp('@gltf-transform/extensions'), F = await imp('@gltf-transform/functions'), sharp = req('sharp');
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
for (const [src, lv] of [['nico_v1', 'u'], ['nico_v1b', 'b']]) {
  const d = await io.read(`orig/${src}.wasm`); await d.transform(F.dequantize());
  const info = {};
  for (const n of d.getRoot().listNodes()) { const m = n.getMesh(); if (!m) continue; const p = m.listPrimitives()[0], o = { s: n.getScale(), t: n.getTranslation() };
    for (const s of p.listSemantics()) { const a = p.getAttribute(s), N = a.getCount(), k = a.getElementSize(), arr = new Float32Array(N * k), el = []; for (let i = 0; i < N; i++) { a.getElement(i, el); arr.set(el, i * k); } fs.writeFileSync(`w/${lv}_${m.getName()}_${s}.f32`, Buffer.from(arr.buffer)); o[s] = [N, k]; }
    fs.writeFileSync(`w/${lv}_${m.getName()}_idx.u32`, Buffer.from(Uint32Array.from(p.getIndices().getArray()).buffer));
    o.targets = p.listTargets().map((t, j) => { const a = t.getAttribute('POSITION'), N = a.getCount(), arr = new Float32Array(N * 3), el = []; for (let i = 0; i < N; i++) { a.getElement(i, el); arr.set(el, i * 3); } fs.writeFileSync(`w/${lv}_${m.getName()}_m${j}.f32`, Buffer.from(arr.buffer)); return N; });
    info[m.getName()] = o; }
  let i = 0; for (const t of d.getRoot().listTextures()) { await sharp(Buffer.from(t.getImage())).png().toFile(`w/${lv}_tex${i++}.png`); }
  fs.writeFileSync(`w/${lv}.json`, JSON.stringify(info)); console.log(lv, JSON.stringify(info));
}
