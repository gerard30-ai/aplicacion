// Service worker mínim: fa l'app instal·lable. No guarda res a la memòria cau (les dades i les pàgines sempre són les actuals).
self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', () => {});
