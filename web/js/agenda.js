// Agenda de feines: què toca cada dia, a quina hora i qui hi va. Mòbil primer, molt senzill.
ICONES.cal = '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>';
Object.assign(TEXTOS.ca, {av_t: 'Avisos de clients', av_nou: 'nou', av_urg: 'URGENT', av_prog: 'Programa', av_pres: 'Fes el pressupost', av_arx: 'Arxiva', av_enl: 'El teu enllaç d\'avisos', av_enl_d: 'Passa aquest enllaç als clients (WhatsApp, web o targeta): t\'escriuen què passa i surt aquí.', av_crea: 'Crea el meu enllaç d\'avisos', av_copia: 'Copia l\'enllaç', av_canvia: 'Canvia l\'enllaç', av_canvia_q: 'L\'enllaç antic deixarà de funcionar. Continuar?', av_foto: 'Foto', ag_inici: 'Avui a l\'agenda: {n}', ag_inici1: 'Avui a l\'agenda: 1 feina', ag_rep: 'Es repeteix (manteniment)', ag_rep0: 'No', ag_rep1: 'Cada mes', ag_rep3: 'Cada 3 mesos', ag_rep6: 'Cada 6 mesos', ag_rep12: 'Cada any', ag_rep24: 'Cada 2 anys', ag_rep_b: 'Manteniment', ag_t: 'Agenda', ag_nova: 'Nova feina a l\'agenda', ag_dia: 'Dia', ag_hora: 'Hora', ag_durada: 'Hores previstes', ag_qui: 'Qui hi va', ag_client: 'Client', ag_obra: 'Obra o adreça',
  ag_nota: 'Què cal fer', ag_desa: 'Desa', ag_res: 'Res a l\'agenda aquests dies.', ag_avui: 'Avui', ag_dema: 'Demà', ag_fet: 'Fet', ag_part: 'Fes el part', ag_pres: 'Obre el pressupost',
  ag_esb: 'Esborrar aquesta feina de l\'agenda?', ag_desat: 'Desat a l\'agenda', ag_ant: '← Abans', ag_seg: 'Després →', ag_prog: 'Posa-ho a l\'agenda', ag_tot_dia: 'Tot el dia'});
Object.assign(TEXTOS.es, {av_t: 'Avisos de clientes', av_nou: 'nuevo', av_urg: 'URGENTE', av_prog: 'Programar', av_pres: 'Hacer el presupuesto', av_arx: 'Archivar', av_enl: 'Tu enlace de avisos', av_enl_d: 'Pasa este enlace a los clientes (WhatsApp, web o tarjeta): te escriben qué pasa y sale aquí.', av_crea: 'Crear mi enlace de avisos', av_copia: 'Copiar el enlace', av_canvia: 'Cambiar el enlace', av_canvia_q: 'El enlace antiguo dejará de funcionar. ¿Continuar?', av_foto: 'Foto', ag_inici: 'Hoy en la agenda: {n}', ag_inici1: 'Hoy en la agenda: 1 trabajo', ag_rep: 'Se repite (mantenimiento)', ag_rep0: 'No', ag_rep1: 'Cada mes', ag_rep3: 'Cada 3 meses', ag_rep6: 'Cada 6 meses', ag_rep12: 'Cada año', ag_rep24: 'Cada 2 años', ag_rep_b: 'Mantenimiento', ag_t: 'Agenda', ag_nova: 'Nuevo trabajo en la agenda', ag_dia: 'Día', ag_hora: 'Hora', ag_durada: 'Horas previstas', ag_qui: 'Quién va', ag_client: 'Cliente', ag_obra: 'Obra o dirección',
  ag_nota: 'Qué hay que hacer', ag_desa: 'Guardar', ag_res: 'Nada en la agenda estos días.', ag_avui: 'Hoy', ag_dema: 'Mañana', ag_fet: 'Hecho', ag_part: 'Hacer el parte', ag_pres: 'Abrir el presupuesto',
  ag_esb: '¿Borrar este trabajo de la agenda?', ag_desat: 'Guardado en la agenda', ag_ant: '← Antes', ag_seg: 'Después →', ag_prog: 'Ponerlo en la agenda', ag_tot_dia: 'Todo el día'});
Object.assign(TEXTOS.en, {av_t: 'Customer requests', av_nou: 'new', av_urg: 'URGENT', av_prog: 'Schedule', av_pres: 'Make the quote', av_arx: 'Archive', av_enl: 'Your request link', av_enl_d: 'Give this link to customers (WhatsApp, web or card): they tell you what is wrong and it shows up here.', av_crea: 'Create my request link', av_copia: 'Copy link', av_canvia: 'Change link', av_canvia_q: 'The old link will stop working. Continue?', av_foto: 'Photo', ag_inici: 'Today on the schedule: {n}', ag_inici1: 'Today on the schedule: 1 job', ag_rep: 'Repeats (maintenance)', ag_rep0: 'No', ag_rep1: 'Monthly', ag_rep3: 'Every 3 months', ag_rep6: 'Every 6 months', ag_rep12: 'Yearly', ag_rep24: 'Every 2 years', ag_rep_b: 'Maintenance', ag_t: 'Schedule', ag_nova: 'New job in the schedule', ag_dia: 'Day', ag_hora: 'Time', ag_durada: 'Planned hours', ag_qui: 'Who goes', ag_client: 'Customer', ag_obra: 'Job or address',
  ag_nota: 'What to do', ag_desa: 'Save', ag_res: 'Nothing scheduled these days.', ag_avui: 'Today', ag_dema: 'Tomorrow', ag_fet: 'Done', ag_part: 'Make the timesheet', ag_pres: 'Open the quote',
  ag_esb: 'Delete this job from the schedule?', ag_desat: 'Saved to the schedule', ag_ant: '← Earlier', ag_seg: 'Later →', ag_prog: 'Add to schedule', ag_tot_dia: 'All day'});

let AG_DES = null, AG_L = [];
(function () {
  const pg = document.createElement('div'); pg.id = 'p-agenda'; pg.className = 'pag'; pg.style.display = 'none';
  pg.innerHTML = `<div class="col" style="max-width:900px"><div class="ag-cap"><h2>${esc(t('ag_t'))}</h2><button class="b ple" onclick="agForm()">${ic('plus')}<span>${esc(t('ag_nova'))}</span></button></div>
    <div id="agAv"></div><div id="agEd" style="display:none"></div><div class="ag-nav"><button class="b" onclick="agMou(-7)">${esc(t('ag_ant'))}</button><b id="agRang"></b><button class="b" onclick="agMou(7)">${esc(t('ag_seg'))}</button></div><div id="agLl"></div></div>`;
  (document.getElementById('p-parts') || document.body).after(pg);
  const nav = document.querySelector('#tNav [data-tp2="factures"]');
  if (nav) { const b = document.createElement('button'); b.dataset.tp2 = 'agenda'; b.textContent = t('ag_t'); b.onclick = () => pagina('agenda'); nav.before(b); }
  const mob = document.querySelector('#tBaix [data-tp2="cataleg"]');
  if (mob) { const b = document.createElement('button'); b.dataset.tp2 = 'agenda'; b.innerHTML = `${ic('cal')}<span>${esc(t('ag_t'))}</span>`; b.onclick = () => pagina('agenda'); mob.after(b); }
})();
const _paginaAg = pagina;
pagina = function (p) {
  _paginaAg(p);
  document.getElementById('p-agenda').style.display = p === 'agenda' ? '' : 'none';
  document.querySelectorAll('[data-tp2]').forEach(b => b.classList.toggle('act', b.dataset.tp2 === p));
  if (p === 'agenda') { AG_DES = AG_DES || avuiISO(); carregaAgenda(); carregaAvisos(); }
};
const agISO = d => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
function agSuma(iso, n) { const d = new Date(iso + 'T12:00'); d.setDate(d.getDate() + n); return agISO(d); }
function agMou(n) { AG_DES = agSuma(AG_DES || avuiISO(), n); carregaAgenda(); }
function agNomDia(iso) {
  if (iso === avuiISO()) return t('ag_avui'); if (iso === agSuma(avuiISO(), 1)) return t('ag_dema');
  return new Date(iso + 'T12:00').toLocaleDateString(IDIOMA === 'en' ? 'en-GB' : IDIOMA === 'es' ? 'es-ES' : 'ca-ES', {weekday: 'long', day: 'numeric', month: 'long'});
}
async function carregaAgenda() {
  const fins = agSuma(AG_DES, 13); const r = await api(`/api/agenda?des=${AG_DES}&fins=${fins}`); AG_L = r.cites;
  agRang.textContent = `${AG_DES.split('-').reverse().join('/')} – ${fins.split('-').reverse().join('/')}`;
  const dies = {}; AG_L.forEach(c => (dies[c.data] = dies[c.data] || []).push(c));
  const html = Object.keys(dies).sort().map(d => `<div class="ag-dia${d === avuiISO() ? ' avui' : ''}"><h3>${esc(agNomDia(d))}</h3>` + dies[d].map(c => `
    <div class="ag-c${c.fet ? ' fet' : ''}"><div class="ag-h">${esc(c.hora || t('ag_tot_dia'))}${c.durada ? `<small>${String(c.durada).replace('.', ',')} h</small>` : ''}</div>
      <div class="ag-q"><b>${esc([c.client, c.obra].filter(Boolean).join(' · ') || c.nota)}</b><span class="ag-tags">${c.treballador ? `<span class="ag-qui">${esc(c.treballador)}</span>` : ''}${c.repeteix ? `<span class="ag-qui rep">↻ ${esc(t('ag_rep' + c.repeteix))}</span>` : ''}</span>${c.nota && (c.client || c.obra) ? `<small>${esc(c.nota)}</small>` : ''}
        <div class="ag-acc"><button class="b${c.fet ? ' ple' : ''}" onclick="agFet(${c.id}, ${c.fet ? 0 : 1})">${ic('check')}<span>${esc(t('ag_fet'))}</span></button><button class="b" onclick="agPart(${c.id})">${ic('clock')}<span>${esc(t('ag_part'))}</span></button>
        ${c.pressupost_id ? `<button class="b" onclick="obre(${c.pressupost_id})">${ic('doc')}<span>${esc(t('ag_pres'))}</span></button>` : ''}<button class="b ico" onclick="agForm(${c.id})" aria-label="${esc(t('editar'))}">${ic('edit')}</button><button class="b ico perill" onclick="agEsb(${c.id})" aria-label="${esc(t('esborrar'))}">${ic('trash')}</button></div></div></div>`).join('') + '</div>').join('');
  agLl.innerHTML = html || `<p class="mut" style="padding:20px 4px;font-size:17px">${esc(t('ag_res'))}</p>`;
}
function agForm(id, previ) {
  const c = id ? AG_L.find(x => x.id === id) : (previ || {}); const noms = typeof treballadorsConeguts === 'function' ? treballadorsConeguts() : [];
  agEd.style.display = '';
  agEd.innerHTML = `<div class="pform ag-form"><div><label>${esc(t('ag_dia'))}</label><input type="date" id="agD" value="${esc(c.data || AG_DES || avuiISO())}"></div>
    <div><label>${esc(t('ag_hora'))}</label><input type="time" id="agH" value="${esc(c.hora || '')}"></div>
    <div><label>${esc(t('ag_qui'))}</label><input id="agQ" list="agNoms" value="${esc(c.treballador || '')}"><datalist id="agNoms">${noms.map(n => `<option value="${esc(n)}">`).join('')}</datalist></div>
    <div><label>${esc(t('ag_durada'))}</label><input id="agDu" type="number" step="0.5" min="0" max="24" inputmode="decimal" value="${c.durada || ''}"></div>
    <div><label>${esc(t('ag_client'))}</label><input id="agC" value="${esc(c.client || '')}"></div><div><label>${esc(t('ag_obra'))}</label><input id="agO" value="${esc(c.obra || '')}"></div>
    <div><label>${esc(t('ag_rep'))}</label><select id="agR">${[0, 1, 3, 6, 12, 24].map(n => `<option value="${n}"${(c.repeteix || 0) == n ? ' selected' : ''}>${esc(t('ag_rep' + n))}</option>`).join('')}</select></div>
    <div class="tot"><label>${esc(t('ag_nota'))}</label><textarea id="agN" rows="2">${esc(c.nota || '')}</textarea></div></div>
    <div style="display:flex;gap:8px;justify-content:flex-end;margin:12px 0 18px"><button class="b" onclick="agEd.style.display='none'">${esc(t('cancela'))}</button><button class="b ple" id="agDesa">${esc(t('ag_desa'))}</button></div>`;
  agDesa.onclick = async () => {
    const cos = {data: agD.value, hora: agH.value, treballador: agQ.value.trim(), durada: agDu.value, client: agC.value.trim(), obra: agO.value.trim(), nota: agN.value.trim(), repeteix: +agR.value, pressupost_id: c.pressupost_id || null};
    try { await api(id ? '/api/agenda/' + id : '/api/agenda', {method: id ? 'PUT' : 'POST', body: cos}); agEd.style.display = 'none'; toast(t('ag_desat')); AG_DES = AG_DES && cos.data >= AG_DES && cos.data <= agSuma(AG_DES, 13) ? AG_DES : cos.data; carregaAgenda(); }
    catch (x) { toast(x.message); } };
  agEd.scrollIntoView({behavior: 'smooth', block: 'nearest'});
}
async function agFet(id, v) { const c = AG_L.find(x => x.id === id) || {}; await api('/api/agenda/' + id, {method: 'PUT', body: {fet: v}}); if (v && c.repeteix) toast(t('ag_rep_b') + ' · ' + t('ag_rep' + c.repeteix) + ' ✓'); carregaAgenda(); }
async function agEsb(id) { if (!confirm(t('ag_esb'))) return; await api('/api/agenda/' + id, {method: 'DELETE'}); carregaAgenda(); }
function agPart(id) {
  const c = AG_L.find(x => x.id === id); pagina('parts');
  setTimeout(() => nouPart(0, {data: c.data, treballador: c.treballador, client: c.client, obra: c.obra, hores: c.durada || '', descripcio: c.nota}), 400);
}
// des d'un pressupost: «Més… → Posa-ho a l'agenda»
function programaP() {
  if (!P) return; const cl = P.client || ((P.dades || {}).client || [])[0] || '';
  pagina('agenda'); setTimeout(() => agForm(0, {client: cl, obra: P.obra || (P.dades || {}).titol || '', pressupost_id: P.id, data: agSuma(avuiISO(), 1)}), 300);
}
// a l'inici: què toca avui
const _pintaIniciAg = pintaInici;
pintaInici = async function (ps) {
  await _pintaIniciAg(ps);
  try {
    const av = avuiISO(), r = await api(`/api/agenda?des=${av}&fins=${av}`), l = r.cites.filter(c => !c.fet);
    const cap = document.querySelector('#inici .tb-cap'); if (!l.length || !cap || document.querySelector('#inici .ag-ban')) return;
    const txt = l.length === 1 ? t('ag_inici1') : t('ag_inici', {n: l.length});
    cap.insertAdjacentHTML('afterend', `<button type="button" class="ag-ban" onclick="AG_DES=avuiISO();pagina('agenda')">${ic('cal')}<span><b>${esc(txt)}</b><small>${esc(l.slice(0, 3).map(c => [c.hora, c.client || c.obra || c.nota].filter(Boolean).join(' ')).join(' · '))}</small></span></button>`);
  } catch (x) {}
};
// avisos d'avaria que envien els clients amb l'enllaç de l'empresa
let AV_L = [];
async function carregaAvisos() {
  let r; try { r = await api('/api/avisos'); } catch (x) { agAv.innerHTML = ''; return; }
  AV_L = r.avisos; const url = r.enllac ? location.origin + r.enllac : '';
  const llista = AV_L.map(a => `<div class="av-c${a.urgent ? ' urg' : ''}"><div class="av-q"><b>${a.urgent ? `<span class="av-u">${esc(t('av_urg'))}</span> ` : ''}${esc(a.nom)}${a.estat === 'nou' ? ` <span class="av-n">${esc(t('av_nou'))}</span>` : ''}</b>
      <span>${esc(a.descripcio)}</span><small>${esc([a.adreca, a.telefon, dmyA(a.creat)].filter(Boolean).join(' · '))}${a.foto ? ` · <a href="/api/avisos/${a.id}/foto" target="_blank">${esc(t('av_foto'))}</a>` : ''}</small></div>
    <div class="ag-acc">${a.telefon ? `<a class="b" href="tel:${esc(a.telefon.replace(/\s/g, ''))}">${ic('phone')}<span>${esc(t('cl_truca'))}</span></a>` : ''}<button class="b ple" onclick="avProg(${a.id})">${ic('cal')}<span>${esc(t('av_prog'))}</span></button>
      <button class="b" onclick="avPres(${a.id})">${ic('doc')}<span>${esc(t('av_pres'))}</span></button><button class="b ico" onclick="avEstat(${a.id}, 'arxivat')" aria-label="${esc(t('av_arx'))}">${ic('x')}</button></div></div>`).join('');
  const enl = esProp2() ? (url ? `<details class="av-enl"><summary>${esc(t('av_enl'))}</summary><p class="mut">${esc(t('av_enl_d'))}</p><input readonly value="${esc(url)}" onclick="this.select()">
      <div class="ag-acc"><button class="b" onclick="navigator.clipboard.writeText('${esc(url)}').then(()=>toast('✓'))">${ic('copy')}<span>${esc(t('av_copia'))}</span></button><button class="b" onclick="avEnllac(true)">${esc(t('av_canvia'))}</button></div></details>`
    : `<button class="b vora av-crea" onclick="avEnllac()">${ic('send')}<span>${esc(t('av_crea'))}</span></button>`) : '';
  agAv.innerHTML = (AV_L.length ? `<h3 class="av-t">${esc(t('av_t'))}</h3>${llista}` : '') + enl;
}
const dmyA = s => { const d = new Date((s || '').replace(' ', 'T') + 'Z'); return isNaN(d) ? '' : d.toLocaleDateString() + ' ' + d.toLocaleTimeString().slice(0, 5); };
async function avEnllac(canvia) { if (canvia && !confirm(t('av_canvia_q'))) return; await api('/api/avisos/enllac', {method: 'POST'}); carregaAvisos(); }
async function avEstat(id, e) { await api('/api/avisos/' + id, {method: 'PUT', body: {estat: e}}); carregaAvisos(); }
function avProg(id) { const a = AV_L.find(x => x.id === id); avEstat(id, 'programat'); agForm(0, {client: a.nom, obra: a.adreca, nota: a.descripcio + (a.telefon ? ' · ' + a.telefon : ''), data: agSuma(avuiISO(), a.urgent ? 0 : 1)}); }
function avPres(id) { const a = AV_L.find(x => x.id === id); avEstat(id, 'vist'); anarInici && anarInici(); setTimeout(() => { const i = document.getElementById('txt'); if (i) { i.value = `${a.descripcio}. Client ${a.nom}${a.adreca ? ', ' + a.adreca : ''}${a.telefon ? ', telèfon ' + a.telefon : ''}`; i.focus(); i.dispatchEvent(new Event('input')); } }, 400); }
