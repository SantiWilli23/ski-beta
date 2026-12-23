// node empaca.mjs entrada.glb salida.wasm [calidad webp]   WebP + Draco (con pesos de huesos); quita lo que sobra
import { createRequire } from 'module'; import path from 'path'; import fs from 'fs';
const req = createRequire(path.resolve(process.env.NODE_DIR || process.env.HOME + '/.cache/ski-bench/gt') + '/'); const imp = async n => import(req.resolve(n));
const { NodeIO } = await imp('@gltf-transform/core'), { ALL_EXTENSIONS, KHRDracoMeshCompression } = await imp('@gltf-transform/extensions'), F = await imp('@gltf-transform/functions'), sharp = req('sharp');
const [A, OUT, Q] = process.argv.slice(2), io = new NodeIO().registerExtensions(ALL_EXTENSIONS), d = await io.read(A), root = d.getRoot();
for (const m of root.listMeshes()) for (const p of m.listPrimitives()) { const n = p.getAttribute('POSITION').getCount(); if (n < 65536) { const x = p.getIndices(); x.setArray(new Uint16Array(x.getArray())); } }
await d.transform(F.weld ? F.weld({}) : x => x, F.dedup(), F.textureCompress({ encoder: sharp, targetFormat: 'webp', quality: +(Q || 84), effort: 6 }));
const d3 = (await imp('draco3dgltf')).default || await imp('draco3dgltf'); io.registerDependencies({ 'draco3d.encoder': await d3.createEncoderModule(), 'draco3d.decoder': await d3.createDecoderModule() });
d.createExtension(KHRDracoMeshCompression).setRequired(true).setEncoderOptions({ method: KHRDracoMeshCompression.EncoderMethod.EDGEBREAKER, encodeSpeed: 3, decodeSpeed: 5, quantizationBits: { POSITION: 13, NORMAL: 9, COLOR: 8, TEX_COORD: 12, GENERIC: 10 } });
fs.writeFileSync(OUT, Buffer.from(await io.writeBinary(d)));
console.log(path.basename(OUT), fs.statSync(OUT).size >> 10, 'KB', root.listTextures().map(t => (t.getImage().byteLength >> 10) + 'k ' + t.getSize().join('x')).join(' | '), root.listNodes().length, 'nodos');
