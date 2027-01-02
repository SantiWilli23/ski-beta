// node simpl.mjs <caras de la piel> <razón>: achica la piel (menos ojos y boca) y deja igual lo demás
import fs from 'node:fs'; import { createRequire } from 'node:module'; import path from 'node:path';
const { MeshoptSimplifier: M } = await import(process.env.MESHOPT || '/home/claude/lib/mo/meshopt_simplifier.js'); await M.ready; M.useExperimentalFeatures = true;
const [nc, rz] = process.argv.slice(2).map(Number), bf = f => { const b = fs.readFileSync(f); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); }, I = new Uint32Array(bf('s_T.bin')), P = new Float32Array(bf('s_P.bin')), K = new Uint8Array(bf('s_K.bin'));
const a = I.slice(0, nc * 3), lib = [], fij = []; for (let i = 0; i < a.length; i += 3) (K[a[i]] && K[a[i + 1]] && K[a[i + 2]] ? fij : lib).push(a[i], a[i + 1], a[i + 2]);
const [r] = M.simplify(new Uint32Array(lib), P, 3, Math.floor(lib.length / 3 * rz * .62) * 3, .02, ['LockBorder']), o = new Uint32Array(r.length + fij.length + I.length - nc * 3); o.set(r); o.set(fij, r.length); o.set(I.slice(nc * 3), r.length + fij.length); fs.writeFileSync('s_O.bin', o); console.log('piel', nc, '->', (r.length + fij.length) / 3);
