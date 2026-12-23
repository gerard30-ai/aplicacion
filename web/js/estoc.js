// Furgoneta: el material que portes a sobre. Botons grans de + i −; a la comanda es descompta el que ja tens.
ICONES.van = '<path d="M3 7h11v9H3zM14 10h4l3 3v3h-7z"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/>';
Object.assign(TEXTOS.ca, {fu_t: 'Furgoneta', fu_d: 'El material que portes a sobre. A la comanda d\'un pressupost es descompta el que ja tens.', fu_art: 'Material', fu_q: 'Quantes', fu_min: 'Mínim',
  fu_afeg: 'Afegeix a la furgoneta', fu_cap: 'Encara no has posat res. Afegeix el que portes sempre (cable, tub, caixes, endolls...).', fu_baix: 'Per sota del mínim', fu_esb: 'Treure aquest material de la llista?', fu_tens: 'a la furgoneta: {n}', fu_mail: 'Correu'});
Object.assign(TEXTOS.es, {fu_t: 'Furgoneta', fu_d: 'El material que llevas encima. En el pedido de un presupuesto se descuenta lo que ya tienes.', fu_art: 'Material', fu_q: 'Cuántos', fu_min: 'Mínimo',
  fu_afeg: 'Añadir a la furgoneta', fu_cap: 'Aún no has puesto nada. Añade lo que llevas siempre (cable, tubo, cajas, enchufes...).', fu_baix: 'Por debajo del mínimo', fu_esb: '¿Quitar este material de la lista?', fu_tens: 'en la furgoneta: {n}', fu_mail: 'Correo'});
Object.assign(TEXTOS.en, {fu_t: 'Van stock', fu_d: 'What you carry in the van. Quote orders subtract what you already have.', fu_art: 'Item', fu_q: 'How many', fu_min: 'Minimum',
  fu_afeg: 'Add to van', fu_cap: 'Nothing yet. Add what you always carry (cable, conduit, boxes, sockets...).', fu_baix: 'Below minimum', fu_esb: 'Remove this item?', fu_tens: 'in the van: {n}', fu_mail: 'Email'});
(function () {
  const pg = document.createElement('div'); pg.id = 'p-estoc'; pg.className = 'pag'; pg.style.display = 'none';
  pg.innerHTML = `<div class="col" style="max-width:800px"><h2>${esc(t('fu_t'))}</h2><p class="mut">${esc(t('fu_d'))}</p>
    <div class="fu-form"><input id="fuA" placeholder="${esc(t('fu_art'))}" list="fuL"><datalist id="fuL"></datalist><input id="fuQ" inputmode="decimal" placeholder="${esc(t('fu_q'))}"><input id="fuM" inputmode="decimal" placeholder="${esc(t('fu_min'))}">
    <button class="b ple" onclick="fuAfegeix()">${ic('plus')}<span>${esc(t('fu_afeg'))}</span></button></div><div id="fuLl"></div></div>`;
  (document.getElementById('p-clients') || document.getElementById('p-parts') || document.body).after(pg);
})();
const _paginaFu = pagina;
pagina = function (p) { _paginaFu(p); document.getElementById('p-estoc').style.display = p === 'estoc' ? '' : 'none'; if (p === 'estoc') carregaEstoc(); };
const _obreMesFu = obreMesMobil;
obreMesMobil = function () {
  _obreMesFu(); const g = document.querySelector('.fons.obert .modal > div'); if (!g) return;
  g.insertAdjacentHTML('afterbegin', `<button class="b vora" style="width:100%;justify-content:flex-start;min-height:56px;font-size:18px" onclick="this.closest('.fons').remove();pagina('estoc')">${ic('van')}<span>${esc(t('fu_t'))}</span></button>`);
};
(function () { const nav = document.querySelector('#tNav [data-tp2="clients"]') || document.querySelector('#tNav [data-tp2="parts"]'); if (nav) { const b = document.createElement('button'); b.dataset.tp2 = 'estoc'; b.textContent = t('fu_t'); b.onclick = () => pagina('estoc'); nav.after(b); } })();
let FU_L = [];
async function carregaEstoc() {
  const r = await api('/api/estoc'); FU_L = r.estoc; const n = q => String(+(+q).toFixed(2)).replace('.', ',');
  fuLl.innerHTML = FU_L.map(x => `<div class="fu-l${x.minim && x.q < x.minim ? ' baix' : ''}"><span class="fu-n"><b>${esc(x.art)}</b>${x.minim ? `<small>${esc(t('fu_min'))}: ${n(x.minim)}${x.q < x.minim ? ' · ' + esc(t('fu_baix')) : ''}</small>` : ''}</span>
    <button class="b fu-b" onclick="fuDelta(${x.id}, -1)" aria-label="−">−</button><b class="fu-q">${n(x.q)}</b><button class="b fu-b" onclick="fuDelta(${x.id}, 1)" aria-label="+">+</button>
    <button class="b ico perill" onclick="fuEsb(${x.id})" aria-label="x">${ic('trash')}</button></div>`).join('') || `<p class="mut" style="font-size:17px;padding:14px 2px">${esc(t('fu_cap'))}</p>`;
}
async function fuAfegeix() { if (!fuA.value.trim()) return; try { await api('/api/estoc', {method: 'POST', body: {art: fuA.value.trim(), q: fuQ.value || 0, minim: fuM.value || 0}}); fuA.value = fuQ.value = fuM.value = ''; carregaEstoc(); } catch (x) { toast(x.message); } }
async function fuDelta(id, d) { await api('/api/estoc/' + id, {method: 'PUT', body: {delta: d}}); carregaEstoc(); }
async function fuEsb(id) { if (!confirm(t('fu_esb'))) return; await api('/api/estoc/' + id, {method: 'DELETE'}); carregaEstoc(); }
