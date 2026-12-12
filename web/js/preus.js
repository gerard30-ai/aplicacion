// «Els meus preus»: preu per hora, % del material (general i per família), hores per feina, i calibrador amb pressupostos antics.
const $ = s => document.querySelector(s);
let P = null, PROP = [];
const fmt = v => v == null || v === '' ? '' : String(+v);

function pinta(d) {
  P = d;
  ['preu_oficial', 'preu_ajudant', 'preu_parella', 'recarrec_material'].forEach(k => $('#' + k).value = fmt(d[k]));
  $('#hores_placa').value = fmt(d.hores_placa); $('#hores_placa').placeholder = fmt(d.hores_placa_defecte);
  $('#families').innerHTML = d.families.map(f => `<div class="fila"><b>${esc(f.nom)}</b><input data-fam="${f.id}" type="number" step="1" inputmode="decimal" value="${fmt(f.pct)}"><span>%</span></div>`).join('');
  $('#feines').innerHTML = d.feines.map(f => `<div class="fila"><b>${esc(f.nom)}</b><input data-feina="${f.id}" type="number" step="0.5" min="0" inputmode="decimal" placeholder="${fmt(f.defecte)}" value="${fmt(f.hores)}"><span>h</span></div>`).join('');
}

async function carrega() {
  try { pinta(await api('/api/preus')); }
  catch (e) { toast(e.message); if (/propietari/.test(e.message)) setTimeout(() => location.href = '/app', 1500); }
}

$('#desa').onclick = async () => {
  const b = $('#desa'); b.disabled = true;
  const cos = {families: {}, feines: {}};
  ['preu_oficial', 'preu_ajudant', 'preu_parella', 'recarrec_material'].forEach(k => cos[k] = $('#' + k).value === '' ? null : +$('#' + k).value);
  cos.hores_placa = $('#hores_placa').value === '' ? null : +$('#hores_placa').value;
  document.querySelectorAll('[data-fam]').forEach(i => cos.families[i.dataset.fam] = i.value === '' ? null : +i.value);
  document.querySelectorAll('[data-feina]').forEach(i => cos.feines[i.dataset.feina] = i.value === '' ? null : +i.value);
  try { pinta(await api('/api/preus', {method: 'PUT', body: cos})); toast('Desat'); } catch (e) { toast(e.message); }
  b.disabled = false;
};

// --- calibrador ---
const zona = $('#zona'), inp = $('#fitxers');
['dragenter', 'dragover'].forEach(e => zona.addEventListener(e, x => { x.preventDefault(); zona.classList.add('sobre'); }));
['dragleave', 'drop'].forEach(e => zona.addEventListener(e, x => { x.preventDefault(); zona.classList.remove('sobre'); }));
zona.addEventListener('drop', x => envia(x.dataTransfer.files));
inp.onchange = () => envia(inp.files);

async function envia(fitxers) {
  if (!fitxers || !fitxers.length) return;
  const fd = new FormData(); [...fitxers].slice(0, 60).forEach(f => fd.append('fitxers', f));
  $('#t_zona').textContent = `Llegint ${fitxers.length} pressupostos…`;
  try {
    const r = await fetch('/api/preus/calibra', {method: 'POST', body: fd, credentials: 'same-origin'});
    const d = await r.json(); if (!r.ok) throw new Error(d.detail || 'Error');
    PROP = d.propostes.map(p => ({...p, tria: null}));
    const rs = d.resum;
    $('#t_zona').textContent = `He llegit ${rs.documents} pressupostos. Toca aquí per afegir-ne més.`;
    pintaProp();
  } catch (e) { $('#t_zona').textContent = 'Toca aquí per triar els PDF'; toast(e.message); }
}

function pintaProp() {
  if (!PROP.length) { $('#propostes').innerHTML = '<p class="desc" style="margin-top:14px">No he trobat prou dades per proposar-te res. Prova amb més pressupostos.</p>'; $('#aplicaBox').style.display = 'none'; return; }
  $('#propostes').innerHTML = PROP.map((p, i) => `<div class="prop"><p>${esc(p.text)} <b>Ho poso així?</b><small>Ho he vist en ${p.n} ${p.n === 1 ? 'línia' : 'línies'}${p.actual != null && p.actual !== '' ? ` · ara tens ${fmt(p.actual)}` : ''}</small></p>
    <button class="bt si ${p.tria === true ? 'on' : ''}" data-i="${i}" data-v="1">Sí</button><button class="bt no ${p.tria === false ? 'on' : ''}" data-i="${i}" data-v="0">No</button></div>`).join('');
  $('#aplicaBox').style.display = '';
}
$('#propostes').onclick = e => { const b = e.target.closest('button[data-i]'); if (!b) return; PROP[+b.dataset.i].tria = b.dataset.v === '1'; pintaProp(); };
$('#aplica').onclick = async () => {
  const si = PROP.filter(p => p.tria === true);
  if (!si.length) { toast('Toca «Sí» al que vulguis posar'); return; }
  try { pinta(await api('/api/preus/aplica', {method: 'POST', body: {propostes: si}})); PROP = PROP.filter(p => p.tria !== true); pintaProp(); toast(`Posat: ${si.length}`); }
  catch (e) { toast(e.message); }
};
carrega();
