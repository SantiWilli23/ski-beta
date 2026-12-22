// Comprime la geometría de un GLB con Draco (nota 56). Uso: npm i @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions draco3dgltf && node tools/models/draco.mjs models/lift_v2_*.wasm
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { draco } from '@gltf-transform/functions'; import draco3d from 'draco3dgltf'; import fs from 'fs'; import zlib from 'zlib';
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.encoder': await draco3d.createEncoderModule(), 'draco3d.decoder': await draco3d.createDecoderModule() });
for (const f of process.argv.slice(2)) {
  const a = fs.readFileSync(f), doc = await io.readBinary(new Uint8Array(a));
  await doc.transform(draco({ method: 'edgebreaker', quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 14, quantizeColor: 10 }));
  const out = await io.writeBinary(doc); fs.writeFileSync(f, out);
  console.log(f, a.length, '->', out.length, 'gz', zlib.gzipSync(a).length, '->', zlib.gzipSync(out).length);
}
