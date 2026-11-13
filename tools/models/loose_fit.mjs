// FASE 3.2: ropa de esquí más holgada y glúteos menos marcados en el cuerpo de Tripo (models/skier_new.wasm).
// Edita SOLO las posiciones y normales de la primera primitiva (el cuerpo de 172 516 vértices) dentro del propio GLB:
// mismos 16 huesos, mismos nombres, mismos pesos de skin, mismos índices, mismo tamaño de archivo. No toca cara ni gafas.
//   (a) glúteos: desplazamiento suave hacia dentro (máscara por orientación de la normal + altura + pesos Pelvis/Muslo)
//   (b) chaqueta, mangas y pantalón: se inflan a lo largo de la normal suavizada, con caída hacia manos, cabeza y botas
//   (c) normales suavizadas (mezcla con la normal promediada entre vértices vecinos)
// Uso: node loose_fit.mjs <entrada.wasm> <salida.wasm>    (entrada = el ORIGINAL; no aplicar dos veces sobre su propia salida)
// No necesita paquetes (lee el GLB a mano). Se escribió así porque en esta máquina no hay Blender.
import fs from 'fs';
const [, , IN, OUT] = process.argv;
if (!IN || !OUT) { console.error('uso: node loose_fit.mjs entrada.wasm salida.wasm'); process.exit(1); }
const buf = fs.readFileSync(IN);
const jl = buf.readUInt32LE(12), J = JSON.parse(buf.slice(20, 20 + jl).toString('utf8')), bin = 20 + jl + 8;
const prim = J.meshes[0].primitives[0];
const acc = i => { const a = J.accessors[i], v = J.bufferViews[a.bufferView]; return { n: a.count, off: bin + (v.byteOffset || 0) + (a.byteOffset || 0), st: v.byteStride || 0 }; };
const A = { p: acc(prim.attributes.POSITION), n: acc(prim.attributes.NORMAL), j: acc(prim.attributes.JOINTS_0), w: acc(prim.attributes.WEIGHTS_0), i: acc(prim.indices) };
const N = A.p.n;
const jn = J.skins[0].joints.map(i => J.nodes[i].name);

// ---- parámetros (metros; el cuerpo mide 1.32 m en la pose de reposo del juego) ----
const K = { jacket: 0.020, sleeve: 0.011, pants: 0.016, glute: 0.030, normalBlend: 0.6, dispSmooth: 3, normSmooth: 4 };

const P = new Float32Array(N * 3), Nr = new Float32Array(N * 3), W = {};
for (const nm of jn) W[nm] = new Float32Array(N);
for (let i = 0; i < N; i++) {
  for (let c = 0; c < 3; c++) { P[i * 3 + c] = buf.readFloatLE(A.p.off + i * A.p.st + c * 4); Nr[i * 3 + c] = buf.readFloatLE(A.n.off + i * A.n.st + c * 4); }
  for (let k = 0; k < 4; k++) { const w = buf[A.w.off + i * A.w.st + k] / 255; if (w) W[jn[buf.readUInt16LE(A.j.off + i * A.j.st + k * 2)]][i] += w; }
}
const ss = (x, a, b) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const wsum = (i, names) => { let s = 0; for (const nm of names) s += W[nm][i]; return s; };

// ---- vecinos soldando vértices con la misma posición (las costuras de UV duplican vértices) ----
const key = i => Math.round(P[i * 3] * 2e4) + ',' + Math.round(P[i * 3 + 1] * 2e4) + ',' + Math.round(P[i * 3 + 2] * 2e4);
const gid = new Int32Array(N), gm = new Map(); let G = 0;
for (let i = 0; i < N; i++) { const k = key(i); let g = gm.get(k); if (g === undefined) { g = G++; gm.set(k, g); } gid[i] = g; }
const nIdx = A.i.n, idx = new Uint32Array(nIdx); for (let t = 0; t < nIdx; t++) idx[t] = buf.readUInt32LE(A.i.off + t * 4);
const adj = Array.from({ length: G }, () => new Set());
for (let t = 0; t < nIdx; t += 3) for (let a = 0; a < 3; a++) { const u = gid[idx[t + a]], v = gid[idx[t + (a + 1) % 3]]; if (u !== v) { adj[u].add(v); adj[v].add(u); } }
const adjA = adj.map(s => Int32Array.from(s));
function smoothG(arr, comps, iters) {   // arr por grupo soldado (G*comps)
  let cur = arr, nxt = new Float32Array(arr.length);
  for (let it = 0; it < iters; it++) {
    for (let g = 0; g < G; g++) { const nb = adjA[g]; for (let c = 0; c < comps; c++) { let s = 0; for (let q = 0; q < nb.length; q++) s += cur[nb[q] * comps + c]; nxt[g * comps + c] = nb.length ? 0.5 * cur[g * comps + c] + 0.5 * s / nb.length : cur[g * comps + c]; } }
    [cur, nxt] = [nxt, cur];
  }
  return cur;
}
// normal suavizada por grupo
let SN = new Float32Array(G * 3);
for (let i = 0; i < N; i++) for (let c = 0; c < 3; c++) SN[gid[i] * 3 + c] += Nr[i * 3 + c];
SN = smoothG(SN, 3, K.normSmooth);
for (let g = 0; g < G; g++) { const l = Math.hypot(SN[g * 3], SN[g * 3 + 1], SN[g * 3 + 2]) || 1; for (let c = 0; c < 3; c++) SN[g * 3 + c] /= l; }

// ---- desplazamiento por vértice (en el espacio de la malla; +z = espalda, -z = frente) ----
const D = new Float32Array(G * 3), cnt = new Float32Array(G), MJ = new Float32Array(N), MP = new Float32Array(N);
for (let i = 0; i < N; i++) {
  const y = P[i * 3 + 1], g = gid[i], nx = SN[g * 3], ny = SN[g * 3 + 1], nz = SN[g * 3 + 2];
  // chaqueta: Spine/Chest, mangas con menos holgura; cae hacia la cabeza (Head no suma) y las manos (Hand no suma)
  const jacket = wsum(i, ['Spine', 'Chest']) * K.jacket + wsum(i, ['UpperArmL', 'UpperArmR']) * K.sleeve + wsum(i, ['ForearmL', 'ForearmR']) * K.sleeve * 0.5;
  const neck = 1 - ss(y, 1.02, 1.10) * 0.8;      // el cuello/capucha casi no se infla
  // pantalón: Pelvis + muslos + piernas; cae hacia las botas (Foot no suma) y los puños
  const pants = (wsum(i, ['Pelvis', 'ThighL', 'ThighR']) + wsum(i, ['ShinL', 'ShinR']) * ss(y, 0.17, 0.32)) * K.pants;
  MJ[i] = jacket * neck; MP[i] = pants;
  const infl = jacket * neck + pants;
  // glúteos: normal mirando hacia atrás (+z), entre y 0.45 y 0.80, ponderado por Pelvis/muslos
  const gl = ss(nz, 0.15, 0.65) * ss(y, 0.44, 0.58) * (1 - ss(y, 0.74, 0.84)) * Math.min(1, wsum(i, ['Pelvis', 'ThighL', 'ThighR']));
  const along = infl * (1 - 0.85 * gl) - K.glute * gl;
  D[g * 3] += nx * along; D[g * 3 + 1] += ny * along + 0.004 * gl; D[g * 3 + 2] += nz * along; cnt[g]++;
}
for (let g = 0; g < G; g++) if (cnt[g]) for (let c = 0; c < 3; c++) D[g * 3 + c] /= cnt[g];
const Ds = smoothG(D, 3, K.dispSmooth);

// ---- escribir posiciones y normales ----
const mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9]; let maxD = 0, sumD = 0;
for (let i = 0; i < N; i++) {
  const g = gid[i], m = Math.min(1, (MJ[i] + MP[i]) / 0.012);
  const p = [0, 1, 2].map(c => P[i * 3 + c] + Ds[g * 3 + c]);
  const d = Math.hypot(Ds[g * 3], Ds[g * 3 + 1], Ds[g * 3 + 2]); maxD = Math.max(maxD, d); sumD += d;
  let n = [0, 1, 2].map(c => Nr[i * 3 + c] * (1 - K.normalBlend * m) + SN[g * 3 + c] * K.normalBlend * m); const l = Math.hypot(...n) || 1; n = n.map(v => v / l);
  for (let c = 0; c < 3; c++) { buf.writeFloatLE(p[c], A.p.off + i * A.p.st + c * 4); buf.writeFloatLE(n[c], A.n.off + i * A.n.st + c * 4); mn[c] = Math.min(mn[c], p[c]); mx[c] = Math.max(mx[c], p[c]); }
}
J.accessors[prim.attributes.POSITION].min = mn; J.accessors[prim.attributes.POSITION].max = mx;
let js = JSON.stringify(J);
if (Buffer.byteLength(js) > jl) throw new Error('el JSON creció');
buf.write(js.padEnd(jl, ' '), 20, jl, 'utf8');
fs.writeFileSync(OUT, buf);
console.log('vértices', N, 'grupos soldados', G, 'desplazamiento medio', (sumD / N * 1000).toFixed(1), 'mm, máx', (maxD * 1000).toFixed(1), 'mm', 'bytes', buf.length);
