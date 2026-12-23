// Seguiment: pressupostos enviats que esperen resposta, amb el recordatori ja redactat (l'envia l'instal·lador; l'app no envia res sola).
Object.assign(TEXTOS.ca, {sg_ban: '{n} pressupostos esperen resposta: prepara els recordatoris', sg_ban1: '1 pressupost espera resposta: prepara el recordatori', sg_t: 'Recordatoris per enviar',
  sg_fa: 'enviat fa {d} dies', sg_cp: 'Copia', sg_wa: 'WhatsApp', sg_fet: 'Ja l\'he trucat', sg_copiat: 'Missatge copiat', sg_cap: 'Cap pressupost espera resposta.'});
Object.assign(TEXTOS.es, {sg_ban: '{n} presupuestos esperan respuesta: prepara los recordatorios', sg_ban1: '1 presupuesto espera respuesta: prepara el recordatorio', sg_t: 'Recordatorios para enviar',
  sg_fa: 'enviado hace {d} días', sg_cp: 'Copiar', sg_wa: 'WhatsApp', sg_fet: 'Ya le he llamado', sg_copiat: 'Mensaje copiado', sg_cap: 'Ningún presupuesto espera respuesta.'});
Object.assign(TEXTOS.en, {sg_ban: '{n} quotes are waiting for an answer: prepare the reminders', sg_ban1: '1 quote is waiting for an answer: prepare the reminder', sg_t: 'Reminders to send',
  sg_fa: 'sent {d} days ago', sg_cp: 'Copy', sg_wa: 'WhatsApp', sg_fet: 'Already called', sg_copiat: 'Message copied', sg_cap: 'No quotes are waiting.'});
const _pintaIniciSg = pintaInici;
pintaInici = async function (ps) {
  await _pintaIniciSg(ps);
  const n = (ps || []).filter(p => p.estat === 'entregat' && dies(p.actualitzat) >= 7).length;
  const cap = document.querySelector('#inici .tb-cap');
  if (n && cap && esProp2()) cap.insertAdjacentHTML('afterend', `<button type="button" class="sg-ban" onclick="obreSeguiment()">${ic('phone')}<span>${esc(n === 1 ? t('sg_ban1') : t('sg_ban', {n}))}</span></button>`);
};
async function obreSeguiment() {
  const r = await api(`/api/seguiment?idioma=${IDIOMA}`);
  let m = document.getElementById('comModal');
  if (!m) { m = document.createElement('div'); m.id = 'comModal'; m.className = 'com-fons'; document.body.appendChild(m); m.onclick = e => { if (e.target === m) m.remove(); }; }
  m.innerHTML = `<div class="com-caixa"><div class="com-cap"><h3>${esc(t('sg_t'))}</h3><button class="b" onclick="comModal.remove()" aria-label="x">✕</button></div>
    <div class="com-cos">${r.pressupostos.map(p => `<div class="sg-p" id="sg${p.id}"><div class="sg-c"><b>${esc(p.client || '—')}</b><small>${esc(p.numero)} · ${esc(p.obra || '')} · ${eur(p.total || 0)} · ${esc(t('sg_fa', {d: p.dies}))}</small></div>
      <textarea rows="3">${esc(p.text)}</textarea>
      <div class="sg-acc"><button class="b" onclick="sgCopia(${p.id})">${ic('copy')}<span>${esc(t('sg_cp'))}</span></button>
      <button class="b ple" onclick="sgWa(${p.id}, '${esc(p.telefon)}')">${ic('send')}<span>${esc(t('sg_wa'))}</span></button>
      <button class="b" onclick="sgFet(${p.id})">${ic('check')}<span>${esc(t('sg_fet'))}</span></button></div></div>`).join('') || `<p class="mut">${esc(t('sg_cap'))}</p>`}</div></div>`;
}
const sgText = id => document.querySelector(`#sg${id} textarea`).value;
async function sgCopia(id) { try { await navigator.clipboard.writeText(sgText(id)); } catch (x) { const a = document.querySelector(`#sg${id} textarea`); a.select(); document.execCommand('copy'); } toast(t('sg_copiat')); }
function sgWa(id, tel) { const n = (tel || '').replace(/^\+?34/, ''); window.open(`https://wa.me/${n ? '34' + n : ''}?text=${encodeURIComponent(sgText(id))}`, '_blank', 'noopener'); }
async function sgFet(id) { await api(`/api/seguiment/${id}/fet`, {method: 'POST'}); document.getElementById('sg' + id).remove(); if (typeof carregaLlista === 'function') carregaLlista(); }
