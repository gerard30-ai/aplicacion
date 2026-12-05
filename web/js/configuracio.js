const OPC = {
  proveidors: ['Saltoki', 'Plana Fàbrega', 'Salvador Escoda', 'Sonepar', 'Rexel', 'Grupo Electro Stocks', 'Cofan', 'Comercial Pazos', 'Dielectro', 'Matelec'],
  marques: ['EFAPEL', 'CHINT', 'Schneider', 'Hager', 'Unex', 'Simon', 'Niessen', 'Legrand', 'ABB', 'Jung', 'Roca', 'Grohe', 'Daikin', 'Mitsubishi', 'Kosner', 'Baxi', 'Junkers', 'Saunier Duval'],
  tipus_obra: ['Obra nova', 'Reforma integral', 'Reforma de bany', 'Reforma de cuina', 'Instal·lació elèctrica', 'Butlletí i legalització', 'Quadres elèctrics', 'Aire condicionat', 'Conductes', 'Calefacció i caldera', 'Aerotèrmia', 'Plaques solars', 'Fontaneria', 'Punt de recàrrega VE', 'Manteniment i reparacions', 'Il·luminació']};
const passos = [...document.querySelectorAll('.pas')]; let i = 0, cfg = {};
progres.innerHTML = passos.map(() => '<span></span>').join('');
document.querySelectorAll('.xips').forEach(x => { const c = x.dataset.camp;
  x.innerHTML = OPC[c].map(o => `<button type="button">${esc(o)}</button>`).join('');
  x.onclick = e => { if (e.target.tagName === 'BUTTON') e.target.classList.toggle('on'); }; });
function mostra() { passos.forEach((p, k) => p.classList.toggle('act', k === i)); [...progres.children].forEach((s, k) => s.classList.toggle('fet', k <= i));
  enrere.style.visibility = i ? '' : 'hidden'; seguent.style.display = i === passos.length - 1 ? 'none' : ''; seguent.textContent = i === passos.length - 2 ? 'Acabar' : 'Següent'; }
const tria = c => [...document.querySelectorAll(`[data-camp=${c}] button.on`)].map(b => b.textContent);
const altres = id => document.getElementById(id).value.split(',').map(s => s.trim()).filter(Boolean);
function marca(c, vals) { document.querySelectorAll(`[data-camp=${c}] button`).forEach(b => b.classList.toggle('on', (vals || []).includes(b.textContent)));
  const extra = (vals || []).filter(v => !OPC[c].includes(v)); return extra.join(', '); }
async function desa() {
  const d = {empresa: {nom: e_nom.value, nif: e_nif.value, adreca: e_adreca.value, telefon: e_telefon.value, email: e_email.value},
    proveidors: [...tria('proveidors'), ...altres('altres_prov')], marques: [...tria('marques'), ...altres('altres_marq')],
    tipus_obra: [...tria('tipus_obra'), ...altres('altres_obra')], preu_oficial: +c_oficial.value, preu_ajudant: +c_ajudant.value,
    comissio_subcontracta: 1 + (+c_sub.value) / 100, idioma: c_idioma.value, ultim_numero: +c_num.value,
    condicions: c_cond.value.split('\n'), notes_ia: c_notes.value};
  cfg = await api('/api/configuracio', {method: 'PUT', body: d});
  if (e_logo.files[0]) { const fd = new FormData(); fd.append('fitxers', e_logo.files[0]); await fetch('/api/configuracio/fitxers?tipus=logo', {method: 'POST', body: fd}); }
}
seguent.onclick = async () => { seguent.disabled = true; try { await desa(); i++; mostra(); } catch (x) { toast(x.message); } seguent.disabled = false; };
enrere.onclick = () => { i--; mostra(); };
async function acaba() { await api('/api/configuracio/acaba', {method: 'POST'}); location.href = '/app'; }
// exemples
const puja = async files => { if (!files.length) return; const fd = new FormData(); [...files].forEach(f => fd.append('fitxers', f));
  resEstil.innerHTML = '<p class="mut">Analitzant els exemples...</p>';
  const r = await fetch('/api/configuracio/fitxers?tipus=exemple', {method: 'POST', body: fd}); const d = await r.json();
  if (!r.ok) { resEstil.innerHTML = `<p class="err">${esc(d.detail)}</p>`; return; }
  const e = d.estil; omple(d.config);
  resEstil.innerHTML = `<div class="card"><b>He après dels ${e.fitxers.length} fitxers</b>
   ${e.partides_habituals?.length ? `<p class="pet"><span class="mut">Partides habituals:</span> ${e.partides_habituals.map(esc).join(' · ')}</p>` : ''}
   ${e.condicions?.length ? `<p class="pet"><span class="mut">Condicions:</span> ${e.condicions.map(esc).join(' · ')}</p>` : ''}
   ${e.preu_oficial ? `<p class="pet"><span class="mut">Hora oficial:</span> ${eur(e.preu_oficial)}</p>` : ''}
   ${e.ultim_numero ? `<p class="pet"><span class="mut">Últim número trobat:</span> ${e.ultim_numero}</p>` : ''}
   <p class="mut pet">Idioma: ${e.idioma === 'es' ? 'castellà' : 'català'}. Pots revisar-ho al pas anterior.</p></div>`; };
zona.onclick = () => fx.click(); fx.onchange = () => puja(fx.files);
zona.ondragover = e => { e.preventDefault(); zona.classList.add('sobre'); }; zona.ondragleave = () => zona.classList.remove('sobre');
zona.ondrop = e => { e.preventDefault(); zona.classList.remove('sobre'); puja(e.dataTransfer.files); };
function omple(c) { const e = c.empresa || {};
  e_nom.value = e.nom || ''; e_nif.value = e.nif || ''; e_adreca.value = e.adreca || ''; e_telefon.value = e.telefon || ''; e_email.value = e.email || '';
  altres_prov.value = marca('proveidors', c.proveidors); altres_marq.value = marca('marques', c.marques); altres_obra.value = marca('tipus_obra', c.tipus_obra);
  if (c.preu_oficial) c_oficial.value = c.preu_oficial; if (c.preu_ajudant) c_ajudant.value = c.preu_ajudant;
  if (c.comissio_subcontracta) c_sub.value = Math.round((c.comissio_subcontracta - 1) * 100); if (c.idioma) c_idioma.value = c.idioma;
  if (c.ultim_numero) c_num.value = c.ultim_numero; if (c.condicions) c_cond.value = c.condicions.join('\n'); if (c.notes_ia) c_notes.value = c.notes_ia; }
api('/api/configuracio').then(c => { cfg = c; omple(c); }); mostra();
