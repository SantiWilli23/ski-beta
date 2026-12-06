// Comprobaciones del repositorio. Uso: node scripts/check.mjs
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
let fails = 0;
const ok = m => console.log('  ok    ' + m);
const bad = m => { fails++; console.log('  FALLA ' + m); };
const rd = p => fs.readFileSync(path.join(root, p), 'utf8');

// 1. Scripts en línea de index.html
console.log('index.html');
const html = rd('index.html');
const inline = [...html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]);
if (inline.length === 3) ok('3 scripts en línea'); else bad(`se esperaban 3 scripts en línea y hay ${inline.length}`);
inline.forEach((code, i) => {
  try { new vm.Script(code, { filename: `index.html#script${i + 1}` }); ok(`script ${i + 1} con sintaxis válida (${code.length} caracteres)`); }
  catch (e) { bad(`script ${i + 1}: ${e.message}`); }
});

// 2. Archivos de modelos que carga el juego
console.log('modelos');
const listOf = name => {
  const m = html.match(new RegExp('const ' + name + '\\s*=\\s*(\\[[^\\]]*\\])'));
  if (!m) { bad('no se encontró ' + name + ' en index.html'); return []; }
  return JSON.parse(m[1].replace(/'/g, '"'));
};
const NEW_CRIT = listOf('NEW_CRIT').concat(listOf('NEW_SKIER'), listOf('NEW_ESQ')), NEW_ST = listOf('NEW_ST'), OLD_KEYS = listOf('OLD_KEYS');
for (const n of NEW_CRIT.concat(NEW_ST)) if (!fs.existsSync(path.join(root, 'models', n + '.wasm'))) bad(`falta models/${n}.wasm`);
for (const k of OLD_KEYS) if (!fs.existsSync(path.join(root, 'models/old', k + '.wasm'))) bad(`falta models/old/${k}.wasm`);
ok(`${NEW_CRIT.length + NEW_ST.length} modelos nuevos y ${OLD_KEYS.length} antiguos revisados`);
if (OLD_KEYS.length !== 47) bad(`OLD_KEYS tiene ${OLD_KEYS.length} claves (se esperaban 47)`);

// 3. models.js
const js = rd('models/models.js');
const mm = js.match(/^window\.MODELS = (\{[\s\S]*\});?\s*$/);
if (!mm) bad('models/models.js no tiene el formato esperado');
else {
  const obj = JSON.parse(mm[1]), keys = Object.keys(obj);
  if (keys.length === 47) ok('models.js tiene 47 claves'); else bad(`models.js tiene ${keys.length} claves`);
  const oldFiles = fs.readdirSync(path.join(root, 'models/old')).filter(f => f.endsWith('.wasm')).map(f => f.slice(0, -5)).sort();
  if (JSON.stringify([...keys].sort()) === JSON.stringify(oldFiles)) ok('las claves de models.js coinciden con models/old/*.wasm'); else bad('las claves de models.js no coinciden con models/old/*.wasm');
  if (JSON.stringify(keys) === JSON.stringify(OLD_KEYS)) ok('el orden coincide con OLD_KEYS'); else bad('el orden de models.js no coincide con OLD_KEYS');
  let same = 0;
  for (const k of keys) {
    const f = path.join(root, 'models/old', k + '.wasm');
    if (fs.existsSync(f) && Buffer.from(obj[k].slice(obj[k].indexOf(',') + 1), 'base64').equals(fs.readFileSync(f))) same++; else bad('contenido distinto: ' + k);
  }
  ok(`${same}/${keys.length} modelos de models.js idénticos a sus .wasm`);
}

// 4. Privacidad y tamaño
console.log('privacidad y tamaño');
const skipDir = new Set(['node_modules', '.git', 'dist', 'worktrees']);
const textExt = new Set(['.html', '.js', '.mjs', '.cjs', '.json', '.md', '.py', '.txt', '.yml', '.yaml']);
const pathRe = /[A-Za-z]:\\Users\\/, mailRe = /[\w.+-]+@[A-Za-z][\w-]*(\.[A-Za-z][\w-]*)*\.[A-Za-z]{2,}\b/;
const big = [], leaks = [];
const walk = dir => {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name), rel = path.relative(root, p).split(path.sep).join('/');
    if (e.isDirectory()) { if (!skipDir.has(e.name)) walk(p); continue; }
    if (fs.statSync(p).size > 50 * 1024 * 1024) big.push(rel);
    const isText = textExt.has(path.extname(e.name).toLowerCase()) || e.name.startsWith('.git') || e.name === 'LICENSE';
    if (!isText || rel === 'models/models.js') continue;
    for (const [i, line] of fs.readFileSync(p, 'utf8').split('\n').entries()) {
      // la línea de datos de index.html (~1,6 M de caracteres) se revisa aparte con expresiones acotadas
      if (rel === 'index.html' && line.length > 500000) {
        if (pathRe.test(line)) leaks.push(`${rel}:${i + 1} ruta de usuario en la línea de datos`);
        if (/[\w.+-]{2,}@(gmail|hotmail|outlook|yahoo)\.[a-z]+/i.test(line)) leaks.push(`${rel}:${i + 1} posible correo en la línea de datos`);
        continue;
      }
      if (pathRe.test(line)) leaks.push(`${rel}:${i + 1} ruta de usuario`);
      if (mailRe.test(line)) leaks.push(`${rel}:${i + 1} posible correo`);
    }
  }
};
walk(root);
if (leaks.length) leaks.forEach(l => bad(l)); else ok('sin rutas de usuario ni correos en archivos de texto');
if (big.length) big.forEach(b => bad('archivo de más de 50 MB: ' + b)); else ok('ningún archivo supera 50 MB');

console.log(fails ? `\n${fails} comprobación(es) fallida(s)` : '\nTodo en orden');
process.exit(fails ? 1 : 0);
