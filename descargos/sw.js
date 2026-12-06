const V = 'descargos-v1';
const ARCHIVOS = ['./', 'index.html', 'manifest.webmanifest', 'css/app.css', 'js/util.js', 'js/reglas.js', 'js/db.js', 'js/ocr.js', 'js/docs.js', 'js/app.js',
  'vendor/jspdf.umd.min.js', 'vendor/docx.umd.js', 'vendor/tess/tesseract.min.js', 'vendor/tess/worker.min.js', 'vendor/tess/tesseract-core-lstm.wasm.js',
  'vendor/tess/tesseract-core-simd-lstm.wasm.js', 'vendor/tess/spa.traineddata.gz', 'icons/icon-192.png', 'icons/icon-512.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(V).then(c => c.addAll(ARCHIVOS)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== V).map(x => caches.delete(x)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then(r => r || fetch(e.request).then(n => { const c = n.clone(); caches.open(V).then(ch => ch.put(e.request, c)); return n; }).catch(() => caches.match('index.html'))));
});
