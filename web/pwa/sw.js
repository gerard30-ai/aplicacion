// Service worker: fa l'app instal·lable i que s'obri encara que a l'obra no hi hagi cobertura.
// Primer sempre la xarxa (les pàgines són les actuals); només si no n'hi ha, la còpia guardada de la pantalla.
// Les dades (/api) mai es guarden aquí: les ordres sense cobertura les guarda l'app i les envia quan torna el senyal.
const CAU = 'ppv-v3';
self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CAU).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin || !(u.pathname === '/app' || u.pathname.startsWith('/static/'))) return;
  e.respondWith(fetch(e.request).then(r => { if (r.ok) { const c = r.clone(); caches.open(CAU).then(x => x.put(e.request, c)); } return r; })
    .catch(() => caches.match(e.request, {ignoreSearch: true})));
});
