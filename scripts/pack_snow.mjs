// Empaqueta las texturas de nieve (JPEG) en models/snow_v2.wasm: 4 bytes con el largo del índice JSON, el índice [{n, o, l}] y los bytes.
// Uso: node scripts/pack_snow.mjs <carpeta con los .jpg>
import fs from 'fs';
const dir = process.argv[2], names = ['polvo_c', 'polvo_n', 'pana_c', 'pana_n', 'sastrugi_c', 'hielo_c', 'var'];
const bufs = names.map(n => fs.readFileSync(`${dir}/${n}.jpg`)); let o = 0;
const idx = Buffer.from(JSON.stringify(names.map((n, i) => { const e = { n, o, l: bufs[i].length }; o += bufs[i].length; return e; })));
const h = Buffer.alloc(4); h.writeUInt32LE(idx.length);
fs.writeFileSync('models/snow_v2.wasm', Buffer.concat([h, idx, ...bufs]));
console.log('models/snow_v2.wasm', fs.statSync('models/snow_v2.wasm').size, 'bytes');
