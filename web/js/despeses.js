// Tiquets i despeses d'una obra: foto del tiquet + import. Es veu al detall intern què s'ha gastat de veritat.
Object.assign(TEXTOS.ca, {dp_m: 'Tiquets i despeses', dp_t: 'Tiquets d\'aquesta feina', dp_foto: 'Foto del tiquet', dp_imp: 'Import (€)', dp_conc: 'Què és', dp_prov: 'On (magatzem)', dp_afeg: 'Afegeix el tiquet',
  dp_cap: 'Encara no hi ha cap tiquet.', dp_tot: 'Total gastat', dp_desat: 'Tiquet desat', dp_esb: 'Esborrar aquest tiquet?', i_desp: 'Gastat en tiquets: {r} (material previst: {p})'});
Object.assign(TEXTOS.es, {dp_m: 'Tiques y gastos', dp_t: 'Tiques de este trabajo', dp_foto: 'Foto del tique', dp_imp: 'Importe (€)', dp_conc: 'Qué es', dp_prov: 'Dónde (almacén)', dp_afeg: 'Añadir el tique',
  dp_cap: 'Aún no hay ningún tique.', dp_tot: 'Total gastado', dp_desat: 'Tique guardado', dp_esb: '¿Borrar este tique?', i_desp: 'Gastado en tiques: {r} (material previsto: {p})'});
Object.assign(TEXTOS.en, {dp_m: 'Receipts and expenses', dp_t: 'Receipts for this job', dp_foto: 'Receipt photo', dp_imp: 'Amount (€)', dp_conc: 'What', dp_prov: 'Where (supplier)', dp_afeg: 'Add receipt',
  dp_cap: 'No receipts yet.', dp_tot: 'Total spent', dp_desat: 'Receipt saved', dp_esb: 'Delete this receipt?', i_desp: 'Spent on receipts: {r} (planned material: {p})'});
async function obreDespeses() {
  if (!P) return; const pid = P.id; const r = await api('/api/despeses?pressupost_id=' + pid);
  let m = document.getElementById('comModal');
  if (!m) { m = document.createElement('div'); m.id = 'comModal'; m.className = 'com-fons'; document.body.appendChild(m); m.onclick = e => { if (e.target === m) m.remove(); }; }
  m.innerHTML = `<div class="com-caixa"><div class="com-cap"><h3>${esc(t('dp_t'))}</h3><button class="b" onclick="comModal.remove()" aria-label="x">✕</button></div><div class="com-cos">
    <div class="dp-form"><label class="b vora dp-foto">${ic('camera')}<span id="dpFn">${esc(t('dp_foto'))}</span><input id="dpF" type="file" accept="image/*" capture="environment" hidden onchange="dpFn.textContent=this.files[0]?this.files[0].name:t('dp_foto')"></label>
      <label>${esc(t('dp_imp'))}<input id="dpI" inputmode="decimal" placeholder="0,00"></label><label>${esc(t('dp_conc'))}<input id="dpC"></label><label>${esc(t('dp_prov'))}<input id="dpP"></label>
      <button class="b ple" id="dpOk">${ic('plus')}<span>${esc(t('dp_afeg'))}</span></button></div>
    ${r.despeses.map(x => `<div class="cl-l"><span><b>${esc(x.concepte || x.proveidor || '—')}</b><small>${dmyD(x.data)}${x.proveidor && x.concepte ? ' · ' + esc(x.proveidor) : ''}${x.foto ? ` · <a href="/api/despeses/${x.id}/foto" target="_blank">${esc(t('dp_foto'))}</a>` : ''}</small></span><span>${eur(x.import)}${esProp2() ? ` <button class="b ico perill" onclick="dpEsb(${x.id})" aria-label="x">${ic('trash')}</button>` : ''}</span></div>`).join('') || `<p class="mut">${esc(t('dp_cap'))}</p>`}
    ${r.despeses.length ? `<p class="dp-tot">${esc(t('dp_tot'))}: <b>${eur(r.total)}</b></p>` : ''}</div></div>`;
  dpOk.onclick = async () => {
    const fd = new FormData(); fd.append('import', dpI.value || '0'); fd.append('concepte', dpC.value); fd.append('proveidor', dpP.value); fd.append('pressupost_id', String(pid));
    if (dpF.files[0]) fd.append('foto', dpF.files[0]);
    const rs = await fetch('/api/despeses', {method: 'POST', body: fd, credentials: 'same-origin'});
    if (!rs.ok) { let e = ''; try { e = (await rs.json()).detail; } catch (x) {} toast(e || 'Error'); return; }
    toast(t('dp_desat')); obreDespeses();
  };
}
const dmyD = s => (s || '').slice(0, 10).split('-').reverse().join('/');
async function dpEsb(id) { if (!confirm(t('dp_esb'))) return; await api('/api/despeses/' + id, {method: 'DELETE'}); obreDespeses(); }
