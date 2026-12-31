const AG = ['interpret', 'cercador', 'calculista', 'redactor', 'revisor', 'maquetador'];
let P = null, vista = 'client', ocupat = false, previes = new Set(), JO = {};
llums.innerHTML = AG.map(a => `<span id="ll-${a}" title="${a}"></span>`).join('');
clip.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="20" height="20"><path d="m21.4 11.1-9.2 9.2a6 6 0 0 1-8.5-8.5l9.2-9.2a4 4 0 0 1 5.7 5.7l-9.2 9.2a2 2 0 0 1-2.8-2.8l8.5-8.5"/></svg>'; mic.innerHTML = ic('mic'); env.innerHTML = ic('up'); foto.innerHTML = ic('camera');
posaIcones(); tradueix();
let EMP = {}; api('/api/configuracio').then(c => EMP = c.empresa || {}).catch(() => {});
api('/api/jo').then(u => { JO = u; qui.textContent = u.empresa || u.nom || u.email; inicial.textContent = (qui.textContent || '·').trim()[0].toUpperCase(); salutacio.textContent = salut();
  if (u.rol_empresa && u.rol_empresa !== 'propietari') { const sp = document.getElementById('secPreus'); if (sp) sp.style.display = 'none'; }
  if (u.rol_empresa === 'ajudant') { document.querySelectorAll('[data-p]').forEach(b => { if (b.dataset.p !== 'parts') b.style.display = 'none'; }); pagina('parts'); } }).catch(() => { if (navigator.onLine) location.href = '/login'; });
if (innerWidth < 800) document.body.classList.add('sense-lateral');
document.body.classList.add('sense-panell');
estatBola.textContent = t('llest');

// efecte d'ona en prémer qualsevol botó
document.addEventListener('pointerdown', e => {
  const b = e.target.closest('.b, .rod, .tema, .idiomes button'); if (!b || b.disabled) return;
  const r = b.getBoundingClientRect(), s = Math.max(r.width, r.height), o = document.createElement('span');
  o.className = 'ona'; o.style.cssText = `width:${s}px;height:${s}px;left:${e.clientX - r.left - s / 2}px;top:${e.clientY - r.top - s / 2}px`;
  if (getComputedStyle(b).position === 'static') b.style.position = 'relative'; b.style.overflow = 'hidden';
  b.append(o); setTimeout(() => o.remove(), 550);
});
function salut() { const h = new Date().getHours(), n = (JO.nom || '').split(' ')[0];
  return t(h < 14 ? 'salutacio_mati' : h < 21 ? 'salutacio_tarda' : 'salutacio_nit') + (n ? ', ' + n : ''); }

// ---------- pàgines ----------
let paginaAct = 'xat';
function pagina(p) {
  paginaAct = p;
  ['cataleg', 'partides', 'informes', 'parts', 'factures'].forEach(x => document.getElementById('p-' + x).style.display = x === p ? '' : 'none');
  document.getElementById('p-xat').style.display = p === 'xat' ? 'flex' : 'none';
  botoPanell.style.display = p === 'xat' ? '' : 'none';
  document.querySelectorAll('[data-p]').forEach(b => b.classList.toggle('act', b.dataset.p === p));
  if (p !== 'xat') { titol.innerHTML = `<button class="b" onclick="pagina('xat')">${ic('back')}<span>${esc(t('tornar'))}</span></button>`; document.body.classList.add('sense-panell'); }
  else posaTitol();
  if (p === 'informes') informes();
  if (p === 'partides') carregaPartides();
  if (p === 'parts') iniciaParts();
  if (p === 'factures') carregaFactures();
  if (innerWidth < 800) document.body.classList.add('sense-lateral');
}
document.querySelectorAll('[data-p]').forEach(b => b.onclick = () => pagina(b.dataset.p));
function togglePanell(v) { const amaga = v === undefined ? !document.body.classList.contains('sense-panell') : !v; document.body.classList.toggle('sense-panell', amaga); }
function posaTitol() { if (window.actualitzaFac) actualitzaFac(); if (P && window.panTitol) panTitol.textContent = `${t('pressupost')} ${P.numero}`; if (paginaAct !== 'xat') return;
  if (!P) { titol.textContent = MARCA; return; }
  const obra = P.obra || (P.dades || {}).titol || '', cli = P.client || ((P.dades || {}).client || [])[0] || '';
  titol.innerHTML = `<span>${esc(t('pressupost'))} ${esc(P.numero)}</span>
    <button class="nom-btn ${obra || cli ? '' : 'buit'}" title="${esc(t('posa_nom'))}" onclick="editaNom()">${obra || cli ? `<small>${esc([cli, obra].filter(Boolean).join(' · '))}</small>` : `<small>${esc(t('posa_nom'))}</small>`}${ic('edit')}</button>
    <span class="pill ${esc(P.estat || 'esborrany')}">${esc(t(P.estat || 'esborrany'))}</span>`; }
// Posar nom en un clic: dos camps al mateix lloc del títol, Intro desa (a l'instant, sense agents), Esc torna
function editaNom() {
  if (!P) return;
  const obra = P.obra || (P.dades || {}).titol || '', cli = P.client || ((P.dades || {}).client || [])[0] || '';
  titol.innerHTML = `<form class="nom-form" onsubmit="event.preventDefault();desaNom()">
    <input id="nomObra" placeholder="${esc(t('nom_obra'))}" value="${esc(obra)}" autocomplete="off">
    <input id="nomClient" placeholder="${esc(t('nom_client'))}" value="${esc(cli)}" autocomplete="off">
    <button class="b ple" type="submit">${esc(t('desa'))}</button></form>`;
  const f = titol.querySelector('form'), o = document.getElementById('nomObra');
  f.onkeydown = e => { if (e.key === 'Escape') posaTitol(); };
  f.addEventListener('focusout', () => setTimeout(() => { if (!f.contains(document.activeElement) && document.body.contains(f)) desaNom(); }, 120));
  o.focus(); o.select();
}
async function canviaNom(id) { if (!P || P.id !== id) await obre(id); editaNom(); }
async function desaNom() {
  const o = document.getElementById('nomObra'), c = document.getElementById('nomClient');
  if (!o || !P) return;
  const titolNou = o.value.trim(), clientNou = c.value.trim();
  P.obra = titolNou; P.client = clientNou; posaTitol();   // es veu al moment; el desament va darrere
  const r = await api('/api/pressupostos/' + P.id, {method: 'PATCH', body: {titol: titolNou, client: clientNou}});
  P.dades = r.dades; pinta(P.dades, P.totals); carregaLlista();
}
async function informes() {
  const d = await api('/api/informes'), tt = d.per_estat.reduce((a, e) => (a[e.estat] = e, a), {}), n = d.per_estat.reduce((a, e) => a + e.n, 0);
  const ok = (tt.acceptat || {}).n || 0, dec = ok + ((tt.rebutjat || {}).n || 0);
  kpis.innerHTML = [[t('pressupostos'), n], [t('import_press'), eur(d.per_estat.reduce((a, e) => a + (e.total || 0), 0))],
    [t('acceptats'), `${ok} <span style="font-size:15px;font-weight:500;opacity:.75;white-space:nowrap">· ${eur((tt.acceptat || {}).total || 0)}</span>`], [t('taxa'), dec ? Math.round(ok / dec * 100) + ' %' : '—']]
    .map(([k, v]) => `<div class="card" style="padding:16px"><div class="mut pet">${k}</div><div style="font-size:22px;font-weight:600;margin-top:4px">${v}</div></div>`).join('');
  iCli.innerHTML = d.per_client.map(c => `<tr><td>${esc(c.client)}</td><td>${c.n}</td><td style="text-align:right">${eur(c.total)}</td><td>${c.acceptats}</td><td style="text-align:right">${eur(c.total_acceptat)}</td></tr>`).join('') || `<tr><td colspan=5 class="mut">${t('sense_dades')}</td></tr>`;
  iMes.innerHTML = d.per_mes.map(m => `<tr><td>${esc(m.mes)}</td><td>${m.n}</td><td style="text-align:right">${eur(m.total)}</td><td>${m.acceptats}</td></tr>`).join('');
}

// ---------- missatges ----------
function msg(text, qui = 'ia', cls = '') {
  buit.style.display = 'none';
  const e = document.createElement('div'); e.className = `m ${qui} ${cls}`;
  if (qui === 'ia') {
    e.innerHTML = `<div class="av"></div><div class="cos"><div class="txt"></div><div class="accions"><button class="b ico" data-tt="copiar">${ic('copy')}</button><button class="b ico" data-tt="llegir">${ic('volume')}</button></div></div>`;
    const [bc, bl] = e.querySelectorAll('.accions .b');
    bc.onclick = () => { navigator.clipboard?.writeText(e.querySelector('.txt').textContent); bc.innerHTML = ic('check'); setTimeout(() => bc.innerHTML = ic('copy'), 1200); };
    bl.onclick = () => diu(e.querySelector('.txt').textContent, true);
    tradueix(e);
  }
  (e.querySelector('.txt') || e).textContent = text; msgs.append(e); conv.scrollTop = 1e9; return e;
}
// la resposta apareix a poc a poc, com si s'escrivís
function escriu(e, text) {
  const el = e.querySelector('.txt'), paraules = String(text).split(/(\s+)/); let i = 0; el.textContent = ''; el.classList.add('cursor');
  return new Promise(ok => { (function pas() {
    el.textContent += paraules.slice(i, i + 2).join(''); i += 2; conv.scrollTop = 1e9;
    if (i < paraules.length) setTimeout(pas, 22); else { el.classList.remove('cursor'); ok(); }
  })(); });
}
function buida() { msgs.innerHTML = ''; buit.style.display = ''; salutacio.textContent = salut(); }
function estatBolaSet(c, txt) { bola.className = 'bola ' + c; estatBola.textContent = txt; }
const llum = (a, c) => { const e = document.getElementById('ll-' + a); if (e) e.className = c || '';
  const x = pensant && pensant.querySelector(`.passos [data-a="${a}"]`); if (x) x.className = c || ''; };
function afegeixPassos(e) { const d = document.createElement('div'); d.className = 'passos';
  d.innerHTML = AG.map(a => `<span data-a="${a}">${esc(t(a))}</span>`).join(''); e.querySelector('.cos').append(d); }

// ---------- llista ----------
async function carregaLlista() {
  const ps = await api('/api/pressupostos'), g = {};
  const f = (filtre.value || '').toLowerCase();
  ps.filter(p => !f || (p.client || '').toLowerCase().includes(f) || String(p.numero).includes(f)).forEach(p => (g[p.client || t('sense_client')] ??= []).push(p));
  llista.innerHTML = Object.entries(g).map(([c, l]) => `<h4>${esc(c)}</h4>` + l.map((p, i) =>
    `<div class="it ${P && P.id === p.id ? 'act' : ''}" style="animation-delay:${Math.min(i, 8) * 20}ms" onclick="obre(${p.id})"><span class="num">${esc(p.numero)}</span><div class="txt"><b>${esc(p.obra || p.client || t('sense_titol'))}</b><small><span class="pill ${esc(p.estat)}">${esc(t(p.estat))}</span>${perTrucar(p) ? `<span class="pill truca">${esc(t('truca'))}</span>` : ''}<span class="tab">${eur(p.total)}</span></small></div><button class="b ico" title="${esc(t('canvia_nom'))}" onclick="event.stopPropagation();canviaNom(${p.id})">${ic('edit')}</button><button class="b ico perill" title="${esc(t('esborrar'))}" onclick="event.stopPropagation();esborraP(${p.id}, '${esc(p.numero)}')">${ic('trash')}</button></div>`).join('')).join('')
    || `<p class="mut pet" style="padding:8px 10px">${t('cap_pressupost')}</p>`;
  pintaInici(ps); return ps;
}
async function obre(id) {
  pagina('xat');
  P = await api('/api/pressupostos/' + id); previes = new Set(); buida();
  const cv = await api(`/api/pressupostos/${id}/conversa`).catch(() => []);
  cv.forEach(c => { msg(c.ordre, 'jo'); msg(c.resposta || (c.error ? 'Error: ' + c.error : '✓'), 'ia', c.error ? 'error' : ''); });
  if (!cv.length && (P.dades.capitols || []).some(c => c.linies.length)) msg(t('obert', {n: P.numero, c: P.client ? ' · ' + P.client : ''}));
  pinta(P.dades, P.totals); avisos.innerHTML = ''; estatP.value = P.estat; enllacos(); posaTitol(); carregaLlista(); pintaOpcio();
  togglePanell(innerWidth >= 1100 && (P.dades.capitols || []).some(c => c.linies.length) || !!P.totals.ma_obra && innerWidth >= 1100);
}
// Nou pressupost: sense formularis. L'agent pregunta al xat de què va i en dedueix el títol, el client i la població.
function demanaNou() { nouPressupost(); }
async function nouPressupost(titol) {
  pagina('xat');
  P = await api('/api/pressupostos', {method: 'POST', body: {titol: titol || ''}}); previes = new Set(); buida();
  pinta(P.dades, P.totals); avisos.innerHTML = ''; estatP.value = 'esborrany'; enllacos(); posaTitol(); carregaLlista(); togglePanell(false); txt.focus();
}

// ---------- seguiment: enviar al client, duplicar, per trucar ----------
const perTrucar = p => p.estat === 'entregat' && p.actualitzat && (Date.now() - new Date(p.actualitzat.replace(' ', 'T') + 'Z')) > 7 * 864e5;
function pintaInici(ps) {
  const el = document.getElementById('inici'); if (!el) return;
  const truca = ps.filter(perTrucar).slice(0, 4), ult = ps.filter(p => p.total > 0 && !perTrucar(p)).slice(0, 4);
  const targ = (p, cls) => `<button type="button" class="tj ${cls || ''}" onclick="obre(${p.id})"><span class="num">${esc(p.numero)}</span><span class="tx"><b>${esc(p.client || t('sense_client'))}</b><small>${esc(p.obra || t('sense_titol'))}</small></span><span class="dr"><b class="tab">${eur(p.total)}</b><span class="pill ${cls ? 'truca' : esc(p.estat)}">${esc(t(cls ? 'truca' : p.estat))}</span></span></button>`;
  el.innerHTML = (truca.length ? `<section class="blc"><h3>${ic('phone')}<span>${esc(t('per_trucar'))}</span></h3><p class="mut">${esc(t('per_trucar_d'))}</p>${truca.map(p => targ(p, 'avisa')).join('')}</section>` : '')
    + '<div id="perCobrar"></div>'
    + (ult.length ? `<section class="blc"><h3>${ic('list')}<span>${esc(t('ultims'))}</span></h3>${ult.map(p => targ(p)).join('')}</section>` : '');
  if (window.pintaCobrar) pintaCobrar();
}
async function enviaClient() {
  if (!P) return;
  try {
    const r = await api(`/api/pressupostos/${P.id}/enllac`, {method: 'POST'});
    const url = r.url && r.url.startsWith('http') ? r.url : location.origin + '/p/' + r.token;
    const cli = P.client || ((P.dades || {}).client || [])[0] || '', emp = EMP.nom || JO.empresa || '';
    const text = t('envia_msg', {c: cli ? ' ' + cli.split(' ')[0].charAt(0) + cli.split(' ')[0].slice(1).toLowerCase() : '', n: P.numero, e: emp ? ' de ' + emp : '', u: url});
    if (P.estat === 'esborrany') { estatP.value = 'entregat'; await canviaEstat(); }
    if (navigator.share) { try { await navigator.share({title: `${t('pressupost')} ${P.numero}`, text}); return; } catch (x) { if (x.name === 'AbortError') return; } }
    await navigator.clipboard?.writeText(text).catch(() => {});
    window.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank'); toast(t('envia_ok'), 5000);
  } catch (x) { toast(x.message); }
}
async function opcioMillor() {
  if (!P) return;
  if ((P.dades || {}).opcio_de) { await obre(P.dades.opcio_de); return; }
  const o = (P.dades.opcions || []).find(i => i !== P.id);
  if (o) { await obre(o); return; }
  try { const n = await api(`/api/pressupostos/${P.id}/opcio`, {method: 'POST'}); await obre(n.id); msg(t('opcio_fet', {n: n.numero})); } catch (x) { toast(x.message); }
}
async function duplica(id) {
  const n = await api(`/api/pressupostos/${id || P.id}/duplica`, {method: 'POST'}); await obre(n.id); toast(t('duplicat', {n: n.numero}), 5000);
}
// ---------- sense cobertura: les ordres es guarden i s'envien soles quan torna el senyal ----------
const cua = () => JSON.parse(localStorage.getItem('cua') || '[]'), desaCua = c => localStorage.setItem('cua', JSON.stringify(c));
async function buidaCua() {
  let c = cua(); if (!c.length || !navigator.onLine || ocupat) return;
  desaCua([]);
  for (const x of c) { try { if (!P || P.id !== x.pid) await obre(x.pid); await envia(x.ordre); } catch (e) { desaCua([...cua(), x]); return; } }
  toast(t('cua_enviada'), 5000);
}
addEventListener('online', () => { document.body.classList.remove('sense-xarxa'); buidaCua(); });
addEventListener('offline', () => document.body.classList.add('sense-xarxa'));
if (!navigator.onLine) document.body.classList.add('sense-xarxa');
// el botó gran «Prem i parla» segueix l'estat del micròfon
new MutationObserver(() => { const on = mic.classList.contains('on'); micGran.classList.toggle('on', on); micGranTxt.textContent = t(on ? 'atura_gran' : 'parla_gran'); }).observe(mic, {attributes: true, attributeFilter: ['class']});
function pintaOpcio() {   // el botó diu «Opció millor» o «Veure l'opció bona/millor»
  const d = (P && P.dades) || {}, b = document.getElementById('opcBtn'); if (!b) return;
  b.querySelector('span').textContent = t(d.opcio_de ? 'veure_bona' : (d.opcions || []).length > 1 ? 'veure_millor' : 'opcio');
  if (d.opcio_de) avisos.innerHTML = `<div class="avis">${ic('layers')}<span>${esc(t('es_opcio'))}</span></div>`;
}
function enllacos() { pdfC.href = `/api/pressupostos/${P.id}/pdf/client`; pdfI.href = `/api/pressupostos/${P.id}/pdf/intern`; }
async function canviaEstat() { if (P) { P = await api('/api/pressupostos/' + P.id, {method: 'PATCH', body: {estat: estatP.value}}); carregaLlista(); posaTitol(); } }
function setVista(v) { vista = v; vClient.classList.toggle('act', v === 'client'); vIntern.classList.toggle('act', v === 'intern'); if (P) pinta(P.dades, P.totals); }

finCk.onchange = async () => { if (!P) { finCk.checked = false; return; } try { P = await api('/api/pressupostos/' + P.id, {method: 'PATCH', body: {financiacio: finCk.checked}}); toast(t(finCk.checked ? 'fin_si' : 'fin_no')); } catch (x) { toast(x.message); } };
// ---------- vista prèvia ----------
const preuL = (l, tf) => l.sub != null ? Math.round(l.sub * (tf.subcontracta || 1.15) * 100) / 100 : l.p;
function pinta(d, tot) {
  finCk.checked = !!d.financiacio;
  const tf = d.tarifes || {}, intern = vista === 'intern', c = d.client || [];
  let files = '';
  d.capitols.forEach((cap, ci) => {
    const tc = (tot.capitols[ci] || {}).total;
    files += `<tr class="cap"><td colspan="${intern ? 3 : 1}">${esc(cap.nom)}</td><td style="text-align:right;white-space:nowrap">${eur(tc)}</td></tr>`;
    cap.linies.forEach(l => { const k = cap.nom + '|' + l.art, nou = !previes.has(k); previes.add(k);
      files += `<tr class="${nou ? 'nou-l' : ''}"><td>${esc(l.art)}${intern && l.sub != null ? ` <span class="xip">subcontracta ${eur(l.sub)} + 15 %</span>` : ''}${intern && l.font ? `<div class="mut pet">${esc(l.font)} · ${esc(l.ref || '')}${l.hores_ofi_u ? ` · ${l.hores_ofi_u} h/u` : ''}</div>` : ''}</td>
        <td style="text-align:right">${l.q}</td>${intern ? `<td style="text-align:right">${eur(preuL(l, tf))}</td><td style="text-align:right">${eur(l.q * preuL(l, tf))}</td>` : ''}</tr>`; });
  });
  if (tot.ma_obra) files += `<tr class="cap"><td colspan="${intern ? 3 : 1}">MÀ D'OBRA${intern ? ' · ' + esc(Object.entries(d.ma_obra || {}).filter(([k]) => k !== 'auto').map(([k, v]) => k + ' ' + v).join(', ')) : ''}</td><td style="text-align:right;white-space:nowrap">${eur(tot.ma_obra)}</td></tr>`;
  kpisP.innerHTML = `<div class="kpi"><small>${esc(t('k_material'))}</small><b class="tab">${eur(Math.max(0, (tot.base || 0) - (tot.ma_obra || 0)))}</b></div>
   <div class="kpi"><small>${esc(t('k_mo'))}</small><b class="tab">${eur(tot.ma_obra || 0)}</b></div>
   <div class="kpi gran"><small>${esc(t('k_total'))}</small><b class="tab">${eur(tot.total)}</b></div>`;
  full.innerHTML = `<div class="doc-cap"><div class="emp">${esc(EMP.nom || JO.empresa || MARCA)}<small>${esc([EMP.adreca, EMP.telefon, EMP.nif].filter(Boolean).join(' · '))}</small></div>
   <div class="num"><small>${intern ? esc(t('detall_intern')) : esc(t('pressupost_n'))}</small><b>${esc(d.num)}</b><small style="letter-spacing:0;font-weight:500">${esc(d.data || '')}</small></div></div>
  <div class="doc-cos"><div class="doc-cli"><div><small>${esc(t('client'))}</small><b>${esc(c[0] || t('client_per_definir'))}</b><div class="mut pet">${esc([c[1], c[2], d.telefons].filter(Boolean).join(' · '))}</div></div>
   ${d.titol ? `<div style="text-align:right"><small>${esc(t('obra'))}</small><b>${esc(d.titol)}</b></div>` : ''}</div>
  ${files ? `<table style="margin-top:4px"><thead><tr><th>${t('article')}</th><th style="text-align:right">${t('quant')}</th>${intern ? `<th style="text-align:right">${t('preu')}</th><th style="text-align:right">${t('import')}</th>` : ''}</tr></thead><tbody>${files}</tbody></table>` : `<p class="mut" style="text-align:center;margin:120px 0">${t('buit')}</p>`}
  <div class="doc-tot"><div><span>${t('base')}</span><b>${eur(tot.base)}</b></div><div><span>${t('iva').replace('21', String(tot.iva_pct ?? 21).replace('.', ','))}</span><span>${eur(tot.iva)}</span></div>
   ${intern && tot.comissio ? `<div><span>${t('comissio')}</span><span>${eur(tot.comissio)}</span></div>` : ''}<div class="t"><span>${t('total')}</span><span>${eur(tot.total)}</span></div></div></div>`;
}

// ---------- resposta en veu alta ----------
parla.checked = localStorage.getItem('parla') === '1';
parla.onchange = () => localStorage.setItem('parla', parla.checked ? '1' : '0');
function diu(text, sempre) {
  if ((!parla.checked && !sempre) || !text || !window.speechSynthesis) return;
  const u = new SpeechSynthesisUtterance(String(text).replace(/€/g, IDIOMA === 'en' ? ' euros' : ' euros').slice(0, 500));
  const v = speechSynthesis.getVoices(), pref = {ca: /^ca/i, es: /^es/i, en: /^en/i}[IDIOMA];
  u.voice = v.find(x => pref.test(x.lang)) || (IDIOMA === 'ca' ? v.find(x => /^es/i.test(x.lang)) : null) || null;
  u.lang = u.voice ? u.voice.lang : {ca: 'ca-ES', es: 'es-ES', en: 'en-GB'}[IDIOMA]; speechSynthesis.cancel(); speechSynthesis.speak(u);
}

// ---------- ordre -> agents ----------
let pensant = null;
async function envia(ordre, jaMostrat) {
  if (ocupat) return; if (!P) await nouPressupost();
  ocupat = true; env.disabled = true; if (!jaMostrat) msg(ordre, 'jo'); pensant = msg(t('treballant'), 'ia', 'pensant'); pensant.querySelector('.txt').classList.add('brilla'); afegeixPassos(pensant);
  estatBolaSet('pensa', t('treballant') + '...'); AG.forEach(a => llum(a));
  if (innerWidth >= 1100) togglePanell(true);
  try {
    if (!navigator.onLine) throw new TypeError('offline');
    const r = await fetch(`/api/pressupostos/${P.id}/ordre`, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ordre, idioma: IDIOMA})});
    if (!r.ok) throw new Error((await r.json()).detail);
    const rd = r.body.getReader(), dec = new TextDecoder(); let buf = '';
    while (true) {
      const {value, done} = await rd.read(); if (done) break;
      buf += dec.decode(value, {stream: true}); let i;
      while ((i = buf.indexOf('\n\n')) >= 0) { const bloc = buf.slice(0, i); buf = buf.slice(i + 2);
        if (bloc.startsWith('data: ')) await esdeveniment(JSON.parse(bloc.slice(6))); }
    }
  } catch (x) {
    if (x instanceof TypeError) { desaCua([...cua(), {pid: P.id, ordre}]); await respon(t('sense_xarxa')); estatBolaSet('', t('llest')); }   // sense cobertura: es guarda
    else { await respon(t('error', {e: x.message}), true); estatBolaSet('', 'Error'); }
  }
  ocupat = false; env.disabled = !txt.value.trim();
}
async function respon(text, error) {
  const e = pensant; pensant = null;
  if (e) { e.querySelector('.passos')?.remove(); e.classList.remove('pensant'); e.classList.toggle('error', !!error); e.querySelector('.txt').classList.remove('brilla'); await escriu(e, text); }
  else msg(text, 'ia', error ? 'error' : '');
}
async function esdeveniment(ev) {
  if (ev.tipus === 'pas') { llum(ev.agent, ev.estat); if (ev.estat === 'treballant') { estatBola.textContent = t(ev.agent) + '...'; if (pensant) pensant.querySelector('.txt').textContent = t(ev.agent); } }
  if (ev.tipus === 'estat') { P.dades = ev.estat; P.totals = ev.totals; pinta(ev.estat, ev.totals); }
  if (ev.tipus === 'fi') {
    if (ev.error) { await respon(t('error', {e: ev.error}), true); estatBolaSet('', 'Error'); return; }
    P.dades = ev.estat; P.totals = ev.totals; pinta(ev.estat, ev.totals); diu(ev.resposta); await respon(ev.resposta);
    avisos.innerHTML = (ev.avisos || []).map(a => `<div class="avis">${ic('alert')}<span>${esc(tradueixAvis(a))}</span></div>`).join('');
    estatBolaSet('', t('llest')); P.client = (ev.estat.client || [])[0] || P.client; P.obra = ev.estat.titol || ev.estat.obra || P.obra; posaTitol(); carregaLlista();
  }
}
const ajusta = () => { txt.style.height = 'auto'; txt.style.height = Math.min(txt.scrollHeight, 220) + 'px'; env.disabled = ocupat || (!txt.value.trim() && !adjunts.length && !fitxers.length); };
txt.oninput = ajusta;
txt.onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); f.requestSubmit(); } };
f.onsubmit = e => { e.preventDefault(); const v = txt.value.trim(); if ((v || adjunts.length || fitxers.length) && !ocupat) { txt.value = ''; ajusta(); if (fitxers.length) enviaAmbFitxers(v); else if (adjunts.length) enviaAmbFotos(v); else envia(v); } };

// ---------- fotos: plànols, croquis, quadres i esquemes ----------
// Com a Claude: la foto es queda a la caixa de text com a miniatura (✕ per treure-la) i s'envia amb el text en prémer Enviar.
let adjunts = [], fitxers = [];
function obreVisor(url) { const v = document.getElementById('visor'); v.querySelector('img').src = url; v.classList.add('obert'); }
document.addEventListener('keydown', e => { if (e.key === 'Escape') document.getElementById('visor').classList.remove('obert'); });
function pintaPrevi() {
  previ.classList.toggle('hi', adjunts.length + fitxers.length > 0);
  previ.innerHTML = adjunts.map((a, k) => `<div class="mini"><img src="${a.url}" alt=""><button type="button" data-k="${k}" title="${esc(t('treu_foto'))}">✕</button></div>`).join('')
    + fitxers.map((a, k) => `<div class="xip"><span>${esc(a.fitxer.name)}</span><button type="button" data-f="${k}" title="Treu">✕</button></div>`).join('');
  previ.querySelectorAll('img').forEach((im, k) => im.onclick = () => obreVisor(adjunts[k].url));
  previ.querySelectorAll('button[data-k]').forEach(b => b.onclick = () => { URL.revokeObjectURL(adjunts[+b.dataset.k].url); adjunts.splice(+b.dataset.k, 1); pintaPrevi(); ajusta(); });
  previ.querySelectorAll('button[data-f]').forEach(b => b.onclick = () => { fitxers.splice(+b.dataset.f, 1); pintaPrevi(); ajusta(); });
  ajusta();
}
clip.onclick = () => { if (!ocupat) clipIn.click(); };
clipIn.onchange = () => { [...clipIn.files].slice(0, 6 - fitxers.length).forEach(fx => fitxers.push({fitxer: fx})); clipIn.value = ''; pintaPrevi(); txt.focus(); };
async function enviaAmbFitxers(ordre) {
  if (ocupat) return; if (!P) await nouPressupost();
  const llista = fitxers.slice(); fitxers = []; pintaPrevi(); ocupat = true; env.disabled = true;
  const jo = msg((ordre || '') + (ordre ? '\n' : '') + llista.map(a => '📎 ' + a.fitxer.name).join('\n'), 'jo');
  pensant = msg('...', 'ia', 'pensant'); pensant.querySelector('.txt').classList.add('brilla');
  try {
    const fd = new FormData(); llista.forEach(a => fd.append('fitxers', a.fitxer));
    const r = await fetch(`/api/adjunts?pressupost_id=${P.id}`, {method: 'POST', body: fd}); const d = await r.json();
    if (!r.ok) throw new Error(d.detail || 'Error ' + r.status);
    pensant.remove(); pensant = null;
    for (const a of d.adjunts) {
      const an = await api(`/api/adjunts/${a.id}/analitza`, {method: 'POST', body: {text: ordre || ''}});
      const m = msg(`${a.nom}: ${an.text}`, 'ia');
      if (an.accio) { const b = document.createElement('button'); b.type = 'button'; b.className = 'b ple'; b.textContent = an.boto; b.style.marginTop = '8px';
        b.onclick = async () => { b.disabled = true; try { const x = await api(`/api/adjunts/${a.id}/aplica`, {method: 'POST', body: {accio: an.accio}}); b.replaceWith(Object.assign(document.createElement('div'), {textContent: x.text})); } catch (e) { b.disabled = false; toast(e.message); } };
        m.querySelector('.cos').append(b); }
    }
  } catch (e) { if (pensant) pensant.remove(); msg(e.message, 'ia'); }
  ocupat = false; ajusta(); txt.focus();
}
foto.onclick = () => { if (!ocupat) fotoIn.click(); };
fotoIn.multiple = true;
fotoIn.onchange = () => { [...fotoIn.files].slice(0, 4 - adjunts.length).forEach(fx => adjunts.push({fitxer: fx, url: URL.createObjectURL(fx)})); fotoIn.value = ''; pintaPrevi(); txt.focus(); };
txt.addEventListener('paste', e => { const im = [...(e.clipboardData?.files || [])].filter(x => x.type.startsWith('image/')); if (im.length) { e.preventDefault(); im.slice(0, 4 - adjunts.length).forEach(fx => adjunts.push({fitxer: fx, url: URL.createObjectURL(fx)})); pintaPrevi(); } });
msgs.addEventListener('click', e => { if (e.target.classList?.contains('miniatura')) obreVisor(e.target.src); });
async function enviaAmbFotos(ordre) {
  if (ocupat) return; if (!P) await nouPressupost();
  const fotos = adjunts.slice(); adjunts = []; pintaPrevi();
  ocupat = true; env.disabled = true;
  const jo = msg(ordre || '', 'jo'); fotos.forEach(a => { const img = document.createElement('img'); img.className = 'miniatura'; img.src = a.url; jo.append(img); });
  pensant = msg(t('mirant_foto') + '...', 'ia', 'pensant'); pensant.querySelector('.txt').classList.add('brilla'); estatBolaSet('pensa', t('mirant_foto') + '...');
  let proposta = '', text = '';
  try {
    for (const a of fotos) {
      const fd = new FormData(); fd.append('foto', a.fitxer, a.fitxer.name || 'foto.jpg');
      const r = await fetch(`/api/pressupostos/${P.id}/foto?idioma=${IDIOMA}`, {method: 'POST', body: fd});
      const d = await r.json().catch(() => ({detail: 'Error ' + r.status}));
      if (!r.ok) throw new Error(d.detail || 'Error ' + r.status);
      text += (text ? '\n\n' : '') + (d.resum || '');
      if ((d.problemes || []).length) text += '\n\n' + t('foto_problemes') + ':\n' + d.problemes.map(x => '• ' + x).join('\n');
      if (d.ordre) proposta += (proposta ? ' ' : '') + d.ordre;
    }
    if (proposta) text += '\n\n' + t('foto_proposta');
    await respon(text.trim()); estatBolaSet('', t('llest'));
  } catch (x) { await respon(t('error', {e: x.message}), true); estatBolaSet('', 'Error'); }
  ocupat = false; env.disabled = !txt.value.trim();
  // CONFIRMACIÓ: mai s'aplica res sol després de llegir una foto; el que has escrit + el que he entès queden a la caixa perquè ho repassis i premis Enviar
  const unio = [ordre, proposta].filter(Boolean).join('. ');
  if (unio) { txt.value = unio; ajusta(); txt.focus(); }
}

// ---------- micròfon ----------
let rec, trossos = [];
const VIRTUAL = /steam|virtual|stereo mix|mezcla est|cable output|voicemeeter|nvidia broadcast/i;
async function llistaMics() {
  if (!navigator.mediaDevices?.enumerateDevices) return [];
  const ds = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === 'audioinput' && d.deviceId !== 'communications');
  const guardat = localStorage.getItem('mic') || '';
  micSel.innerHTML = `<option value="">${esc(t('mic_defecte'))}</option>` + ds.filter(d => d.deviceId !== 'default').map((d, i) =>
    `<option value="${esc(d.deviceId)}">${esc(d.label || t('microfon') + ' ' + (i + 1))}</option>`).join('');
  if (guardat && ds.some(d => d.deviceId === guardat)) micSel.value = guardat;
  else { const def = ds.find(d => d.deviceId === 'default'); const bo = ds.find(d => d.label && !VIRTUAL.test(d.label) && d.deviceId !== 'default');
    if (def && VIRTUAL.test(def.label) && bo) { micSel.value = bo.deviceId; localStorage.setItem('mic', bo.deviceId); } }
  return ds;
}
micSel.onchange = () => localStorage.setItem('mic', micSel.value);
llistaMics(); navigator.mediaDevices?.addEventListener?.('devicechange', llistaMics);
const barres = [...nivell.querySelectorAll('i')];
const diagVeu = o => { try { fetch('/api/veu/diag', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({mic: micSel.selectedOptions[0]?.text || '', ...o})}); } catch (e) {} };
mic.onclick = async () => {
  if (rec && rec.state === 'recording') { rec.stop(); return; }
  if (!navigator.mediaDevices || !window.MediaRecorder) { diagVeu({motiu: 'sense MediaRecorder'}); msg(t('mic_bloquejat'), 'ia', 'error'); return; }
  let s;
  try { s = await navigator.mediaDevices.getUserMedia({audio: micSel.value ? {deviceId: {exact: micSel.value}} : true}); llistaMics(); }
  catch (x) { diagVeu({motiu: 'getUserMedia', error: x.name + ' ' + x.message}); msg(x.name === 'NotAllowedError' ? t('sense_permis') : x.name === 'NotFoundError' ? t('sense_mic') : t('veu_error', {e: x.message}), 'ia', 'error'); return; }
  const ctx = new AudioContext(), an = ctx.createAnalyser(); ctx.createMediaStreamSource(s).connect(an); const buf = new Uint8Array(an.fftSize);
  rec = new MediaRecorder(s); trossos = []; const t0 = Date.now(); let maxNivell = 0;
  rec.ondataavailable = e => { if (e.data.size) trossos.push(e.data); };
  rec.onstop = async () => {
    s.getTracks().forEach(x => x.stop()); ctx.close(); mic.classList.remove('on'); mic.innerHTML = ic('mic'); f.classList.remove('escolta'); mic.title = t('parlar');
    if (Date.now() - t0 < 700) { estatBolaSet('', t('massa_curt')); return; }
    if (maxNivell < 4) { diagVeu({motiu: 'silenci', nivell: maxNivell, ms: Date.now() - t0}); msg(t('no_sentit', {m: micSel.selectedOptions[0]?.text || t('mic_defecte')}), 'ia', 'error'); estatBolaSet('', t('llest')); return; }
    estatBolaSet('pensa', t('transcrivint'));
    const fd = new FormData(); fd.append('audio', new Blob(trossos, {type: rec.mimeType || 'audio/webm'}), 'veu.webm');
    try { const r = await fetch('/api/veu', {method: 'POST', body: fd}); const d = await r.json().catch(() => ({detail: 'Error ' + r.status}));
      if (!r.ok) throw new Error(d.detail || 'Error ' + r.status);
      if (d.text && d.text.trim()) { txt.value = (txt.value.trim() ? txt.value.trim() + ' ' : '') + d.text.trim(); ajusta(); txt.focus(); txt.setSelectionRange(txt.value.length, txt.value.length); estatBolaSet('', t('revisa_envia')); } else { msg(t('no_entes_veu'), 'ia', 'error'); estatBolaSet('', t('llest')); } }
    catch (x) { diagVeu({motiu: 'error servidor', error: x.message}); msg(t('veu_error', {e: x.message}), 'ia', 'error'); estatBolaSet('', 'Error'); }
  };
  rec.start(250); mic.classList.add('on'); mic.innerHTML = ic('stop'); mic.title = t('aturar'); f.classList.add('escolta'); estatBolaSet('escolta', t('escoltant'));
  (function niv() { if (rec.state !== 'recording') { bola.style.setProperty('--nivell', 1); return; }
    an.getByteTimeDomainData(buf); let m = 0; for (const v of buf) m = Math.max(m, Math.abs(v - 128)); maxNivell = Math.max(maxNivell, m);
    bola.style.setProperty('--nivell', 1 + m / 160); barres.forEach((b, i) => b.style.height = Math.max(4, Math.min(20, m / 3 * (0.6 + Math.abs(Math.sin(Date.now() / 120 + i))))) + 'px');
    requestAnimationFrame(niv); })();
};

// ---------- ajustos ----------
function obreAjustos() { pintaAjustos(); llistaMics(); ajustos.classList.add('obert'); }
function tancaAjustos() { ajustos.classList.remove('obert'); }
document.addEventListener('keydown', e => { if (e.key === 'Escape') { tancaAjustos(); } });
function pintaAjustos() {
  const tm = localStorage.getItem('tema') || 'fosc';
  document.querySelectorAll('.tema').forEach(b => b.classList.toggle('act', b.dataset.tema === tm));
  document.querySelectorAll('[data-idioma]').forEach(b => b.classList.toggle('act', b.dataset.idioma === IDIOMA));
}
document.querySelectorAll('.tema').forEach(b => b.onclick = () => { localStorage.setItem('tema', b.dataset.tema); aplicaTema(b.dataset.tema); pintaAjustos(); });
matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', () => aplicaTema());
document.querySelectorAll('[data-idioma]').forEach(b => b.onclick = () => {
  IDIOMA = b.dataset.idioma; localStorage.setItem('idioma', IDIOMA); tradueix(); pintaAjustos(); posaTitol(); salutacio.textContent = salut();
  if (!ocupat) estatBola.textContent = t('llest'); if (P) pinta(P.dades, P.totals); carregaLlista(); llistaMics();
  if (paginaAct !== 'xat') pagina(paginaAct);
});

// ---------- catàleg ----------
let tC; cq.oninput = () => { clearTimeout(tC); tC = setTimeout(async () => {
  if (cq.value.trim().length < 2) { cres.innerHTML = ''; return; }
  const d = await api('/api/cerca?n=30&q=' + encodeURIComponent(cq.value));
  cres.innerHTML = d.resultats.map(r => `<tr><td>${esc(r.descripcio)}<div class="mut pet"><span class="nomes-pc">${esc(r.categoria || '')}</span><span class="nomes-mob">${esc([r.categoria, r.ref || r.codi].filter(Boolean).join(' · '))}</span></div></td><td class="pet">${esc(r.ref || r.codi)}</td><td><span class="xip">${esc(r.font)}</span></td><td style="text-align:right;white-space:nowrap">${eur(r.pvp)}</td></tr>`).join('') || `<tr><td colspan=4 class="mut">${t('sense_res')}</td></tr>`;
}, 200); };
api('/api/fonts').then(f => { const tot = f.reduce((a, x) => a + (x.n || 0), 0);
  cfonts.innerHTML = `<details><summary>${esc(t('cat_resum').replace('{n}', tot.toLocaleString('ca-ES')).replace('{f}', f.length))}</summary>${esc(f.map(x => `${x.nom}: ${x.n.toLocaleString('ca-ES')}`).join(' · '))}</details>`; });
carregaLlista().then(() => setTimeout(buidaCua, 1500));   // s'obre al taulell de feines

// ---------- partides pròpies ----------
let PARTS = [], PE = null;
async function carregaPartides() { PARTS = await api('/api/partides');
  tPart.innerHTML = PARTS.map(p => `<tr style="cursor:pointer" onclick="editaPartida(${p.id})"><td><b>${esc(p.nom)}</b><div class="mut pet">${p.components.length} materials · ${p.hores_oficial || 0} h oficial · ${p.hores_ajudant || 0} h ajudant</div></td><td style="text-align:right;white-space:nowrap">${eur(p.preu)} / ${esc(p.unitat)}</td></tr>`).join('')
    || `<tr><td colspan=2 class="mut">${t('cap_partida')}</td></tr>`; }
function editaPartida(id) {
  PE = id ? JSON.parse(JSON.stringify(PARTS.find(p => p.id === id))) : {nom: '', unitat: 'ud', components: [], hores_oficial: 0, hores_ajudant: 0, notes: ''};
  pintaPE();
}
function pintaPE() {
  const mat = PE.components.reduce((a, c) => a + c.q * c.p, 0);
  edPart.innerHTML = `<div style="display:grid;grid-template-columns:2fr 1fr;gap:0 12px"><div><label>Nom</label><input id="peNom" value="${esc(PE.nom)}" placeholder="PUNT DE LLUM COMPLET"></div><div><label>Unitat</label><select id="peUni">${['ud', 'm', 'm2', 'h'].map(u => `<option ${u === PE.unitat ? 'selected' : ''}>${u}</option>`).join('')}</select></div>
   <div><label>Hores d'oficial per unitat</label><input id="peHo" type="number" step="0.05" value="${PE.hores_oficial || 0}"></div><div><label>Hores d'ajudant per unitat</label><input id="peHa" type="number" step="0.05" value="${PE.hores_ajudant || 0}"></div></div>
   <label>Materials</label><table><tbody>${PE.components.map((c, i) => `<tr><td class="pet">${esc(c.art)}</td><td style="width:80px"><input type="number" step="0.1" value="${c.q}" onchange="PE.components[${i}].q=+this.value;pintaPE()" style="padding:5px 8px"></td><td style="width:100px"><input type="number" step="0.01" value="${c.p}" onchange="PE.components[${i}].p=+this.value;pintaPE()" style="padding:5px 8px;text-align:right" title="Preu"></td><td style="text-align:right;white-space:nowrap" class="pet">${eur(c.p)}</td><td><a href="#" onclick="PE.components.splice(${i},1);pintaPE();return false">✕</a></td></tr>`).join('') || '<tr><td class="mut pet">Afegeix materials amb el cercador</td></tr>'}</tbody></table>
   <input id="peQ" placeholder="Busca un material per afegir-lo..." style="margin-top:8px"><div id="peRes"></div>
   <label>Paraules clau (opcional, perquè la trobin)</label><input id="peNotes" value="${esc(PE.notes || '')}" placeholder="punt llum, interruptor, caixa">
   <p style="margin-top:14px">Material ${eur(mat)} · <span class="mut">la mà d'obra es calcula amb els teus preus/hora</span></p>
   <div style="display:flex;gap:10px"><button class="btn" onclick="desaPE()">Desar</button>${PE.id ? '<button class="btn sec" onclick="esborraPE()">Esborrar</button>' : ''}</div>`;
  const sinc = () => { PE.nom = peNom.value; PE.unitat = peUni.value; PE.hores_oficial = +peHo.value; PE.hores_ajudant = +peHa.value; PE.notes = peNotes.value; };
  [peNom, peUni, peHo, peHa, peNotes].forEach(e => e.onchange = sinc);
  let t; peQ.oninput = () => { clearTimeout(t); t = setTimeout(async () => { if (peQ.value.length < 2) { peRes.innerHTML = ''; return; }
    const d = await api('/api/cerca?n=8&q=' + encodeURIComponent(peQ.value));
    peRes.innerHTML = d.resultats.map((r, i) => `<div class="it" data-i="${i}">${esc(r.descripcio)} <span class="mut">${eur(r.pvp)}</span></div>`).join('');
    peRes.querySelectorAll('.it').forEach(e => e.onclick = () => { sinc(); const r = d.resultats[+e.dataset.i]; PE.components.push({art: r.descripcio, q: 1, p: r.pvp, ref: r.ref || r.codi}); pintaPE(); });
  }, 200); };
}
async function desaPE() { PE.nom = peNom.value; PE.unitat = peUni.value; PE.hores_oficial = +peHo.value; PE.hores_ajudant = +peHa.value; PE.notes = peNotes.value;
  try { if (PE.id) await api('/api/partides/' + PE.id, {method: 'PUT', body: PE}); else PE.id = (await api('/api/partides', {method: 'POST', body: PE})).id;
    toast('Partida desada'); await carregaPartides(); editaPartida(PE.id); } catch (x) { toast(x.message); } }
async function esborraPE() { if (!confirm('Esborrar la partida?')) return; await api('/api/partides/' + PE.id, {method: 'DELETE'}); edPart.innerHTML = '<p class="mut">Partida esborrada.</p>'; carregaPartides(); }

// ---------- esborrar pressupostos ----------
async function esborraP(id, num) {
  id = id || (P && P.id); num = num || (P && P.numero); if (!id) return;
  if (!confirm(t('confirma_esborrar', {n: num}))) return;
  await api('/api/pressupostos/' + id, {method: 'DELETE'}); toast(t('esborrat', {n: num}));
  const ps = await carregaLlista();
  if (P && P.id === id) { if (window.anarInici) anarInici(); else { P = null; if (ps.length) obre(ps[0].id); else nouPressupost(); } }
}

// ---------- parts de feina ----------
let PARTS_L = [];
const avuiISO = () => new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);
const qsParts = () => new URLSearchParams({treballador: fTreb.value || '', obra: fObra.value.trim(), des: fDes.value || '', fins: fFins.value || ''}).toString();
const treballadorsConeguts = () => { const pe = (EMP_CFG.persones || {}); return [...new Set([pe.tu, ...(pe.treballadors || []).map(x => x.nom), ...PARTS_L.map(x => x.treballador)].filter(Boolean))]; };
let EMP_CFG = {}; api('/api/configuracio').then(c => EMP_CFG = c).catch(() => {});
async function iniciaParts() {
  const sel = fTreb.value; await carregaParts();
  fTreb.innerHTML = `<option value="">${esc(t('tots'))} · ${esc(t('treballador'))}</option>` + treballadorsConeguts().map(n => `<option>${esc(n)}</option>`).join(''); fTreb.value = sel;
}
async function carregaParts() {
  const q = qsParts(), r = await api('/api/parts?' + q); PARTS_L = r.parts;
  pxX.href = '/api/parts/exporta.xlsx?' + q; pxP.href = '/api/parts/exporta.pdf?' + q;
  const trb = Object.entries(r.per_treballador).map(([k, v]) => `<div class="kpi"><small>${esc(k)}</small><b>${String(v).replace('.', ',')} h</b></div>`).join('');
  resParts.innerHTML = `<div class="kpi gran"><small>${esc(t('total_hores'))}</small><b>${String(r.hores_total).replace('.', ',')} h</b></div>` + trb;
  llParts.innerHTML = r.parts.length ? r.parts.map(p => `<div class="part"><div><b>${esc(p.data.split('-').reverse().join('/'))}</b><small>${esc(p.treballador || '—')}</small></div>
    <div><b>${esc([p.client, p.obra].filter(Boolean).join(' · ') || '—')}</b>${p.descripcio ? `<small>${esc(p.descripcio)}</small>` : ''}${p.materials ? `<div class="mat">${esc(p.materials)}</div>` : ''}
     <div class="fo" id="fo${p.id}"></div>
     <div class="signa-r">${p.signat_at ? `<span class="signat">✓ ${esc(t('signat_per', {n: p.signat_nom, d: p.signat_at.split(' ')[0].split('-').reverse().join('/')}))}</span>` : `<button class="b ple signa-b" onclick="signaPart(${p.id})">✍ ${esc(t('fes_signar'))}</button>`}<a class="b" target="_blank" href="/api/parts/${p.id}/pdf">PDF</a></div></div>
    <div><div class="h">${String(p.hores).replace('.', ',')} h</div><div style="display:flex;gap:4px;justify-content:flex-end;margin-top:6px"><button class="b ico" title="${esc(t('editar'))}" onclick="nouPart(${p.id})">${ic('edit')}</button><button class="b ico perill" title="${esc(t('esborrar'))}" onclick="esborraPart(${p.id})">${ic('trash')}</button></div></div></div>`).join('')
    : `<p class="mut" style="padding:18px 4px">${esc(t('sense_parts'))}</p>`;
  r.parts.filter(p => p.fotos).forEach(async p => { const f = await api(`/api/parts/${p.id}/fotos`); const el = document.getElementById('fo' + p.id); if (!el) return;
    el.innerHTML = f.fotos.map(n => `<img src="/api/parts/${p.id}/fotos/${n}" alt="">`).join(''); el.querySelectorAll('img').forEach(im => im.onclick = () => obreVisor(im.src)); });
}
async function nouPart(id, previ) {
  const p = id ? PARTS_L.find(x => x.id === id) : (previ || {}); const noms = treballadorsConeguts();
  const ed = edParts; ed.style.display = '';
  ed.innerHTML = `${id ? '' : `<div style="display:flex;gap:8px;margin-bottom:14px"><textarea id="pDicta" rows="2" style="flex:1;font:inherit;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--input);color:inherit" placeholder="${esc(t('np_dicta_ph'))}"></textarea><button class="b ple" id="pOmple">${esc(t('np_omple'))}</button></div>`}
   <div class="pform"><div><label>${esc(t('data'))}</label><input type="date" id="pData" value="${esc(p.data || avuiISO())}"></div>
   <div><label>${esc(t('treballador'))}</label><input id="pTreb" list="llNoms" value="${esc(p.treballador || '')}"><datalist id="llNoms">${noms.map(n => `<option value="${esc(n)}">`).join('')}</datalist></div>
   <div><label>${esc(t('client2'))}</label><input id="pClient" value="${esc(p.client || '')}"></div><div><label>${esc(t('obra2'))}</label><input id="pObra" value="${esc(p.obra || '')}"></div>
   <div><label>${esc(t('hores'))}</label><input id="pHores" type="number" step="0.25" min="0" max="24" inputmode="decimal" value="${p.hores || ''}"></div>
   <div><label>${esc(t('fotos'))}</label><input id="pFotos" type="file" accept="image/*" multiple></div>
   <div class="tot"><label>${esc(t('materials'))}</label><textarea id="pMat" rows="3" placeholder="${esc(t('ph_mat'))}">${esc(p.materials || '')}</textarea></div>
   <div class="tot"><label>${esc(t('descripcio'))}</label><textarea id="pDesc" rows="2">${esc(p.descripcio || '')}</textarea></div></div>
   <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:14px"><button class="b" onclick="edParts.style.display='none'">${esc(t('cancela'))}</button><button class="b ple" id="pDesa">${esc(t('desa_part'))}</button></div>`;
  if (!id) pOmple.onclick = async () => { const tx = pDicta.value.trim(); if (!tx) return; pOmple.disabled = true;
    try { const r = await api('/api/parts/interpreta', {method: 'POST', body: {text: tx}}); nouPart(0, r); pDicta.value = tx; } catch (x) { toast(x.message); } };
  pDesa.onclick = async () => {
    const cos = {data: pData.value, treballador: pTreb.value.trim(), client: pClient.value.trim(), obra: pObra.value.trim(), hores: pHores.value, materials: pMat.value, descripcio: pDesc.value.trim()};
    try { const r = await api(id ? '/api/parts/' + id : '/api/parts', {method: id ? 'PUT' : 'POST', body: cos});
      if (pFotos.files.length) { const fd = new FormData(); [...pFotos.files].forEach(f => fd.append('fotos', f)); await fetch(`/api/parts/${r.id}/fotos`, {method: 'POST', body: fd}); }
      edParts.style.display = 'none'; toast(t('part_desat')); iniciaParts(); }
    catch (x) {
      if (!id && (x instanceof TypeError || !navigator.onLine)) {   // sense cobertura: es guarda al mòbil i s'envia sol quan torna el senyal
        const c = JSON.parse(localStorage.getItem('cua_parts') || '[]'); c.push(cos); localStorage.setItem('cua_parts', JSON.stringify(c));
        edParts.style.display = 'none'; toast(t('part_cua')); return;
      }
      toast(x.message); } };
  ed.scrollIntoView({behavior: 'smooth', block: 'nearest'}); (id ? pHores : pDicta).focus();
}
function signaPart(id) {
  const p = PARTS_L.find(x => x.id === id) || {};
  const m = document.createElement('div'); m.className = 'signa-fons'; document.body.appendChild(m);
  m.innerHTML = `<div class="signa-caixa"><h3>${esc(t('signa_t'))}</h3><p class="mut">${esc([p.client, p.obra].filter(Boolean).join(' · '))} · ${esc(String(p.hores || 0).replace('.', ','))} h</p>
    <label>${esc(t('signa_nom'))}<input id="sgNom" value="${esc(p.client || '')}" autocomplete="name"></label>
    <canvas id="sgCv"></canvas><p class="mut pet">${esc(t('signa_ajuda'))}</p>
    <div class="signa-peu"><button class="b" id="sgEsb">${esc(t('signa_esborra'))}</button><span style="flex:1"></span><button class="b" id="sgNo">${esc(t('cancela'))}</button><button class="b ple" id="sgOk">${esc(t('signa_ok'))}</button></div></div>`;
  const cv = sgCv, r = window.devicePixelRatio || 1; cv.width = cv.clientWidth * r; cv.height = cv.clientHeight * r;
  const g = cv.getContext('2d'); g.scale(r, r); g.lineWidth = 2.6; g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = '#111';
  let dib = false, tocat = false; const pos = e => { const b = cv.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
  cv.onpointerdown = e => { dib = true; tocat = true; cv.setPointerCapture(e.pointerId); g.beginPath(); g.moveTo(...pos(e)); };
  cv.onpointermove = e => { if (dib) { g.lineTo(...pos(e)); g.stroke(); } };
  cv.onpointerup = cv.onpointercancel = () => { dib = false; };
  sgEsb.onclick = () => { g.clearRect(0, 0, cv.width, cv.height); tocat = false; };
  sgNo.onclick = () => m.remove();
  sgOk.onclick = async () => {
    if (!sgNom.value.trim() || !tocat) { toast(t('signa_falta')); return; }
    const w = document.createElement('canvas'); w.width = cv.width; w.height = cv.height; const wg = w.getContext('2d'); wg.fillStyle = '#fff'; wg.fillRect(0, 0, w.width, w.height); wg.drawImage(cv, 0, 0);
    try { await api(`/api/parts/${id}/signatura`, {method: 'POST', body: {nom: sgNom.value.trim(), imatge: w.toDataURL('image/png')}}); m.remove(); toast(t('signa_fet')); carregaParts(); } catch (x) { toast(x.message); }
  };
}
async function esborraPart(id) { if (!confirm(t('esborra_part'))) return; await api('/api/parts/' + id, {method: 'DELETE'}); iniciaParts(); }

// parts fets sense cobertura: s'envien quan torna el senyal
async function enviaPartsCua() {
  const c = JSON.parse(localStorage.getItem('cua_parts') || '[]'); if (!c.length || !navigator.onLine) return;
  const queden = [];
  for (const cos of c) { try { await api('/api/parts', {method: 'POST', body: cos}); } catch (x) { if (x instanceof TypeError) queden.push(cos); } }
  localStorage.setItem('cua_parts', JSON.stringify(queden));
  if (queden.length < c.length) { toast(t('part_cua_ok', {n: c.length - queden.length})); if (paginaAct === 'parts') iniciaParts(); }
}
addEventListener('online', enviaPartsCua); setTimeout(enviaPartsCua, 3000);
