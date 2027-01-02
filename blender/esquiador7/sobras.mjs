// Saca del esquiador los pedacitos sueltos de V3_Strap que quedaron fuera del cuerpo (silicona de las yemas, tirador del bolsillo y de la pierna,
// y los nervios finos de las correas de la bota). Va después de correa.mjs y antes de antiparras.mjs.   node sobras.mjs models/skier_v5.wasm [salida]   (NODE_DIR = carpeta con @gltf-transform y draco3dgltf)
import { createRequire } from 'module'; import path from 'path'; import fs from 'fs';
const req = createRequire(path.resolve(process.env.NODE_DIR || process.env.HOME + '/.cache/ski-bench/gt') + '/'), imp = async n => import(req.resolve(n));
const { NodeIO } = await imp('@gltf-transform/core'), { ALL_EXTENSIONS } = await imp('@gltf-transform/extensions'), F = await imp('@gltf-transform/functions'), d3 = (await imp('draco3dgltf')).default;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.encoder': await d3.createEncoderModule(), 'draco3d.decoder': await d3.createDecoderModule() });
const [A, OUT = A] = process.argv.slice(2), doc = await io.read(A), prim = n => doc.getRoot().listMeshes().find(m => m.getName() === 'V3_' + n).listPrimitives()[0], H = doc.getRoot().listSkins()[0].listJoints().map(j => j.getName());
{ const p = prim('Strap'), P = p.getAttribute('POSITION'), J = p.getAttribute('JOINTS_0'), W = p.getAttribute('WEIGHTS_0'), I = p.getIndices().getArray(), n = P.getCount(), par = new Int32Array(n).map((_, i) => i), id = new Map(), v = [], raiz = i => { while (par[i] !== i) i = par[i] = par[par[i]]; return i; };
  for (let i = 0; i < n; i++) { P.getElement(i, v); const k = v.map(x => Math.round(x * 1e5)).join(); if (id.has(k)) par[raiz(i)] = raiz(id.get(k)); else id.set(k, i); }
  for (let i = 0; i < I.length; i += 3) { par[raiz(I[i])] = raiz(I[i + 1]); par[raiz(I[i + 1])] = raiz(I[i + 2]); }
  const C = new Map(); for (const i of new Set(I)) { const r = raiz(i), b = C.get(r) || { a: [9, 9, 9], z: [-9, -9, -9], i }; P.getElement(i, v); v.forEach((x, k) => { b.a[k] = Math.min(b.a[k], x); b.z[k] = Math.max(b.z[k], x); }); C.set(r, b); }
  const fuera = new Set(); for (const [r, b] of C) { const j = [], w = []; J.getElement(b.i, j); W.getElement(b.i, w); const h = H[j[w.indexOf(Math.max(...w))]], d = b.z.map((x, k) => x - b.a[k]), t = Math.max(...d);
    if ((/^Hand/.test(h) && t < .03) || (/^Thigh/.test(h) && t < .03) || (/^Shin/.test(h) && ((t < .03 && b.a[1] > .33) || d[1] < .008))) { fuera.add(r); console.log('fuera', h, d.map(x => (x * 1000).toFixed(0)).join('x'), 'mm'); } }
  const K = []; for (let i = 0; i < I.length; i += 3) if (!fuera.has(raiz(I[i]))) K.push(I[i], I[i + 1], I[i + 2]); console.log('triángulos', I.length / 3, '->', K.length / 3); p.getIndices().setArray(new I.constructor(K)); }
await doc.transform(F.prune({ keepAttributes: true, keepLeaves: true, keepSolidTextures: true }), F.draco({ method: 'edgebreaker', quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 13, quantizeColor: 8, quantizeGeneric: 12 }));
const antes = fs.statSync(A).size; fs.writeFileSync(OUT, await io.writeBinary(doc)); console.log(path.basename(OUT), antes, '->', fs.statSync(OUT).size, 'bytes');
