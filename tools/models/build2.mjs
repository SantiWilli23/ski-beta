// Monta la cara escaneada (Lee Perry-Smith, CC BY 3.0) y unas antiparras en el esquiador de Tripo.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import fs from 'fs'; import path from 'path'; import jpeg from 'jpeg-js';
const root = process.argv[2], io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const C = {
  cx: 0.006, eyeY: 0.922, s: 0.027, faceY: 0.9353, faceZ: 0.058, eyeScanY: 1.9, planeScanZ: 1.0,   // colocación de la cara
  ellX: 0.07, ellY: 0.055, ellCY: 0.895, push: 0.05,                                  // hueco bajo el casco
  R: 0.076, frontZ: 0.1, thM: 0.74, hh: 0.0188,                                          // antiparras
};
const sm = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

const doc = await io.read(path.join(root, 'dl2/latest.glb')), R = doc.getRoot(), buf = R.listBuffers()[0], scene = R.listScenes()[0];
const suitP = R.listMeshes()[0].listPrimitives()[0], P = suitP.getAttribute('POSITION'), Nrm = suitP.getAttribute('NORMAL');
// 1) la cara negra se hunde hacia adentro para que la cara nueva quede metida bajo el casco
const v = [0, 0, 0], t = [0, 0], ptsHead = [], N = P.getCount(), UV = suitP.getAttribute('TEXCOORD_0'), idxS = suitP.getIndices();
const img = jpeg.decode(suitP.getMaterial().getBaseColorTexture().getImage(), { useTArray: true, maxMemoryUsageInMB: 4000 });
const cloth = (u, w) => { const x = Math.min(img.width - 1, Math.floor(u * img.width)), y = Math.min(img.height - 1, Math.floor(w * img.height)), o = (y * img.width + x) * 4, r = img.data[o], g = img.data[o + 1], b = img.data[o + 2]; return (r > 150 && g < 140 && b < 100) || (b > r + 60 && b > 140); };
// interior del gorro en negro: se pintan en la textura los triángulos que quedan dentro de la abertura
{ const cz0 = 0.0075, A = [0, 0, 0], B = [0, 0, 0], Cc = [0, 0, 0], ua = [0, 0], ub = [0, 0], uc = [0, 0]; let painted = 0;
  const W = img.width, Hh = img.height, d = img.data;
  for (let q = 0; q < idxS.getCount(); q += 3) { const ia = idxS.getScalar(q), ib = idxS.getScalar(q + 1), ic = idxS.getScalar(q + 2); P.getElement(ia, A); P.getElement(ib, B); P.getElement(ic, Cc);
    const y = (A[1] + B[1] + Cc[1]) / 3, x = (A[0] + B[0] + Cc[0]) / 3, z = (A[2] + B[2] + Cc[2]) / 3; const rd = Math.hypot(x - C.cx, z - cz0); if (y < 0.848 || y > 0.936 || rd > (y > 0.885 ? 0.082 : 0.0745)) continue;
    UV.getElement(ia, ua); UV.getElement(ib, ub); UV.getElement(ic, uc); if ((y > 0.93 || rd > 0.0745) && cloth((ua[0] + ub[0] + uc[0]) / 3, (ua[1] + ub[1] + uc[1]) / 3)) continue;
    const x0 = ua[0] * W, y0 = ua[1] * Hh, x1 = ub[0] * W, y1 = ub[1] * Hh, x2 = uc[0] * W, y2 = uc[1] * Hh, den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2); if (Math.abs(den) < 1e-6) continue;
    for (let py = Math.max(0, Math.floor(Math.min(y0, y1, y2)) - 2); py <= Math.min(Hh - 1, Math.ceil(Math.max(y0, y1, y2)) + 2); py++) for (let px = Math.max(0, Math.floor(Math.min(x0, x1, x2)) - 2); px <= Math.min(W - 1, Math.ceil(Math.max(x0, x1, x2)) + 2); px++) { const l0 = ((y1 - y2) * (px + .5 - x2) + (x2 - x1) * (py + .5 - y2)) / den, l1 = ((y2 - y0) * (px + .5 - x2) + (x0 - x2) * (py + .5 - y2)) / den, l2 = 1 - l0 - l1, m = 2.5 / Math.sqrt(Math.abs(den)); if (l0 < -m || l1 < -m || l2 < -m) continue; const o = (py * W + px) * 4; d[o] = 7; d[o + 1] = 7; d[o + 2] = 9; }
    painted++; }
  suitP.getMaterial().getBaseColorTexture().setImage(new Uint8Array(jpeg.encode({ data: d, width: W, height: Hh }, 92).data)); console.log('painted tris', painted); }
let mask = new Float32Array(N);
for (let i = 0; i < N; i++) { P.getElement(i, v); if (v[1] > 0.84 && v[1] < 0.96) ptsHead.push(v.slice()); if (v[2] > 0.02) { const e = Math.hypot((v[0] - C.cx) / C.ellX, (v[1] - C.ellCY) / C.ellY), k = (1 - sm(0.72, 1.0, e)) * (1 - sm(0.936, 0.946, v[1])); UV.getElement(i, t); if (k > 0 && !cloth(t[0], t[1])) mask[i] = k; const box = (1 - sm(0.038, 0.054, Math.abs(v[0] - C.cx))) * sm(0.846, 0.856, v[1]) * (1 - sm(0.905, 0.92, v[1])); if (box > mask[i]) mask[i] = box; } }
for (let pass = 0; pass < 3; pass++) { const sum = new Float32Array(N), cnt = new Uint16Array(N); for (let q = 0; q < idxS.getCount(); q += 3) { const tri = [idxS.getScalar(q), idxS.getScalar(q + 1), idxS.getScalar(q + 2)]; for (const i of tri) for (const j of tri) { sum[i] += mask[j]; cnt[i]++; } } for (let i = 0; i < N; i++) if (cnt[i]) mask[i] = sum[i] / cnt[i]; }
let moved = 0; for (let i = 0; i < N; i++) if (mask[i] > 0.002) { P.getElement(i, v); v[2] -= C.push * mask[i]; P.setElement(i, v); moved++; } console.log('moved', moved);

const addMesh = (name, pos, nor, uv, idx, mat) => {
  const prim = doc.createPrimitive().setMaterial(mat)
    .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(pos)).setBuffer(buf))
    .setAttribute('NORMAL', doc.createAccessor().setType('VEC3').setArray(new Float32Array(nor)).setBuffer(buf))
    .setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(idx)).setBuffer(buf));
  if (uv) prim.setAttribute('TEXCOORD_0', doc.createAccessor().setType('VEC2').setArray(new Float32Array(uv)).setBuffer(buf));
  const mesh = doc.createMesh(name).addPrimitive(prim), node = doc.createNode(name).setMesh(mesh); scene.addChild(node); return node; };
const normalsOf = (pos, idx) => { const n = new Float32Array(pos.length); for (let t = 0; t < idx.length; t += 3) { const a = idx[t] * 3, b = idx[t + 1] * 3, c = idx[t + 2] * 3, ux = pos[b] - pos[a], uy = pos[b + 1] - pos[a + 1], uz = pos[b + 2] - pos[a + 2], vx = pos[c] - pos[a], vy = pos[c + 1] - pos[a + 1], vz = pos[c + 2] - pos[a + 2], nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; for (const q of [a, b, c]) { n[q] += nx; n[q + 1] += ny; n[q + 2] += nz; } } for (let i = 0; i < n.length; i += 3) { const l = Math.hypot(n[i], n[i + 1], n[i + 2]) || 1; n[i] /= l; n[i + 1] /= l; n[i + 2] /= l; } return [...n]; };

// 2) cara descargada (avatar masculino de Ready Player Me, repositorio readyplayerme/visage): solo la cara, sin cuello
{
  const hd = await io.read(path.join(root, 'head3/half-body.glb')), hm = hd.getRoot().listMeshes().find(m => m.getName() === 'Wolf3D_Avatar'), hp = hm.listPrimitives()[0], H = hp.getAttribute('POSITION'), Hn = hp.getAttribute('NORMAL'), Hu = hp.getAttribute('TEXCOORD_0'), Hi = hp.getIndices(), Ht = hp.getMaterial().getBaseColorTexture();
  const F = { s: 0.46, mouthY: 0.881, noseZ: 0.086, srcMouthY: 0.5812, srcNoseZ: 0.106 };
  const Nh = H.getCount(), par = new Int32Array(Nh).map((_, i) => i), fnd = x => { while (par[x] !== x) { par[x] = par[par[x]]; x = par[x]; } return x; }, seen = new Map();
  for (let i = 0; i < Nh; i++) { const k = H.getElement(i, [0, 0, 0]).map(a => Math.round(a * 1e4)).join(','); if (seen.has(k)) par[fnd(i)] = fnd(seen.get(k)); else seen.set(k, i); }
  for (let t = 0; t < Hi.getCount(); t += 3) { const a = Hi.getScalar(t), b = Hi.getScalar(t + 1), c = Hi.getScalar(t + 2); par[fnd(b)] = fnd(a); par[fnd(c)] = fnd(a); }
  const cnt = new Map(); for (let t = 0; t < Hi.getCount(); t += 3) { const r = fnd(Hi.getScalar(t)); cnt.set(r, (cnt.get(r) || 0) + 1); } const headRoot = [...cnt].sort((a, b) => b[1] - a[1])[0][0];
  const inside = (q, i) => fnd(i) === headRoot && q[1] > 0.530 && q[1] < 0.683 && q[2] > -0.0205;
  const map = new Map(), pos = [], nor = [], uv = [], idx = [], g = i => { if (!map.has(i)) { map.set(i, pos.length / 3); const q = H.getElement(i, [0, 0, 0]), n = Hn.getElement(i, [0, 0, 0]), u = Hu.getElement(i, [0, 0]); pos.push(C.cx + q[0] * F.s, F.mouthY + (q[1] - F.srcMouthY) * F.s, F.noseZ + (q[2] - F.srcNoseZ) * F.s); nor.push(...n); uv.push(u[0], u[1]); } return map.get(i); };
  for (let t = 0; t < Hi.getCount(); t += 3) { const a = Hi.getScalar(t), b = Hi.getScalar(t + 1), c = Hi.getScalar(t + 2); if ([a, b, c].every(i => inside(H.getElement(i, [0, 0, 0]), i))) idx.push(g(a), g(b), g(c)); }
  const tex = doc.createTexture('face_col').setImage(Ht.getImage()).setMimeType(Ht.getMimeType());
  const m = doc.createMaterial('Face').setBaseColorTexture(tex).setRoughnessFactor(0.7).setMetallicFactor(0).setDoubleSided(true);
  addMesh('Face', pos, nor, uv, idx, m); console.log('face tris', idx.length / 3);
}
// 3) antiparras: lente curva, marco y correa que rodea el casco
{
  const lensM = doc.createMaterial('GoggleLens').setBaseColorFactor([0.1, 0.5, 0.95, 1]).setMetallicFactor(0.85).setRoughnessFactor(0.12).setEmissiveFactor([0.02, 0.09, 0.2]);
  const frameM = doc.createMaterial('GoggleFrame').setBaseColorFactor([0.035, 0.04, 0.05, 1]).setMetallicFactor(0).setRoughnessFactor(0.45).setDoubleSided(true);
  const strapM = doc.createMaterial('GoggleStrap').setBaseColorFactor([0.06, 0.07, 0.11, 1]).setMetallicFactor(0).setRoughnessFactor(0.8).setDoubleSided(true);
  const z0 = C.frontZ - C.R, A = 56, sEll = a => { const c = Math.abs(Math.cos(a)), s = Math.abs(Math.sin(a)); return Math.pow(Math.pow(c, 4) + Math.pow(s, 4), -1 / 4); };
  const P3 = (a, r, dR, nose) => { const rho = sEll(a) * r, th = C.thM * rho * Math.cos(a); let h = C.hh * rho * Math.sin(a); const Rr = C.R + dR; if (nose && h < 0) h *= 1 - 0.32 * Math.exp(-Math.pow(th / 0.2, 2)); return [C.cx + Rr * Math.sin(th), C.eyeY + h, z0 + Rr * Math.cos(th)]; };
  const ringMesh = (rings, wrapCenter) => { const pos = [], idx = [], n = rings.length; for (const [r, d, nose] of rings) for (let a = 0; a < A; a++) pos.push(...P3(a / A * 2 * Math.PI, r, d, nose)); for (let j = 0; j < n - 1; j++) for (let a = 0; a < A; a++) { const p = j * A + a, q = j * A + (a + 1) % A, p2 = (j + 1) * A + a, q2 = (j + 1) * A + (a + 1) % A; idx.push(p, p2, q, q, p2, q2); } if (wrapCenter) { const c = pos.length / 3; pos.push(...P3(0, 0, wrapCenter, false)); for (let a = 0; a < A; a++) idx.push(c, (n - 1) * A + (a + 1) % A, (n - 1) * A + a); } return { pos, idx }; };
  const flip = o => { for (let t = 0; t < o.idx.length; t += 3) { const b = o.idx[t + 1]; o.idx[t + 1] = o.idx[t + 2]; o.idx[t + 2] = b; } return o; };
  const L = flip(ringMesh([[1.0, 0.0012, true], [0.75, 0.0030, true], [0.45, 0.0040, true]], 0.0044)); addMesh('GoggleLens', L.pos, normalsOf(L.pos, L.idx), null, L.idx, lensM);
  const F = ringMesh([[0.96, 0.002, true], [1.03, 0.0056, true], [1.16, 0.0056, true], [1.24, 0.0005, true], [1.26, -0.008, true]], 0); flip(F); addMesh('GoggleFrame', F.pos, normalsOf(F.pos, F.idx), null, F.idx, frameM);
  // correa: toma la superficie real del casco, ángulo por ángulo
  const cz = 0.0075, y0 = C.eyeY + 0.002, hw = 0.0125, Ns = 72, band = ptsHead.filter(q => Math.abs(q[1] - y0) < 0.016), rad = new Float32Array(Ns).fill(0);
  for (const q of band) { const a = Math.atan2(q[0] - C.cx, q[2] - cz), k = ((Math.round((a + Math.PI) / (2 * Math.PI) * Ns) % Ns) + Ns) % Ns; rad[k] = Math.max(rad[k], Math.hypot(q[0] - C.cx, q[2] - cz)); }
  for (let p = 0; p < 4; p++) { const c = rad.slice(); for (let k = 0; k < Ns; k++) { const a = c[(k + Ns - 1) % Ns], b = c[(k + 1) % Ns]; if (!rad[k]) rad[k] = Math.max(a, b); else rad[k] = Math.max(c[k], (a + 2 * c[k] + b) / 4); } }
  const pos = [], idx = [], Th0 = C.thM * 0.98, pts = []; for (let k = 0; k < Ns; k++) { const a = (k / Ns) * 2 * Math.PI - Math.PI; if (Math.abs(a) < 0.72) continue; pts.push(k); }
  pts.sort((a, b) => ((a + Ns / 2) % Ns) - ((b + Ns / 2) % Ns));
  pts.forEach(k => { const a = (k / Ns) * 2 * Math.PI - Math.PI, r = rad[k] + 0.0028, x = C.cx + r * Math.sin(a), z = cz + r * Math.cos(a); pos.push(x, y0 + hw, z, x, y0 - hw, z); });
  for (let j = 0; j < pts.length - 1; j++) { const p = j * 2; idx.push(p, p + 1, p + 2, p + 2, p + 1, p + 3); }
  addMesh('GoggleStrap', pos, normalsOf(pos, idx), null, idx, strapM);
}
fs.mkdirSync(path.join(root, 'out'), { recursive: true });
const out = path.join(root, 'out/skier_final.glb'); await io.write(out, doc); const glb = fs.readFileSync(out); console.log('glb bytes', glb.length);
// página de vista previa con el GLB incrustado
const html = `<!doctype html><meta charset=utf-8><title>preview</title><style>body{margin:0;background:#3a3f47;display:grid;grid-template-columns:repeat(4,1fr);gap:2px}canvas{width:100%;display:block}</style>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"></script><script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/GLTFLoader.js"></script><script>
const b=atob("${glb.toString('base64')}"),a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);
new THREE.GLTFLoader().parse(a.buffer,'',g=>{const views=[[0.006,0.9,0.75,0.006,0.9,0,18],[0.42,0.94,0.6,0.006,0.9,0,18],[0.75,0.92,0.02,0.006,0.9,0,18],[0.35,1.05,-0.62,0.006,0.9,0,18],[0.006,0.5,1.7,0.006,0.5,0,38],[0.006,0.9,0.42,0.006,0.905,0.03,15],[-0.42,0.82,0.55,0.006,0.9,0,18],[-0.75,0.92,0.02,0.006,0.9,0,18]];
views.forEach(v=>{const s=new THREE.Scene();s.background=new THREE.Color(0x4a505a);s.add(new THREE.HemisphereLight(0xcfe0ff,0x8a8a90,0.75));const d=new THREE.DirectionalLight(0xfff0e0,1.15);d.position.set(0.5,1.6,1.5);s.add(d);const d2=new THREE.DirectionalLight(0xbfd0ff,0.5);d2.position.set(-1,0.8,-1);s.add(d2);s.add(g.scene.clone(true));const c=new THREE.PerspectiveCamera(v[6],1,0.01,20);c.position.set(v[0],v[1],v[2]);c.lookAt(v[3],v[4],v[5]);const r=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});r.setSize(400,400);r.outputEncoding=THREE.sRGBEncoding;document.body.appendChild(r.domElement);r.render(s,c);});document.title='ready';},e=>{document.title='err '+e});
</script>`;
fs.writeFileSync(path.join(root, 'out/preview.html'), html);
