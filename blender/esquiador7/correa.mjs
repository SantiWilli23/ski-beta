// Pega la correa de las antiparras al casco (antes flotaba hasta 1,5 cm por atrás). Va después de pulir.py y de la compresión.
// node correa.mjs models/skier_v5.wasm [salida]   (NODE_DIR = carpeta con @gltf-transform y draco3dgltf). Con MIDE=1 solo informa la separación.
import { createRequire } from 'module'; import path from 'path'; import fs from 'fs';
const req = createRequire(path.resolve(process.env.NODE_DIR || process.env.HOME + '/.cache/ski-bench/gt') + '/'), imp = async n => import(req.resolve(n));
const { NodeIO } = await imp('@gltf-transform/core'), { ALL_EXTENSIONS } = await imp('@gltf-transform/extensions'), F = await imp('@gltf-transform/functions'), d3 = (await imp('draco3dgltf')).default;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.encoder': await d3.createEncoderModule(), 'draco3d.decoder': await d3.createDecoderModule() });
const [A, OUT = A] = process.argv.slice(2), doc = await io.read(A), prim = n => doc.getRoot().listMeshes().find(m => m.getName() === 'V3_' + n).listPrimitives()[0];
const T = []; for (const n of ['Helmet', 'HelmetRidge']) { const p = prim(n), P = p.getAttribute('POSITION').getArray(), I = p.getIndices().getArray(); for (let i = 0; i < I.length; i += 3) T.push([0, 1, 2].map(k => [P[I[i + k] * 3], P[I[i + k] * 3 + 1], P[I[i + k] * 3 + 2]])); }
const CX = 0, CZ = -.115;
function casco(y, az) {   // radio del casco a esa altura y en esa dirección (rayo desde afuera hacia el eje)
  const dx = Math.sin(az), dz = Math.cos(az); let best = -1;
  for (const [a, b, c] of T) { if (Math.min(a[1], b[1], c[1]) > y || Math.max(a[1], b[1], c[1]) < y) continue;
    const e1 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], e2 = [c[0] - a[0], c[1] - a[1], c[2] - a[2]], h = [-dz * e2[1], dz * e2[0] - dx * e2[2], dx * e2[1]], det = e1[0] * h[0] + e1[1] * h[1] + e1[2] * h[2]; if (Math.abs(det) < 1e-12) continue;
    const s = [CX - a[0], y - a[1], CZ - a[2]], u = (s[0] * h[0] + s[1] * h[1] + s[2] * h[2]) / det; if (u < -1e-4 || u > 1.0001) continue; const q = [s[1] * e1[2] - s[2] * e1[1], s[2] * e1[0] - s[0] * e1[2], s[0] * e1[1] - s[1] * e1[0]], v = (dx * q[0] + dz * q[2]) / det; if (v < -1e-4 || u + v > 1.0001) continue;
    const t = (e2[0] * q[0] + e2[1] * q[1] + e2[2] * q[2]) / det; if (t > best) best = t; }
  return best; }
const ZF = -.115, ZB = -.075, L = [];   // desde los clips (adelante) hasta que la correa ya va pegada
for (const n of ['GoggleFrame', 'Strap', 'Metal']) { const p = prim(n), at = p.getAttribute('POSITION'), P = at.getArray(); for (let i = 0; i < P.length / 3; i++) { const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2]; if (y > 1.37 && z > ZF && Math.hypot(x, z - CZ) > .05) L.push({ n, P, i, y, az: Math.atan2(x - CX, z - CZ), r: Math.hypot(x - CX, z - CZ), z }); } }
for (const v of L) { let y = v.y, r = casco(y, v.az); while (r < 0 && y < 1.5) { y += .003; r = casco(y, v.az); } v.h = r; v.d = v.r - r; v.falta = y - v.y; }
const NB = 60, bin = v => Math.min(NB - 1, Math.floor((v.az + Math.PI) / (2 * Math.PI) * NB)), mn = Array(NB).fill(null), mx = Array(NB).fill(null), yy = Array(NB).fill(null); for (const v of L) { const b = bin(v); if (mn[b] == null || v.d < mn[b]) mn[b] = v.d; if (mx[b] == null || v.d > mx[b]) mx[b] = v.d; (yy[b] = yy[b] || []).push(v.y); }
if (process.env.MIDE) { console.log(Object.entries(L.reduce((o, v) => (o[v.n] = (o[v.n] || 0) + 1, o), {}))); for (let b = 0; b < NB; b++) if (mn[b] != null) console.log(((b + .5) / NB * 360 - 180).toFixed(0) + '°', 'cerca', (mn[b] * 1000).toFixed(1), 'lejos', (mx[b] * 1000).toFixed(1), 'mm  y', Math.min(...yy[b]).toFixed(3), Math.max(...yy[b]).toFixed(3), 'falta', Math.max(...L.filter(v => bin(v) === b).map(v => v.falta)).toFixed(3)); process.exit(); }
const suave = a => { let o = a.map((v, i) => v == null ? null : v); for (let k = 0; k < 3; k++) o = o.map((v, i) => v == null ? null : [o[i - 1], v, v, o[i + 1]].filter(q => q != null).reduce((s, q, _, w) => s + q / w.length, 0)); return o; }, lee = (a, v) => { const f = (v.az + Math.PI) / (2 * Math.PI) * NB - .5, i = Math.floor(f), t = f - i, g = k => a[k] ?? a[k + 1] ?? a[k - 1] ?? 0; return g(i) * (1 - t) + g(i + 1) * t; };
const m = suave(mn), M = suave(mx), GR = .0046, HU = .0007, ss = (a, b, x) => { const u = Math.max(0, Math.min(1, (x - a) / (b - a))); return u * u * (3 - 2 * u); }; let mxA = 0;
const alto = v => { let q = v.h; for (const dy of [-.006, -.003, 0, .003]) for (const da of [-.08, -.04, 0, .04, .08]) q = Math.max(q, Math.min(v.h + .006, casco(v.y + dy, v.az + da))); return q; };   // lo más salido del casco alrededor: si no, el casco atraviesa el borde de la correa entre dos vértices
for (const v of L) { const a = lee(m, v), k = GR / Math.max(.004, lee(M, v) - a), w = ss(ZF, ZB, v.z), h = alto(v), r = v.r + (h + HU + (v.n === 'Strap' ? .0004 : 0) + Math.max(0, Math.min(1.1, (v.d - a) * k / GR)) * GR - v.r) * w; mxA = Math.max(mxA, v.r - r);
  v.P[v.i * 3] = CX + Math.sin(v.az) * r; v.P[v.i * 3 + 2] = CZ + Math.cos(v.az) * r;
  const N = prim(v.n).getAttribute('NORMAL').getArray(), s = Math.sin(v.az), c = Math.cos(v.az), i = v.i * 3, nr = N[i] * s + N[i + 2] * c, e = nr * ((1 / k - 1) * w), x = N[i] + s * e, y = N[i + 1], z = N[i + 2] + c * e, l = Math.hypot(x, y, z) || 1; if (N instanceof Float32Array) { N[i] = x / l; N[i + 1] = y / l; N[i + 2] = z / l; } }
for (const n of ['GoggleFrame', 'Strap']) for (const s of ['POSITION', 'NORMAL']) { const a = prim(n).getAttribute(s); a.setArray(a.getArray().slice()); }
await doc.transform(F.draco({ method: 'edgebreaker', quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 13, quantizeColor: 8, quantizeGeneric: 12 }));
const antes = fs.statSync(A).size; fs.writeFileSync(OUT, await io.writeBinary(doc)); console.log(path.basename(OUT), L.length, 'vértices, la correa entra hasta', (mxA * 1000).toFixed(1), 'mm;', antes, '->', fs.statSync(OUT).size, 'bytes');
