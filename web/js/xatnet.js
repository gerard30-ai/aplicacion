// «Xat net» (des/2026): l'app és una conversa. El pressupost surt al xat com una targeta (total, resum i botons);
// el PDF s'obre a pantalla completa; agenda, clients, factures... al menú de l'esquerra. Es carrega l'últim i
// reaprofita les funcions de app.js, taulell.js i la resta. L'estil antic es pot triar a Ajustos.
(function () {
// fins que no es posi en marxa, el nou només surt al servidor de proves (8001) o si s'ha triat a Ajustos
if (localStorage.getItem('estil') === 'antic') { afegeixTriaEstil(); return; }   // des del 29/12 l'estil nou és el de sempre; l'antic es tria a Ajustos
Object.assign(TEXTOS.ca, {xn_obre_pdf: 'Obre el PDF', xn_envia: 'Envia al client', xn_canvia: 'Canvia alguna cosa', xn_intern: 'Detall intern', xn_mes: 'Més', xn_linies: '+ {n} línies més',
  xn_recorda: 'Prepara els recordatoris (els envies tu)', xn_iva: 'IVA inclòs', xn_acceptat: 'Acceptat! Posa-hi data i prepara el material amb un toc. No s\'envia res a ningú.', xn_posa_data: 'Posa-hi data', xn_material: 'Llista de material', xn_factura: 'Fes la factura', xn_ningu: 'Ningú et deu res', xn_envia_c: 'Envia', xn_canvia_c: 'Canvia', xn_intern_c: 'Intern', xn_versio: 'versió {n}', xn_que_canvio: 'Digues què vols canviar…', xn_trucar: 'Per trucar', xn_agenda: 'Avui a l\'agenda', xn_acabar: 'Per acabar',
  xn_accept: 'Acceptats sense data', xn_sub0: 'Prem el micro i explica la feina. Jo faig el pressupost.', xn_agenda_m: 'Agenda', xn_clients_m: 'Clients', xn_fac_m: 'Factures', xn_furgo_m: 'Furgoneta',
  xn_mat_m: 'Material', xn_part_m: 'Partides', xn_parts_m: 'Parts', xn_inf_m: 'Informes', xn_estil: 'Estil de l\'app', xn_estil_d: 'Si el nou et costa, pots tornar al d\'abans.', xn_nou: 'Nou (xat)', xn_antic: 'Antic',
  xn_ex: ['Canviar el termo de 80 litres', 'Posar 4 endolls a la cuina', 'Quadre nou per a un pis', 'Instal·lar un split de 3.000 frigories'], xn_sense_client: 'Sense client', xn_fa: 'fa {d} dies'});
Object.assign(TEXTOS.es, {xn_obre_pdf: 'Abrir el PDF', xn_envia: 'Enviar al cliente', xn_canvia: 'Cambiar algo', xn_intern: 'Detalle interno', xn_mes: 'Más', xn_linies: '+ {n} líneas más',
  xn_recorda: 'Preparar los recordatorios (los envías tú)', xn_iva: 'IVA incluido', xn_acceptat: '¡Aceptado! Ponle fecha y prepara el material con un toque. No se envía nada a nadie.', xn_posa_data: 'Ponerle fecha', xn_material: 'Lista de material', xn_factura: 'Hacer la factura', xn_ningu: 'Nadie te debe nada', xn_envia_c: 'Enviar', xn_canvia_c: 'Cambiar', xn_intern_c: 'Interno', xn_versio: 'versión {n}', xn_que_canvio: 'Dime qué quieres cambiar…', xn_trucar: 'Por llamar', xn_agenda: 'Hoy en la agenda', xn_acabar: 'Por acabar',
  xn_accept: 'Aceptados sin fecha', xn_sub0: 'Pulsa el micro y explica el trabajo. Yo hago el presupuesto.', xn_agenda_m: 'Agenda', xn_clients_m: 'Clientes', xn_fac_m: 'Facturas', xn_furgo_m: 'Furgoneta',
  xn_mat_m: 'Material', xn_part_m: 'Partidas', xn_parts_m: 'Partes', xn_inf_m: 'Informes', xn_estil: 'Estilo de la app', xn_estil_d: 'Si el nuevo te cuesta, puedes volver al de antes.', xn_nou: 'Nuevo (chat)', xn_antic: 'Antiguo',
  xn_ex: ['Cambiar el termo de 80 litros', 'Poner 4 enchufes en la cocina', 'Cuadro nuevo para un piso', 'Instalar un split de 3.000 frigorías'], xn_sense_client: 'Sin cliente', xn_fa: 'hace {d} días'});
Object.assign(TEXTOS.en, {xn_obre_pdf: 'Open the PDF', xn_envia: 'Send to client', xn_canvia: 'Change something', xn_intern: 'Internal detail', xn_mes: 'More', xn_linies: '+ {n} more lines',
  xn_recorda: 'Draft the reminders (you send them)', xn_iva: 'VAT included', xn_acceptat: 'Accepted! Schedule it and prepare the materials in one tap. Nothing is sent to anyone.', xn_posa_data: 'Schedule it', xn_material: 'Materials list', xn_factura: 'Invoice it', xn_ningu: 'Nobody owes you anything', xn_envia_c: 'Send', xn_canvia_c: 'Change', xn_intern_c: 'Internal', xn_versio: 'version {n}', xn_que_canvio: 'Tell me what to change…', xn_trucar: 'To call', xn_agenda: 'Today in the diary', xn_acabar: 'To finish',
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
    + blc('phone', 'xn_trucar', truca.length ? truca.map(p => fila(p, 'avisa', `<b>${eur(p.total || 0)}</b><small>${esc(t('xn_fa', {d: dies(p.actualitzat)}))}</small>`)).join('')
        + (typeof obreSeguiment === 'function' ? `<button type="button" class="xn-recorda" onclick="obreSeguiment()">${ic('send')}<span>${esc(t('xn_recorda'))}</span></button>` : '') : '')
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
      ${P.estat === 'acceptat' ? `<button type="button" data-a="agenda">${ic('clock')}<span>${esc(t('xn_posa_data'))}</span></button><button type="button" data-a="material">${ic('list')}<span>${esc(t('xn_material'))}</span></button>${esProp2() ? `<button type="button" data-a="factura">${ic('receipt')}<span>${esc(t('xn_factura'))}</span></button>` : ''}` : ''}
      ${esProp2() ? `<button type="button" data-a="intern">${ic('lock')}<span class="llarg">${esc(t('xn_intern'))}</span><span class="curt">${esc(t('xn_intern_c'))}</span></button>` : ''}
      <span class="tg-mes esq"><button type="button" data-a="mes">${ic('menu')}<span>${esc(t('xn_mes'))}</span></button><ul></ul></span></div>`;
  const pid = P.id;
  e.querySelector('.tg-acc').onclick = async ev => {
    const b = ev.target.closest('[data-a]'); if (!b) return;
    if (P.id !== pid) await obre(pid);
    const a = b.dataset.a;
    if (a === 'pdf') window.open(`/api/pressupostos/${pid}/pdf/client`, '_blank');
    if (a === 'envia') enviaClient();
    if (a === 'agenda') programaP();
    if (a === 'material') comandaMat();
    if (a === 'factura') obreFactura();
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
