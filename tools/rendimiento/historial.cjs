// Mide varios commits (modo --mini: hiperrealista, Baja) y muestra cómo cambiaron las llamadas.
// Uso: node tools/rendimiento/historial.cjs <commit> <commit> ...   (cada uno ~3 min en la nube)
const { execSync } = require('child_process'), fs = require('fs'), path = require('path');
const REPO = path.resolve(__dirname, '../..'), rows = {}, shas = process.argv.slice(2);
for (const c of shas) {
  const d = '/tmp/ski-wt-' + c, out = d + '.json';
  if (!fs.existsSync(d)) execSync(`git worktree add --detach ${d} ${c}`, { cwd: REPO, stdio: 'ignore' });
  console.log('midiendo', c); execSync(`node ${__dirname}/banco.cjs --mini --rapido`, { env: { ...process.env, SKI_REPO: d, SKI_OUT: out }, stdio: 'inherit' });
  const j = JSON.parse(fs.readFileSync(out)); for (const [k, v] of Object.entries(j.filas)) (rows[k] = rows[k] || {})[c] = v;
  execSync(`git worktree remove --force ${d}`, { cwd: REPO, stdio: 'ignore' });
}
let md = `| Escena | ${shas.join(' | ')} |\n|---|${shas.map(() => '---').join('|')}|\n`;
for (const [k, r] of Object.entries(rows)) md += `| ${k} | ${shas.map(c => r[c] ? `${r[c].calls} · ${(r[c].tris / 1e6).toFixed(2)} M · ${r[c].msDraw} ms` : '-').join(' | ')} |\n`;
console.log(md); fs.writeFileSync(path.join(__dirname, 'historial.md'), md);
