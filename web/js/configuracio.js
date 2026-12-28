// Preguntes ràpides d'inici: una pregunta per pantalla, es pot ometre i es torna a obrir des d'Ajustos.
const TX = {
  ca: {
    q_marques: 'Quines marques fas servir?', d_marques: "Si no dius cap marca quan parles, faré servir aquestes per a cada tipus de material.",
    q_persones: "Com t'he de dir?", d_persones: 'Així et parlo pel teu nom, i sé qui treballa amb tu.', l_tu: 'El teu nom (com vols que et digui)', l_treb: 'Treballadors (opcional)', add_treb: '+ Afegir treballador', n_treb: 'Escriu el nom i tria si és oficial o ajudant.', ph_nom: 'Nom', oficial: 'Oficial', ajudant: 'Ajudant', treu: 'Treure', m_mec: 'Mecanismes (endolls, interruptors)', m_quadres: 'Quadres i proteccions', m_cables: 'Cable i tubs', m_clima: 'Aire condicionat i calefacció', m_altres: 'Altres', ph_marca: "Ex.: EFAPEL (separa'ls amb comes)", 
    q_idioma: 'En quin idioma vols treballar?', d_idioma: "La pantalla, les respostes i els pressupostos sortiran en aquest idioma. Ho pots canviar quan vulguis.",
    q_empresa: 'Com es diu la teva empresa?', d_empresa: 'Surt a la capçalera de cada pressupost.', l_nom: 'Nom o raó social', l_nif: 'NIF', l_tel: 'Telèfon',
    l_adreca: 'Adreça i població', l_email: 'Correu', l_logo: 'Logo (opcional)',
    q_oficis: 'Quines feines fas?', d_multi: 'Toca les que facis. Pots triar-ne diverses.', ph_altres: 'Altres (separades per comes)',
    q_prov: 'On compres el material?', d_prov: 'Tria els teus proveïdors i posa el descompte que et fan. El descompte només el veus tu (al detall intern), mai el client.',
    n_desc: 'Si no saps el descompte, deixa-ho en blanc.', l_dte: 'dte.',
    
    q_hores: 'Quant cobres per hora?', d_hores: "Ho farem servir per calcular la mà d'obra. Si no ho saps, deixa-ho així (40 i 30 €).", l_oficial: 'Oficial (€/h)', l_ajudant: 'Ajudant (€/h)',
    q_material: 'A quin preu cobres el material?', d_material: 'Partim sempre del preu de tarifa (PVP) del fabricant.',
    m_pvp: 'A preu de tarifa', m_pvp_d: 'El PVP tal qual. Si no ho saps, tria aquesta', m_mes: 'Tarifa + un %', m_mes_d: 'Hi sumo un recàrrec', m_menys: 'Tarifa − un %', m_menys_d: 'Hi faig descompte al client',
    l_pct: 'Quin percentatge?', l_sub: 'Comissió que afegeixes a les subcontractes (pintor, pladur...) en %',
    q_cond: 'IVA i condicions', d_cond: 'Surten al peu del pressupost.', l_iva: 'IVA habitual', l_validesa: "Dies de validesa de l'oferta", l_pagament: 'Forma de pagament',
    p_final: 'Tot al final', l_textcond: 'Text de les condicions (el pots retocar)',
    q_zona: 'On treballes?', d_zona: "Així l'app sap quan una feina queda lluny i et pot recordar el desplaçament.", l_poblacio: 'Població on tens la base',
    l_radi: 'Fins a quants km vas normalment?', l_despl: 'Desplaçament fora de zona (€, opcional)',
    q_format: 'Puja un pressupost teu antic', d_format: 'El copiarem tal qual: el teu logo, les teves lletres i les teves columnes. Els pressupostos sortiran amb el teu format, i els clients els rebran així. Si no en tens cap, en farem servir un de net.', q_extra: 'Últims detalls', d_extra: 'Tot és opcional.', l_num: "Número de l'últim pressupost que vas fer", l_notes: "Alguna manera de treballar que l'app hagi de saber?",
    l_format: 'Vull que els meus pressupostos surtin amb el meu format', z_format: 'Puja un pressupost teu en PDF', z_format2: 'i el copiaré igual (logo, lletres, columnes)', format_ok: 'Format copiat. Els pressupostos nous sortiran així', ph_notes: 'Ex.: els quadres sempre de superfície; mai apliquis descomptes...', l_exemples: 'Pressupostos antics per aprendre el teu estil (PDF o Excel)',
    z_arrossega: 'Arrossega aquí els fitxers', z_clica: 'o toca per triar-los', z_analitza: 'Mirant els exemples...', z_apres: 'He après dels {n} fitxers',
    q_llest: 'Tot a punt', d_llest: "L'app ja treballa com tu. Ja pots fer el primer pressupost parlant.", comencar: 'Començar',
    enrere: 'Enrere', seguent: 'Següent', ometre: 'Ometre', sortir: 'Ara no', desar_sortir: 'Desar i tornar', pas: 'Pregunta {i} de {n}',
    cond: ['VALIDESA DE L\'OFERTA {d} DIES'], pag: {'35-35-30': ['35% A LA FIRMA DEL PRESSUPOST.', "35% A L'INICI DELS TREBALLS.", '30% AL FINALITZAR ELS TREBALLS.'],
      '50-50': ['50% A LA FIRMA DEL PRESSUPOST.', '50% AL FINALITZAR ELS TREBALLS.'], '30-70': ['30% A LA FIRMA DEL PRESSUPOST.', '70% AL FINALITZAR ELS TREBALLS.'], final: ['PAGAMENT AL FINALITZAR ELS TREBALLS.']},
    oficis: ['Electricitat', 'Quadres elèctrics', 'Il·luminació', 'Aire condicionat', 'Conductes', 'Calefacció i caldera', 'Aerotèrmia', 'Fontaneria', 'Plaques solars', 'Punt de recàrrega', 'Reformes', 'Manteniment'], aviat: ['Paleta', 'Pintor', 'Fuster'], t_aviat: 'aviat',
  },
  es: {
    q_marques: '¿Qué marcas usas?', d_marques: "Si no dices ninguna marca al hablar, usaré estas para cada tipo de material.",
    q_persones: '¿Cómo te llamo?', d_persones: 'Así te hablo por tu nombre y sé quién trabaja contigo.', l_tu: 'Tu nombre (cómo quieres que te llame)', l_treb: 'Trabajadores (opcional)', add_treb: '+ Añadir trabajador', n_treb: 'Escribe el nombre y elige si es oficial o ayudante.', ph_nom: 'Nombre', oficial: 'Oficial', ajudant: 'Ayudante', treu: 'Quitar', m_mec: 'Mecanismos (enchufes, interruptores)', m_quadres: 'Cuadros y protecciones', m_cables: 'Cable y tubos', m_clima: 'Aire acondicionado y calefacción', m_altres: 'Otras', ph_marca: 'Ej.: EFAPEL (sepáralas con comas)', 
    q_idioma: '¿En qué idioma quieres trabajar?', d_idioma: 'La pantalla, las respuestas y los presupuestos saldrán en este idioma. Lo puedes cambiar cuando quieras.',
    q_empresa: '¿Cómo se llama tu empresa?', d_empresa: 'Sale en la cabecera de cada presupuesto.', l_nom: 'Nombre o razón social', l_nif: 'NIF', l_tel: 'Teléfono',
    l_adreca: 'Dirección y población', l_email: 'Correo', l_logo: 'Logo (opcional)',
    q_oficis: '¿Qué trabajos haces?', d_multi: 'Toca los que hagas. Puedes elegir varios.', ph_altres: 'Otros (separados por comas)',
    q_prov: '¿Dónde compras el material?', d_prov: 'Elige tus proveedores y pon el descuento que te hacen. El descuento solo lo ves tú (en el detalle interno), nunca el cliente.',
    n_desc: 'Si no sabes el descuento, déjalo en blanco.', l_dte: 'dto.',
    
    q_hores: '¿Cuánto cobras por hora?', d_hores: 'Lo usaremos para calcular la mano de obra. Si no lo sabes, déjalo así (40 y 30 €).', l_oficial: 'Oficial (€/h)', l_ajudant: 'Ayudante (€/h)',
    q_material: '¿A qué precio cobras el material?', d_material: 'Partimos siempre del precio de tarifa (PVP) del fabricante.',
    m_pvp: 'A precio de tarifa', m_pvp_d: 'El PVP tal cual. Si no lo sabes, elige esta', m_mes: 'Tarifa + un %', m_mes_d: 'Le sumo un recargo', m_menys: 'Tarifa − un %', m_menys_d: 'Hago descuento al cliente',
    l_pct: '¿Qué porcentaje?', l_sub: 'Comisión que añades a las subcontratas (pintor, pladur...) en %',
    q_cond: 'IVA y condiciones', d_cond: 'Salen al pie del presupuesto.', l_iva: 'IVA habitual', l_validesa: 'Días de validez de la oferta', l_pagament: 'Forma de pago',
    p_final: 'Todo al final', l_textcond: 'Texto de las condiciones (lo puedes retocar)',
    q_zona: '¿Dónde trabajas?', d_zona: 'Así la app sabe cuándo un trabajo queda lejos y te puede recordar el desplazamiento.', l_poblacio: 'Población donde tienes la base',
    l_radi: '¿Hasta cuántos km vas normalmente?', l_despl: 'Desplazamiento fuera de zona (€, opcional)',
    q_format: 'Sube un presupuesto tuyo antiguo', d_format: 'Lo copiaremos tal cual: tu logo, tus letras y tus columnas. Los presupuestos saldrán con tu formato y los clientes los recibirán así. Si no tienes ninguno, usaremos uno limpio.', q_extra: 'Últimos detalles', d_extra: 'Todo es opcional.', l_num: 'Número del último presupuesto que hiciste', l_notes: '¿Alguna forma de trabajar que la app deba saber?',
    l_format: 'Quiero que mis presupuestos salgan con mi formato', z_format: 'Sube un presupuesto tuyo en PDF', z_format2: 'y lo copiaré igual (logo, letras, columnas)', format_ok: 'Formato copiado. Los presupuestos nuevos saldrán así', ph_notes: 'Ej.: los cuadros siempre de superficie; nunca apliques descuentos...', l_exemples: 'Presupuestos antiguos para aprender tu estilo (PDF o Excel)',
    z_arrossega: 'Arrastra aquí los archivos', z_clica: 'o toca para elegirlos', z_analitza: 'Mirando los ejemplos...', z_apres: 'He aprendido de los {n} archivos',
    q_llest: 'Todo listo', d_llest: 'La app ya trabaja como tú. Ya puedes hacer el primer presupuesto hablando.', comencar: 'Empezar',
    enrere: 'Atrás', seguent: 'Siguiente', ometre: 'Omitir', sortir: 'Ahora no', desar_sortir: 'Guardar y volver', pas: 'Pregunta {i} de {n}',
    cond: ['VALIDEZ DE LA OFERTA {d} DÍAS'], pag: {'35-35-30': ['35% A LA FIRMA DEL PRESUPUESTO.', '35% AL INICIO DE LOS TRABAJOS.', '30% AL FINALIZAR LOS TRABAJOS.'],
      '50-50': ['50% A LA FIRMA DEL PRESUPUESTO.', '50% AL FINALIZAR LOS TRABAJOS.'], '30-70': ['30% A LA FIRMA DEL PRESUPUESTO.', '70% AL FINALIZAR LOS TRABAJOS.'], final: ['PAGO AL FINALIZAR LOS TRABAJOS.']},
    oficis: ['Electricidad', 'Cuadros eléctricos', 'Iluminación', 'Aire acondicionado', 'Conductos', 'Calefacción y caldera', 'Aerotermia', 'Fontanería', 'Placas solares', 'Punto de recarga', 'Reformas', 'Mantenimiento'], aviat: ['Albañil', 'Pintor', 'Carpintero'], t_aviat: 'pronto',
  },
  en: {
    q_marques: 'Which brands do you use?', d_marques: "If you don't name a brand when you speak, I'll use these for each type of material.",
    q_persones: 'What should I call you?', d_persones: 'So I can talk to you by name and know who works with you.', l_tu: "Your name (what you'd like me to call you)", l_treb: 'Workers (optional)', add_treb: '+ Add worker', n_treb: 'Type the name and choose tradesman or assistant.', ph_nom: 'Name', oficial: 'Tradesman', ajudant: 'Assistant', treu: 'Remove', m_mec: 'Wiring devices (sockets, switches)', m_quadres: 'Consumer units and protection', m_cables: 'Cable and conduit', m_clima: 'Air conditioning and heating', m_altres: 'Other', ph_marca: 'E.g. EFAPEL (comma-separated)', 
    q_idioma: 'Which language do you want to work in?', d_idioma: 'The screen, the replies and the quotes will use this language. You can change it any time.',
    q_empresa: "What's your company called?", d_empresa: 'It appears at the top of every quote.', l_nom: 'Company name', l_nif: 'Tax ID', l_tel: 'Phone',
    l_adreca: 'Address and town', l_email: 'Email', l_logo: 'Logo (optional)',
    q_oficis: 'What work do you do?', d_multi: 'Tap the ones you do. You can pick several.', ph_altres: 'Others (comma separated)',
    q_prov: 'Where do you buy your materials?', d_prov: 'Pick your suppliers and enter the discount they give you. Only you see it (in the internal detail), never the client.',
    n_desc: "If you don't know the discount, leave it blank.", l_dte: 'disc.',
    
    q_hores: 'What do you charge per hour?', d_hores: "We'll use it to work out labour. If unsure, leave it (40 and 30 €).", l_oficial: 'Tradesman (€/h)', l_ajudant: 'Assistant (€/h)',
    q_material: 'What do you charge for materials?', d_material: "We always start from the manufacturer's list price.",
    m_pvp: 'List price', m_pvp_d: 'As it is. If unsure, pick this', m_mes: 'List + %', m_mes_d: 'I add a markup', m_menys: 'List − %', m_menys_d: 'I give the client a discount',
    l_pct: 'What percentage?', l_sub: 'Markup you add to subcontractors (painter, drywall...) in %',
    q_cond: 'VAT and terms', d_cond: 'They appear at the bottom of the quote.', l_iva: 'Usual VAT', l_validesa: 'Days the quote is valid', l_pagament: 'Payment terms',
    p_final: 'All at the end', l_textcond: 'Terms text (you can edit it)',
    q_zona: 'Where do you work?', d_zona: 'So the app knows when a job is far away and can remind you about travel.', l_poblacio: 'Town where you are based',
    l_radi: 'How many km do you usually travel?', l_despl: 'Travel charge outside your area (€, optional)',
    q_format: 'Upload one of your old quotes', d_format: 'We will copy it as it is: your logo, fonts and columns. Your quotes will come out in your own layout, and clients will get them like that. If you have none, we will use a clean one.', q_extra: 'Last details', d_extra: 'All optional.', l_num: 'Number of your last quote', l_notes: 'Anything about how you work the app should know?',
    l_format: 'I want my quotes to use my own layout', z_format: 'Upload one of your quotes as a PDF', z_format2: 'and I will copy it exactly (logo, fonts, columns)', format_ok: 'Layout copied. New quotes will look like this', ph_notes: 'E.g. boards always surface-mounted; never apply discounts...', l_exemples: 'Old quotes so it learns your style (PDF or Excel)',
    z_arrossega: 'Drop the files here', z_clica: 'or tap to choose them', z_analitza: 'Looking at the examples...', z_apres: 'I learned from {n} files',
    q_llest: 'All set', d_llest: 'The app now works your way. You can make your first quote by speaking.', comencar: 'Start',
    enrere: 'Back', seguent: 'Next', ometre: 'Skip', sortir: 'Not now', desar_sortir: 'Save and go back', pas: 'Question {i} of {n}',
    cond: ['QUOTE VALID FOR {d} DAYS'], pag: {'35-35-30': ['35% ON SIGNING.', '35% AT THE START OF WORK.', '30% ON COMPLETION.'],
      '50-50': ['50% ON SIGNING.', '50% ON COMPLETION.'], '30-70': ['30% ON SIGNING.', '70% ON COMPLETION.'], final: ['PAYMENT ON COMPLETION.']},
    oficis: ['Electrical', 'Distribution boards', 'Lighting', 'Air conditioning', 'Ductwork', 'Heating and boilers', 'Heat pumps', 'Plumbing', 'Solar panels', 'EV charging', 'Renovations', 'Maintenance'], aviat: ['Bricklayer', 'Painter', 'Carpenter'], t_aviat: 'soon',
  }};
const PROV = ['Saltoki', 'Sonepar', 'Rexel', 'Grupo Electro Stocks', 'Salvador Escoda', 'Plana Fàbrega', 'Cofan', 'Dielectro', 'Comercial Pazos', 'Matelec'];
const MARQ = ['EFAPEL', 'Simon', 'Niessen', 'Schneider', 'Legrand', 'Jung', 'Hager', 'CHINT', 'ABB', 'Unex', 'Daikin', 'Mitsubishi', 'Baxi', 'Junkers', 'Saunier Duval', 'Roca', 'Grohe'];
let L = localStorage.getItem('idioma') || 'ca';
const tx = (k, v = {}) => { let s = (TX[L] || TX.ca)[k] ?? TX.ca[k] ?? k; if (typeof s === 'string') for (const [a, b] of Object.entries(v)) s = s.replace('{' + a + '}', b); return s; };
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const passos = $$('.pas'); let i = 0, cfg = {}, configurat = false, tocades = new Set();

function tradueix() {
  document.documentElement.lang = L;
  $$('[data-t]').forEach(e => { const v = tx(e.dataset.t); if (typeof v === 'string') e.textContent = v; });
  $$('[data-tp]').forEach(e => e.placeholder = tx(e.dataset.tp));
  $('#sortir').textContent = configurat ? tx('desar_sortir') : tx('sortir');
  pintaXips('oficis', tx('oficis')); $$('#treballadors .treb').forEach(d => { const o = d.querySelectorAll('option'); o[0].textContent = tx('oficial'); o[1].textContent = tx('ajudant'); }); mostra();
}
// --- xips (tria múltiple) ---
const triats = {oficis: [], proveidors: [], marques: []};
const CATS = ['mecanismes', 'quadres', 'cables', 'clima', 'altres'];
const llegeixMarquesCat = () => Object.fromEntries(CATS.map(c => [c, $('#mq_' + c).value.split(',').map(x => x.trim()).filter(Boolean)]));
// --- treballadors ---
function filaTreb(n = {}) {
  const d = document.createElement('div'); d.className = 'g2 treb'; d.style.marginBottom = '8px';
  d.innerHTML = `<input class="tnom" placeholder="${esc(tx('ph_nom'))}" value="${esc(n.nom || '')}"><div style="display:flex;gap:8px"><select class="trol" style="flex:1"><option value="oficial">${esc(tx('oficial'))}</option><option value="ajudant">${esc(tx('ajudant'))}</option></select><button type="button" class="b" title="${esc(tx('treu'))}">✕</button></div>`;
  d.querySelector('.trol').value = n.rol || 'oficial'; d.querySelector('button').onclick = () => d.remove();
  $('#treballadors').appendChild(d);
}
$('#addTreb').onclick = () => { filaTreb(); $$('#treballadors .tnom').pop().focus(); };
const llegeixTreb = () => $$('#treballadors .treb').map(d => ({nom: d.querySelector('.tnom').value.trim(), rol: d.querySelector('.trol').value})).filter(t => t.nom);
function pintaXips(camp, opc) {
  const x = $(`[data-camp=${camp}]`), extra = triats[camp].filter(v => !opc.includes(v));
  x.innerHTML = opc.map(o => `<button type="button" class="${triats[camp].includes(o) ? 'on' : ''}">${esc(o)}</button>`).join('')
    + (camp === 'oficis' ? (tx('aviat') || []).map(o => `<button type="button" class="aviat" disabled title="${esc(tx('t_aviat'))}">${esc(o)} · ${esc(tx('t_aviat'))}</button>`).join('') : '');   // oficis que encara no surten prou bé
  x.onclick = e => { const b = e.target.closest('button'); if (!b || b.disabled) return; b.classList.toggle('on');
    const v = b.textContent; triats[camp] = b.classList.contains('on') ? [...triats[camp], v] : triats[camp].filter(z => z !== v);
    if (camp === 'proveidors') pintaDescomptes(); };
  const inp = $('#x_' + camp); if (inp && document.activeElement !== inp) inp.value = extra.join(', ');
}
const llegeixXips = camp => { const opc = camp === 'oficis' ? tx('oficis') : camp === 'proveidors' ? PROV : MARQ;
  return [...new Set([...triats[camp].filter(v => opc.includes(v)), ...$('#x_' + camp).value.split(',').map(s => s.trim()).filter(Boolean)])]; };
$('#x_proveidors').oninput = () => pintaDescomptes();
function pintaDescomptes() {
  const d = llegeixDescomptes(), provs = llegeixXips('proveidors');
  $('#descomptes').innerHTML = provs.map(p => `<div class="desc-fila"><b>${esc(p)}</b><input type="number" min="0" max="90" step="0.5" inputmode="decimal" data-prov="${esc(p)}" value="${d[p] ?? (cfg.descomptes || {})[p] ?? ''}"><span>% ${tx('l_dte')}</span></div>`).join('');
}
function llegeixDescomptes() { const d = {}; $$('#descomptes input').forEach(x => { if (x.value !== '') d[x.dataset.prov] = +x.value; }); return d; }
// --- botons d'una sola tria ---
function unaTria(sel, cb) { $(sel).onclick = e => { const b = e.target.closest('button'); if (!b) return;
  $$(sel + ' button').forEach(x => x.classList.toggle('on', x === b)); cb && cb(b.dataset.v); }; }
const valor = sel => $(sel + ' button.on')?.dataset.v;
const marcaTria = (sel, v) => $$(sel + ' button').forEach(x => x.classList.toggle('on', x.dataset.v === String(v)));
unaTria('#idiomes', v => { L = v; localStorage.setItem('idioma', v); tradueix(); refesCondicions(); });
unaTria('#modeMat', v => { $('#pctMat').style.display = v === 'pvp' ? 'none' : ''; });
['#iva', '#validesa', '#pagament'].forEach(s => unaTria(s, () => refesCondicions(true)));
$('#c_cond').oninput = () => tocades.add('cond');
function refesCondicions(forca) {   // regenera el text si l'usuari no l'ha escrit a mà
  if (tocades.has('cond') && !forca) return;
  const dies = valor('#validesa') || 60, pag = valor('#pagament') || '35-35-30';
  $('#c_cond').value = [tx('cond')[0].replace('{d}', dies), '', ...(tx('pag')[pag] || [])].join('\n'); if (forca) tocades.delete('cond');
}
// --- navegació ---
function mostra(dir = 1) {
  passos.forEach((p, k) => { p.classList.toggle('act', k === i); p.classList.toggle('enrere', dir < 0); });
  const n = passos.length - 1; $('#barra').style.width = (i / n * 100) + '%';
  passos.forEach((p, k) => { const e = p.querySelector('.num'); if (e) e.textContent = tx('pas', {i: k + 1, n}); });
  $('#peu').style.display = i === n ? 'none' : ''; $('#enrere').style.visibility = i ? '' : 'hidden';
  $('#ometre').style.display = i === 0 ? 'none' : '';
  scrollTo({top: 0, behavior: 'smooth'});
  setTimeout(() => passos[i].querySelector('input:not([type=file]),textarea')?.focus({preventScroll: true}), 350);
}
function recull() {
  const mode = valor('#modeMat') || 'pvp', pct = +($('#c_pct').value || 0);
  return {idioma: L, empresa: {nom: e_nom.value.trim(), nif: e_nif.value.trim(), adreca: e_adreca.value.trim(), telefon: e_telefon.value.trim(), email: e_email.value.trim()},
    oficis: llegeixXips('oficis'), tipus_obra: llegeixXips('oficis'), proveidors: llegeixXips('proveidors'), descomptes: llegeixDescomptes(), marques: [...new Set(Object.values(llegeixMarquesCat()).flat())], marques_cat: llegeixMarquesCat(), persones: {tu: $('#p_tu').value.trim(), treballadors: llegeixTreb()},
    preu_oficial: +c_oficial.value || 40, preu_ajudant: +c_ajudant.value || 30,
    recarrec_material: mode === 'mes' ? pct : mode === 'menys' ? -pct : 0, comissio_subcontracta: 1 + (+c_sub.value || 0) / 100,
    iva: +(valor('#iva') ?? 21), validesa_dies: +(valor('#validesa') || 60), pagament: valor('#pagament') || '35-35-30',
    condicions: c_cond.value.split('\n'), zona: {poblacio: z_pob.value.trim(), radi_km: +z_radi.value || null, desplacament: +z_despl.value || null},
    ultim_numero: +c_num.value || 0, notes_ia: c_notes.value.trim()};
}
async function desa() {
  cfg = await api('/api/configuracio', {method: 'PUT', body: recull()});
  if (e_logo.files[0]) { const fd = new FormData(); fd.append('fitxers', e_logo.files[0]); await fetch('/api/configuracio/fitxers?tipus=logo', {method: 'POST', body: fd}); e_logo.value = ''; }
}
async function endavant() { $('#seguent').disabled = true; try { await desa(); if (i < passos.length - 1) { i++; mostra(1); if (i === passos.length - 1) api('/api/configuracio/acaba', {method: 'POST'}).catch(() => {}); } } catch (x) { toast(x.message); } $('#seguent').disabled = false; }
$('#seguent').onclick = endavant;
$('#ometre').onclick = () => { if (i < passos.length - 1) { i++; mostra(1); } };
$('#enrere').onclick = () => { if (i) { i--; mostra(-1); } };
$('#sortir').onclick = async () => { try { await desa(); } catch (x) {} await acaba(); };
document.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.tagName === 'INPUT' && e.target.type !== 'file') { e.preventDefault(); endavant(); } });
async function acaba() { await api('/api/configuracio/acaba', {method: 'POST'}); location.href = '/app'; }
// --- exemples ---
const puja = async files => { if (!files.length) return; const fd = new FormData(); [...files].forEach(f => fd.append('fitxers', f));
  resEstil.innerHTML = `<p class="nota">${tx('z_analitza')}</p>`;
  const r = await fetch('/api/configuracio/fitxers?tipus=exemple', {method: 'POST', body: fd}); const d = await r.json();
  if (!r.ok) { resEstil.innerHTML = `<p class="err">${esc(d.detail)}</p>`; return; }
  const e = d.estil; cfg = d.config; if (!c_num.value && cfg.ultim_numero) c_num.value = cfg.ultim_numero;
  resEstil.innerHTML = `<div class="card"><b>${esc(tx('z_apres', {n: e.fitxers.length}))}</b>
   ${e.partides_habituals?.length ? `<p class="nota">${e.partides_habituals.map(esc).join(' · ')}</p>` : ''}
   ${e.ultim_numero ? `<p class="nota">Nº ${e.ultim_numero}</p>` : ''}</div>`; };
zona.onclick = () => fx.click(); fx.onchange = () => puja(fx.files);
zonaF.onclick = () => fxF.click();
fxF.onchange = async () => {
  const fd = new FormData(); fd.append('fitxer', fxF.files[0]); resFormat.innerHTML = `<p class="nota">${tx('z_analitza')}</p>`;
  const r = await fetch('/api/configuracio/format', {method: 'POST', body: fd}), d = await r.json().catch(() => ({}));
  resFormat.innerHTML = r.ok ? `<div class="card"><b>${esc(tx('format_ok'))}</b><br><span class="nota">${esc((d.reconegut || []).join(' · '))}</span></div>` : `<p class="err">${esc(d.detail || 'Error')}</p>`;
};
zona.ondragover = e => { e.preventDefault(); zona.classList.add('sobre'); }; zona.ondragleave = () => zona.classList.remove('sobre');
zona.ondrop = e => { e.preventDefault(); zona.classList.remove('sobre'); puja(e.dataTransfer.files); };
// --- omplir amb el que ja hi ha ---
function omple(c) {
  const e = c.empresa || {};
  e_nom.value = e.nom || ''; e_nif.value = e.nif || ''; e_adreca.value = e.adreca || ''; e_telefon.value = e.telefon || ''; e_email.value = e.email || '';
  if (c.idioma) { L = localStorage.getItem('idioma') || c.idioma; } marcaTria('#idiomes', L);
  triats.oficis = c.oficis || c.tipus_obra || []; triats.proveidors = c.proveidors || []; triats.marques = c.marques || [];
  pintaXips('proveidors', PROV); pintaDescomptes();
  const mc = c.marques_cat || {}; CATS.forEach(k => { $('#mq_' + k).value = (mc[k] || (k === 'altres' && !c.marques_cat ? c.marques : []) || []).join(', '); });
  const pe = c.persones || {}; $('#p_tu').value = pe.tu || ''; $('#treballadors').innerHTML = ''; (pe.treballadors || []).forEach(filaTreb);
  c_oficial.value = c.preu_oficial ?? 40; c_ajudant.value = c.preu_ajudant ?? 30;
  const r = +c.recarrec_material || 0; marcaTria('#modeMat', r > 0 ? 'mes' : r < 0 ? 'menys' : 'pvp'); $('#pctMat').style.display = r ? '' : 'none'; c_pct.value = r ? Math.abs(r) : '';
  c_sub.value = c.comissio_subcontracta ? Math.round((c.comissio_subcontracta - 1) * 100) : 15;
  marcaTria('#iva', c.iva ?? 21); marcaTria('#validesa', c.validesa_dies || 60); marcaTria('#pagament', c.pagament || '35-35-30');
  if (c.condicions?.length) { c_cond.value = c.condicions.join('\n'); tocades.add('cond'); } else refesCondicions();
  const z = c.zona || {}; z_pob.value = z.poblacio || ''; z_radi.value = z.radi_km || ''; z_despl.value = z.desplacament || '';
  c_num.value = c.ultim_numero || ''; c_notes.value = c.notes_ia || '';
}
Promise.all([api('/api/configuracio'), api('/api/jo')]).then(([c, u]) => { cfg = c; configurat = !!u.configurat; omple(c); tradueix(); mostra(); })
  .catch(() => location.href = '/login');
