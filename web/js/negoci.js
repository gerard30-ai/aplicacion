// «El meu negoci»: preu per hora, materials preferits i preus propis, descomptes, el que s'ha après, marques
(async function () {
  document.querySelectorAll('[data-marca]').forEach(e => e.textContent = MARCA);
  let D, MAT = {}, DTE = [], MARQ = [], canvis = false;
  const marca = () => { canvis = true; };
  try { D = await api('/api/negoci'); } catch (e) { document.querySelector('main').innerHTML = '<p class="desc">Només el propietari de l\'empresa pot veure aquesta pàgina.</p>'; return; }
  preu_oficial.value = D.preu_oficial ?? ''; preu_ajudant.value = D.preu_ajudant ?? '';
  [preu_oficial, preu_ajudant].forEach(e => e.oninput = marca);
  D.materials.forEach(m => MAT[m.clau] = {...m});
  DTE = Object.entries(D.descomptes).map(([n, v]) => ({n, v}));
  MARQ = [...D.marques];

  function pintaMat() {
    const q = cercaMat.value.trim().toLowerCase(); const ll = Object.values(MAT).filter(m => !q || (m.art || '').toLowerCase().includes(q)).slice(0, q ? 80 : 40);
    llistaMat.innerHTML = ll.length ? ll.map(m => `<div class="mat"><button class="estrella ${m.preferit ? 'on' : ''}" data-k="${esc(m.clau)}" aria-label="Preferit" title="Preferit">★</button>
      <p>${esc(m.art)}<small>${esc(m.font || '')}${m.vegades ? ' · ' + m.vegades + (m.vegades === 1 ? ' vegada' : ' vegades') : ''}${m.preu_tarifa ? ' · tarifa ' + eur(m.preu_tarifa) : ''}</small></p>
      <input type="number" step="0.01" min="0" inputmode="decimal" placeholder="El teu preu" value="${m.preu ?? ''}" data-k="${esc(m.clau)}"><span>€</span></div>`).join('')
      : '<p class="desc">Encara no hi ha materials: sortiran sols a mesura que facis pressupostos.</p>';
    llistaMat.querySelectorAll('.estrella').forEach(b => b.onclick = () => { const m = MAT[b.dataset.k]; m.preferit = !m.preferit; m._c = 1; b.classList.toggle('on', m.preferit); marca(); });
    llistaMat.querySelectorAll('input').forEach(i => i.oninput = () => { const m = MAT[i.dataset.k]; m.preu = i.value; m._c = 1; marca(); });
  }
  cercaMat.oninput = pintaMat; pintaMat();

  function pintaDte() {
    llistaDte.innerHTML = DTE.map((d, i) => `<div class="fila dte"><input class="nom" type="text" value="${esc(d.n)}" data-i="${i}" data-c="n" placeholder="Proveïdor o marca"><input type="number" step="0.5" min="0" max="89" inputmode="decimal" value="${d.v}" data-i="${i}" data-c="v"><span>%</span><button class="x" data-i="${i}" aria-label="Treu">×</button></div>`).join('')
      || '<p class="desc">Encara no n\'has posat cap.</p>';
    llistaDte.querySelectorAll('input').forEach(e => e.oninput = () => { DTE[+e.dataset.i][e.dataset.c] = e.value; marca(); exemple(); });
    llistaDte.querySelectorAll('.x').forEach(b => b.onclick = () => { if (!confirm('Treure aquest descompte?')) return; DTE.splice(+b.dataset.i, 1); marca(); pintaDte(); });
    exemple();
  }
  function exemple() {
    const d = DTE.find(x => x.n && +x.v > 0);
    exDte.textContent = d ? `Exemple: un material de 100 € de tarifa de ${d.n} et costa ${eur(100 - +d.v)}; si el cobres a preu de tarifa, hi guanyes ${eur(+d.v)}.` : '';
  }
  nouDte.onclick = () => { DTE.push({n: '', v: ''}); pintaDte(); llistaDte.querySelector('.fila:last-child input').focus(); };
  pintaDte();

  apres.innerHTML = D.apres.length ? D.apres.map(x => `<li>${esc(x)}</li>`).join('') : '<li>Encara res: puja uns quants pressupostos teus i ho aprendré.</li>';
  function pintaMarq() {
    llistaMarques.innerHTML = MARQ.map((m, i) => `<span class="marca-x">${esc(m)}<button data-i="${i}" aria-label="Treu">×</button></span>`).join('') || '<p class="desc">Cap marca preferida.</p>';
    llistaMarques.querySelectorAll('button').forEach(b => b.onclick = () => { MARQ.splice(+b.dataset.i, 1); marca(); pintaMarq(); });
  }
  afMarca.onclick = () => { const v = novaMarca.value.trim(); if (v && !MARQ.includes(v)) { MARQ.push(v); marca(); pintaMarq(); } novaMarca.value = ''; };
  novaMarca.onkeydown = e => { if (e.key === 'Enter') afMarca.onclick(); };
  pintaMarq();
  empInfo.textContent = (D.empresa ? 'Empresa: ' + D.empresa + '. ' : '') + (D.plantilla ? 'Tens una plantilla de PDF pròpia.' : 'Fas servir la plantilla de PDF normal.');

  desa.onclick = async () => {
    desa.disabled = true;
    try {
      const mats = {}; Object.values(MAT).filter(m => m._c).forEach(m => mats[m.clau] = {art: m.art, font: m.font, preu_tarifa: m.preu_tarifa, preferit: m.preferit, preu: m.preu});
      const dte = {}; DTE.filter(d => d.n && String(d.n).trim()).forEach(d => dte[String(d.n).trim()] = d.v);
      await api('/api/negoci', {method: 'PUT', body: {descomptes: dte, marques: MARQ, materials: mats}});
      const pr = {}; if (preu_oficial.value !== '') pr.preu_oficial = preu_oficial.value; if (preu_ajudant.value !== '') pr.preu_ajudant = preu_ajudant.value;
      if (Object.keys(pr).length) await api('/api/preus', {method: 'PUT', body: pr});
      canvis = false; toast('Desat'); Object.values(MAT).forEach(m => delete m._c);
    } catch (e) { toast(e.message); }
    desa.disabled = false;
  };
  addEventListener('beforeunload', e => { if (canvis) { e.preventDefault(); e.returnValue = ''; } });
})();
