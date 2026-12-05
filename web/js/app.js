const AG = ['interpret', 'cercador', 'calculista', 'redactor', 'revisor', 'maquetador'];
const NOMS = {interpret: 'Entenent el que has dit', cercador: 'Buscant el material', calculista: 'Calculant', redactor: 'Escrivint el pressupost', revisor: 'Revisant', maquetador: 'Preparant el PDF'};
let P = null, vista = 'client', ocupat = false, previes = new Set();
llums.innerHTML = AG.map(a => `<span id="ll-${a}" title="${a}"></span>`).join('');
api('/api/jo').then(u => qui.textContent = u.empresa || u.email).catch(() => location.href = '/login');
if (innerWidth < 800) document.body.classList.add('sense-lateral');
document.body.classList.add('sense-panell');

// ---------- pàgines (xat / catàleg / partides / informes) ----------
function pagina(p) {
  ['xat', 'cataleg', 'partides', 'informes'].forEach(x => document.getElementById('p-' + x).style.display = x === p ? '' : 'none');
  document.getElementById('p-xat').style.display = p === 'xat' ? 'flex' : 'none';
  botoPanell.style.display = p === 'xat' ? '' : 'none';
  if (p !== 'xat') { titol.innerHTML = '<a href="#" onclick="pagina(\'xat\');return false" style="text-decoration:none">← Tornar al pressupost</a>'; document.body.classList.add('sense-panell'); }
  else posaTitol();
  if (p === 'informes') informes();
  if (p === 'partides') carregaPartides();
  if (innerWidth < 800) document.body.classList.add('sense-lateral');
}
document.querySelectorAll('.lat-peu [data-p]').forEach(b => b.onclick = () => pagina(b.dataset.p));
function togglePanell(v) { const amaga = v === undefined ? !document.body.classList.contains('sense-panell') : !v; document.body.classList.toggle('sense-panell', amaga); }
function posaTitol() { titol.textContent = P ? `Pressupost Nº ${P.numero}${P.client ? ' · ' + P.client : ''}` : 'Pressupost per veu'; }
async function informes() {
  const d = await api('/api/informes'), t = d.per_estat.reduce((a, e) => (a[e.estat] = e, a), {}), n = d.per_estat.reduce((a, e) => a + e.n, 0);
  const ok = (t.acceptat || {}).n || 0, dec = ok + ((t.rebutjat || {}).n || 0);
  kpis.innerHTML = [['Pressupostos', n], ['Import pressupostat', eur(d.per_estat.reduce((a, e) => a + (e.total || 0), 0))],
    ['Acceptats', `${ok} · ${eur((t.acceptat || {}).total || 0)}`], ['Taxa d\'acceptació', dec ? Math.round(ok / dec * 100) + ' %' : '—']]
    .map(([k, v]) => `<div class="card" style="padding:16px"><div class="mut pet">${k}</div><div style="font-size:22px;font-weight:600;margin-top:4px">${v}</div></div>`).join('');
  iCli.innerHTML = d.per_client.map(c => `<tr><td>${esc(c.client)}</td><td>${c.n}</td><td style="text-align:right">${eur(c.total)}</td><td>${c.acceptats}</td><td style="text-align:right">${eur(c.total_acceptat)}</td></tr>`).join('') || '<tr><td colspan=5 class="mut">Encara no hi ha dades</td></tr>';
  iMes.innerHTML = d.per_mes.map(m => `<tr><td>${esc(m.mes)}</td><td>${m.n}</td><td style="text-align:right">${eur(m.total)}</td><td>${m.acceptats}</td></tr>`).join('');
}

// ---------- missatges (estil xat) ----------
function msg(t, qui = 'ia', cls = '') {
  buit.style.display = 'none';
  const e = document.createElement('div'); e.className = `m ${qui} ${cls}`;
  if (qui === 'ia') e.innerHTML = '<div class="av"></div><div class="txt"></div>';
  (e.querySelector('.txt') || e).textContent = t; msgs.append(e); conv.scrollTop = 1e9; return e;
}
function buida() { msgs.innerHTML = ''; buit.style.display = ''; }
function estatBolaSet(c, t) { bola.className = 'bola ' + c; estatBola.textContent = t; }
const llum = (a, c) => { const e = document.getElementById('ll-' + a); if (e) e.className = c || ''; };

// ---------- llista de pressupostos (a l'esquerra, per client) ----------
async function carregaLlista() {
  const ps = await api('/api/pressupostos'), g = {};
  const f = (filtre.value || '').toLowerCase();
  ps.filter(p => !f || (p.client || '').toLowerCase().includes(f) || String(p.numero).includes(f)).forEach(p => (g[p.client || 'Sense client'] ??= []).push(p));
  llista.innerHTML = Object.entries(g).map(([c, l]) => `<h4>${esc(c)}</h4>` + l.map(p =>
    `<div class="it ${P && P.id === p.id ? 'act' : ''}" onclick="obre(${p.id})"><div class="txt"><b>Nº ${esc(p.numero)} · ${esc(p.obra || 'sense títol')}</b><small>${eur(p.total)} · ${esc(p.estat)}</small></div><button class="x" title="Esborrar" onclick="event.stopPropagation();esborraP(${p.id}, '${esc(p.numero)}')">🗑</button></div>`).join('')).join('')
    || '<p class="mut pet" style="padding:8px 10px">Encara no tens pressupostos.</p>';
  return ps;
}
async function obre(id) {
  pagina('xat');
  P = await api('/api/pressupostos/' + id); previes = new Set(); buida();
  const conv_ = await api(`/api/pressupostos/${id}/conversa`).catch(() => []);
  conv_.forEach(c => { msg(c.ordre, 'jo'); msg(c.resposta || (c.error ? 'Error: ' + c.error : 'Fet.'), 'ia', c.error ? 'error' : ''); });
  if (!conv_.length && (P.dades.capitols || []).length) msg(`Pressupost ${P.numero}${P.client ? ' de ' + P.client : ''}. Digues què vols afegir o canviar.`);
  pinta(P.dades, P.totals); avisos.innerHTML = ''; estatP.value = P.estat; enllacos(); posaTitol(); carregaLlista();
  togglePanell(innerWidth >= 1100 && (P.dades.capitols || []).some(c => c.linies.length) );
}
async function nouPressupost() {
  pagina('xat');
  P = await api('/api/pressupostos', {method: 'POST'}); previes = new Set(); buida();
  pinta(P.dades, P.totals); avisos.innerHTML = ''; estatP.value = 'esborrany'; enllacos(); posaTitol(); carregaLlista(); togglePanell(false); txt.focus();
}
const EXEMPLES = ["Per a Joan Garcia: 20 metres de cable 3x2,5", "Posa-hi 6 endolls Efapel blancs", "4 hores d'oficial i 4 d'ajudant", "Canviar una caldera, preu tancat 250 euros"];
exemples.innerHTML = EXEMPLES.map(e => `<button type="button">${esc(e)}</button>`).join('');
exemples.querySelectorAll('button').forEach(b => b.onclick = () => envia(b.textContent));
function enllacos() { pdfC.href = `/api/pressupostos/${P.id}/pdf/client`; pdfI.href = `/api/pressupostos/${P.id}/pdf/intern`; }
async function canviaEstat() { if (P) { P = await api('/api/pressupostos/' + P.id, {method: 'PATCH', body: {estat: estatP.value}}); carregaLlista(); } }
function setVista(v) { vista = v; vClient.classList.toggle('act', v === 'client'); vIntern.classList.toggle('act', v === 'intern'); if (P) pinta(P.dades, P.totals); }

// ---------- vista prèvia ----------
const preuL = (l, t) => l.sub != null ? Math.round(l.sub * (t.subcontracta || 1.15) * 100) / 100 : l.p;
function pinta(d, tot) {
  const t = d.tarifes || {}, intern = vista === 'intern', c = d.client || [];
  let files = '';
  d.capitols.forEach((cap, ci) => {
    const tc = (tot.capitols[ci] || {}).total;
    files += `<tr class="cap"><td colspan="${intern ? 3 : 1}">${esc(cap.nom)}</td><td style="text-align:right;white-space:nowrap">${eur(tc)}</td></tr>`;
    cap.linies.forEach(l => { const k = cap.nom + '|' + l.art, nou = !previes.has(k); previes.add(k);
      files += `<tr class="${nou ? 'nou-l' : ''}"><td>${esc(l.art)}${intern && l.sub != null ? ` <span class="xip">subcontracta ${eur(l.sub)} + 15 %</span>` : ''}${intern && l.font ? `<div class="mut pet">${esc(l.font)} · ${esc(l.ref || '')}${l.hores_ofi_u ? ` · ${l.hores_ofi_u} h/u` : ''}</div>` : ''}</td>
        <td style="text-align:right">${l.q}</td>${intern ? `<td style="text-align:right">${eur(preuL(l, t))}</td><td style="text-align:right">${eur(l.q * preuL(l, t))}</td>` : ''}</tr>`; });
  });
  if (tot.ma_obra) files += `<tr class="cap"><td colspan="${intern ? 3 : 1}">MÀ D'OBRA${intern ? ' · ' + esc(JSON.stringify(d.ma_obra)) : ''}</td><td style="text-align:right;white-space:nowrap">${eur(tot.ma_obra)}</td></tr>`;
  full.innerHTML = `<div style="display:flex;justify-content:space-between"><b style="font-size:16px">PRESSUPOST Nº ${esc(d.num)}${intern ? ' · DETALL INTERN' : ''}</b><span class="mut">${esc(d.data || '')}</span></div>
  <p style="margin:6px 0 0"><b>${esc(c[0] || 'Client per definir')}</b><br><span class="mut">${esc([c[1], c[2], d.telefons].filter(Boolean).join(' · '))}</span></p>
  ${d.titol ? `<p style="margin-top:14px"><b>${esc(d.titol)}</b></p>` : ''}
  ${files ? `<table style="margin-top:14px"><thead><tr><th>Article</th><th style="text-align:right">Quant.</th>${intern ? '<th style="text-align:right">Preu</th><th style="text-align:right">Import</th>' : ''}</tr></thead><tbody>${files}</tbody></table>` : '<p class="mut" style="text-align:center;margin:120px 0">Encara buit</p>'}
  <p style="text-align:right;font-size:15px;margin-top:18px"><b>Base imposable: ${eur(tot.base)}</b><br><span class="mut">IVA 21 %: ${eur(tot.iva)} · Total: ${eur(tot.total)}</span>
  ${intern && tot.comissio ? `<br><span class="mut pet">Inclou comissió de company: ${eur(tot.comissio)}</span>` : ''}</p>`;
}

// ---------- resposta en veu alta (navegador, sense serveis externs) ----------
parla.checked = localStorage.getItem('parla') === '1';
parla.onchange = () => localStorage.setItem('parla', parla.checked ? '1' : '0');
function diu(t) {
  if (!parla.checked || !t || !window.speechSynthesis) return;
  const u = new SpeechSynthesisUtterance(String(t).replace(/€/g, ' euros').slice(0, 400));
  const v = speechSynthesis.getVoices(); u.voice = v.find(x => /^ca/i.test(x.lang)) || v.find(x => /^es/i.test(x.lang)) || null;
  u.lang = u.voice ? u.voice.lang : 'ca-ES'; speechSynthesis.cancel(); speechSynthesis.speak(u);
}

// ---------- ordre -> agents (en directe) ----------
let pensant = null;
async function envia(ordre) {
  if (ocupat) return; if (!P) await nouPressupost();
  ocupat = true; env.disabled = true; msg(ordre, 'jo'); pensant = msg('Hi estic treballant', 'ia', 'pensant');
  estatBolaSet('pensa', 'Hi estic treballant...'); AG.forEach(a => llum(a));
  if (innerWidth >= 1100) togglePanell(true);
  try {
    const r = await fetch(`/api/pressupostos/${P.id}/ordre`, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ordre})});
    if (!r.ok) throw new Error((await r.json()).detail);
    const rd = r.body.getReader(), dec = new TextDecoder(); let buf = '';
    while (true) {
      const {value, done} = await rd.read(); if (done) break;
      buf += dec.decode(value, {stream: true}); let i;
      while ((i = buf.indexOf('\n\n')) >= 0) { const bloc = buf.slice(0, i); buf = buf.slice(i + 2);
        if (bloc.startsWith('data: ')) esdeveniment(JSON.parse(bloc.slice(6))); }
    }
  } catch (x) { respon('Hi ha hagut un problema: ' + x.message, true); estatBolaSet('', 'Error'); }
  ocupat = false; env.disabled = !txt.value.trim();
}
function respon(t, error) { if (pensant) { pensant.remove(); pensant = null; } msg(t, 'ia', error ? 'error' : ''); }
function esdeveniment(ev) {
  if (ev.tipus === 'pas') { llum(ev.agent, ev.estat); if (ev.estat === 'treballant') { estatBola.textContent = NOMS[ev.agent] + '...'; if (pensant) pensant.querySelector('.txt').textContent = NOMS[ev.agent]; } }
  if (ev.tipus === 'estat') { P.dades = ev.estat; P.totals = ev.totals; pinta(ev.estat, ev.totals); }
  if (ev.tipus === 'fi') {
    if (ev.error) { respon('Hi ha hagut un error: ' + ev.error, true); estatBolaSet('', 'Error'); return; }
    P.dades = ev.estat; P.totals = ev.totals; pinta(ev.estat, ev.totals); respon(ev.resposta); diu(ev.resposta);
    avisos.innerHTML = (ev.avisos || []).map(a => `<div class="avis">${esc(a)}</div>`).join('');
    estatBolaSet('', 'Llest'); P.client = (ev.estat.client || [])[0] || P.client; posaTitol(); carregaLlista();
  }
}
// caixa d'escriure: Enter envia, Maj+Enter fa salt de línia, creix sola
const ajusta = () => { txt.style.height = 'auto'; txt.style.height = Math.min(txt.scrollHeight, 200) + 'px'; env.disabled = ocupat || !txt.value.trim(); };
txt.oninput = ajusta;
txt.onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); f.requestSubmit(); } };
f.onsubmit = e => { e.preventDefault(); const t = txt.value.trim(); if (t && !ocupat) { txt.value = ''; ajusta(); envia(t); } };

// ---------- veu: es grava al navegador i es transcriu al servidor (Whisper local) ----------
let rec, trossos = [];
// Tria del micròfon: evita els virtuals (Steam, Virtual, Stereo Mix...) que no capten res
const VIRTUAL = /steam|virtual|stereo mix|mezcla est|cable output|voicemeeter|nvidia broadcast/i;
async function llistaMics() {
  if (!navigator.mediaDevices?.enumerateDevices) return [];
  const ds = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === 'audioinput' && d.deviceId !== 'communications');
  const guardat = localStorage.getItem('mic') || '';
  micSel.innerHTML = '<option value="">Micròfon per defecte</option>' + ds.filter(d => d.deviceId !== 'default').map((d, i) =>
    `<option value="${esc(d.deviceId)}">${esc(d.label || 'Micròfon ' + (i + 1))}</option>`).join('');
  if (guardat && ds.some(d => d.deviceId === guardat)) micSel.value = guardat;
  else { const def = ds.find(d => d.deviceId === 'default'); const bo = ds.find(d => d.label && !VIRTUAL.test(d.label) && d.deviceId !== 'default');
    if (def && VIRTUAL.test(def.label) && bo) { micSel.value = bo.deviceId; localStorage.setItem('mic', bo.deviceId); } }
  return ds;
}
micSel.onchange = () => localStorage.setItem('mic', micSel.value);
llistaMics(); navigator.mediaDevices?.addEventListener?.('devicechange', llistaMics);
mic.onclick = async () => {
  if (rec && rec.state === 'recording') { rec.stop(); return; }
  if (!navigator.mediaDevices || !window.MediaRecorder) {
    msg(location.hostname === 'localhost' || location.hostname === '127.0.0.1'
      ? 'Aquest navegador no deixa gravar. Prova amb Chrome o Edge.'
      : `El micròfon només funciona si obres l'app com a http://localhost:${location.port || 80} en aquest mateix ordinador (o amb https). Des d'una adreça com ${location.host} el navegador el bloqueja.`, 'ia', 'error');
    return;
  }
  let s;
  try { s = await navigator.mediaDevices.getUserMedia({audio: micSel.value ? {deviceId: {exact: micSel.value}} : true}); llistaMics(); }
  catch (x) { msg(x.name === 'NotAllowedError' ? 'El navegador no té permís per fer servir el micròfon. Clica el cadenat de la barra d\'adreces, posa Micròfon: Permetre i torna-ho a provar.'
      : x.name === 'NotFoundError' ? 'No trobo cap micròfon connectat a l\'ordinador.' : 'No puc fer servir el micròfon: ' + x.message, 'ia', 'error'); return; }
  const ctx = new AudioContext(), an = ctx.createAnalyser(); ctx.createMediaStreamSource(s).connect(an); const buf = new Uint8Array(an.fftSize);
  rec = new MediaRecorder(s); trossos = []; const t0 = Date.now(); let maxNivell = 0;
  rec.ondataavailable = e => { if (e.data.size) trossos.push(e.data); };
  rec.onstop = async () => {
    s.getTracks().forEach(t => t.stop()); ctx.close(); mic.classList.remove('on'); mic.textContent = '🎙';
    if (Date.now() - t0 < 700) { estatBolaSet('', 'Massa curt: prem, parla i torna a prémer per acabar'); return; }
    if (maxNivell < 4) { msg(`No he sentit res pel micròfon «${micSel.selectedOptions[0]?.text || 'per defecte'}». Tria un altre micròfon a la llista de sota (per exemple, els auriculars) i torna-ho a provar.`, 'ia', 'error'); estatBolaSet('', 'No he sentit res'); return; }
    estatBolaSet('pensa', 'Passant la veu a text...'); txt.placeholder = 'Passant la veu a text...';
    const fd = new FormData(); fd.append('audio', new Blob(trossos, {type: rec.mimeType || 'audio/webm'}), 'veu.webm');
    try { const r = await fetch('/api/veu', {method: 'POST', body: fd}); const d = await r.json().catch(() => ({detail: 'Error ' + r.status}));
      if (!r.ok) throw new Error(d.detail || 'Error ' + r.status);
      if (d.text && d.text.trim()) envia(d.text.trim()); else { msg('No he entès res del que has dit. Parla una mica més a prop del micròfon i torna-ho a provar.', 'ia', 'error'); estatBolaSet('', 'No t\'he sentit bé'); } }
    catch (x) { msg('La veu no ha funcionat: ' + x.message + '. Mentrestant, pots escriure-ho.', 'ia', 'error'); estatBolaSet('', 'Error de veu'); }
    txt.placeholder = 'Explica la feina...';
  };
  rec.start(250); mic.classList.add('on'); mic.textContent = '■'; estatBolaSet('escolta', 'T\'escolto... prem ■ quan acabis');
  (function nivell() { if (rec.state !== 'recording') { bola.style.setProperty('--nivell', 1); return; }
    an.getByteTimeDomainData(buf); let m = 0; for (const v of buf) m = Math.max(m, Math.abs(v - 128)); maxNivell = Math.max(maxNivell, m);
    bola.style.setProperty('--nivell', 1 + m / 160); requestAnimationFrame(nivell); })();
};

// ---------- catàleg ----------
let tC; cq.oninput = () => { clearTimeout(tC); tC = setTimeout(async () => {
  if (cq.value.trim().length < 2) { cres.innerHTML = ''; return; }
  const d = await api('/api/cerca?n=30&q=' + encodeURIComponent(cq.value));
  cres.innerHTML = d.resultats.map(r => `<tr><td>${esc(r.descripcio)}<div class="mut pet">${esc(r.categoria || '')}</div></td><td class="pet">${esc(r.ref || r.codi)}</td><td><span class="xip">${esc(r.font)}</span></td><td style="text-align:right;white-space:nowrap">${eur(r.pvp)}</td></tr>`).join('') || '<tr><td colspan=4 class="mut">Sense resultats</td></tr>';
}, 200); };
api('/api/fonts').then(f => cfonts.textContent = f.map(x => `${x.nom}: ${x.n.toLocaleString('ca-ES')}`).join(' · '));
carregaLlista().then(ps => { if (ps.length) obre(ps[0].id); else nouPressupost(); });

// ---------- partides pròpies ----------
let PARTS = [], PE = null;
async function carregaPartides() { PARTS = await api('/api/partides');
  tPart.innerHTML = PARTS.map(p => `<tr style="cursor:pointer" onclick="editaPartida(${p.id})"><td><b>${esc(p.nom)}</b><div class="mut pet">${p.components.length} materials · ${p.hores_oficial || 0} h oficial · ${p.hores_ajudant || 0} h ajudant</div></td><td style="text-align:right;white-space:nowrap">${eur(p.preu)} / ${esc(p.unitat)}</td></tr>`).join('')
    || '<tr><td colspan=2 class="mut">Encara no n\'has creat cap.</td></tr>'; }
function editaPartida(id) {
  PE = id ? JSON.parse(JSON.stringify(PARTS.find(p => p.id === id))) : {nom: '', unitat: 'ud', components: [], hores_oficial: 0, hores_ajudant: 0, notes: ''};
  pintaPE();
}
function pintaPE() {
  const mat = PE.components.reduce((a, c) => a + c.q * c.p, 0);
  edPart.innerHTML = `<div style="display:grid;grid-template-columns:2fr 1fr;gap:0 12px"><div><label>Nom</label><input id="peNom" value="${esc(PE.nom)}" placeholder="PUNT DE LLUM COMPLET"></div><div><label>Unitat</label><select id="peUni">${['ud', 'm', 'm2', 'h'].map(u => `<option ${u === PE.unitat ? 'selected' : ''}>${u}</option>`).join('')}</select></div>
   <div><label>Hores d'oficial per unitat</label><input id="peHo" type="number" step="0.05" value="${PE.hores_oficial || 0}"></div><div><label>Hores d'ajudant per unitat</label><input id="peHa" type="number" step="0.05" value="${PE.hores_ajudant || 0}"></div></div>
   <label>Materials</label><table><tbody>${PE.components.map((c, i) => `<tr><td class="pet">${esc(c.art)}</td><td style="width:80px"><input type="number" step="0.1" value="${c.q}" onchange="PE.components[${i}].q=+this.value;pintaPE()" style="padding:5px 8px"></td><td style="text-align:right;white-space:nowrap" class="pet">${eur(c.p)}</td><td><a href="#" onclick="PE.components.splice(${i},1);pintaPE();return false">✕</a></td></tr>`).join('') || '<tr><td class="mut pet">Afegeix materials amb el cercador</td></tr>'}</tbody></table>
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
  if (!confirm(`Segur que vols esborrar el pressupost ${num}? No es pot desfer.`)) return;
  await api('/api/pressupostos/' + id, {method: 'DELETE'}); toast(`Pressupost ${num} esborrat`);
  const ps = await carregaLlista();
  if (P && P.id === id) { P = null; if (ps.length) obre(ps[0].id); else nouPressupost(); }
}
