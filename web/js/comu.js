// Tema clar/fosc (es guarda al navegador). 'sistema' segueix el del Windows/mòbil
function aplicaTema(t = localStorage.getItem('tema') || 'fosc') {
  const fosc = t === 'fosc' || (t === 'sistema' && matchMedia('(prefers-color-scheme: dark)').matches);
  document.documentElement.dataset.tema = fosc ? 'fosc' : 'clar';
}
aplicaTema();
const MARCA = 'Pressupost per veu';
async function api(url, opts = {}) {
  const r = await fetch(url, {headers: {'Content-Type': 'application/json'}, credentials: 'same-origin', ...opts,
    body: opts.body && typeof opts.body !== 'string' ? JSON.stringify(opts.body) : opts.body});
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.detail || `Error ${r.status}`);
  return d;
}
function toast(t, ms = 3000) { const e = document.createElement('div'); e.className = 'toast'; e.textContent = t; document.body.append(e); setTimeout(() => e.remove(), ms); }
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const eur = n => n == null ? '—' : Number(n).toLocaleString('ca-ES', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + ' €';
async function surt() { const pend = JSON.parse(localStorage.getItem('cua_parts') || '[]').length; if (pend && !confirm(`Tens ${pend} parts sense enviar (sense cobertura). Si surts ara es perdran. Vols sortir igualment?`)) return; try { navigator.serviceWorker && navigator.serviceWorker.controller && navigator.serviceWorker.controller.postMessage('esborra-dades'); if (window.caches) await caches.delete('ppv-dades'); localStorage.removeItem('cua_parts'); } catch (x) {} await api('/api/logout', {method: 'POST'}); location.href = '/'; }
document.querySelectorAll('[data-marca]').forEach(e => e.textContent = MARCA);

if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
