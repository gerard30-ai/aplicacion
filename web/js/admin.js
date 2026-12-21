let AGENTS = [], exActual = null, agSel = null;
document.querySelectorAll('aside button').forEach(b => b.onclick = () => {
  document.querySelectorAll('aside button').forEach(x => x.classList.toggle('act', x === b));
  document.querySelectorAll('.sec').forEach(s => s.classList.toggle('act', s.id === 's-' + b.dataset.s));
  ({usuaris: carregaU, monitor: carregaM, contactes: carregaC, sistema: carregaS})[b.dataset.s]();
});
// ---- usuaris ----
async function carregaU() {
  const us = await api('/api/admin/usuaris');
  tu.innerHTML = us.map(u => `<tr><td><b>${esc(u.empresa || u.nom || '—')}</b><div class="mut pet">${esc(u.email)}</div></td><td><span class="xip">${u.rol}</span></td>
   <td>${u.configurat ? '<span class="xip fet">sí</span>' : '<span class="xip">pendent</span>'}</td><td>${u.pressupostos}</td><td>${u.execucions}</td><td class="pet mut">${esc(u.ultim_acces || 'mai')}</td>
   <td style="white-space:nowrap"><button class="btn sec pet" onclick="veuCfg(${u.id},'${esc(u.empresa || u.email)}')">Configuració</button> <button class="btn sec pet" onclick="resta(${u.id},'${esc(u.email)}')">Nova contrasenya</button> <button class="btn sec pet" onclick="actiu(${u.id},${u.actiu ? 0 : 1})">${u.actiu ? 'Desactivar' : 'Activar'}</button></td></tr>`).join('');
  filtreU.innerHTML = '<option value="">Tots els clients</option>' + us.map(u => `<option value="${u.id}">${esc(u.empresa || u.email)}</option>`).join('');
}
function mostraCred(email, pw) { cred.innerHTML = `<div class="card apareix" style="margin-top:16px;border-color:var(--ok)"><b>Contrasenya provisional</b> (copia-la ara, no es tornarà a mostrar). En entrar per primer cop, l'app li demanarà que posi la seva.<pre>Adreça: ${location.origin}/login\nCorreu: ${esc(email)}\nContrasenya: ${esc(pw)}</pre><button class="btn sec pet" onclick="navigator.clipboard.writeText(this.previousElementSibling.textContent);toast('Copiat')">Copiar</button></div>`; }
fu.onsubmit = async e => { e.preventDefault(); try { const d = await api('/api/admin/usuaris', {method: 'POST', body: Object.fromEntries(new FormData(fu))}); mostraCred(d.email, d.contrasenya); fu.reset(); carregaU(); } catch (x) { toast(x.message); } };
async function resta(id, email) { if (!confirm(`Generar una contrasenya nova per a ${email}?`)) return; const d = await api(`/api/admin/usuaris/${id}/restableix`, {method: 'POST'}); mostraCred(email, d.contrasenya); }
async function actiu(id, v) { try { await api(`/api/admin/usuaris/${id}/actiu`, {method: 'POST', body: {actiu: v}}); carregaU(); } catch (x) { toast(x.message); } }
// ---- monitor ----
function dibuixa() {
  const n = AGENTS.length;
  cercle.querySelectorAll('.ag').forEach(e => e.remove());
  AGENTS.forEach((a, i) => { const ang = -Math.PI / 2 + i * 2 * Math.PI / n, e = document.createElement('div');
    e.className = 'ag'; e.id = 'ag-' + a.id; e.style.left = (50 + 38 * Math.cos(ang)) + '%'; e.style.top = (50 + 38 * Math.sin(ang)) + '%';
    e.innerHTML = `<div>${esc(a.nom)}<small id="t-${a.id}"></small></div>`; e.title = a.desc; e.onclick = () => selAg(a.id); cercle.append(e); });
}
function estatAg(id, estat, txt) { const e = document.getElementById('ag-' + id); if (!e) return; e.className = 'ag ' + (estat || '') + (agSel === id ? ' sel' : ''); document.getElementById('t-' + id).textContent = txt || ''; }
async function carregaM() {
  if (!AGENTS.length) { AGENTS = (await api('/api/admin/agents')).agents; dibuixa(); }
  const [ex, st] = await Promise.all([api('/api/admin/execucions' + (filtreU.value ? '?usuari=' + filtreU.value : '')), api('/api/admin/estadistiques')]);
  tex.innerHTML = ex.map(e => `<tr class="clic" onclick="obre(${e.id})"><td>${e.id}</td><td class="pet">${esc(e.empresa || e.email || '')}</td><td class="pet">${esc((e.ordre || '').slice(0, 60))}</td><td><span class="xip ${e.estat}">${e.estat.replace('_', ' ')}</span></td><td class="pet">${e.segons} s</td></tr>`).join('') || '<tr><td colspan=5 class="mut">Encara no hi ha execucions</td></tr>';
  tstats.innerHTML = AGENTS.map(a => { const s = st.find(x => x.agent === a.id) || {}; return `<tr><td>${esc(a.nom)}</td><td>${s.total || 0}</td><td class="${s.errors ? 'err' : ''}">${s.errors || 0}</td><td>${s.mitjana_s ?? '—'} s</td></tr>`; }).join('');
}
filtreU.onchange = carregaM;
async function obre(id) {
  exActual = await api('/api/admin/execucions/' + id); exSel.innerHTML = `Execució #${id}<br><span class="xip ${exActual.estat}">${exActual.estat}</span>`;
  AGENTS.forEach(a => { const p = exActual.passos.find(x => x.agent === a.id); estatAg(a.id, p ? p.estat : '', p ? p.segons + ' s' : 'no executat'); });
  logs.innerHTML = exActual.logs.map(l => `<div class="log ${l.nivell}">${esc(l.moment.slice(11, 23))} · ${esc(l.agent)} · ${esc(l.missatge)}</div>`).join('') || 'Sense logs';
  if (exActual.error) logs.innerHTML = `<p class="err"><b>Error:</b> ${esc(exActual.error)}</p>` + logs.innerHTML;
  if (agSel) selAg(agSel);
}
function selAg(id) {
  agSel = id; AGENTS.forEach(a => document.getElementById('ag-' + a.id).classList.toggle('sel', a.id === id));
  const a = AGENTS.find(x => x.id === id), p = exActual && exActual.passos.find(x => x.agent === id);
  detAg.innerHTML = `<h3>${esc(a.nom)}</h3><p class="mut pet">${esc(a.desc)}</p>` + (!exActual ? '<p class="mut pet">Selecciona una execució per veure\'n el detall.</p>' : !p ? '<p class="mut pet">Aquest agent no s\'ha arribat a executar.</p>' :
    `<p><span class="xip ${p.estat}">${p.estat}</span> · ${p.segons} s · inici ${esc(p.inici.slice(11, 23))}</p>${p.error ? `<p class="err"><b>Fallada:</b></p><pre class="err">${esc(p.error)}</pre>` : ''}
     <details><summary class="pet">Entrada</summary><pre>${esc(fmt(p.entrada))}</pre></details><details><summary class="pet">Sortida</summary><pre>${esc(fmt(p.sortida))}</pre></details>`);
}
const fmt = s => { try { return JSON.stringify(JSON.parse(s), null, 2); } catch { return s || ''; } };
// temps real
const es = new EventSource('/api/admin/directe');
es.onmessage = m => { const ev = JSON.parse(m.data);
  if (ev.tipus === 'pas') { if (!exActual || exActual.id !== ev.execucio) { exActual = {id: ev.execucio, passos: [], logs: []}; AGENTS.forEach(a => estatAg(a.id, '', '')); exSel.innerHTML = `Execució #${ev.execucio}<br><span class="xip en_curs">en curs</span>`; }
    estatAg(ev.agent, ev.estat, ev.estat === 'fet' ? ev.segons + ' s' : ev.estat === 'error' ? 'error' : 'treballant…'); bolaM.className = 'bola ' + (ev.estat === 'treballant' ? 'pensa' : ''); }
  if (ev.tipus === 'execucio' && ev.estat !== 'en_curs') { bolaM.className = 'bola'; setTimeout(() => { carregaM(); obre(ev.id); }, 300); } };
// ---- contactes / sistema ----
async function carregaC() { const c = await api('/api/admin/contactes');
  tc.innerHTML = c.map(x => `<tr><td class="pet mut">${esc(x.creat)}</td><td>${esc(x.nom)}</td><td>${esc(x.empresa)}</td><td class="pet"><a href="mailto:${esc(x.email)}">${esc(x.email)}</a><br>${esc(x.telefon)}</td><td class="pet">${esc(x.missatge)}</td></tr>`).join('') || '<tr><td colspan=5 class="mut">Cap missatge</td></tr>'; }
async function carregaS() { const d = await api('/api/admin/agents'), f = await api('/api/fonts'), m = d.model;
  sis.innerHTML = `<h3>Model d'IA</h3><p>${m.ok ? '<span class="xip fet">en marxa</span>' : '<span class="xip error">no disponible</span>'} ${esc(m.proveidor)} · ${esc(m.model)}</p>${m.error ? `<p class="mut pet">${esc(m.error)}</p>` : ''}
   <h3 style="margin-top:20px">Veu (Whisper local)</h3><p>${d.veu ? '<span class="xip fet">instal·lada</span>' : '<span class="xip">no instal·lada</span> <span class="mut pet">pip install faster-whisper</span>'}</p>
   <h3 style="margin-top:20px">Catàlegs (RAG propi)</h3><table>${f.map(x => `<tr><td>${esc(x.nom)}</td><td>${x.n.toLocaleString('ca-ES')} articles</td><td class="mut pet">${esc(x.actualitzat)}</td></tr>`).join('')}</table>`; }
carregaU();

// ---- configuració d'un client ----
let cfgU = null;
async function veuCfg(id, nom) { cfgU = id; cfgTitol.textContent = 'Configuració · ' + nom;
  cfgTxt.value = JSON.stringify(await api(`/api/admin/usuaris/${id}/configuracio`), null, 2);
  document.querySelectorAll('.sec').forEach(s => s.classList.toggle('act', s.id === 's-cfg')); }
async function desaCfg() { try { await api(`/api/admin/usuaris/${cfgU}/configuracio`, {method: 'PUT', body: JSON.parse(cfgTxt.value)}); toast('Desat'); } catch (x) { toast(x.message); } }
// ---- proveïdors nous ----
fTarifa.onchange = async () => { const fd = new FormData(); fd.append('fitxer', fTarifa.files[0]);
  const r = await fetch('/api/admin/fonts/puja', {method: 'POST', body: fd}); const d = await r.json(); if (!r.ok) { toast(d.detail); return; }
  const op = '<option value="">—</option>' + d.columnes.map(c => `<option>${esc(c)}</option>`).join('');
  const camp = (k, t) => `<div><label>${t}</label><select data-k="${k}">${op}</select></div>`;
  mapa.innerHTML = `<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:0 12px;margin-top:10px"><div><label>Nom del proveïdor</label><input id="fNom" value="${esc(d.fitxer.replace(/\.[^.]+$/, ''))}"></div>
   <div><label>Prioritat (1 normal, 3 preferent)</label><input id="fPrio" type="number" value="1"></div><div></div>
   ${camp('descripcio', 'Descripció *')}${camp('pvp', 'Preu (PVP) *')}${camp('ref', 'Referència')}${camp('codi', 'Codi')}${camp('categoria', 'Família / categoria')}${camp('unitat', 'Unitat')}</div>
   <pre>${esc(JSON.stringify(d.mostra.slice(0, 3), null, 1))}</pre><button class="btn" id="fOk">Afegir al cercador</button>`;
  fOk.onclick = async () => { const col = {}; mapa.querySelectorAll('select').forEach(s => col[s.dataset.k] = s.value);
    try { const x = await api('/api/admin/fonts/afegeix', {method: 'POST', body: {fitxer: d.fitxer, nom: fNom.value, prioritat: fPrio.value, columnes: col}});
      toast(x.missatge, 5000); setTimeout(carregaS, 6000); } catch (e) { toast(e.message); } }; };
