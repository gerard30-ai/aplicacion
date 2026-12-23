// Fitxa de client: tot el que s'ha fet per a cada client (pressupostos, factures, parts, agenda). Es construeix sol.
ICONES.user = '<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>';
Object.assign(TEXTOS.ca, {cl_t: 'Clients', cl_busca: 'Busca un client', cl_cap: 'Encara no hi ha clients: surten sols quan fas pressupostos.', cl_n: '{n} pressupostos', cl_pres: 'Pressupostos',
  cl_fac: 'Factures', cl_parts: 'Parts de feina', cl_ag: 'Agenda', cl_tot: 'Pressupostat', cl_acc: 'Acceptat', cl_pend: 'Per cobrar', cl_hores: 'Hores fetes', cl_truca: 'Truca', cl_wa: 'WhatsApp',
  cl_nou: 'Nou pressupost per a aquest client', cl_res: 'Res encara.', cl_darrer: 'Última feina: {d}', cl_fitxa: 'Fitxa del client', est_esborrany: 'Per fer', est_entregat: 'Enviat', est_acceptat: 'Acceptat', est_rebutjat: 'No l\'ha volgut'});
Object.assign(TEXTOS.es, {cl_t: 'Clientes', cl_busca: 'Busca un cliente', cl_cap: 'Aún no hay clientes: salen solos al hacer presupuestos.', cl_n: '{n} presupuestos', cl_pres: 'Presupuestos',
  cl_fac: 'Facturas', cl_parts: 'Partes de trabajo', cl_ag: 'Agenda', cl_tot: 'Presupuestado', cl_acc: 'Aceptado', cl_pend: 'Por cobrar', cl_hores: 'Horas hechas', cl_truca: 'Llamar', cl_wa: 'WhatsApp',
  cl_nou: 'Nuevo presupuesto para este cliente', cl_res: 'Nada todavía.', cl_darrer: 'Último trabajo: {d}', cl_fitxa: 'Ficha del cliente', est_esborrany: 'Por hacer', est_entregat: 'Enviado', est_acceptat: 'Aceptado', est_rebutjat: 'No lo ha querido'});
Object.assign(TEXTOS.en, {cl_t: 'Customers', cl_busca: 'Search a customer', cl_cap: 'No customers yet: they appear on their own when you make quotes.', cl_n: '{n} quotes', cl_pres: 'Quotes',
  cl_fac: 'Invoices', cl_parts: 'Timesheets', cl_ag: 'Schedule', cl_tot: 'Quoted', cl_acc: 'Accepted', cl_pend: 'To collect', cl_hores: 'Hours worked', cl_truca: 'Call', cl_wa: 'WhatsApp',
  cl_nou: 'New quote for this customer', cl_res: 'Nothing yet.', cl_darrer: 'Last job: {d}', cl_fitxa: 'Customer file', est_esborrany: 'To do', est_entregat: 'Sent', est_acceptat: 'Accepted', est_rebutjat: 'Declined'});

(function () {
  const pg = document.createElement('div'); pg.id = 'p-clients'; pg.className = 'pag'; pg.style.display = 'none';
  pg.innerHTML = `<div class="col" style="max-width:900px"><h2>${esc(t('cl_t'))}</h2><input id="clQ" type="search" class="cl-q" placeholder="${esc(t('cl_busca'))}" oninput="clearTimeout(window._clT);window._clT=setTimeout(carregaClients,250)">
    <div id="clLl"></div><div id="clFx" style="display:none"></div></div>`;
  (document.getElementById('p-agenda') || document.getElementById('p-parts') || document.body).after(pg);
  const nav = document.querySelector('#tNav [data-tp2="agenda"]') || document.querySelector('#tNav [data-tp2="factures"]');
  if (nav) { const b = document.createElement('button'); b.dataset.tp2 = 'clients'; b.textContent = t('cl_t'); b.onclick = () => pagina('clients'); nav.after(b); }
})();
const _paginaCl = pagina;
pagina = function (p) {
  _paginaCl(p);
  document.getElementById('p-clients').style.display = p === 'clients' ? '' : 'none';
  document.querySelectorAll('#tNav [data-tp2], #tBaix [data-tp2]').forEach(b => b.classList.toggle('act', b.dataset.tp2 === p));
  if (p === 'clients') { clFx.style.display = 'none'; clLl.style.display = ''; clQ.style.display = ''; carregaClients(); }
};
// també al menú «Més» del mòbil
const _obreMesCl = obreMesMobil;
obreMesMobil = function () {
  _obreMesCl();
  const g = document.querySelector('.fons.obert .modal > div'); if (!g || !esProp2() && JO.rol_empresa === 'ajudant') return;
  g.insertAdjacentHTML('afterbegin', `<button class="b vora" style="width:100%;justify-content:flex-start;min-height:56px;font-size:18px" onclick="this.closest('.fons').remove();pagina('clients')">${ic('user')}<span>${esc(t('cl_t'))}</span></button>`);
};
const dmy = s => (s || '').slice(0, 10).split('-').reverse().join('/');
async function carregaClients() {
  const r = await api('/api/clients?q=' + encodeURIComponent(clQ.value || ''));
  clLl.innerHTML = r.clients.map(c => `<button type="button" class="cl-f" onclick="obreClient('${esc(c.clau)}')"><span class="cl-av">${esc((c.nom || '?')[0])}</span>
    <span class="cl-nm"><b>${esc(c.nom)}</b><small>${esc(t('cl_n', {n: c.n}))}${c.darrer ? ' · ' + esc(t('cl_darrer', {d: dmy(c.darrer)})) : ''}</small></span>${esProp2() ? `<span class="cl-eur">${eur(c.total)}</span>` : ''}</button>`).join('')
    || `<p class="mut" style="font-size:17px;padding:16px 4px">${esc(t('cl_cap'))}</p>`;
}
async function obreClient(clau, nom) {
  if (paginaAct !== 'clients') pagina('clients');
  const f = await api(`/api/clients/fitxa?c=${encodeURIComponent(clau || '')}&nom=${encodeURIComponent(nom || '')}`);
  const tel = (f.telefon || '').replace(/[^\d+]/g, ''), telN = tel.replace(/^\+?34/, '');
  const sec = (tit, html) => `<section class="cl-sec"><h3>${esc(tit)}</h3>${html || `<p class="mut">${esc(t('cl_res'))}</p>`}</section>`;
  clLl.style.display = 'none'; clQ.style.display = 'none'; clFx.style.display = '';
  clFx.innerHTML = `<button class="b" onclick="clFx.style.display='none';clLl.style.display='';clQ.style.display=''">${ic('back')}<span>${esc(t('cl_t'))}</span></button>
    <div class="cl-cap"><span class="cl-av gran">${esc((f.nom || '?')[0])}</span><div><h2>${esc(f.nom)}</h2>${f.adreca ? `<p class="mut">${esc(f.adreca)}</p>` : ''}${tel ? `<p class="mut">${esc(f.telefon)}</p>` : ''}</div></div>
    <div class="cl-acc">${tel ? `<a class="b vora" href="tel:${esc(tel)}">${ic('phone')}<span>${esc(t('cl_truca'))}</span></a><a class="b vora" target="_blank" rel="noopener" href="https://wa.me/34${esc(telN)}">${ic('send')}<span>${esc(t('cl_wa'))}</span></a>` : ''}</div>
    <div class="cl-k">${'total' in f ? `<div><small>${esc(t('cl_tot'))}</small><b>${eur(f.total)}</b></div><div><small>${esc(t('cl_acc'))}</small><b>${eur(f.acceptat)}</b></div>` : ''}${f.pendent ? `<div><small>${esc(t('cl_pend'))}</small><b>${eur(f.pendent)}</b></div>` : ''}<div><small>${esc(t('cl_hores'))}</small><b>${String(f.hores || 0).replace('.', ',')} h</b></div></div>
    ${sec(t('cl_pres'), f.pressupostos.map(p => `<button type="button" class="cl-l" onclick="obre(${p.id})"><span><b>${esc(p.obra || p.numero)}</b><small>${esc(p.numero)} · ${dmy(p.data)} · ${esc(t('est_' + p.estat) || p.estat)}</small></span><span>${eur(p.total)}</span></button>`).join(''))}
    ${esProp2() ? sec(t('cl_fac'), f.factures.map(x => `<div class="cl-l"><span><b>${esc(x.codi)}</b><small>${dmy(x.data)} · ${esc(x.estat)}</small></span><span>${eur(x.total)}</span></div>`).join('')) : ''}
    ${sec(t('cl_parts'), f.parts.map(x => `<div class="cl-l"><span><b>${esc(x.obra || x.descripcio || '')}</b><small>${dmy(x.data)} · ${esc(x.treballador || '')}${x.signat_at ? ' · ✓' : ''}</small></span><span>${String(x.hores || 0).replace('.', ',')} h</span></div>`).join(''))}
    ${sec(t('cl_ag'), f.agenda.map(x => `<div class="cl-l${x.fet ? ' fet' : ''}"><span><b>${esc(x.nota || x.obra || '')}</b><small>${dmy(x.data)} ${esc(x.hora || '')} · ${esc(x.treballador || '')}</small></span></div>`).join(''))}`;
  scrollTo({top: 0});
}
