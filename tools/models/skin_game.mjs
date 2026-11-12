// Esquiador de Tripo -> esqueleto del juego (16 huesos), ya en la pose de reposo del juego (agachado).
// Salida: un GLB con el mismo esqueleto/skin del skier.glb del juego y solo el cuerpo nuevo (cuerpo, cara, gafas).
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import fs from 'fs';
// Uso: node skin_game.mjs <carpeta_de_trabajo>/   (con refs/skier_tripo_final.glb y models/skier.glb dentro). Requiere @gltf-transform/core y @gltf-transform/extensions (no incluidos).
const SKI = (process.argv[2] || '.').replace(/[\/]*$/, '') + '/';
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const tri = await io.read(SKI + 'refs/skier_tripo_final.glb');
const game = await io.read(SKI + 'models/skier.glb');
const S = +(process.env.SC || 1.35);          // escala del cuerpo nuevo respecto del juego

// ---- esqueleto del juego (posición de reposo en el mundo) ----
const skin = game.getRoot().listSkins()[0], joints = skin.listJoints(), JI = {}, G = {};
joints.forEach((j, i) => { JI[j.getName()] = i; G[j.getName()] = j.getWorldTranslation(); });

// ---- huesos del cuerpo nuevo en T-pose (espacio de Tripo, altura 1). Lado L del juego = x negativo de Tripo (el modelo se gira 180° en Y) ----
const T = {
  Pelvis: [0, .46, 0], Spine: [0, .55, 0], Chest: [0, .66, 0], Head: [0, .80, 0], HeadTop: [0, 1.0, 0],
  UpperArmL: [-.13, .80, 0], ForearmL: [-.28, .80, 0], HandL: [-.40, .80, 0], HandTipL: [-.47, .80, 0],
  UpperArmR: [.13, .80, 0], ForearmR: [.28, .80, 0], HandR: [.40, .80, 0], HandTipR: [.47, .80, 0],
  ThighL: [-.065, .42, 0], ShinL: [-.07, .23, 0], FootL: [-.085, .08, 0], ToeL: [-.09, .03, .11],
  ThighR: [.065, .42, 0], ShinR: [.07, .23, 0], FootR: [.085, .08, 0], ToeR: [.09, .03, .11],
};
// T -> T' : giro de 180° en Y (Tripo mira a +z, el juego a -z) y escala
const tp = p => [-p[0] * S, p[1] * S, -p[2] * S];
const Tp = {}; for (const k in T) Tp[k] = tp(T[k]);

// hueso: [nombre, extremo en T, extremo en el juego]
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const len = a => Math.hypot(a[0], a[1], a[2]), nrm = a => mul(a, 1 / (len(a) || 1)), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const g = n => [G[n][0], G[n][1], G[n][2]];
const dirG = (from, to) => nrm(sub(g(to), g(from)));
const bones = [];
function B(name, tEnd, gEnd) { bones.push({ name, A_t: Tp[name], B_t: Tp[tEnd], A_g: g(name), B_g: gEnd }); }
B('Pelvis', 'Spine', g('Spine')); B('Spine', 'Chest', g('Chest')); B('Chest', 'Head', g('Head'));
B('Head', 'HeadTop', add(g('Head'), mul(dirG('Chest', 'Head'), len(sub(Tp.HeadTop, Tp.Head)))));
for (const s of ['L', 'R']) {
  B('UpperArm' + s, 'Forearm' + s, g('Forearm' + s)); B('Forearm' + s, 'Hand' + s, g('Hand' + s));
  B('Hand' + s, 'HandTip' + s, add(g('Hand' + s), mul(dirG('Forearm' + s, 'Hand' + s), len(sub(Tp['HandTip' + s], Tp['Hand' + s])))));
  B('Thigh' + s, 'Shin' + s, g('Shin' + s)); B('Shin' + s, 'Foot' + s, g('Foot' + s));
  B('Foot' + s, 'Toe' + s, add(g('Foot' + s), sub(Tp['Toe' + s], Tp['Foot' + s])));   // el pie queda plano, sin giro
}
// rotación de arco mínimo u -> v como matriz 3x3 (filas)
function rotUV(u, v) {
  const c = dot(u, v);
  if (c > 0.999999) return [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  let a, w;
  if (c < -0.999999) { a = Math.abs(u[0]) < 0.9 ? cross(u, [1, 0, 0]) : cross(u, [0, 1, 0]); a = nrm(a); const [x, y, z] = a; return [[2 * x * x - 1, 2 * x * y, 2 * x * z], [2 * x * y, 2 * y * y - 1, 2 * y * z], [2 * x * z, 2 * y * z, 2 * z * z - 1]]; }
  a = cross(u, v); w = 1 + c; const n = Math.hypot(a[0], a[1], a[2], w), x = a[0] / n, y = a[1] / n, z = a[2] / n, ww = w / n;
  return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * ww), 2 * (x * z + y * ww)], [2 * (x * y + z * ww), 1 - 2 * (x * x + z * z), 2 * (y * z - x * ww)], [2 * (x * z - y * ww), 2 * (y * z + x * ww), 1 - 2 * (x * x + y * y)]];
}
const mv = (M, p) => [M[0][0] * p[0] + M[0][1] * p[1] + M[0][2] * p[2], M[1][0] * p[0] + M[1][1] * p[1] + M[1][2] * p[2], M[2][0] * p[0] + M[2][1] * p[1] + M[2][2] * p[2]];
for (const b of bones) {
  const dt = sub(b.B_t, b.A_t), dg = sub(b.B_g, b.A_g), lt = len(dt), lg = len(dg);
  b.u = nrm(dt); b.R = rotUV(b.u, nrm(dg)); b.k = lg / lt; b.idx = JI[b.name];
  // las piernas largas del juego: se estira solo a lo largo del hueso
  b.k = Math.min(b.k, 1.7);
}
const segDist = (p, a, b) => { const ab = sub(b, a), ap = sub(p, a); let t = dot(ap, ab) / (dot(ab, ab) || 1); t = Math.max(0, Math.min(1, t)); const c = add(a, mul(ab, t)); return len(sub(p, c)); };
function pose(p) {   // p en T' -> [posición, pesos, matriz para normales]
  const ds = bones.map(b => segDist(p, b.A_t, b.B_t));
  const dmin = Math.min(...ds);
  let ws = ds.map(d => d <= dmin + 0.06 ? 1 / Math.pow(d + 0.012, 4) : 0);
  // quedarse con los 4 mayores
  const order = ws.map((w, i) => [w, i]).sort((x, y) => y[0] - x[0]).slice(0, 4);
  const sum = order.reduce((s, o) => s + o[0], 0);
  const use = order.map(([w, i]) => [w / sum, i]).filter(o => o[0] > 0.01);
  const s2 = use.reduce((s, o) => s + o[0], 0);
  let out = [0, 0, 0]; const info = [];
  for (const [w0, i] of use) {
    const w = w0 / s2, b = bones[i], d = sub(p, b.A_t), al = dot(d, b.u), sc = add(d, mul(b.u, al * (b.k - 1)));
    out = add(out, mul(add(b.A_g, mv(b.R, sc)), w)); info.push([w, i]);
  }
  return { out, info, use: use.map(([w, i]) => [w / s2, i]) };
}

// ---- construir el documento de salida a partir del skier.glb del juego (mismo esqueleto) ----
const bodyNode = game.getRoot().listNodes().find(n => n.getSkin());
const oldMesh = bodyNode.getMesh();
for (const p of oldMesh.listPrimitives()) { for (const s of p.listSemantics()) p.getAttribute(s)?.dispose(); p.getIndices()?.dispose(); p.dispose(); }
const oldMats = game.getRoot().listMaterials();
const mesh = game.createMesh('NewBody');
const matCache = new Map();
function material(srcMat) {
  if (matCache.has(srcMat)) return matCache.get(srcMat);
  const m = game.createMaterial(srcMat.getName() || 'Mat').setBaseColorFactor(srcMat.getBaseColorFactor()).setRoughnessFactor(0.8).setMetallicFactor(0);
  const tex = srcMat.getBaseColorTexture();
  if (tex) m.setBaseColorTexture(game.createTexture(tex.getName() || 'tex').setImage(tex.getImage()).setMimeType(tex.getMimeType()));
  matCache.set(srcMat, m); return m;
}
const headIdx = JI.Head;
let nv = 0;
for (const sm of tri.getRoot().listMeshes()) for (const p of sm.listPrimitives()) {
  const P = p.getAttribute('POSITION'), N = p.getAttribute('NORMAL'), U = p.getAttribute('TEXCOORD_0'), I = p.getIndices(), n = P.getCount();
  const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), jnt = new Uint16Array(n * 4), wgt = new Uint8Array(n * 4);
  const isBody = sm.getName().startsWith('tripo_mesh');
  const v = [0, 0, 0], nn = [0, 0, 0];
  for (let i = 0; i < n; i++) {
    P.getElement(i, v); const q = tp(v);
    if (isBody) {
      const r = pose(q); pos.set(r.out, i * 3);
      if (N) { N.getElement(i, nn); const nq = [-nn[0], nn[1], -nn[2]]; let o = [0, 0, 0]; for (const [w, k] of r.use) o = add(o, mul(mv(bones[k].R, nq), w)); const l = len(o) || 1; nor.set([o[0] / l, o[1] / l, o[2] / l], i * 3); }
      // pesos a 8 bits que suman 255
      let acc = 0; const ws = r.use.map(([w]) => Math.round(w * 255)); ws.forEach(w => acc += w); if (ws.length) ws[0] += 255 - acc;
      r.use.forEach(([w, k], c) => { jnt[i * 4 + c] = bones[k].idx; wgt[i * 4 + c] = ws[c]; });
    } else {
      // cara y gafas: siguen al hueso de la cabeza (se mueven con él, rígidas)
      const b = bones.find(x => x.name === 'Head'), d = sub(q, b.A_t), al = dot(d, b.u), sc = add(d, mul(b.u, al * (b.k - 1)));
      pos.set(add(b.A_g, mv(b.R, sc)), i * 3);
      if (N) { N.getElement(i, nn); const o = mv(b.R, [-nn[0], nn[1], -nn[2]]); nor.set(o, i * 3); }
      jnt[i * 4] = headIdx; wgt[i * 4] = 255;
    }
  }
  const prim = game.createPrimitive();
  prim.setAttribute('POSITION', game.createAccessor().setType('VEC3').setArray(pos));
  if (N) prim.setAttribute('NORMAL', game.createAccessor().setType('VEC3').setArray(nor));
  if (U) prim.setAttribute('TEXCOORD_0', game.createAccessor().setType('VEC2').setArray(new Float32Array(U.getArray())));
  prim.setAttribute('JOINTS_0', game.createAccessor().setType('VEC4').setArray(jnt));
  prim.setAttribute('WEIGHTS_0', game.createAccessor().setType('VEC4').setArray(wgt).setNormalized(true));
  prim.setIndices(game.createAccessor().setType('SCALAR').setArray(new Uint32Array(I.getArray())));
  prim.setMaterial(material(p.getMaterial()));
  mesh.addPrimitive(prim); nv += n;
}
bodyNode.setMesh(mesh);
oldMesh.dispose(); for (const m of oldMats) m.dispose();
for (const t of game.getRoot().listTextures()) if (!t.listParents().some(p => p.propertyType === 'Material')) t.dispose();
fs.mkdirSync(SKI + 'artifact/models', { recursive: true });
const out = SKI + 'artifact/models/skier_new.glb';
await io.write(out, game);
console.log('ok', nv, 'vértices', (fs.statSync(out).size / 1e6).toFixed(1), 'MB', 'huesos', bones.map(b => b.name + ':' + b.k.toFixed(2)).join(' '));
