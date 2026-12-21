// Service worker: guarda la aplicación para abrirla sin conexión (los datos en línea los gestiona la app).
const V = 'jb-activos-web-v4';
const BASE = ['./', 'index.html', 'estilos.css', 'config.js', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/logo_jb.png',
  'js/app.js', 'js/datos.js', 'js/dominio.js', 'js/fichas.js', 'js/intercambio.js', 'js/pdf.js', 'js/ui.js', 'js/vistas1.js', 'js/vistas2.js', 'js/vistas3.js', 'js/vistas4.js',
  'vendor/supabase.js', 'vendor/jszip.min.js', 'vendor/xlsx.full.min.js', 'vendor/jspdf.umd.min.js', 'vendor/jspdf.plugin.autotable.min.js', 'vendor/qrcode.js'];
self.addEventListener('install', (e) => { e.waitUntil(caches.open(V).then((c) => c.addAll(BASE)).then(() => self.skipWaiting())); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== V).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  // Red primero (para recibir actualizaciones) y caché como respaldo sin conexión.
  e.respondWith(fetch(e.request).then((r) => { if (r.ok) { const c = r.clone(); caches.open(V).then((ca) => ca.put(e.request, c)); } return r; }).catch(() => caches.match(e.request).then((r) => r || caches.match('index.html'))));
});
