// «Taulell d'obra»: barra de dalt, inici amb les feines per estat, feina oberta amb el PDF real a l'esquerra
// i el xat fix a la dreta. Es carrega després d'app.js i envia.js i en reaprofita les funcions.
Object.assign(TEXTOS.ca, {t_m_uni: 'Esquema unifilar del quadre', t_uni_desc: 'Descarrega l\'esquema', t_uni_no: 'Aquest pressupost no té quadre', i_dte_t: 'Els teus descomptes de compra', i_dte_d: 'Posa el descompte que et fa cada proveïdor. Serveix per a tots els pressupostos i només el veus tu.', i_dte_tots: 'General (la resta)', i_dte_desa: 'Desa els descomptes', i_dte_ok: 'Descomptes desats', t_m_com: 'Llista de material per al magatzem', t_com_t: 'Material per demanar', t_com_cp: 'Copia', t_com_wa: 'Envia per WhatsApp', t_com_ok: 'Copiat', t_com_buit: 'Aquest pressupost encara no té material.', t_sense_iva: 'sense IVA', t_m_fin: "Afegeix l'oferta de finançament", t_m_fin_treu: "Treu l'oferta de finançament", envia: 'Envia-ho al client',
  t_feines: 'Feines', t_m_cie: 'Esborrany del butlletí (CIE)', i_reals: 'Hores reals (parts): {r} h de {p} h pressupostades ({n} parts)', t_material: 'Material', t_partides: 'Partides', t_parts: 'Parts de feina', t_informes: 'Informes', t_ajustos: 'Ajustos', t_mes_m: 'Més',
  t_per_fer: 'Per fer', t_enviats: 'Enviats', t_acceptats: 'Acceptats', t_cobrats: 'Cobrats', t_buit_c: 'Cap feina aquí',
  t_pressupostat: 'Pressupostat aquest mes', t_acceptat: 'Acceptat', t_per_cobrar: 'Per cobrar', t_busca: 'Busca client, obra o número',
  t_nova: 'Nova feina', t_resum: 'Tens {a} per trucar i {b} per començar.', t_resum0: 'Prem el micro i explica la feina.',
  t_truca: 'fa {d} dies — truca-li', t_fa: 'fa {d} dies', t_avui: 'avui', t_ahir: 'ahir', t_cobrat: 'cobrat', t_perduts: 'Perduts: {n}', t_veure: 'veure\'ls',
  t_mes: 'Més…', t_m_pdf: 'Descarrega el PDF', t_m_dup: 'Fes-ne una còpia', t_m_opc: 'Prepara una opció més cara', t_m_opc2: 'Veure l\'altra opció', t_m_int: 'PDF del detall intern', t_m_nom: 'Canvia el nom', t_m_esb: 'Esborra el pressupost',
  t_v_pres: 'El pressupost', t_v_int: 'Detall intern', t_tornar: 'Feines', t_xat: 'Conversa', t_carregant: 'Preparant el PDF…', t_sense_pdf: 'Encara no hi ha res. Explica la feina al xat.',
  i_venda: 'Vens', i_cost: 'Et costa', i_benefici: 'Et queda', i_marge: 'Marge', i_art: 'Material', i_q: 'Q.', i_pvp: 'Preu', i_dte: 'Dte.', i_costu: 'Cost/u', i_cost_t: 'Cost', i_venda_t: 'Venda', i_marge_t: 'Marge',
  i_mo: 'Mà d\'obra', i_hores: '{q} h {qui} a {p} €/h', i_sense_dte: 'No sabem el teu descompte de {n} materials: el cost i el marge d\'aquests no hi són. Posa els teus descomptes a «Preguntes d\'inici».',
  i_privat: 'Només ho veus tu. No surt mai al PDF del client ni a l\'enllaç que li envies.', i_comissio: 'Comissió', i_preu_tancat: 'Preu tancat'
});
Object.assign(TEXTOS.es, {t_m_uni: 'Esquema unifilar del cuadro', t_uni_desc: 'Descargar el esquema', t_uni_no: 'Este presupuesto no tiene cuadro', i_dte_t: 'Tus descuentos de compra', i_dte_d: 'Pon el descuento que te hace cada proveedor. Sirve para todos los presupuestos y solo lo ves tú.', i_dte_tots: 'General (el resto)', i_dte_desa: 'Guardar descuentos', i_dte_ok: 'Descuentos guardados', t_m_com: 'Lista de material para el almacén', t_com_t: 'Material para pedir', t_com_cp: 'Copiar', t_com_wa: 'Enviar por WhatsApp', t_com_ok: 'Copiado', t_com_buit: 'Este presupuesto aún no tiene material.', t_sense_iva: 'sin IVA', t_m_fin: "Añadir la oferta de financiación", t_m_fin_treu: "Quitar la oferta de financiación", envia: 'Envíalo al cliente',
  t_feines: 'Trabajos', t_m_cie: 'Borrador del boletín (CIE)', i_reals: 'Horas reales (partes): {r} h de {p} h presupuestadas ({n} partes)', t_material: 'Material', t_partides: 'Partidas', t_parts: 'Partes de trabajo', t_informes: 'Informes', t_ajustos: 'Ajustes', t_mes_m: 'Más',
  t_per_fer: 'Por hacer', t_enviats: 'Enviados', t_acceptats: 'Aceptados', t_cobrats: 'Cobrados', t_buit_c: 'Ningún trabajo aquí',
  t_pressupostat: 'Presupuestado este mes', t_acceptat: 'Aceptado', t_per_cobrar: 'Por cobrar', t_busca: 'Busca cliente, obra o número',
  t_nova: 'Nuevo trabajo', t_resum: 'Tienes {a} por llamar y {b} por empezar.', t_resum0: 'Pulsa el micro y explica el trabajo.',
  t_truca: 'hace {d} días — llámale', t_fa: 'hace {d} días', t_avui: 'hoy', t_ahir: 'ayer', t_cobrat: 'cobrado', t_perduts: 'Perdidos: {n}', t_veure: 'verlos',
  t_mes: 'Más…', t_m_pdf: 'Descargar el PDF', t_m_dup: 'Hacer una copia', t_m_opc: 'Preparar una opción más cara', t_m_opc2: 'Ver la otra opción', t_m_int: 'PDF del detalle interno', t_m_nom: 'Cambiar el nombre', t_m_esb: 'Borrar el presupuesto',
  t_v_pres: 'El presupuesto', t_v_int: 'Detalle interno', t_tornar: 'Trabajos', t_xat: 'Conversación', t_carregant: 'Preparando el PDF…', t_sense_pdf: 'Aún no hay nada. Explica el trabajo en el chat.',
  i_venda: 'Vendes', i_cost: 'Te cuesta', i_benefici: 'Te queda', i_marge: 'Margen', i_art: 'Material', i_q: 'C.', i_pvp: 'Precio', i_dte: 'Dto.', i_costu: 'Coste/u', i_cost_t: 'Coste', i_venda_t: 'Venta', i_marge_t: 'Margen',
  i_mo: 'Mano de obra', i_hores: '{q} h {qui} a {p} €/h', i_sense_dte: 'No sabemos tu descuento de {n} materiales: su coste y margen no salen. Pon tus descuentos en «Preguntas iniciales».',
  i_privat: 'Solo lo ves tú. Nunca sale en el PDF del cliente ni en el enlace que le envías.', i_comissio: 'Comisión', i_preu_tancat: 'Precio cerrado'
});
Object.assign(TEXTOS.en, {t_m_uni: 'Single-line diagram of the panel', t_uni_desc: 'Download the diagram', t_uni_no: 'This quote has no panel', i_dte_t: 'Your purchase discounts', i_dte_d: 'Enter the discount each supplier gives you. It applies to all quotes and only you see it.', i_dte_tots: 'General (the rest)', i_dte_desa: 'Save discounts', i_dte_ok: 'Discounts saved', t_m_com: 'Material list for the supplier', t_com_t: 'Material to order', t_com_cp: 'Copy', t_com_wa: 'Send by WhatsApp', t_com_ok: 'Copied', t_com_buit: 'This quote has no material yet.', t_sense_iva: 'excl. VAT', t_m_fin: "Add the financing offer", t_m_fin_treu: "Remove the financing offer", 
  t_feines: 'Jobs', t_m_cie: 'Electrical certificate draft (CIE)', i_reals: 'Actual hours (timesheets): {r} h of {p} h quoted ({n} sheets)', t_material: 'Materials', t_partides: 'Bundles', t_parts: 'Timesheets', t_informes: 'Reports', t_ajustos: 'Settings', t_mes_m: 'More',
  t_per_fer: 'To do', t_enviats: 'Sent', t_acceptats: 'Accepted', t_cobrats: 'Paid', t_buit_c: 'No jobs here',
  t_pressupostat: 'Quoted this month', t_acceptat: 'Accepted', t_per_cobrar: 'To collect', t_busca: 'Search client, job or number',
  t_nova: 'New job', t_resum: '{a} to call and {b} to start.', t_resum0: 'Press the mic and describe the job.',
  t_truca: '{d} days ago — call them', t_fa: '{d} days ago', t_avui: 'today', t_ahir: 'yesterday', t_cobrat: 'paid', t_perduts: 'Lost: {n}', t_veure: 'show',
  t_mes: 'More…', t_m_pdf: 'Download the PDF', t_m_dup: 'Make a copy', t_m_opc: 'Prepare a better option', t_m_opc2: 'See the other option', t_m_int: 'Internal detail PDF', t_m_nom: 'Rename', t_m_esb: 'Delete the quote',
  t_v_pres: 'The quote', t_v_int: 'Internal detail', t_tornar: 'Jobs', t_xat: 'Conversation', t_carregant: 'Preparing the PDF…', t_sense_pdf: 'Nothing yet. Describe the job in the chat.',
  i_venda: 'You sell', i_cost: 'It costs you', i_benefici: 'You keep', i_marge: 'Margin', i_art: 'Material', i_q: 'Qty', i_pvp: 'Price', i_dte: 'Disc.', i_costu: 'Cost/u', i_cost_t: 'Cost', i_venda_t: 'Sale', i_marge_t: 'Margin',
  i_mo: 'Labour', i_hores: '{q} h {qui} at {p} €/h', i_sense_dte: 'Your discount is unknown for {n} materials: their cost and margin are missing. Add your discounts in «Setup questions».',
  i_privat: 'Only you see this. It never appears in the client PDF or the link you send.', i_comissio: 'Commission', i_preu_tancat: 'Fixed price'
});
Object.assign(ICONES, {
  o_llamp: '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>', o_gota: '<path d="M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z"/>',
  o_flama: '<path d="M12 3c1 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-4 3-7 1 2 2 2 3 2 0-2-1-4 0-6z"/>', o_floc: '<path d="M12 2v20M3.5 7l17 10M20.5 7l-17 10"/>',
  o_sol: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5 19 19M5 19l1.5-1.5M17.5 6.5 19 5"/>',
  o_eina: '<path d="M14.7 6.3a4 4 0 0 0 5 5L22 14l-8 8-2.3-2.3 0 0a4 4 0 0 0-5-5L2 10l8-8z"/>', menu: '<path d="M4 6h16M4 12h16M4 18h16"/>'
});
const OFICIS = [['o_floc', /aire|split|clima|bomba de calor|aerot|condicionat|aerotermia/i], ['o_flama', /calder|calentador|escalfador|gas|calefac|radiador|termo|acs\b/i],
  ['o_sol', /placa|plaques|fotovolt|solar|bateria/i], ['o_gota', /aigua|bany|lavabo|aixeta|canonad|baixant|desguàs|desguas|fuita|wc|vàter|vater|dutxa|pica|fontaner|comptador d'aigua/i],
  ['o_llamp', /quadre|elèctric|electric|llum|endoll|cable|enllumen|led|interruptor|diferencial|boletí|butlletí|carregador|punt de recàrrega|ve\b/i]];
const ofici = p => (OFICIS.find(([, re]) => re.test((p.obra || '') + ' ' + (p.client || ''))) || ['o_eina'])[0];
const esProp2 = () => (JO.rol_empresa || 'propietari') === 'propietari';
const dies = s => s ? Math.floor((Date.now() - new Date(s.replace(' ', 'T') + 'Z')) / 864e5) : 0;
let CARRIL = 'esborrany', FACT = [], PS = [];

// ---------- barra de dalt i de baix ----------
(function () {
  const h = document.createElement('header'); h.id = 'tHead';
  h.innerHTML = `<a class="marca" href="/app" onclick="event.preventDefault();anarInici()"><i></i><span data-marca>${esc(MARCA)}</span></a>
    <nav id="tNav"><button data-tp2="xat">${esc(t('t_feines'))}</button><button data-tp2="factures">${esc(t('factures'))}</button><button data-tp2="cataleg">${esc(t('t_material'))}</button>
      <button data-tp2="partides">${esc(t('t_partides'))}</button><button data-tp2="parts">${esc(t('t_parts'))}</button><button data-tp2="informes">${esc(t('t_informes'))}</button></nav>
    <button id="tQui" type="button" onclick="obreAjustos()"><span class="avatar" id="tIni">·</span><span class="nom" id="tNom"></span></button>`;
  document.body.prepend(h);
  const b = document.createElement('nav'); b.id = 'tBaix';
  b.innerHTML = `<button data-tp2="xat">${ic('o_eina')}<span>${esc(t('t_feines'))}</span></button><button data-tp2="factures">${ic('receipt')}<span>${esc(t('factures'))}</span></button>
    <button data-tp2="cataleg">${ic('search')}<span>${esc(t('t_material'))}</span></button><button data-tp2="parts">${ic('clock')}<span>${esc(t('t_parts'))}</span></button>
    <button type="button" id="tMesB">${ic('menu')}<span>${esc(t('t_mes_m'))}</span></button>`;
  document.body.append(b);
  document.querySelectorAll('[data-tp2]').forEach(x => x.onclick = () => x.dataset.tp2 === 'xat' ? anarInici() : pagina(x.dataset.tp2));
  tMesB.onclick = () => obreMesMobil();
  api('/api/jo').then(u => { tIni.textContent = (u.empresa || u.nom || u.email || '·').trim()[0].toUpperCase(); tNom.textContent = u.empresa || u.nom || u.email;
    if (u.rol_empresa && u.rol_empresa !== 'propietari') document.querySelectorAll('[data-tp2=factures],[data-tp2=informes],[data-tp2=partides]').forEach(x => x.style.display = 'none');
    if (u.rol_empresa === 'ajudant') document.querySelectorAll('[data-tp2]').forEach(x => { if (x.dataset.tp2 !== 'parts') x.style.display = 'none'; }); }).catch(() => {});
})();
function obreMesMobil() {
  const fons = document.createElement('div'); fons.className = 'fons obert';
  fons.onclick = e => { if (e.target === fons) fons.remove(); };
  const op = (p, i, k) => `<button class="b vora" style="width:100%;justify-content:flex-start;min-height:56px;font-size:18px" onclick="this.closest('.fons').remove();${p}">${ic(i)}<span>${esc(t(k))}</span></button>`;
  fons.innerHTML = `<div class="modal" style="width:min(460px,96vw)"><div style="display:grid;gap:10px">${esProp2() ? op("pagina('partides')", 'layers', 't_partides') + op("pagina('informes')", 'chart', 't_informes') : ''}${op('obreAjustos()', 'sliders', 't_ajustos')}</div></div>`;
  document.body.append(fons);
}

// la salutació només porta el nom si és un nom de persona (no «Administrador»)
salut = function () { const h = new Date().getHours(), n = (JO.nom || '').split(' ')[0];
  return t(h < 14 ? 'salutacio_mati' : h < 21 ? 'salutacio_tarda' : 'salutacio_nit') + (n && !/^(admin|administrador|administrator)$/i.test(n) ? ', ' + n : ''); };

// ---------- estat de la pantalla ----------
function vistaT() {
  const b = document.body, doc = paginaAct === 'xat' && !!P;
  b.classList.toggle('t-doc', doc); b.classList.toggle('t-inici', paginaAct === 'xat' && !P); b.classList.toggle('t-pag', paginaAct !== 'xat');
  b.classList.remove('sense-lateral');
  document.querySelectorAll('[data-tp2]').forEach(x => x.classList.toggle('act', x.dataset.tp2 === paginaAct));
}
const _pagina = pagina;
pagina = function (p) { _pagina(p); vistaT(); };
togglePanell = function () {};   // el document sempre és a la vista quan hi ha una feina oberta
function anarInici() { P = null; previes = new Set(); _pagina('xat'); document.querySelectorAll('.pag').forEach(x => { if (x.id !== 'p-xat') x.style.display = 'none'; }); document.querySelectorAll('[data-tp2]').forEach(b => b.classList.toggle('act', b.dataset.tp2 === 'xat')); buida(); posaTitol(); vistaT(); carregaLlista(); document.body.classList.remove('xat-obert'); }
const _obre = obre;
obre = async function (id) { await _obre(id); vistaT(); refrescaDoc(true); };
const _nou = nouPressupost;
nouPressupost = async function (titol) { await _nou(titol); vistaT(); refrescaDoc(true); };

// ---------- inici: el taulell ----------
function resumT(a, b) {
  const ca = IDIOMA === 'ca', es = IDIOMA === 'es', parts = [];
  if (a) parts.push(ca ? `${a} ${a === 1 ? 'client per trucar' : 'clients per trucar'}` : es ? `${a} ${a === 1 ? 'cliente por llamar' : 'clientes por llamar'}` : `${a} to call`);
  if (b) parts.push(ca ? `${b} ${b === 1 ? 'pressupost per acabar' : 'pressupostos per acabar'}` : es ? `${b} ${b === 1 ? 'presupuesto por acabar' : 'presupuestos por acabar'}` : `${b} to finish`);
  if (!parts.length) return t('t_resum0');
  return (ca ? 'Tens ' : es ? 'Tienes ' : 'You have ') + parts.join(ca ? ' i ' : es ? ' y ' : ' and ') + '.';
}
pintaInici = async function (ps) {
  PS = ps; const el = document.getElementById('inici'); if (!el) return;
  if (esProp2()) { try { FACT = await api('/api/factures'); } catch (x) { FACT = []; } }
  const cobr = new Set(FACT.filter(f => f.estat === 'cobrada').map(f => f.pressupost_id));
  const q = (document.getElementById('tBusca') || {}).value || '';
  const f = q.toLowerCase(), vis = ps.filter(p => !f || [p.client, p.obra, p.numero].some(x => String(x || '').toLowerCase().includes(f)));
  const C = {esborrany: [], entregat: [], acceptat: [], cobrat: []}; let perduts = 0;
  vis.forEach(p => { if (p.estat === 'rebutjat') perduts++; else if (p.estat === 'acceptat' && cobr.has(p.id)) C.cobrat.push(p); else (C[p.estat] || C.esborrany).push(p); });
  const mes = new Date().toISOString().slice(0, 7), delMes = ps.filter(p => (p.creat || '').startsWith(mes));
  const sum = l => l.reduce((a, p) => a + (p.total || 0), 0);
  const perCobrar = FACT.filter(f => f.estat === 'pendent').reduce((a, f) => a + f.total, 0);
  const truca = ps.filter(p => p.estat === 'entregat' && dies(p.actualitzat) >= 7).length;
  const quan = p => { const d = dies(p.actualitzat);
    if (p.estat === 'entregat' && d >= 7) return `<span class="av">${esc(t('t_truca', {d}))}</span>`;
    return `<span>${esc(d === 0 ? t('t_avui') : d === 1 ? t('t_ahir') : t('t_fa', {d}))}</span>`; };
  const targ = p => `<button type="button" class="feina" onclick="obre(${p.id})"><span class="ofi">${ic(ofici(p))}</span>
      <span class="nm">${esc(p.client || t('sense_client'))}</span><span class="ob">${esc(p.obra || t('sense_titol'))} · ${esc(p.numero)}</span>
      <span class="pe"><b>${eur(p.total || 0)} <small class="iva">+ IVA</small></b>${quan(p)}</span></button>`;
  const NOMS = {esborrany: 't_per_fer', entregat: 't_enviats', acceptat: 't_acceptats', cobrat: 't_cobrats'};
  const voltes = document.activeElement && document.activeElement.id === 'tBusca';
  el.innerHTML = `<div class="tb-cap"><h1>${esc(salut())}<small>${esc(resumT(truca, C.esborrany.length))}</small></h1>
      <div class="tb-xif"><div><small>${esc(t('t_pressupostat'))} · ${esc(t('t_sense_iva'))}</small><b>${eur(sum(delMes))}</b></div><div class="ac"><small>${esc(t('t_acceptat'))}</small><b>${eur(sum(delMes.filter(p => p.estat === 'acceptat')))}</b></div>
      ${esProp2() ? `<div><small>${esc(t('t_per_cobrar'))}</small><b>${eur(perCobrar)}</b></div>` : ''}</div></div>
    <div class="tb-eines"><input id="tBusca" type="search" placeholder="${esc(t('t_busca'))}" value="${esc(q)}" oninput="pintaInici(PS)"><button class="b nou" type="button" onclick="demanaNou()">${ic('plus')}<span>${esc(t('t_nova'))}</span></button></div>
    <div class="tb-tabs">${Object.keys(C).map(k => `<button type="button" class="${k === CARRIL ? 'act' : ''}" onclick="CARRIL='${k}';pintaInici(PS)">${esc(t(NOMS[k]))} ${C[k].length}</button>`).join('')}</div>
    <div class="taulell">${Object.entries(C).map(([k, l]) => `<section class="carril ${k === CARRIL ? 'act' : ''}"><h3>${esc(t(NOMS[k]))}<span>${l.length}</span></h3>${l.map(targ).join('') || `<div class="buit-c">${esc(t('t_buit_c'))}</div>`}</section>`).join('')}</div>
    ${perduts ? `<div class="tb-perduts">${esc(t('t_perduts', {n: perduts}))}</div>` : ''}`;
  if (voltes) { const i = document.getElementById('tBusca'); i.focus(); i.setSelectionRange(i.value.length, i.value.length); }
};

// ---------- feina oberta: accions ----------
(function () {
  const acc = document.querySelector('#panell .pc-acc'), top = document.querySelector('#panell .pc-top');
  top.insertAdjacentHTML('afterbegin', `<button type="button" class="t-torna" onclick="anarInici()">${ic('back')}<span>${esc(t('t_tornar'))}</span></button>`);
  const mes = document.createElement('div'); mes.className = 't-mes';
  mes.innerHTML = `<button type="button" id="tMes">${esc(t('t_mes'))}</button><ul id="tMesL"></ul>`;
  envBtn.after(mes);
  tMes.onclick = e => { e.stopPropagation(); pintaMes(); mes.classList.toggle('obert'); };
  document.addEventListener('click', e => { if (!e.target.closest('.t-mes')) mes.classList.remove('obert'); });
  vClient.textContent = t('t_v_pres'); vIntern.textContent = t('t_v_int');
  const se = envBtn.querySelector('[data-t=envia]'); if (se) se.textContent = t('envia');
  const pc = document.querySelector('#panell .pan-cos'); pc.insertAdjacentHTML('beforeend', '<div id="pdfPags"></div><div id="intDet" hidden></div>');
  const cc = document.querySelector('.capcal'); cc.insertAdjacentHTML('beforeend', `<span class="t-xat-et" hidden>${esc(t('t_xat'))}</span>`);
  cc.addEventListener('click', e => { if (innerWidth <= 860 && document.body.classList.contains('t-doc') && !e.target.closest('button,input,a')) document.body.classList.toggle('xat-obert'); });
  txt.addEventListener('focus', () => { if (innerWidth <= 860) document.body.classList.add('xat-obert'); });
})();
function pintaMes() {
  const o = (P.dades || {}).opcio_de || (P.dades.opcions || []).find(i => i !== P.id);
  const it = (f, i, k, cls = '') => `<li><button type="button" class="${cls}" onclick="document.querySelector('.t-mes').classList.remove('obert');${f}">${ic(i)}<span>${esc(t(k))}</span></button></li>`;
  tMesL.innerHTML = it(`window.open('/api/pressupostos/${P.id}/pdf/client','_blank')`, 'download', 't_m_pdf') + it('duplica()', 'dup', 't_m_dup')
    + it('opcioMillor()', 'layers', o ? 't_m_opc2' : 't_m_opc') + (esProp2() ? it(`window.open('/api/pressupostos/${P.id}/pdf/intern','_blank')`, 'doc', 't_m_int') : '')
    + (innerWidth <= 860 ? it('finCk.click()', finCk.checked ? 'check' : 'plus', finCk.checked ? 't_m_fin_treu' : 't_m_fin') : '')
    + it('comandaMat()', 'list', 't_m_com') + it('unifilar()', 'list', 't_m_uni') + it('obreCie()', 'doc', 't_m_cie') + (typeof programaP === 'function' ? it('programaP()', 'clock', 'ag_prog') : '') + (typeof obreDespeses === 'function' ? it('obreDespeses()', 'camera', 'dp_m') : '') + (typeof obreClient === 'function' && P && P.client ? it("obreClient('', P.client)", 'user', 'cl_fitxa') : '') + it('editaNom()', 'edit', 't_m_nom') + (esProp2() ? it('esborraP()', 'trash', 't_m_esb', 'perill') : '');
}

// ---------- el document: el PDF de veritat (client) o el detall intern ----------
let docTimer = null, docV = {};
let docTimer2 = null;
function refrescaDoc(ara) { clearTimeout(docTimer); clearTimeout(docTimer2); docTimer = setTimeout(pintaDoc, ara ? 0 : 700); if (!ara) docTimer2 = setTimeout(pintaDoc, 3500); }   // el PDF es pot acabar d'escriure una mica després
async function pintaDoc() {
  if (!P || !document.body.classList.contains('t-doc')) return;
  vIntern.style.display = esProp2() ? '' : 'none';
  const intern = vista === 'intern' && esProp2();
  intDet.hidden = !intern; pdfPags.hidden = intern; document.body.classList.toggle('t-int', intern);
  if (intern) { document.body.classList.add('amb-pdf'); return pintaIntern(); }
  const id = P.id;
  let r; try { r = await api(`/api/pressupostos/${id}/pagines/client`); } catch (x) { r = {n: 0}; }
  if (!P || P.id !== id) return;
  if (!r.n) { document.body.classList.remove('amb-pdf'); pdfPags.innerHTML = ''; return; }
  document.body.classList.add('amb-pdf');
  if (docV[id] === r.v && pdfPags.children.length === r.n) return;
  docV[id] = r.v;
  pdfPags.innerHTML = Array.from({length: r.n}, (_, k) => `<img loading="${k ? 'lazy' : 'eager'}" alt="${esc(t('pressupost'))} ${esc(P.numero)} · ${k + 1}" src="/api/pressupostos/${id}/pagines/client/${k + 1}.png?v=${r.v}" onclick="obreVisor(this.src)">`).join('');
}
// descomptes de compra per proveïdor, aquí mateix (es desen a la configuració de l'empresa i valen per a tots els pressupostos)
const clauProv = f => { f = (f || '').toLowerCase(); const m = f.match(/^web_([a-z]+)/); return m ? (m[1] === 'sp' ? 's&p' : m[1]) : ['saltoki', 'cahors', 'schneider'].includes(f) ? f : '*'; };
function dteForm(d) {
  const provs = [...new Set(d.linies.filter(l => l.tipus === 'material').map(l => clauProv(l.font)))].filter(k => k !== '*');
  const act = (EMP_CFG && EMP_CFG.descomptes) || {};
  const camp = (k, nom) => `<label class="dte-c"><span>${esc(nom)}</span><input type="number" min="0" max="90" step="0.5" inputmode="decimal" data-k="${esc(k)}" value="${act[k] ?? ''}" placeholder="—"><i>%</i></label>`;
  return `<details class="dte-f" ${d.sense_cost ? 'open' : ''}><summary>${esc(t('i_dte_t'))}</summary><p class="mut pet">${esc(t('i_dte_d'))}</p>
    <div class="dte-g">${camp('*', t('i_dte_tots'))}${provs.map(k => camp(k, k.charAt(0).toUpperCase() + k.slice(1))).join('')}</div>
    <button class="b ple" onclick="desaDte()">${esc(t('i_dte_desa'))}</button></details>`;
}
async function desaDte() {
  const dte = {...((EMP_CFG && EMP_CFG.descomptes) || {})};
  document.querySelectorAll('.dte-f input').forEach(x => { if (x.value === '') delete dte[x.dataset.k]; else dte[x.dataset.k] = +x.value; });
  try { EMP_CFG = await api('/api/configuracio', {method: 'PUT', body: {descomptes: dte}}); toast(t('i_dte_ok')); pintaIntern(); } catch (x) { toast(x.message); }
}
async function pintaIntern() {
  const id = P.id; let d; try { d = await api(`/api/pressupostos/${id}/intern`); } catch (x) { intDet.innerHTML = `<p class="nota">${esc(x.message)}</p>`; return; }
  if (!P || P.id !== id) return;
  const n = x => x == null ? '—' : eur(x), pct = x => x == null ? '' : `${String(x).replace('.', ',')} %`;
  let cap = null, files = '';
  d.linies.forEach(l => {
    if (l.capitol !== cap) { cap = l.capitol; files += `<tr class="cp"><td colspan="8">${esc(cap || '')}</td></tr>`; }
    files += `<tr><td>${esc(l.art)}${l.font ? `<small>${esc(l.font)}${l.ref ? ' · ' + esc(l.ref) : ''}${l.tipus === 'subcontracta' ? ' · subcontracta' : ''}</small>` : ''}</td>
      <td>${String(l.q).replace('.', ',')}</td><td class="c-opt">${n(l.preu)}</td><td class="c-opt">${l.descompte != null ? pct(l.descompte) : '—'}</td><td class="c-opt">${n(l.cost_u)}</td>
      <td>${n(l.cost)}</td><td>${n(l.venda)}</td><td class="${l.marge == null ? '' : l.marge < 0 ? 'neg' : 'pos'}">${n(l.marge)}<small>${pct(l.marge_pct)}</small></td></tr>`;
  });
  const hores = d.hores.map(h => esc(t('i_hores', {q: String(h.hores).replace('.', ','), qui: h.qui, p: String(h.preu_h).replace('.', ',')}))).join(' · ');
  intDet.innerHTML = `<div class="avis-i">${esc(t('i_privat'))}</div>
    <div class="int-kpis"><div><small>${esc(t('i_venda'))}</small><b>${eur(d.base)}</b></div><div><small>${esc(t('i_cost'))}${d.aprox ? ' *' : ''}</small><b>${n(d.cost_material)}</b></div>
      <div class="bo"><small>${esc(t('i_benefici'))}${d.aprox ? ' *' : ''}</small><b>${n(d.benefici)}</b></div><div class="bo"><small>${esc(t('i_marge'))}${d.aprox ? ' *' : ''}</small><b>${d.benefici_pct == null ? '—' : pct(d.benefici_pct)}</b></div></div>
    ${d.sense_cost ? `<p class="nota">${esc(t('i_sense_dte', {n: d.sense_cost}))}</p>` : ''}
    ${d.despeses ? `<div class="int-reals ${d.despeses.previst != null && d.despeses.import > d.despeses.previst ? 'mal' : 'be'}">${ic('camera')}<span>${esc(t('i_desp', {r: eur(d.despeses.import), p: d.despeses.previst == null ? '—' : eur(d.despeses.previst)}))}</span></div>` : ''}
    ${d.reals ? `<div class="int-reals ${d.reals.hores > d.reals.previstes ? 'mal' : 'be'}">${ic('clock')}<span>${esc(t('i_reals', {r: String(d.reals.hores).replace('.', ','), p: String(d.reals.previstes).replace('.', ','), n: d.reals.parts}))}${d.reals.diferencia_eur != null && d.reals.previstes ? ' · <b>' + (d.reals.diferencia_eur >= 0 ? '+' : '') + eur(d.reals.diferencia_eur) + '</b>' : ''}</span></div>` : ''}
    ${dteForm(d)}
    <table><thead><tr><th>${esc(t('i_art'))}</th><th>${esc(t('i_q'))}</th><th class="c-opt">${esc(t('i_pvp'))}</th><th class="c-opt">${esc(t('i_dte'))}</th><th class="c-opt">${esc(t('i_costu'))}</th><th>${esc(t('i_cost_t'))}</th><th>${esc(t('i_venda_t'))}</th><th>${esc(t('i_marge_t'))}</th></tr></thead>
    <tbody>${files}${d.ma_obra ? `<tr class="cp"><td colspan="8">${esc(t('i_mo'))}</td></tr><tr><td>${d.preu_tancat ? esc(t('i_preu_tancat')) : hores}</td><td></td><td class="c-opt"></td><td class="c-opt"></td><td class="c-opt"></td><td>—</td><td>${eur(d.ma_obra)}</td><td class="pos">${eur(d.ma_obra)}</td></tr>` : ''}
    ${d.comissio ? `<tr><td>${esc(t('i_comissio'))}</td><td></td><td class="c-opt"></td><td class="c-opt"></td><td class="c-opt"></td><td>${eur(d.comissio)}</td><td></td><td class="neg">−${eur(d.comissio)}</td></tr>` : ''}</tbody></table>`;
}
const _setVista = setVista;
setVista = function (v) { _setVista(v); refrescaDoc(true); };
const _pinta = pinta;
pinta = function (d, tot) { _pinta(d, tot); refrescaDoc(); };

vistaT();
addEventListener('resize', () => document.body.classList.remove('sense-lateral'));

// ---------- llista de material per al magatzem ----------
function obreCie() { if (!P) return; const w = window.open('', '_blank'); fetch(`/api/pressupostos/${P.id}/cie.pdf`, {credentials: 'same-origin'}).then(async r => { if (!r.ok) { if (w) w.close(); let e = ''; try { e = (await r.json()).detail; } catch (x) {} toast(e || t('t_uni_no')); return; } const u = URL.createObjectURL(await r.blob()); if (w) w.location = u; else location.href = u; }); }
async function unifilar() {
  if (!P) return; const url = `/api/pressupostos/${P.id}/unifilar.svg?t=${Date.now()}`;
  const r = await fetch(url, {credentials: 'same-origin'});
  if (!r.ok) { let m = t('t_uni_no'); try { m = (await r.json()).detail || m; } catch (x) {} toast(m); return; }
  const svgTxt = await r.text(); const blob = URL.createObjectURL(new Blob([svgTxt], {type: 'image/svg+xml'}));
  let m = document.getElementById('comModal');
  if (!m) { m = document.createElement('div'); m.id = 'comModal'; m.className = 'com-fons'; document.body.appendChild(m); m.onclick = e => { if (e.target === m) m.remove(); }; }
  m.innerHTML = `<div class="com-caixa uni"><div class="com-cap"><h3>${esc(t('t_m_uni'))} · ${esc(P.numero || '')}</h3><button class="b" onclick="comModal.remove()" aria-label="x">✕</button></div>
    <div class="com-cos uni-cos"><img src="${blob}" alt="${esc(t('t_m_uni'))}"></div>
    <div class="com-peu"><a class="b ple" href="${blob}" download="unifilar_${esc(P.numero || P.id)}.svg">${esc(t('t_uni_desc'))}</a></div></div>`;
}
async function comandaMat() {
  if (!P) return; const d = await api(`/api/pressupostos/${P.id}/comanda`);
  let m = document.getElementById('comModal');
  if (!m) { m = document.createElement('div'); m.id = 'comModal'; m.className = 'com-fons'; document.body.appendChild(m); m.onclick = e => { if (e.target === m) m.remove(); }; }
  const n = q => String(+q.toFixed(2)).replace('.', ',');
  m.innerHTML = `<div class="com-caixa"><div class="com-cap"><h3>${esc(t('t_com_t'))} · ${esc(P.numero || '')}</h3><button class="b" onclick="comModal.remove()" aria-label="x">✕</button></div>
    <div class="com-cos">${d.peces ? d.grups.map(g => `<div class="com-g">${esc(g.proveidor)}</div>` + g.peces.map(e => `<div class="com-l${e.demanar === 0 ? ' fet' : ''}"><b>${n(e.demanar != null ? e.demanar : e.q)}</b><span>${esc(e.art)}${e.ref ? `<small>${esc(e.ref)}</small>` : ''}${e.furgo != null && typeof t === 'function' ? `<small class="com-fu">${esc(t('fu_tens', {n: n(e.furgo)}))}</small>` : ''}</span></div>`).join('')).join('') : `<p class="mut">${esc(t('t_com_buit'))}</p>`}</div>
    ${d.peces ? `<div class="com-peu"><button class="b" id="comCp">${esc(t('t_com_cp'))}</button><a class="b" href="mailto:?subject=${encodeURIComponent('Comanda ' + (P.numero || ''))}&body=${encodeURIComponent(d.text)}">${esc(t('fu_mail'))}</a><a class="b ple" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(d.text)}">${esc(t('t_com_wa'))}</a></div>` : ''}</div>`;
  const cp = document.getElementById('comCp');
  if (cp) cp.onclick = async () => { try { await navigator.clipboard.writeText(d.text); } catch (x) { const a = document.createElement('textarea'); a.value = d.text; document.body.appendChild(a); a.select(); document.execCommand('copy'); a.remove(); } toast(t('t_com_ok')); };
}
