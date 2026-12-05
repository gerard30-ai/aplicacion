const AG = ['interpret', 'cercador', 'calculista', 'redactor', 'revisor', 'maquetador'];
const NOMS = {interpret: 'Entenent l\'ordre', cercador: 'Buscant al catàleg', calculista: 'Calculant', redactor: 'Redactant', revisor: 'Revisant', maquetador: 'Fent el PDF'};
let P = null, vista = 'client', ocupat = false, previes = new Set();
llums.innerHTML = AG.map(a => `<span id="ll-${a}" title="${a}"></span>`).join('');
api('/api/jo').then(u => qui.textContent = u.empresa || u.email).catch(() => location.href = '/login');
document.querySelectorAll('nav .pestanyes button').forEach(b => b.onclick = () => {
  document.querySelectorAll('nav .pestanyes button').forEach(x => x.classList.toggle('act', x === b));
  document.getElementById('p-xat').style.display = b.dataset.p === 'xat' ? '' : 'none';
  document.getElementById('p-cataleg').style.display = b.dataset.p === 'cataleg' ? 'grid' : 'none';
});
function msg(t, qui = 'ia') { const e = document.createElement('div'); e.className = 'm ' + qui; e.textContent = t; msgs.append(e); msgs.scrollTop = 1e9; return e; }
function estatBolaSet(c, t) { bola.className = 'bola ' + c; estatBola.textContent = t; }
const llum = (a, c) => { const e = document.getElementById('ll-' + a); if (e) e.className = c || ''; };

// ---------- llista de pressupostos per client ----------
async function carregaLlista() {
  const ps = await api('/api/pressupostos'), g = {};
  ps.forEach(p => (g[p.client || 'Sense client'] ??= []).push(p));
  llista.innerHTML = Object.entries(g).map(([c, l]) => `<h4>${esc(c)}</h4>` + l.map(p =>
    `<div class="it ${P && P.id === p.id ? 'act' : ''}" onclick="obre(${p.id})">${esc(p.numero)} · ${esc(p.obra || 'sense títol')}<small>${eur(p.total)} · ${esc(p.estat)}</small></div>`).join('')).join('')
    || '<p class="mut pet" style="padding:8px">Encara no tens pressupostos.</p>';
  return ps;
}
async function obre(id) {
  P = await api('/api/pressupostos/' + id); previes = new Set();
  msgs.innerHTML = ''; msg(`Pressupost ${P.numero}${P.client ? ' de ' + P.client : ''}. Digues què vols afegir o canviar.`);
  pinta(P.dades, P.totals); avisos.innerHTML = ''; estatP.value = P.estat; enllacos(); carregaLlista();
}
async function nouPressupost() {
  P = await api('/api/pressupostos', {method: 'POST'}); previes = new Set(); msgs.innerHTML = '';
  msg(`Pressupost nou, número ${P.numero}. Explica'm l'obra: client, què cal fer, materials i hores.\nExemple: «Per a Marta Puig: 20 metres de cable 3x2,5, 6 endolls Efapel blancs i 4 hores d'oficial».`);
  pinta(P.dades, P.totals); avisos.innerHTML = ''; estatP.value = 'esborrany'; enllacos(); carregaLlista(); txt.focus();
}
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
      files += `<tr class="${nou ? 'nou' : ''}"><td>${esc(l.art)}${intern && l.sub != null ? ` <span class="xip">subcontracta ${eur(l.sub)} + 15 %</span>` : ''}${intern && l.font ? `<div class="mut pet">${esc(l.font)} · ${esc(l.ref || '')}${l.hores_ofi_u ? ` · ${l.hores_ofi_u} h/u` : ''}</div>` : ''}</td>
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

// ---------- ordre -> agents (en directe) ----------
async function envia(ordre) {
  if (ocupat) return; if (!P) await nouPressupost();
  ocupat = true; msg(ordre, 'jo'); estatBolaSet('pensa', 'Els agents hi treballen...'); AG.forEach(a => llum(a));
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
  } catch (x) { msg(x.message); estatBolaSet('', 'Error'); }
  ocupat = false;
}
function esdeveniment(ev) {
  if (ev.tipus === 'pas') { llum(ev.agent, ev.estat); if (ev.estat === 'treballant') estatBola.textContent = NOMS[ev.agent] + '...'; }
  if (ev.tipus === 'estat') { P.dades = ev.estat; P.totals = ev.totals; pinta(ev.estat, ev.totals); }
  if (ev.tipus === 'fi') {
    if (ev.error) { msg('Hi ha hagut un error: ' + ev.error); estatBolaSet('', 'Error'); return; }
    P.dades = ev.estat; P.totals = ev.totals; pinta(ev.estat, ev.totals); msg(ev.resposta);
    avisos.innerHTML = (ev.avisos || []).map(a => `<div class="avis">${esc(a)}</div>`).join('');
    estatBolaSet('', 'Llest. Pots afegir o canviar coses.'); carregaLlista();
  }
}
f.onsubmit = e => { e.preventDefault(); const t = txt.value.trim(); if (t) { txt.value = ''; envia(t); } };

// ---------- veu: es grava al navegador i es transcriu al servidor (Whisper local) ----------
let rec, trossos = [];
mic.onclick = async () => {
  if (rec && rec.state === 'recording') { rec.stop(); return; }
  try {
    const s = await navigator.mediaDevices.getUserMedia({audio: true});
    const ctx = new AudioContext(), an = ctx.createAnalyser(); ctx.createMediaStreamSource(s).connect(an); const buf = new Uint8Array(an.fftSize);
    rec = new MediaRecorder(s); trossos = [];
    rec.ondataavailable = e => trossos.push(e.data);
    rec.onstop = async () => { s.getTracks().forEach(t => t.stop()); ctx.close(); mic.classList.remove('on'); estatBolaSet('pensa', 'Transcrivint...');
      const fd = new FormData(); fd.append('audio', new Blob(trossos, {type: rec.mimeType}), 'veu.webm');
      try { const r = await fetch('/api/veu', {method: 'POST', body: fd}); const d = await r.json(); if (!r.ok) throw new Error(d.detail);
        if (d.text) envia(d.text); else estatBolaSet('', 'No t\'he sentit bé, torna-ho a provar'); }
      catch (x) { msg(x.message); estatBolaSet('', 'Escriu l\'ordre mentre no hi hagi veu'); } };
    rec.start(); mic.classList.add('on'); estatBolaSet('escolta', 'T\'escolto... prem un altre cop per acabar');
    (function nivell() { if (rec.state !== 'recording') { bola.style.setProperty('--nivell', 1); return; }
      an.getByteTimeDomainData(buf); let m = 0; for (const v of buf) m = Math.max(m, Math.abs(v - 128));
      bola.style.setProperty('--nivell', 1 + m / 160); requestAnimationFrame(nivell); })();
  } catch (x) { msg('No puc fer servir el micròfon: ' + x.message); }
};

// ---------- catàleg ----------
let tC; cq.oninput = () => { clearTimeout(tC); tC = setTimeout(async () => {
  if (cq.value.trim().length < 2) { cres.innerHTML = ''; return; }
  const d = await api('/api/cerca?n=30&q=' + encodeURIComponent(cq.value));
  cres.innerHTML = d.resultats.map(r => `<tr><td>${esc(r.descripcio)}<div class="mut pet">${esc(r.categoria || '')}</div></td><td class="pet">${esc(r.ref || r.codi)}</td><td><span class="xip">${esc(r.font)}</span></td><td style="text-align:right;white-space:nowrap">${eur(r.pvp)}</td></tr>`).join('') || '<tr><td colspan=4 class="mut">Sense resultats</td></tr>';
}, 200); };
api('/api/fonts').then(f => cfonts.textContent = f.map(x => `${x.nom}: ${x.n.toLocaleString('ca-ES')}`).join(' · '));
carregaLlista().then(ps => { if (ps.length) obre(ps[0].id); else nouPressupost(); });
