// «Xat net» (des/2026): l'app és una conversa. El pressupost surt al xat com una targeta (total, resum i botons);
// el PDF s'obre a pantalla completa; agenda, clients, factures... al menú de l'esquerra. Es carrega l'últim i
// reaprofita les funcions de app.js, taulell.js i la resta. L'estil antic es pot triar a Ajustos.
(function () {
// fins que no es posi en marxa, el nou només surt al servidor de proves (8001) o si s'ha triat a Ajustos
if (localStorage.getItem('estil') === 'antic') { afegeixTriaEstil(); return; }   // des del 29/12 l'estil nou és el de sempre; l'antic es tria a Ajustos
Object.assign(TEXTOS.ca, {xn_obre_pdf: 'Obre el PDF', xn_envia: 'Envia al client', xn_canvia: 'Canvia alguna cosa', xn_intern: 'Detall intern', xn_mes: 'Més', xn_linies: '+ {n} línies més',
  xn_recorda: 'Prepara els recordatoris (els envies tu)', xn_iva: 'IVA inclòs', xn_acceptat: 'Acceptat! Posa-hi data i prepara el material amb un toc. No s\'envia res a ningú.', xn_posa_data: 'Posa-hi data', xn_material: 'Llista de material', xn_factura: 'Fes la factura', xn_ningu: 'Ningú et deu res', xn_envia_c: 'Envia', xn_canvia_c: 'Canvia', xn_intern_c: 'Intern', xn_versio: 'versió {n}', xn_que_canvio: 'Digues què vols canviar…', xn_trucar: 'Per trucar', xn_agenda: 'Avui a l\'agenda', xn_acabar: 'Per acabar',
  xn_accept: 'Acceptats sense data', xn_sub0: 'Toca «Parla» i explica la feina. Jo faig el pressupost.', xn_agenda_m: 'Agenda', xn_clients_m: 'Clients', xn_fac_m: 'Factures', xn_furgo_m: 'Furgoneta',
  xn_mat_m: 'Material', xn_part_m: 'Partides', xn_parts_m: 'Parts', xn_inf_m: 'Informes', xn_estil: 'Estil de l\'app', xn_estil_d: 'Si el nou et costa, pots tornar al d\'abans.', xn_nou: 'Nou (xat)', xn_antic: 'Antic',
  xn_ex: ['Canviar el termo de 80 litres', 'Posar 4 endolls a la cuina', 'Quadre nou per a un pis', 'Instal·lar un split de 3.000 frigories'], xn_sense_client: 'Sense client', xn_toca_pdf: 'Toca per veure el PDF', xn_n_cites: '{n} feines avui', xn_veure_client: 'Veure el del client', xn_fa: 'fa {d} dies'});
Object.assign(TEXTOS.es, {xn_obre_pdf: 'Abrir el PDF', xn_envia: 'Enviar al cliente', xn_canvia: 'Cambiar algo', xn_intern: 'Detalle interno', xn_mes: 'Más', xn_linies: '+ {n} líneas más',
  xn_recorda: 'Preparar los recordatorios (los envías tú)', xn_iva: 'IVA incluido', xn_acceptat: '¡Aceptado! Ponle fecha y prepara el material con un toque. No se envía nada a nadie.', xn_posa_data: 'Ponerle fecha', xn_material: 'Lista de material', xn_factura: 'Hacer la factura', xn_ningu: 'Nadie te debe nada', xn_envia_c: 'Enviar', xn_canvia_c: 'Cambiar', xn_intern_c: 'Interno', xn_versio: 'versión {n}', xn_que_canvio: 'Dime qué quieres cambiar…', xn_trucar: 'Por llamar', xn_agenda: 'Hoy en la agenda', xn_acabar: 'Por acabar',
  xn_accept: 'Aceptados sin fecha', xn_sub0: 'Toca «Habla» y explica el trabajo. Yo hago el presupuesto.', xn_agenda_m: 'Agenda', xn_clients_m: 'Clientes', xn_fac_m: 'Facturas', xn_furgo_m: 'Furgoneta',
  xn_mat_m: 'Material', xn_part_m: 'Partidas', xn_parts_m: 'Partes', xn_inf_m: 'Informes', xn_estil: 'Estilo de la app', xn_estil_d: 'Si el nuevo te cuesta, puedes volver al de antes.', xn_nou: 'Nuevo (chat)', xn_antic: 'Antiguo',
  xn_ex: ['Cambiar el termo de 80 litros', 'Poner 4 enchufes en la cocina', 'Cuadro nuevo para un piso', 'Instalar un split de 3.000 frigorías'], xn_sense_client: 'Sin cliente', xn_toca_pdf: 'Toca para ver el PDF', xn_n_cites: '{n} trabajos hoy', xn_veure_client: 'Ver el del cliente', xn_fa: 'hace {d} días'});
Object.assign(TEXTOS.en, {xn_obre_pdf: 'Open the PDF', xn_envia: 'Send to client', xn_canvia: 'Change something', xn_intern: 'Internal detail', xn_mes: 'More', xn_linies: '+ {n} more lines',
  xn_recorda: 'Draft the reminders (you send them)', xn_iva: 'VAT included', xn_acceptat: 'Accepted! Schedule it and prepare the materials in one tap. Nothing is sent to anyone.', xn_posa_data: 'Schedule it', xn_material: 'Materials list', xn_factura: 'Invoice it', xn_ningu: 'Nobody owes you anything', xn_envia_c: 'Send', xn_canvia_c: 'Change', xn_intern_c: 'Internal', xn_versio: 'version {n}', xn_que_canvio: 'Tell me what to change…', xn_trucar: 'To call', xn_agenda: 'Today in the diary', xn_acabar: 'To finish',
  xn_accept: 'Accepted, no date', xn_sub0: 'Tap “Talk” and describe the job. I write the quote.', xn_agenda_m: 'Diary', xn_clients_m: 'Clients', xn_fac_m: 'Invoices', xn_furgo_m: 'Van stock',
  xn_mat_m: 'Materials', xn_part_m: 'Bundles', xn_parts_m: 'Timesheets', xn_inf_m: 'Reports', xn_estil: 'App style', xn_estil_d: 'If the new one is hard, go back to the old one.', xn_nou: 'New (chat)', xn_antic: 'Old',
  xn_ex: ['Replace an 80-litre water heater', 'Add 4 sockets in the kitchen', 'New consumer unit for a flat', 'Install a 3,000 frigorie split'], xn_sense_client: 'No client', xn_toca_pdf: 'Tap to see the PDF', xn_n_cites: '{n} jobs today', xn_veure_client: 'Client version', xn_fa: '{d} days ago'});

Object.assign(ICONES, {chev: '<path d="m9 18 6-6-6-6"/>', send: ICONES.send || '<path d="m22 2-7 20-4-9-9-4z"/><path d="M22 2 11 13"/>', lock: ICONES.lock || '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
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
  // 30/12: s'obre directament com un xat nou: salutació i el botó de parlar; la resta, plegada en una línia
  const n_ = cites.length + truca.length + acabar.length;
  el.innerHTML = `<div class="xn-buit"><h1 class="xn-h1">${esc(salut())}</h1><p class="xn-sub">${esc(t('xn_sub0'))}</p></div>`
    + (n_ ? `<details class="xn-pendent"><summary>${ic('list')}<span>${esc([cites.length ? t('xn_n_cites', {n: cites.length}) : '', truca.length || acabar.length ? resumT(truca.length, acabar.length) : ''].filter(Boolean).join(' · '))}</span>${ic('chev')}</summary>` : '')
    + blc('clock', 'xn_agenda', cites.map(c => `<button type="button" class="xn-fila agenda" onclick="${c.pressupost_id ? `obre(${c.pressupost_id})` : `pagina('agenda')`}"><span class="tx"><b>${esc(c.hora || '—')} · ${esc(c.client || c.obra || c.nota || '')}</b><small>${esc([c.obra, c.nota, c.treballador].filter(Boolean).join(' · '))}</small></span></button>`).join(''))
    + blc('phone', 'xn_trucar', truca.length ? truca.map(p => fila(p, 'avisa', `<b>${eur(p.total || 0)}</b><small>${esc(t('xn_fa', {d: dies(p.actualitzat)}))}</small>`)).join('')
        + (typeof obreSeguiment === 'function' ? `<button type="button" class="xn-recorda" onclick="obreSeguiment()">${ic('send')}<span>${esc(t('xn_recorda'))}</span></button>` : '') : '')
    + blc('list', 'xn_acabar', acabar.map(p => fila(p, '', `<b>${eur(p.total || 0)}</b><small>+ IVA</small>`)).join(''))
    + (n_ ? '</details>' : '');
  el.querySelectorAll('[data-ex]').forEach(b => b.onclick = () => { txt.value = b.dataset.ex; ajusta(); txt.focus(); });
};

// ---------- la targeta del pressupost al xat ----------
let versio = 0;
function linies(d, tot) {
  const ls = []; (d.capitols || []).forEach(c => c.linies.forEach(l => ls.push(l)));
  ls.sort((a, b) => (b.q * (b.p || 0)) - (a.q * (a.p || 0)));
  return ls;
}
function targeta(nova) {   // com Claude mostra un document: una línia dins del missatge; en tocar-la s'obre el PDF a pantalla completa
  if (!P || !(P.dades.capitols || []).some(c => c.linies.length) && !(P.totals || {}).ma_obra) return;
  if (nova) versio++;
  const d = P.dades, tot = P.totals || {}, cli = (d.client || [])[0] || P.client || '', obra = d.titol || P.obra || '';
  const e = document.createElement('button'); e.type = 'button'; e.className = 'xn-doc';
  e.innerHTML = `<span class="ico">${ic('doc')}</span><span class="tx"><b>${esc(t('pressupost'))} ${esc(P.numero)}${obra ? ' · ' + esc(obra) : ''}</b><small>${esc([cli, versio > 1 ? t('xn_versio', {n: versio}) : ''].filter(Boolean).join(' · ') || t('xn_toca_pdf'))}</small></span><span class="eur">${eur(tot.total || 0)}</span><span class="fl">${ic('chev')}</span>`;
  const pid = P.id; e.onclick = () => visor(pid);
  msgs.append(e); conv.scrollTop = 1e9;
}
// ---------- visor del PDF a pantalla completa (les pàgines com a imatges: es veu igual a tots els mòbils) ----------
async function visor(pid, versio = 'client') {
  if (!P || P.id !== pid) await obre(pid);
  let v = document.getElementById('xnVisor');
  if (!v) { v = document.createElement('div'); v.id = 'xnVisor'; document.body.append(v); history.pushState({visor: 1}, ''); }
  const prop = esProp2(), acc = P.estat === 'acceptat';
  const it = (a, i, k, cls = '') => `<button type="button" class="${cls}" data-a="${a}">${ic(i)}<span>${esc(t(k))}</span></button>`;
  v.innerHTML = `<header><button type="button" class="tanca" data-a="tanca" aria-label="${esc(t('tancar'))}">${ic('back')}</button>
    <span class="tit"><b>${esc(versio === 'intern' ? t('xn_intern') : t('pressupost') + ' ' + P.numero)}</b><small>${esc(eur((P.totals || {}).total || 0))} · ${esc(t('xn_iva'))}</small></span>
    ${it('envia', 'send', 'xn_envia_c', 'pri')}${it('canvia', 'edit', 'xn_canvia_c', 'nomes-gran')}
    <span class="v-mes"><button type="button" data-a="mes" aria-label="${esc(t('xn_mes'))}">${ic('dots')}</button><div class="menu">
      ${it('canvia', 'edit', 'xn_canvia')}${prop ? it(versio === 'intern' ? 'client' : 'intern', versio === 'intern' ? 'doc' : 'lock', versio === 'intern' ? 'xn_veure_client' : 'xn_intern') : ''}
      ${it('pdf', 'download', 't_m_pdf')}${acc ? it('agenda', 'clock', 'xn_posa_data') + it('material', 'list', 'xn_material') + (prop ? it('factura', 'receipt', 'xn_factura') : '') : ''}
      ${it('duplica', 'copy', 't_m_dup')}${it('opcio', 'layers', 't_m_opc')}${typeof programaP === 'function' && !acc ? it('agenda', 'clock', 'ag_prog') : ''}</div></span></header>
    <div class="pags"><div class="carrega">${esc(t('treballant'))}…</div></div>`;
  const pags = v.querySelector('.pags');
  try { const inf = await api(`/api/pressupostos/${pid}/visor/${versio}`);
    pags.innerHTML = Array.from({length: inf.pagines}, (_, n) => `<img alt="" loading="${n ? 'lazy' : 'eager'}" src="/api/pressupostos/${pid}/visor/${versio}/${n}.png?v=${inf.mtime}">`).join(''); }
  catch (x) { pags.innerHTML = `<div class="carrega">${esc(x.message || 'Error')}</div>`; }
  v.onclick = async ev => {
    const b = ev.target.closest('[data-a]'); if (!b) { if (!ev.target.closest('.v-mes')) v.querySelector('.v-mes')?.classList.remove('obert'); return; }
    const a = b.dataset.a; v.querySelector('.v-mes').classList.toggle('obert', a === 'mes' && !v.querySelector('.v-mes').classList.contains('obert'));
    if (a === 'mes') return;
    if (a === 'intern' || a === 'client') return visor(pid, a);
    if (a === 'pdf') return window.open(`/api/pressupostos/${pid}/pdf/${versio}`, '_blank');
    tancaVisor();
    if (a === 'envia') enviaClient();
    if (a === 'canvia') { txt.placeholder = t('xn_que_canvio'); txt.focus(); }
    if (a === 'agenda') programaP();
    if (a === 'material') comandaMat();
    if (a === 'factura') obreFactura();
    if (a === 'duplica') duplica();
    if (a === 'opcio') opcioMillor();
  };
}
function tancaVisor() { const v = document.getElementById('xnVisor'); if (!v) return; v.remove(); if (history.state && history.state.visor) history.back(); }
window.addEventListener('popstate', () => document.getElementById('xnVisor')?.remove());
document.addEventListener('keydown', e => { if (e.key === 'Escape') tancaVisor(); });
window.visor = visor;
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

// ---------- preguntes al xat que es responen sense IA (agenda, cobraments, factures, buscar) ----------
const sense = x => (x || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
function bombolla(html, jo) { if (jo) return msg(html, 'jo'); const e = msg('', 'ia'); e.querySelector('.txt').innerHTML = html; B.classList.add('xn-conv'); conv.scrollTop = 1e9; return e; }
function blocCard(titol, files, peu) { const e = document.createElement('div'); e.className = 'tg xn-q';
  e.innerHTML = `<div class="tg-cap"><span class="tx"><b>${esc(titol)}</b></span></div><div class="xn-q-cos">${files || `<p class="buit">${esc(t('xn_res'))}</p>`}</div>${peu ? `<div class="tg-acc">${peu}</div>` : ''}`;
  msgs.append(e); conv.scrollTop = 1e9; return e; }
const filaP = (p, dr) => `<button type="button" class="xn-fila" onclick="obre(${p.id})"><span class="tx"><b>${esc(p.client || t('xn_sense_client'))}</b><small>${esc(p.obra || '')} · ${esc(p.numero)}</small></span><span class="dr">${dr || `<b>${eur(p.total || 0)}</b><small>+ IVA</small>`}</span></button>`;
function diaDe(q) {
  const d = new Date(), iso = x => new Date(x - x.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  if (/passat dema|pasado manana/.test(q)) { d.setDate(d.getDate() + 2); return [iso(d), iso(d)]; }
  if (/\bdema\b|\bmanana\b|tomorrow/.test(q)) { d.setDate(d.getDate() + 1); return [iso(d), iso(d)]; }
  if (/setmana|semana|week/.test(q)) { const f = new Date(); f.setDate(f.getDate() + 6); return [iso(d), iso(f)]; }
  const dies = ['diumenge|domingo', 'dilluns|lunes', 'dimarts|martes', 'dimecres|miercoles', 'dijous|jueves', 'divendres|viernes', 'dissabte|sabado'];
  const i = dies.findIndex(x => new RegExp('\\b(' + x + ')\\b').test(q));
  if (i >= 0) { let n = (i - d.getDay() + 7) % 7 || 7; d.setDate(d.getDate() + n); return [iso(d), iso(d)]; }
  return [iso(d), iso(d)];
}
async function pregunta(v) {
  const q = sense(v).replace(/[¿?¡!.,]/g, ' ').replace(/\s+/g, ' ').trim();
  if (q.split(' ').length > 14) return false;
  // agenda
  if (/(que|quin|quina|quines|que es lo que) .*(tinc|tengo|hi ha|hay|toca|faig|hago)\b.*(avui|hoy|dema|manana|setmana|semana|dilluns|dimarts|dimecres|dijous|divendres|dissabte|diumenge|lunes|martes|miercoles|jueves|viernes|sabado|domingo)|^(agenda|la agenda|l agenda)( d.*)?$|^(i )?(avui|dema|hoy|manana)( que)?$/.test(q)) {
    bombolla(v, true); const [des, fins] = diaDe(q);
    let cs = []; try { cs = (await api(`/api/agenda?des=${des}&fins=${fins}`)).cites; } catch (x) {}
    const tit = des === fins ? t('xn_ag_dia', {d: agNomDia ? agNomDia(des) : des}) : t('xn_ag_set');
    blocCard(tit, cs.map(c => `<button type="button" class="xn-fila agenda" onclick="${c.pressupost_id ? `obre(${c.pressupost_id})` : `pagina('agenda')`}"><span class="tx"><b>${esc((des !== fins ? agNomDia(c.data) + ' · ' : '') + (c.hora || '—'))} · ${esc(c.client || c.obra || c.nota || '')}</b><small>${esc([c.obra, c.nota, c.treballador].filter(Boolean).join(' · '))}</small></span>${c.fet ? '<span class="dr">✓</span>' : ''}</button>`).join(''),
      `<button type="button" data-q="agenda">${ic('clock')}<span>${esc(t('xn_obre_agenda'))}</span></button><button type="button" data-q="nova">${ic('plus')}<span>${esc(t('xn_nova_cita'))}</span></button>`)
      .querySelector('.tg-acc').onclick = e => { const b = e.target.closest('[data-q]'); if (!b) return; pagina('agenda'); if (b.dataset.q === 'nova') setTimeout(() => agForm(0, {data: des}), 400); };
    return true;
  }
  // cobraments
  if (/(qui|que|quant|cuanto|quien) .*(em deu|em deuen|me debe|me deben|falta cobrar|queda per cobrar|tinc per cobrar|tengo por cobrar)|per cobrar$|por cobrar$|^(factures|facturas) pendents?$/.test(q)) {
    bombolla(v, true);
    if (!esProp2()) { bombolla(esc(t('xn_nomes_prop'))); return true; }
    let fs = []; try { fs = (await api('/api/factures')).filter(f => f.estat === 'pendent'); } catch (x) {}
    const tot = fs.reduce((a, f) => a + f.total, 0);
    blocCard(fs.length ? t('xn_deuen', {n: fs.length}) + ' · ' + eur(tot) : t('xn_ningu'), fs.map(f => `<button type="button" class="xn-fila ${f.dies > 30 ? 'avisa' : ''}" onclick="pagina('factures')"><span class="tx"><b>${esc(f.client || '—')}</b><small>${esc(f.codi)} · ${esc(t('xn_fa', {d: f.dies}))}</small></span><span class="dr"><b>${eur(f.total)}</b><small>${esc(t('xn_iva'))}</small></span></button>`).join(''),
      `<button type="button" onclick="pagina('factures')">${ic('receipt')}<span>${esc(t('xn_fac_m'))}</span></button>`);
    return true;
  }
  // factura el de X / obre el de X / busca X
  let m = q.match(/^(?:fes(?:-me)? |haz(?:me)? |prepara(?:-me)? |vull |quiero )?(?:la )?factura(?:r)? (?:a |de |per a |para |pel |del |el de |la de |lo de |al )*(?:la |el |en |na |l )?(.{2,40})$/)
    || q.match(/^(?:obre|obrir|ensenya(?:-me)?|busca|buscar|abre|abrir|ensename|mira) (?:el |la |lo )?(?:pressupost |presupuesto |feina |trabajo )?(?:de |del |d )?(?:la |el |en |na |l )?(.{2,40})$/);
  if (m) {
    const fac = /factur/.test(q), nom = m[1].replace(/^(de |del |la |el |en |na )/, '').trim();
    const ps = window.PS || await api('/api/pressupostos').catch(() => []);
    const hits = ps.filter(p => sense([p.client, p.obra, p.numero].join(' ')).includes(nom)).slice(0, 6);
    if (!hits.length) return false;
    bombolla(v, true);
    if (fac && hits.length >= 1) {
      const p = hits.find(x => x.estat === 'acceptat') || hits[0];
      const e = blocCard(t('xn_fac_de', {n: p.client || p.obra}), filaP(p), `<button type="button" class="pri" data-q="fac">${ic('receipt')}<span>${esc(t('xn_prep_fac'))}</span></button>`);
      e.querySelector('[data-q=fac]').onclick = async () => { await obre(p.id); obreFactura(); };
      if (p.estat !== 'acceptat') bombolla(esc(t('xn_no_acc')));
      return true;
    }
    if (hits.length === 1) { await obre(hits[0].id); return true; }
    blocCard(t('xn_trobats', {n: hits.length}), hits.map(p => filaP(p)).join(''));
    return true;
  }
  return false;
}
const _cEstat = canviaEstat;
canviaEstat = async function () { const abans = P && P.estat; await _cEstat(); if (P && abans !== P.estat && P.estat === 'acceptat') { bombolla(esc(t('xn_acceptat'))); targeta(false); } };
const _envX = envia;
envia = async function (ordre, jaMostrat) {
  const sk = document.createElement('div'); sk.className = 'tg esquelet'; sk.innerHTML = '<i></i><i></i><i></i><i></i>';
  setTimeout(() => { if (ocupat && !sk.isConnected) { msgs.append(sk); conv.scrollTop = 1e9; } }, 250);
  try { return await _envX(ordre, jaMostrat); } finally { sk.remove(); }
};
const _anarI = anarInici;
anarInici = function () { B.classList.remove('xn-conv'); msgs.innerHTML = ''; _anarI(); };
const _sub = f.onsubmit;
f.onsubmit = async e => {
  e.preventDefault(); const v = txt.value.trim();
  if (v && !adjunts.length && !fitxers.length && !ocupat && await pregunta(v)) { txt.value = ''; ajusta(); B.classList.add('xn-conv'); return; }
  _sub(e);
};
Object.assign(TEXTOS.ca, {xn_res: 'No hi ha res.', xn_ag_dia: 'Agenda · {d}', xn_ag_set: 'Agenda · aquesta setmana', xn_obre_agenda: 'Obre l\'agenda', xn_nova_cita: 'Afegeix una cita',
  xn_nomes_prop: 'Això només ho pot veure el propietari.', xn_deuen: 'Et deuen {n} factures', xn_fac_de: 'Factura · {n}', xn_prep_fac: 'Prepara l\'esborrany de factura',
  xn_no_acc: 'Compte: aquest pressupost encara no està marcat com a acceptat.', xn_trobats: 'He trobat {n} feines'});
Object.assign(TEXTOS.es, {xn_res: 'No hay nada.', xn_ag_dia: 'Agenda · {d}', xn_ag_set: 'Agenda · esta semana', xn_obre_agenda: 'Abrir la agenda', xn_nova_cita: 'Añadir una cita',
  xn_nomes_prop: 'Esto solo lo puede ver el propietario.', xn_deuen: 'Te deben {n} facturas', xn_fac_de: 'Factura · {n}', xn_prep_fac: 'Preparar el borrador de factura',
  xn_no_acc: 'Ojo: este presupuesto aún no está marcado como aceptado.', xn_trobats: 'He encontrado {n} trabajos'});
Object.assign(TEXTOS.en, {xn_res: 'Nothing here.', xn_ag_dia: 'Diary · {d}', xn_ag_set: 'Diary · this week', xn_obre_agenda: 'Open the diary', xn_nova_cita: 'Add an appointment',
  xn_nomes_prop: 'Only the owner can see this.', xn_deuen: '{n} invoices unpaid', xn_fac_de: 'Invoice · {n}', xn_prep_fac: 'Prepare a draft invoice',
  xn_no_acc: 'Note: this quote is not marked as accepted yet.', xn_trobats: 'Found {n} jobs'});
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

// ---------- part signat → esborrany de factura (un toc; no s'envia res) ----------
if (typeof carregaParts === 'function') {
  const _carregaParts = carregaParts;
  carregaParts = async function () {
    await _carregaParts();
    if (!esProp2()) return;
    (PARTS_L || []).filter(p => p.signat_at && p.pressupost_id).forEach(p => {
      const r = document.querySelector(`#fo${p.id}`)?.parentElement?.querySelector('.signa-r'); if (!r || r.querySelector('.xn-pfac')) return;
      const b = document.createElement('button'); b.type = 'button'; b.className = 'b xn-pfac'; b.innerHTML = `${ic('receipt')}<span>${esc(t('xn_prep_fac'))}</span>`;
      b.onclick = async () => { pagina('xat'); await obre(p.pressupost_id); obreFactura(); };
      r.append(b);
    });
  };
}
