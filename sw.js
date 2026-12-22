// Al abrir el juego se carga siempre lo último de main, sin Ctrl+F5.
// - index.html y lo demás: se le pregunta al servidor si cambió; si no cambió, no se vuelve a bajar.
// - models/ y audio/: se guardan con su SHA de git y solo se bajan los que cambiaron (GitHub Pages
//   marca TODOS los archivos como nuevos en cada publicación). Sirve con cambios bajo el mismo nombre.
// No recarga la página ni toca el progreso guardado (localStorage).
const CACHE = 'ski-archivos-v1';
const TREE = 'https://api.github.com/repos/SantiWilli23/ski-beta/git/trees/main?recursive=1';
const SCOPE = new URL('./', self.location).pathname;
const LIST = new URL('__versiones', self.location).href;   // dónde queda guardada la lista de SHA
const HEAVY = /^(models|audio)\//;
let shas = null;   // promesa de { ruta: sha }

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

// Una consulta por cada apertura del juego. Si falla (sin internet o límite de GitHub), la lista queda vacía
// y cada archivo se le pregunta al servidor.
async function downloadList() {
  const cache = await caches.open(CACHE), map = {};
  const ac = new AbortController(), timer = setTimeout(() => ac.abort(), 4000);
  try {
    const r = await fetch(TREE, { cache: 'no-cache', signal: ac.signal });
    if (r.ok) for (const f of (await r.json()).tree) if (f.type === 'blob' && HEAVY.test(f.path)) map[f.path] = f.sha;
  } catch (e) {} finally { clearTimeout(timer); }
  await cache.put(LIST, new Response(JSON.stringify(map))).catch(() => {});
  return map;
}
const savedList = () => caches.match(LIST, { cacheName: CACHE }).then(r => r ? r.json() : downloadList());

// Guarda el archivo con el SHA de lo que de verdad llegó: si la publicación va atrasada respecto de main,
// no coincide con la lista y se vuelve a pedir la próxima vez.
async function save(cache, key, res) {
  try {
    const body = await res.arrayBuffer();
    const head = new TextEncoder().encode('blob ' + body.byteLength + '\0');
    const all = new Uint8Array(head.length + body.byteLength);
    all.set(head); all.set(new Uint8Array(body), head.length);
    const sha = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-1', all)), b => b.toString(16).padStart(2, '0')).join('');
    await cache.put(key, new Response(body, { headers: { 'Content-Type': res.headers.get('Content-Type') || '', 'Content-Length': body.byteLength, 'x-sha': sha } }));
  } catch (e) {}
}

async function heavy(e, url, path) {
  const cache = await caches.open(CACHE), key = url.origin + url.pathname;
  const [list, hit] = await Promise.all([shas || (shas = savedList()), cache.match(key)]);
  if (hit && list[path] && hit.headers.get('x-sha') === list[path]) return hit;
  let res;
  try { res = await fetch(url.href, { cache: 'no-cache' }); }
  catch (err) { if (hit) return hit; throw err; }
  if (res.status === 200) e.waitUntil(save(cache, key, res.clone()));   // el juego lo recibe mientras se guarda
  else if (hit && res.status >= 500) return hit;
  return res;
}

// El audio pide trozos (Range) y hay navegadores que exigen respuesta 206.
async function ranged(req, res) {
  const m = /^bytes=(\d+)-(\d*)$/.exec(req.headers.get('range') || '');
  if (!m || res.status !== 200) return res;
  const buf = await res.arrayBuffer(), a = +m[1], b = m[2] ? Math.min(+m[2], buf.byteLength - 1) : buf.byteLength - 1;
  return new Response(buf.slice(a, b + 1), { status: 206, headers: { 'Content-Type': res.headers.get('Content-Type') || '', 'Content-Range': 'bytes ' + a + '-' + b + '/' + buf.byteLength, 'Content-Length': b - a + 1 } });
}

async function fresh(url) {
  try {
    const r = await fetch(url.href, { cache: 'no-cache' });
    return r.redirected ? Response.redirect(r.url) : r;
  } catch (e) { return fetch(url.href, { cache: 'force-cache' }); }   // sin internet: lo último que haya
}

self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== self.location.origin || !url.pathname.startsWith(SCOPE)) return;
  if (req.mode === 'navigate') { shas = downloadList(); e.waitUntil(shas); e.respondWith(fresh(url)); return; }
  const path = url.pathname.slice(SCOPE.length);
  e.respondWith(HEAVY.test(path) ? heavy(e, url, path).then(r => ranged(req, r)) : fresh(url));
});
