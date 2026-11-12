// Prepara los modelos nuevos para el juego: estaciones tal cual (sin reducir), vehículos simplificados (se repiten decenas de veces)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptSimplifier } from 'meshoptimizer';
import fs from 'fs';
await MeshoptSimplifier.ready;
// Uso: node pack.mjs <carpeta_de_trabajo>/   (con refs/stations y refs/lifts dentro; escribe en <carpeta>/artifact/models/). Requiere @gltf-transform/core, @gltf-transform/extensions y meshoptimizer (no incluidos).
const ski = (process.argv[2] || '.').replace(/[\/]*$/, '') + '/';
const out = ski + 'artifact/models/'; fs.mkdirSync(out, { recursive: true });
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const copy = [['refs/stations/', ['gondola_base','gondola_llegada','desemb_base','desemb_llegada','silla_fija_base','silla_fija_llegada','arrastre_base','arrastre_llegada'], 'st_']];
for (const n of copy[0][1]) { const doc = await io.read(ski + 'refs/stations/' + n + '.glb'); await io.write(out + 'st_' + n + '.glb', doc); }
const veh = [['gondola_roja', 'car_gondola_roja', 3500], ['gondola_azul', 'car_gondola_azul', 3500], ['silla', 'car_silla', 3000], ['arrastre', 'car_arrastre', 1500]];
for (const [src, dst, tris] of veh) {
  const doc = await io.read(ski + 'refs/lifts/' + src + '.glb');
  for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
    const idx = p.getIndices(), pos = p.getAttribute('POSITION');
    const ia = new Uint32Array(idx.getArray()), pa = new Float32Array(pos.getArray());
    const target = Math.floor(tris * 3 / 3) * 3;
    const [ni, err] = MeshoptSimplifier.simplify(ia, pa, 3, target, 0.02, ['LockBorder']);
    // reindexa: compacta vértices usados
    const used = new Map(); let k = 0; const remap = new Uint32Array(ni.length);
    for (let i = 0; i < ni.length; i++) { const v = ni[i]; if (!used.has(v)) used.set(v, k++); remap[i] = used.get(v); }
    const sem = p.listSemantics();
    for (const s of sem) { const a = p.getAttribute(s), n = a.getElementSize(), old = a.getArray(), arr = new old.constructor(k * n);
      for (const [v, nv] of used) for (let c = 0; c < n; c++) arr[nv * n + c] = old[v * n + c];
      a.setArray(arr); }
    idx.setArray(k > 65535 ? new Uint32Array(remap) : new Uint16Array(remap));
    console.log(dst, 'tris', ia.length / 3, '->', ni.length / 3, 'err', err.toFixed(4));
  }
  await io.write(out + dst + '.glb', doc);
}
for (const f of fs.readdirSync(out)) console.log(f, fs.statSync(out + f).size);
