// Service worker: fa l'app instal·lable i que s'obri encara que a l'obra no hi hagi cobertura.
// Primer sempre la xarxa (les pàgines són les actuals); només si no n'hi ha, la còpia guardada de la pantalla.
// Les ordres i els parts sense cobertura els guarda l'app i els envia quan torna el senyal. En sortir es buida la còpia de dades.
const CAU = 'ppv-v4', CAU_API = 'ppv-dades';
self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CAU && k !== CAU_API).map(k => caches.delete(k)))).then(() => self.clients.claim())));
// Per poder MIRAR sense cobertura (agenda, clients, pressupostos, parts, furgoneta): l'última còpia que s'ha vist.
const API_LLEGIR = /^\/api\/(pressupostos(\/\d+)?|agenda|clients(\/fitxa)?|parts|estoc|jo|configuracio)$/;
self.addEventListener('message', e => { if (e.data === 'esborra-dades') caches.delete(CAU_API); });
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method === 'GET' && u.origin === location.origin && API_LLEGIR.test(u.pathname)) {
    e.respondWith(fetch(e.request).then(r => { if (r.ok) { const c = r.clone(); caches.open(CAU_API).then(x => x.put(e.request, c)); } return r; })
      .catch(() => caches.open(CAU_API).then(x => x.match(e.request)).then(r => r || Response.error())));
    return;
  }
  if (e.request.method !== 'GET' || u.origin !== location.origin || !(u.pathname === '/app' || u.pathname.startsWith('/static/'))) return;
  e.respondWith(fetch(e.request).then(r => { if (r.ok) { const c = r.clone(); caches.open(CAU).then(x => x.put(e.request, c)); } return r; })
    .catch(() => caches.match(e.request, {ignoreSearch: true})));
});
