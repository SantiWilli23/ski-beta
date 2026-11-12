// Regenera models/models.js desde models/old/*.wasm (GLB con extensión .wasm), en el orden de models/old/keys.json.
// Formato idéntico al histórico: una sola línea, sin salto final:
//   window.MODELS = {"nombre": "data:model/gltf-binary;base64,...","otro": "data:...",...};
// Uso: node scripts/build-models-js.mjs [--check]   (--check no escribe: solo compara con el archivo actual)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const keys = JSON.parse(fs.readFileSync(path.join(root, 'models/old/keys.json'), 'utf8'));
const entries = keys.map(k => `${JSON.stringify(k)}: "data:model/gltf-binary;base64,${fs.readFileSync(path.join(root, 'models/old', k + '.wasm')).toString('base64')}"`);
const text = 'window.MODELS = {' + entries.join(',') + '};';
const target = path.join(root, 'models/models.js');
if (process.argv.includes('--check')) {
  const same = fs.existsSync(target) && fs.readFileSync(target, 'utf8') === text;
  console.log(same ? 'models.js idéntico al regenerado' : 'models.js DIFIERE del regenerado');
  process.exit(same ? 0 : 1);
}
fs.writeFileSync(target, text);
console.log(`models/models.js escrito (${keys.length} modelos, ${text.length} caracteres)`);
