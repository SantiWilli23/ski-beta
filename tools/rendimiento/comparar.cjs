// Compara ultimo.json con base.json (la medición anterior guardada) e imprime una tabla Markdown.
const fs = require('fs'), path = require('path');
const rd = f => fs.existsSync(path.join(__dirname, f)) ? JSON.parse(fs.readFileSync(path.join(__dirname, f))) : null;
const U = rd('ultimo.json'), B = rd('base.json');
const pc = (a, b) => b ? ((a - b) / b * 100 >= 0 ? '+' : '') + ((a - b) / b * 100).toFixed(0) + ' %' : '';
let md = `Medido en ${U.motor}, commit ${U.commit}, ${U.fecha}.${B ? ` Comparado con ${B.commit} (${B.fecha}).` : ''}\n\n| Escena · punto · estilo · calidad | Llamadas | ${B ? 'Antes | Cambio | ' : ''}Triángulos | CPU dibujo ms | CPU lógica ms |\n|---|---|${B ? '---|---|' : ''}---|---|---|\n`;
for (const [k, v] of Object.entries(U.filas)) { const o = B && B.filas[k]; md += `| ${k} | ${v.calls} | ${B ? (o ? o.calls : '-') + ' | ' + (o ? pc(v.calls, o.calls) : '') + ' | ' : ''}${(v.tris / 1e6).toFixed(2)} M | ${v.msDraw} | ${v.msStep} |\n`; }
if (U.errores.length) md += `\nErrores de página: ${[...new Set(U.errores)].join('; ')}\n`;
console.log('\n' + md); fs.writeFileSync(path.join(__dirname, 'ultimo.md'), md);
const peor = B ? Object.entries(U.filas).filter(([k, v]) => B.filas[k] && v.calls > B.filas[k].calls * 1.1) : [];
if (peor.length) console.log('AVISO: más de 10 % más llamadas en: ' + peor.map(p => p[0]).join('; '));
