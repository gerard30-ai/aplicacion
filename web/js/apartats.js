// Xats propis de cada apartat (31/12): Agenda (amb Calendari mes/setmana/dia), Llibreta (amb la llista de notes) i Factures.
// Fan servir la mateixa caixa, el mateix micro i la mateixa veu que el xat de pressupostos, però cada apartat té les seves
// converses (fils) a l'esquerra, amb cerca. El xat de pressupostos queda com estava.
(function () {
const TX = {
  ca: {agenda: 'Agenda', llibreta: 'Llibreta', factures: 'Factures', negoci: 'El meu negoci', xat: 'Xat', cal: 'Calendari', notes: 'Notes', llistat: 'Llistat',
    nova: 'Conversa nova', cerca: 'Busca a les converses', cap_fil: 'Encara no hi ha cap conversa.', mes: 'Mes', setmana: 'Setmana', dia: 'Dia', avui: 'Avui',
    res_dia: 'Res aquest dia.', fet: 'Fet', esborra: 'Esborra', mou: 'Canvia-la', conf_esb: 'Segur que vols esborrar-la?', cerca_notes: 'Busca a les notes', cap_nota: 'Encara no has apuntat res.',
    hola_agenda: 'Digues què has d\'apuntar o què vols saber de l\'agenda.', hola_llibreta: 'Apunta el que vulguis: ho desaré amb el dia i l\'hora, i després m\'ho pots preguntar.',
    hola_factures: 'Pregunta\'m per les teves factures: què et deuen, quant has facturat...',
    ex_agenda: ['Apunta\'m que demà a les 2 he quedat amb el Carles el paleta per anar a mirar l\'obra', 'Què tinc demà?', 'Què tinc aquesta setmana?', 'Mou la cita del Carles a les 5'],
    ex_llibreta: ['Apunta que he de comprar 3 diferencials a Saltoki', 'Què tinc pendent aquesta setmana?', 'Què vaig apuntar ahir?', 'Què havia de comprar a Saltoki?'],
    ex_factures: ['Què em deuen?', 'Quant he facturat aquest mes?', 'Les factures del Puig'],
    ph_agenda: 'Digues: apunta\'m que demà a les 2...', ph_llibreta: 'Digues: apunta que...', ph_factures: 'Digues: què em deuen?', cita: 'Cita', nota: 'Nota', factura: 'Factura', pendent: 'pendent',
    dies: ['dl', 'dt', 'dc', 'dj', 'dv', 'ds', 'dg'], mesos: ['gener', 'febrer', 'març', 'abril', 'maig', 'juny', 'juliol', 'agost', 'setembre', 'octubre', 'novembre', 'desembre'],
    dies_l: ['Dilluns', 'Dimarts', 'Dimecres', 'Dijous', 'Divendres', 'Dissabte', 'Diumenge'], tot_dia: 'Tot el dia', esb_fil: 'Esborrar aquesta conversa? Les cites i les notes no s\'esborren.'},
  es: {agenda: 'Agenda', llibreta: 'Libreta', factures: 'Facturas', negoci: 'Mi negocio', xat: 'Chat', cal: 'Calendario', notes: 'Notas', llistat: 'Listado',
    nova: 'Conversación nueva', cerca: 'Buscar en las conversaciones', cap_fil: 'Aún no hay ninguna conversación.', mes: 'Mes', setmana: 'Semana', dia: 'Día', avui: 'Hoy',
    res_dia: 'Nada este día.', fet: 'Hecho', esborra: 'Borrar', mou: 'Cambiarla', conf_esb: '¿Seguro que quieres borrarla?', cerca_notes: 'Buscar en las notas', cap_nota: 'Aún no has apuntado nada.',
    hola_agenda: 'Dime qué apunto o qué quieres saber de la agenda.', hola_llibreta: 'Apunta lo que quieras: lo guardo con el día y la hora, y luego me lo puedes preguntar.',
    hola_factures: 'Pregúntame por tus facturas: qué te deben, cuánto has facturado...',
    ex_agenda: ['Apúntame que mañana a las 2 he quedado con Carlos el paleta para mirar la obra', '¿Qué tengo mañana?', '¿Qué tengo esta semana?', 'Mueve la cita de Carlos a las 5'],
    ex_llibreta: ['Apunta que tengo que comprar 3 diferenciales en Saltoki', '¿Qué tengo pendiente esta semana?', '¿Qué apunté ayer?', '¿Qué tenía que comprar en Saltoki?'],
    ex_factures: ['¿Qué me deben?', '¿Cuánto he facturado este mes?'],
    ph_agenda: 'Di: apúntame que mañana a las 2...', ph_llibreta: 'Di: apunta que...', ph_factures: 'Di: ¿qué me deben?', cita: 'Cita', nota: 'Nota', factura: 'Factura', pendent: 'pendiente',
    dies: ['lu', 'ma', 'mi', 'ju', 'vi', 'sá', 'do'], mesos: ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'],
    dies_l: ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'], tot_dia: 'Todo el día', esb_fil: '¿Borrar esta conversación? Las citas y las notas no se borran.'}
};
TX.en = {...TX.ca, agenda: 'Diary', llibreta: 'Notebook', factures: 'Invoices', negoci: 'My business', xat: 'Chat', cal: 'Calendar', notes: 'Notes', llistat: 'List', nova: 'New chat', avui: 'Today'};
const tA = k => (TX[IDIOMA] || TX.ca)[k] ?? TX.ca[k] ?? k;
Object.assign(ICONES, {note: '<path d="M5 3h10l4 4v14H5z"/><path d="M9 9h6M9 13h6M9 17h4"/>', cal: ICONES.cal || '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
  maleta: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 13h18"/>'});

const B = document.body, PH0 = txt.placeholder;
let AP = null, FIL = null, VISTA = 'xat', CAL = {mode: innerWidth <= 700 ? 'setmana' : 'mes', dia: new Date()}, entrant = false, ocupatAp = false;
const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const deIso = s => { const [a, m, d] = s.split('-').map(Number); return new Date(a, m - 1, d); };
const dl = d => { const x = new Date(d); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x; };

// ---------- menú: Llibreta i El meu negoci; Agenda i Factures obren el seu xat ----------
const menu = document.querySelector('.xn-menu');
if (menu) {
  const ag = menu.querySelector('[data-xn=agenda]');
  const ll = document.createElement('button'); ll.className = 'b'; ll.type = 'button'; ll.dataset.xn = 'llibreta'; ll.innerHTML = `${ic('note')}<span>${esc(tA('llibreta'))}</span>`;
  ag ? ag.after(ll) : menu.prepend(ll);
  if (ag) ag.innerHTML = `${ic('cal')}<span>${esc(tA('agenda'))}</span>`;
  const ng = document.createElement('button'); ng.className = 'b'; ng.type = 'button'; ng.dataset.xn = 'negoci'; ng.innerHTML = `${ic('maleta')}<span>${esc(tA('negoci'))}</span>`;
  menu.append(ng);
  api('/api/jo').then(u => { if (u.rol_empresa && u.rol_empresa !== 'propietari') ng.style.display = 'none'; if (u.rol_empresa === 'ajudant') ll.style.display = 'none'; }).catch(() => {});
  menu.addEventListener('click', e => {
    const b = e.target.closest('[data-xn]'); if (!b) return;
    if (b.dataset.xn === 'negoci') { e.stopPropagation(); location.href = '/negoci'; return; }
    if (['agenda', 'llibreta', 'factures'].includes(b.dataset.xn)) { e.stopPropagation(); obreApartat(b.dataset.xn); if (innerWidth <= 860) B.classList.add('sense-lateral'); }
  }, true);
}

// ---------- entrar i sortir d'un apartat ----------
window.obreApartat = function (ap, vista) {
  entrant = true;
  try { pagina('xat'); } finally { entrant = false; }
  AP = ap; FIL = null; VISTA = 'xat';
  B.classList.add('ap-mode', 'xn-conv'); B.dataset.ap = ap;
  const ts = document.querySelector('#lateral .titol-sec'); if (ts) { ts.dataset.abans ??= ts.textContent; ts.textContent = tA(ap); }
  txt.placeholder = tA('ph_' + ap);
  benvinguda(); pintaCap(); pintaFils();
  if (vista && vista !== 'xat') mostraVista(vista);
};
function surt() {
  if (!AP) return;
  const ts = document.querySelector('#lateral .titol-sec'); if (ts && ts.dataset.abans != null) ts.textContent = ts.dataset.abans;
  AP = null; FIL = null; B.classList.remove('ap-mode'); delete B.dataset.ap; tancaVista();
  txt.placeholder = PH0;
}
const _obre = obre; obre = async function (id) { surt(); return _obre(id); };
const _inici = anarInici; anarInici = function () { surt(); return _inici(); };
if (typeof nouPressupost === 'function') { const _nou = nouPressupost; nouPressupost = function () { surt(); return _nou.apply(this, arguments); }; }
const _pag = pagina; pagina = function (p) { if (!entrant && AP) { surt(); if (p === 'xat') return anarInici(); } return _pag(p); };
const _tit = posaTitol; posaTitol = function () { if (AP) return pintaCap(); return _tit(); };
const _llista = carregaLlista; carregaLlista = async function () { if (AP) { pintaFils(); return window.PS || []; } return _llista(); };

function pintaCap() {
  const vistes = AP === 'agenda' ? ['xat', 'cal'] : AP === 'llibreta' ? ['xat', 'notes'] : ['xat', 'llistat'];
  titol.innerHTML = `<div class="ap-cap"><b>${esc(tA(AP))}</b><div class="ap-tabs" role="tablist">${vistes.map(v => `<button type="button" role="tab" data-v="${v}" class="${VISTA === v ? 'act' : ''}">${esc(tA(v))}</button>`).join('')}</div></div>`;
  titol.querySelectorAll('[data-v]').forEach(b => b.onclick = () => b.dataset.v === 'llistat' ? (surt(), _pag('factures')) : mostraVista(b.dataset.v));
}

function benvinguda() {
  msgs.innerHTML = '';
  const e = msg('', 'ia'); e.classList.add('ap-hola');
  e.querySelector('.txt').innerHTML = `<p>${esc(tA('hola_' + AP))}</p><div class="ap-ex">${(tA('ex_' + AP) || []).map(x => `<button type="button" class="ap-x">${esc(x)}</button>`).join('')}</div>`;
  e.querySelectorAll('.ap-x').forEach(b => b.onclick = () => { txt.value = b.textContent; ajusta(); txt.focus(); });
  const ac = e.querySelector('.accions'); if (ac) ac.remove();
}

// ---------- converses (fils) a l'esquerra ----------
let qFils = '';
async function pintaFils() {
  if (!AP) return;
  let fs = []; try { fs = await api(`/api/apartat/${AP}/fils?q=${encodeURIComponent(qFils)}`); } catch (x) {}
  llista.innerHTML = `<div class="ap-fils"><button type="button" class="b ap-nou">${ic('plus')}<span>${esc(tA('nova'))}</span></button>
    <input type="search" class="ap-cerca" placeholder="${esc(tA('cerca'))}" value="${esc(qFils)}">
    <h4>${esc(tA(AP))}</h4>${fs.map(f => `<div class="it ${f.id === FIL ? 'act' : ''}" data-f="${f.id}"><div class="txt"><b>${esc(f.titol)}</b><small>${esc((f.actualitzat || '').slice(0, 16).replace('T', ' '))}</small></div><button type="button" class="b ico ap-x-fil" data-f="${f.id}" aria-label="Esborra">${ic('x')}</button></div>`).join('')
      || `<p class="mut pet" style="padding:8px 10px">${esc(tA('cap_fil'))}</p>`}</div>`;
  llista.querySelector('.ap-nou').onclick = () => { FIL = null; benvinguda(); mostraVista('xat'); pintaFils(); txt.focus(); };
  const ce = llista.querySelector('.ap-cerca'); let tm;
  ce.oninput = () => { clearTimeout(tm); tm = setTimeout(() => { qFils = ce.value; pintaFils().then(() => { const c2 = llista.querySelector('.ap-cerca'); c2.focus(); c2.setSelectionRange(c2.value.length, c2.value.length); }); }, 300); };
  llista.querySelectorAll('.it[data-f]').forEach(it => it.onclick = e => { if (e.target.closest('.ap-x-fil')) return; obreFil(+it.dataset.f); });
  llista.querySelectorAll('.ap-x-fil').forEach(b => b.onclick = async e => { e.stopPropagation(); if (!confirm(tA('esb_fil'))) return;
    await api('/api/apartat/fil/' + b.dataset.f, {method: 'DELETE'}); if (+b.dataset.f === FIL) { FIL = null; benvinguda(); } pintaFils(); });
}
async function obreFil(id) {
  const f = await api('/api/apartat/fil/' + id); FIL = id; mostraVista('xat'); msgs.innerHTML = '';
  f.missatges.forEach(m => m.rol === 'jo' ? msg(m.text, 'jo') : resposta(m.text, m.targetes));
  conv.scrollTop = 1e9; pintaFils(); if (innerWidth <= 860) B.classList.add('sense-lateral');
}

// ---------- enviar ----------
const _sub = f.onsubmit;
f.onsubmit = async e => {
  if (!AP) return _sub(e);
  e.preventDefault(); const v = txt.value.trim(); if (!v || ocupatAp) return;
  txt.value = ''; ajusta(); if (VISTA !== 'xat') mostraVista('xat');
  msg(v, 'jo'); const pens = msg('…', 'ia'); pens.classList.add('ap-pensa'); conv.scrollTop = 1e9; ocupatAp = true;
  try {
    const r = await api(`/api/apartat/${AP}/xat`, {method: 'POST', body: {text: v, fil: FIL, idioma: IDIOMA}});
    pens.remove(); const nou = !FIL; FIL = r.fil; resposta(r.resposta, r.targetes); conv.scrollTop = 1e9;
    if (typeof diu === 'function') diu(r.resposta);
    pintaFils(); if (nou) {}
  } catch (x) { pens.querySelector('.txt').textContent = x.message; }
  finally { ocupatAp = false; }
};

function resposta(text, targ) {
  const e = msg('', 'ia');
  e.querySelector('.txt').innerHTML = esc(text).replace(/\n/g, '<br>');
  let ref = e; (targ || []).slice(0, 8).forEach(c => { const x = targeta(c); ref.after(x); ref = x; });
  return e;
}
function targeta(c) {
  const b = document.createElement('button'); b.type = 'button'; b.className = 'xn-doc ap-card';
  if (c.tipus === 'cita') {
    const d = deIso(c.data), dt = `${tA('dies_l')[(d.getDay() + 6) % 7]} ${d.getDate()} ${tA('mesos')[d.getMonth()]}`;
    b.innerHTML = `<span class="ico">${ic('cal')}</span><span class="tx"><b>${esc(c.hora || tA('tot_dia'))} · ${esc(dt)}${c.fet ? ' ✓' : ''}</b><small>${esc(c.titol)}</small></span>${ic('chev')}`;
    b.onclick = () => { CAL.dia = d; CAL.marca = c.id; CAL.mode = 'dia'; mostraVista('cal'); };
  } else if (c.tipus === 'nota') {
    b.innerHTML = `<span class="ico">${ic('note')}</span><span class="tx"><b>${esc(c.text)}</b><small>${esc((c.creat || '').slice(0, 16))}${c.pendent && !c.fet ? ' · ' + esc(tA('pendent')) : ''}${c.fet ? ' ✓' : ''}</small></span>${ic('chev')}`;
    b.onclick = () => { NOTA_MARCA = c.id; mostraVista('notes'); };
  } else if (c.tipus === 'factura') {
    b.innerHTML = `<span class="ico">${ic('receipt')}</span><span class="tx"><b>${esc(c.codi)} · ${esc(c.client || '')}</b><small>${esc(c.estat)}</small></span><span class="eur">${eur(c.total)}</span>`;
    b.onclick = () => { surt(); _pag('factures'); };
  }
  return b;
}

// ---------- vistes: Calendari i Notes (sobre la conversa) ----------
let NOTA_MARCA = null;
function mostraVista(v) {
  VISTA = v; pintaCap();
  if (v === 'xat') return tancaVista();
  let el = document.getElementById('apVista');
  if (!el) { el = document.createElement('div'); el.id = 'apVista'; document.getElementById('conv').after(el); }
  B.classList.add('ap-vista');
  if (v === 'cal') pintaCal(); else if (v === 'notes') pintaNotes();
}
function tancaVista() { const el = document.getElementById('apVista'); if (el) el.remove(); B.classList.remove('ap-vista'); }
window.refrescaApVista = () => { if (VISTA === 'cal') pintaCal(); if (VISTA === 'notes') pintaNotes(); };

async function pintaCal() {
  const el = document.getElementById('apVista'); if (!el) return;
  const d = CAL.dia; let des, fins, tit;
  if (CAL.mode === 'mes') { const p = new Date(d.getFullYear(), d.getMonth(), 1); des = dl(p); fins = new Date(des); fins.setDate(fins.getDate() + 41); tit = `${tA('mesos')[d.getMonth()]} ${d.getFullYear()}`; }
  else if (CAL.mode === 'setmana') { des = dl(d); fins = new Date(des); fins.setDate(fins.getDate() + 6); tit = `${des.getDate()} ${tA('mesos')[des.getMonth()].slice(0, 3)} – ${fins.getDate()} ${tA('mesos')[fins.getMonth()].slice(0, 3)}`; }
  else { des = fins = d; tit = `${tA('dies_l')[(d.getDay() + 6) % 7]} ${d.getDate()} ${tA('mesos')[d.getMonth()]}`; }
  let cs = []; try { cs = (await api(`/api/agenda?des=${iso(des)}&fins=${iso(fins)}`)).cites; } catch (x) {}
  const per = {}; cs.forEach(c => (per[c.data] ??= []).push(c));
  const avui = iso(new Date());
  const cita = c => `<div class="ap-cita ${c.fet ? 'fet' : ''} ${CAL.marca === c.id ? 'marca' : ''}" data-c="${c.id}"><span class="h">${esc(c.hora || '·')}</span><span class="n">${esc(c.nota || c.obra || c.client || '')}${c.client && !(c.nota || '').includes(c.client) ? ` <small>· ${esc(c.client)}</small>` : ''}</span></div>`;
  let cos = '';
  if (CAL.mode === 'mes') {
    cos = `<div class="ap-mes">${tA('dies').map(x => `<div class="cap">${esc(x)}</div>`).join('')}` + Array.from({length: 42}, (_, i) => { const x = new Date(des); x.setDate(x.getDate() + i); const k = iso(x), l = per[k] || [];
      return `<button type="button" class="dia ${x.getMonth() !== d.getMonth() ? 'fora' : ''} ${k === avui ? 'avui' : ''}" data-d="${k}"><span class="num">${x.getDate()}</span>${l.slice(0, 2).map(c => `<span class="pt">${esc(c.hora || '')} ${esc((c.client || c.nota || '').slice(0, 18))}</span>`).join('')}${l.length > 2 ? `<span class="mes-n">+${l.length - 2}</span>` : ''}${l.length ? '<i class="punt"></i>' : ''}</button>`; }).join('') + '</div>';
  } else if (CAL.mode === 'setmana') {
    cos = '<div class="ap-set">' + Array.from({length: 7}, (_, i) => { const x = new Date(des); x.setDate(x.getDate() + i); const k = iso(x), l = per[k] || [];
      return `<section class="${k === avui ? 'avui' : ''}"><h4 data-d="${k}">${esc(tA('dies_l')[i])} ${x.getDate()}</h4>${l.map(cita).join('') || `<p class="mut pet">—</p>`}</section>`; }).join('') + '</div>';
  } else {
    const l = per[iso(d)] || [];
    cos = `<div class="ap-dia">${l.map(c => cita(c) + `<div class="ap-acc" data-c="${c.id}"><button type="button" class="b" data-a="fet">${ic('check')}<span>${esc(tA('fet'))}</span></button><button type="button" class="b" data-a="mou">${esc(tA('mou'))}</button><button type="button" class="b" data-a="esb">${esc(tA('esborra'))}</button></div>`).join('') || `<p class="mut">${esc(tA('res_dia'))}</p>`}</div>`;
  }
  el.innerHTML = `<div class="ap-barra"><div class="ap-seg">${['mes', 'setmana', 'dia'].map(m => `<button type="button" data-m="${m}" class="${CAL.mode === m ? 'act' : ''}">${esc(tA(m))}</button>`).join('')}</div>
    <div class="ap-nav"><button type="button" class="b ico" data-n="-1" aria-label="Abans">‹</button><b>${esc(tit)}</b><button type="button" class="b ico" data-n="1" aria-label="Després">›</button><button type="button" class="b" data-n="0">${esc(tA('avui'))}</button></div></div>${cos}`;
  el.querySelectorAll('[data-m]').forEach(b => b.onclick = () => { CAL.mode = b.dataset.m; pintaCal(); });
  el.querySelectorAll('[data-n]').forEach(b => b.onclick = () => { const n = +b.dataset.n; if (!n) CAL.dia = new Date(); else { const x = new Date(CAL.dia);
    if (CAL.mode === 'mes') x.setMonth(x.getMonth() + n); else x.setDate(x.getDate() + n * (CAL.mode === 'setmana' ? 7 : 1)); CAL.dia = x; } pintaCal(); });
  el.querySelectorAll('[data-d]').forEach(b => b.onclick = () => { CAL.dia = deIso(b.dataset.d); CAL.mode = 'dia'; pintaCal(); });
  el.querySelectorAll('.ap-set .ap-cita').forEach(b => b.onclick = () => { const c = cs.find(x => x.id === +b.dataset.c); CAL.dia = deIso(c.data); CAL.marca = c.id; CAL.mode = 'dia'; pintaCal(); });
  el.querySelectorAll('.ap-acc [data-a]').forEach(b => b.onclick = async () => {
    const id = +b.parentElement.dataset.c, c = cs.find(x => x.id === id);
    if (b.dataset.a === 'fet') { await api('/api/agenda/' + id, {method: 'PUT', body: {fet: !c.fet}}); pintaCal(); }
    if (b.dataset.a === 'esb') { if (!confirm(tA('conf_esb'))) return; await api('/api/agenda/' + id, {method: 'DELETE'}); pintaCal(); }
    if (b.dataset.a === 'mou') { mostraVista('xat'); txt.value = (IDIOMA === 'es' ? 'Mueve la cita de ' : 'Mou la cita de ') + (c.client || c.nota || '').slice(0, 40) + (IDIOMA === 'es' ? ' a las ' : ' a les '); ajusta(); txt.focus(); }
  });
  CAL.marca = null;
}

async function pintaNotes(q = '') {
  const el = document.getElementById('apVista'); if (!el) return;
  let ns = []; try { ns = await api('/api/notes?q=' + encodeURIComponent(q)); } catch (x) {}
  el.innerHTML = `<div class="ap-barra"><input type="search" class="ap-cn" placeholder="${esc(tA('cerca_notes'))}" value="${esc(q)}"></div>
    <div class="ap-notes">${ns.map(n => `<div class="ap-nota ${n.fet ? 'fet' : ''} ${NOTA_MARCA === n.id ? 'marca' : ''}" data-n="${n.id}"><label><input type="checkbox" ${n.fet ? 'checked' : ''}><span>${esc(n.text)}<small>${esc(n.creat.slice(0, 16))}${n.pendent && !n.fet ? ' · ' + esc(tA('pendent')) : ''}</small></span></label><button type="button" class="b ico" aria-label="${esc(tA('esborra'))}">${ic('x')}</button></div>`).join('') || `<p class="mut">${esc(tA('cap_nota'))}</p>`}</div>`;
  const ci = el.querySelector('.ap-cn'); let tm; ci.oninput = () => { clearTimeout(tm); tm = setTimeout(() => pintaNotes(ci.value).then(() => { const c = el.querySelector('.ap-cn'); c.focus(); c.setSelectionRange(c.value.length, c.value.length); }), 300); };
  el.querySelectorAll('.ap-nota').forEach(r => {
    const id = +r.dataset.n;
    r.querySelector('input').onchange = async e => { await api('/api/notes/' + id, {method: 'PUT', body: {fet: e.target.checked}}); r.classList.toggle('fet', e.target.checked); };
    r.querySelector('button').onclick = async () => { if (!confirm(tA('conf_esb'))) return; await api('/api/notes/' + id, {method: 'DELETE'}); r.remove(); };
  });
  const m = el.querySelector('.marca'); if (m) m.scrollIntoView({block: 'center'}); NOTA_MARCA = null;
}
})();
