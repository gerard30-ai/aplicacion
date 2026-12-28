// «Xat net» (des/2026): l'app és una conversa. El pressupost surt al xat com una targeta (total, resum i botons);
// el PDF s'obre a pantalla completa; agenda, clients, factures... al menú de l'esquerra. Es carrega l'últim i
// reaprofita les funcions de app.js, taulell.js i la resta. L'estil antic es pot triar a Ajustos.
(function () {
// fins que no es posi en marxa, el nou només surt al servidor de proves (8001) o si s'ha triat a Ajustos
if (localStorage.getItem('estil') === 'antic' || (location.port === '8000' && localStorage.getItem('estil') !== 'nou')) { afegeixTriaEstil(); return; }
Object.assign(TEXTOS.ca, {xn_obre_pdf: 'Obre el PDF', xn_envia: 'Envia al client', xn_canvia: 'Canvia alguna cosa', xn_intern: 'Detall intern', xn_mes: 'Més', xn_linies: '+ {n} línies més',
  xn_iva: 'IVA inclòs', xn_envia_c: 'Envia', xn_canvia_c: 'Canvia', xn_intern_c: 'Intern', xn_versio: 'versió {n}', xn_que_canvio: 'Digues què vols canviar…', xn_trucar: 'Per trucar', xn_agenda: 'Avui a l\'agenda', xn_acabar: 'Per acabar',
  xn_accept: 'Acceptats sense data', xn_sub0: 'Prem el micro i explica la feina. Jo faig el pressupost.', xn_agenda_m: 'Agenda', xn_clients_m: 'Clients', xn_fac_m: 'Factures', xn_furgo_m: 'Furgoneta',
  xn_mat_m: 'Material', xn_part_m: 'Partides', xn_parts_m: 'Parts', xn_inf_m: 'Informes', xn_estil: 'Estil de l\'app', xn_estil_d: 'Si el nou et costa, pots tornar al d\'abans.', xn_nou: 'Nou (xat)', xn_antic: 'Antic',
  xn_ex: ['Canviar el termo de 80 litres', 'Posar 4 endolls a la cuina', 'Quadre nou per a un pis', 'Instal·lar un split de 3.000 frigories'], xn_sense_client: 'Sense client', xn_fa: 'fa {d} dies'});
Object.assign(TEXTOS.es, {xn_obre_pdf: 'Abrir el PDF', xn_envia: 'Enviar al cliente', xn_canvia: 'Cambiar algo', xn_intern: 'Detalle interno', xn_mes: 'Más', xn_linies: '+ {n} líneas más',
  xn_iva: 'IVA incluido', xn_envia_c: 'Enviar', xn_canvia_c: 'Cambiar', xn_intern_c: 'Interno', xn_versio: 'versión {n}', xn_que_canvio: 'Dime qué quieres cambiar…', xn_trucar: 'Por llamar', xn_agenda: 'Hoy en la agenda', xn_acabar: 'Por acabar',
  xn_accept: 'Aceptados sin fecha', xn_sub0: 'Pulsa el micro y explica el trabajo. Yo hago el presupuesto.', xn_agenda_m: 'Agenda', xn_clients_m: 'Clientes', xn_fac_m: 'Facturas', xn_furgo_m: 'Furgoneta',
  xn_mat_m: 'Material', xn_part_m: 'Partidas', xn_parts_m: 'Partes', xn_inf_m: 'Informes', xn_estil: 'Estilo de la app', xn_estil_d: 'Si el nuevo te cuesta, puedes volver al de antes.', xn_nou: 'Nuevo (chat)', xn_antic: 'Antiguo',
  xn_ex: ['Cambiar el termo de 80 litros', 'Poner 4 enchufes en la cocina', 'Cuadro nuevo para un piso', 'Instalar un split de 3.000 frigorías'], xn_sense_client: 'Sin cliente', xn_fa: 'hace {d} días'});
Object.assign(TEXTOS.en, {xn_obre_pdf: 'Open the PDF', xn_envia: 'Send to client', xn_canvia: 'Change something', xn_intern: 'Internal detail', xn_mes: 'More', xn_linies: '+ {n} more lines',
  xn_iva: 'VAT included', xn_envia_c: 'Send', xn_canvia_c: 'Change', xn_intern_c: 'Internal', xn_versio: 'version {n}', xn_que_canvio: 'Tell me what to change…', xn_trucar: 'To call', xn_agenda: 'Today in the diary', xn_acabar: 'To finish',
  xn_accept: 'Accepted, no date', xn_sub0: 'Press the mic and describe the job. I write the quote.', xn_agenda_m: 'Diary', xn_clients_m: 'Clients', xn_fac_m: 'Invoices', xn_furgo_m: 'Van stock',
  xn_mat_m: 'Materials', xn_part_m: 'Bundles', xn_parts_m: 'Timesheets', xn_inf_m: 'Reports', xn_estil: 'App style', xn_estil_d: 'If the new one is hard, go back to the old one.', xn_nou: 'New (chat)', xn_antic: 'Old',
  xn_ex: ['Replace an 80-litre water heater', 'Add 4 sockets in the kitchen', 'New consumer unit for a flat', 'Install a 3,000 frigorie split'], xn_sense_client: 'No client', xn_fa: '{d} days ago'});

Object.assign(ICONES, {lock: ICONES.lock || '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  user: ICONES.user || '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>', receipt: ICONES.receipt || '<path d="M6 2h12v20l-3-2-3 2-3-2-3 2z"/><path d="M9 7h6M9 11h6M9 15h4"/>'});
const B = document.body; B.classList.add('xn');
document.querySelector('meta[name=theme-color]')?.setAttribute('content', document.documentElement.dataset.tema === 'fosc' ? '#15181b' : '#ecedea');
if (innerWidth <= 860) B.classList.add('sense-lateral'); else B.classList.remove('sense-lateral');

// ---------- menú de l'esquerra ----------
const m = document.createElement('div'); m.className = 'lat-peu xn-menu';
const op = (p, i, k) => `<button class="b" type="button" data-xn="${p}">${ic(i)}<span>${esc(t(k))}</span></button>`;
m.innerHTML = op('agenda', 'clock', 'xn_agenda_m') + op('clients', 'user', 'xn_clients_m') + op('factures', 'receipt', 'xn_fac_m') + op('estoc', 'box', 'xn_furgo_m')
  + op('cataleg', 'search', 'xn_mat_m') + op('partides', 'layers', 'xn_part_m') + op('parts', 'list', 'xn_parts_m') + op('informes', 'chart', 'xn_inf_m');
document.querySelector('#lateral .cerca').after(m);
m.onclick = e => { const b = e.target.closest('[data-xn]'); if (!b) return; pagina(b.dataset.xn); if (innerWidth <= 860) B.classList.add('sense-lateral'); };
api('/api/jo').then(u => { if (u.rol_empresa && u.rol_empresa !== 'propietari') m.querySelectorAll('[data-xn=factures],[data-xn=informes],[data-xn=partides]').forEach(x => x.style.display = 'none');
  if (u.rol_empresa === 'ajudant') m.querySelectorAll('[data-xn]').forEach(x => { if (x.dataset.xn !== 'parts') x.style.display = 'none'; }); }).catch(() => {});
const fons = document.createElement('div'); fons.className = 'xn-fons';
fons.style.cssText = 'position:fixed;inset:0;background:#0007;z-index:39;display:none';
document.body.append(fons); fons.onclick = () => B.classList.add('sense-lateral');
new MutationObserver(() => { fons.style.display = innerWidth <= 860 && !B.classList.contains('sense-lateral') ? 'block' : 'none'; }).observe(B, {attributes: true, attributeFilter: ['class']});
document.getElementById('llista').addEventListener('click', e => { if (e.target.closest('.it') && innerWidth <= 860) B.classList.add('sense-lateral'); });
document.querySelector('.marca')?.addEventListener('click', e => { e.preventDefault(); anarInici(); });
const nouB = document.querySelector('#lateral .b.nou'); if (nouB) nouB.onclick = () => { if (innerWidth <= 860) B.classList.add('sense-lateral'); nouPressupost(); };

// ---------- títol de dalt ----------
const _posaTitol = posaTitol;
posaTitol = function () { _posaTitol(); if (!P && paginaAct === 'xat') titol.innerHTML = `<span>${esc(MARCA)}</span>`; };

// ---------- inici: el que toca avui ----------
const hoy = () => new Date().toISOString().slice(0, 10);
pintaInici = async function (ps) {
  const el = document.getElementById('inici'); if (!el) return; window.PS = ps;
  let cites = []; try { cites = (await api(`/api/agenda?des=${hoy()}&fins=${hoy()}`)).cites.filter(c => !c.fet); } catch (x) {}
  const truca = ps.filter(p => p.estat === 'entregat' && dies(p.actualitzat) >= 7).slice(0, 4);
  const acabar = ps.filter(p => p.estat === 'esborrany' && p.total > 0).slice(0, 4);
  const fila = (p, cls, dr) => `<button type="button" class="xn-fila ${cls || ''}" onclick="obre(${p.id})"><span class="tx"><b>${esc(p.client || t('xn_sense_client'))}</b><small>${esc(p.obra || t('sense_titol'))} · ${esc(p.numero)}</small></span><span class="dr">${dr}</span></button>`;
  const blc = (i, k, h) => h ? `<section class="xn-blc"><h3>${ic(i)}<span>${esc(t(k))}</span></h3>${h}</section>` : '';
  el.innerHTML = `<h1 class="xn-h1">${esc(salut())}</h1><p class="xn-sub">${esc(truca.length || acabar.length ? resumT(truca.length, acabar.length) : t('xn_sub0'))}</p>
    <div class="xn-exemples">${t('xn_ex').map(x => `<button type="button" data-ex="${esc(x)}">${esc(x)}</button>`).join('')}</div>`
    + blc('clock', 'xn_agenda', cites.map(c => `<button type="button" class="xn-fila agenda" onclick="${c.pressupost_id ? `obre(${c.pressupost_id})` : `pagina('agenda')`}"><span class="tx"><b>${esc(c.hora || '—')} · ${esc(c.client || c.obra || c.nota || '')}</b><small>${esc([c.obra, c.nota, c.treballador].filter(Boolean).join(' · '))}</small></span></button>`).join(''))
    + blc('phone', 'xn_trucar', truca.map(p => fila(p, 'avisa', `<b>${eur(p.total || 0)}</b><small>${esc(t('xn_fa', {d: dies(p.actualitzat)}))}</small>`)).join(''))
    + blc('list', 'xn_acabar', acabar.map(p => fila(p, '', `<b>${eur(p.total || 0)}</b><small>+ IVA</small>`)).join(''));
  el.querySelectorAll('[data-ex]').forEach(b => b.onclick = () => { txt.value = b.dataset.ex; ajusta(); txt.focus(); });
};

// ---------- la targeta del pressupost al xat ----------
let versio = 0;
function linies(d, tot) {
  const ls = []; (d.capitols || []).forEach(c => c.linies.forEach(l => ls.push(l)));
  ls.sort((a, b) => (b.q * (b.p || 0)) - (a.q * (a.p || 0)));
  return ls;
}
function targeta(nova) {
  if (!P || !(P.dades.capitols || []).some(c => c.linies.length) && !(P.totals || {}).ma_obra) return;
  msgs.querySelectorAll('.tg').forEach(x => x.classList.add('vella'));
  if (nova) versio++;
  const d = P.dades, tot = P.totals || {}, ls = linies(d, tot), cli = (d.client || [])[0] || P.client || '', obra = d.titol || P.obra || `${t('pressupost')} ${P.numero}`;
  const e = document.createElement('div'); e.className = 'tg';
  const q = x => String(x).replace('.', ',');
  e.innerHTML = `<div class="tg-cap"><span class="ofi">${ic(ofici({obra, client: cli}))}</span><span class="tx"><b>${esc(obra)}</b><small>${esc([cli || t('xn_sense_client'), (d.client || [])[2], '#' + P.numero].filter(Boolean).join(' · '))}</small></span>${versio > 1 ? `<span class="tg-ver">${esc(t('xn_versio', {n: versio}))}</span>` : ''}</div>
    <div class="tg-total"><b>${eur(tot.total || 0)}</b><small>${esc(t('xn_iva'))}</small></div>
    <ul class="tg-lin">${ls.slice(0, 4).map(l => `<li><span class="q">${q(l.q)}</span><span class="a">${esc(l.art)}</span></li>`).join('')}${tot.ma_obra ? `<li><span class="q">${ic('clock')}</span><span class="a">${esc(t('i_mo'))} · ${eur(tot.ma_obra)}</span></li>` : ''}${ls.length > 4 ? `<li class="mes">${esc(t('xn_linies', {n: ls.length - 4}))}</li>` : ''}</ul>
    <div class="tg-acc"><button type="button" class="pri" data-a="pdf">${ic('doc')}<span>${esc(t('xn_obre_pdf'))}</span></button>
      <button type="button" data-a="envia">${ic('send')}<span class="llarg">${esc(t('xn_envia'))}</span><span class="curt">${esc(t('xn_envia_c'))}</span></button>
      <button type="button" data-a="canvia">${ic('edit')}<span class="llarg">${esc(t('xn_canvia'))}</span><span class="curt">${esc(t('xn_canvia_c'))}</span></button>
      ${esProp2() ? `<button type="button" data-a="intern">${ic('lock')}<span class="llarg">${esc(t('xn_intern'))}</span><span class="curt">${esc(t('xn_intern_c'))}</span></button>` : ''}
      <span class="tg-mes esq"><button type="button" data-a="mes">${ic('menu')}<span>${esc(t('xn_mes'))}</span></button><ul></ul></span></div>`;
  const pid = P.id;
  e.querySelector('.tg-acc').onclick = async ev => {
    const b = ev.target.closest('[data-a]'); if (!b) return;
    if (P.id !== pid) await obre(pid);
    const a = b.dataset.a;
    if (a === 'pdf') window.open(`/api/pressupostos/${pid}/pdf/client`, '_blank');
    if (a === 'envia') enviaClient();
    if (a === 'canvia') { txt.placeholder = t('xn_que_canvio'); txt.focus(); }
    if (a === 'intern') {
      let x = e.querySelector('.tg-int'); if (x) { x.remove(); return; }
      x = document.createElement('div'); x.className = 'tg-int'; x.innerHTML = `<p class="priv">${esc(t('i_privat'))}</p>…`; e.querySelector('.tg-acc').before(x);
      await pintaIntern(); x.innerHTML = `<p class="priv">${esc(t('i_privat'))}</p>` + intDet.innerHTML; }
    if (a === 'mes') { const s = b.parentElement, ul = s.querySelector('ul'); pintaMes(); ul.innerHTML = tMesL.innerHTML; s.classList.toggle('obert'); ul.onclick = () => s.classList.remove('obert'); }
  };
  msgs.append(e); conv.scrollTop = 1e9;
}
document.addEventListener('click', e => { if (!e.target.closest('.tg-mes')) document.querySelectorAll('.tg-mes.obert').forEach(x => x.classList.remove('obert')); });
function avisosXat(llista) {
  if (!llista || !llista.length) return;
  const e = document.createElement('div'); e.className = 'xn-avisos';
  e.innerHTML = llista.map(a => `<div class="avis">${ic('alert')}<span>${esc(tradueixAvis(a))}</span></div>`).join('');
  msgs.append(e); conv.scrollTop = 1e9;
}
const _esd = esdeveniment;
esdeveniment = async function (ev) {
  await _esd(ev);
  if (ev.tipus === 'fi' && !ev.error) { targeta(true); avisosXat(ev.avisos); txt.placeholder = t('placeholder'); }
};
const _obreX = obre;
obre = async function (id) { versio = 0; await _obreX(id); B.classList.remove('t-doc'); versio = (await api(`/api/pressupostos/${id}/conversa`).catch(() => [])).filter(c => !c.error).length || 1; targeta(false); };
const _nouX = nouPressupost;
nouPressupost = async function (titol) { versio = 0; await _nouX(titol); B.classList.remove('t-doc'); };

// ---------- estat de pantalla: sense panell del PDF ----------
const _vistaT = vistaT;
vistaT = function () { const tancat = B.classList.contains('sense-lateral'); _vistaT(); B.classList.remove('t-doc'); B.classList.toggle('sense-lateral', innerWidth <= 860 ? tancat || !window._xnLatObert : tancat); };
document.getElementById('obreLat').addEventListener('click', () => { window._xnLatObert = true; });
new MutationObserver(() => { if (B.classList.contains('sense-lateral')) window._xnLatObert = false; }).observe(B, {attributes: true, attributeFilter: ['class']});
togglePanell = function () {};
refrescaDoc = function () {};
afegeixTriaEstil();
setTimeout(() => { vistaT(); if (window.PS) pintaInici(window.PS); posaTitol(); }, 0);
})();

// ---------- Ajustos: triar l'estil ----------
function afegeixTriaEstil() {
  const md = document.querySelector('#ajustos .modal'); if (!md || md.querySelector('.xn-estil')) return;
  const nou = localStorage.getItem('estil') !== 'antic';
  const s = document.createElement('div'); s.className = 'sec';
  s.innerHTML = `<h5>${esc(t('xn_estil') === 'xn_estil' ? 'Estil de l\'app' : t('xn_estil'))}</h5><p class="desc">${esc(t('xn_estil_d') === 'xn_estil_d' ? '' : t('xn_estil_d'))}</p>
    <div class="xn-estil" style="display:grid;grid-template-columns:1fr 1fr;gap:10px"><button type="button" class="${nou ? 'act' : ''}" data-e="nou">${esc(t('xn_nou') === 'xn_nou' ? 'Nou (xat)' : t('xn_nou'))}</button><button type="button" class="${nou ? '' : 'act'}" data-e="antic">${esc(t('xn_antic') === 'xn_antic' ? 'Antic' : t('xn_antic'))}</button></div>`;
  const cap = md.querySelector('.modal-cap'); (cap ? cap.nextElementSibling : md.firstElementChild).before(s);
  s.querySelectorAll('[data-e]').forEach(b => b.onclick = () => { localStorage.setItem('estil', b.dataset.e); location.reload(); });
}
