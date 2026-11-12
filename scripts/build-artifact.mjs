// Genera dist/artifact/ para publicarlo como artefacto de Claude.
// Uso: node scripts/build-artifact.mjs [--stamp vNN]
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const out = path.join(root, 'dist', 'artifact');
const si = process.argv.indexOf('--stamp');
const stamp = si > 0 ? process.argv[si + 1] : null;
if (si > 0 && !/^v\d+$/.test(stamp || '')) { console.error('--stamp necesita un valor tipo v53'); process.exit(1); }

const sha = b => crypto.createHash('sha256').update(b).digest('hex');
const src = fs.readFileSync(path.join(root, 'index.html'));
let html = src.toString('utf8');

// Piezas que se quitan (con su salto de línea): cada una debe aparecer EXACTAMENTE una vez
const pieces = [
  ['doctype', /<!doctype html>\r?\n?/gi],
  ['<html>', /<html\b[^>]*>\r?\n?/gi],
  ['<head>', /<head>\r?\n?/gi],
  ['meta charset', /<meta charset="utf-8">\r?\n?/gi],
  ['meta viewport', /<meta name="viewport"[^>]*>\r?\n?/gi],
  ['</head>', /<\/head>\r?\n?/gi],
  ['<body>', /<body>\r?\n?/gi],
  ['</body>', /<\/body>\r?\n?/gi],
  ['</html>', /<\/html>\r?\n?/gi],
];
for (const [name, re] of pieces) {
  const n = (html.match(re) || []).length;
  if (n !== 1) { console.error(`Falla: "${name}" aparece ${n} veces (debe ser 1)`); process.exit(1); }
  html = html.replace(re, '');
}
html = html.replace(/\s+$/, '\n');
if (stamp) html += `\n<!-- ${stamp} -->\n`;

fs.rmSync(out, { recursive: true, force: true });
fs.mkdirSync(path.join(out, 'models', 'old'), { recursive: true });
fs.writeFileSync(path.join(out, 'ski.html'), html);

const files = [];
const add = rel => { const b = fs.readFileSync(path.join(out, rel)); files.push({ path: rel, bytes: b.length, sha256: sha(b) }); };
add('ski.html');
for (const dir of ['models', 'models/old']) {
  for (const f of fs.readdirSync(path.join(root, dir)).filter(f => f.endsWith('.wasm')).sort()) {
    fs.copyFileSync(path.join(root, dir, f), path.join(out, dir, f));
    add(dir + '/' + f);
  }
}
const manifest = { generado_de: 'index.html', index_sha256: sha(src), stamp: stamp || null, files };
fs.writeFileSync(path.join(out, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
const nw = files.filter(f => f.path.endsWith('.wasm')).length;
console.log(`dist/artifact listo: ski.html (${files[0].bytes} bytes) + ${nw} .wasm + manifest.json`);
