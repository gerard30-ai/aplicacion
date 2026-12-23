// Biblioteca de partides: centenars de partides de lampista ja fetes (materials de tarifa + hores), per afegir-les a les teves.
(function () {
  const TX = {
    ca: {b_meves: 'Les meves', b_bib: 'Biblioteca', b_cerca: 'Busca: punt de llum, termo, caldera, plat de dutxa...', b_totes: 'Tots els oficis',
      b_afegeix: 'Afegeix a les meves', b_afegides: 'Ja la tens', b_totes_af: 'Afegeix-les totes', b_aprox: 'aprox.', b_mat: 'materials',
      b_trobats: '{t} de {n} materials amb preu de tarifa; la resta, preu orientatiu', b_ok: '{n} partides afegides a les teves',
      b_conf: 'Afegir {n} partides a les teves? Després les pots canviar o esborrar.', b_desc: 'Partides ja fetes, amb els materials de les tarifes i les hores. Afegeix les que vulguis i el xat les farà servir.',
      b_ofi: 'h oficial', b_aju: 'h ajudant', b_mo: "Mà d'obra", b_material: 'Material', b_total: 'Preu per unitat', b_buit: 'Cap partida amb aquestes paraules.'},
    es: {b_meves: 'Las mías', b_bib: 'Biblioteca', b_cerca: 'Busca: punto de luz, termo, caldera, plato de ducha...', b_totes: 'Todos los oficios',
      b_afegeix: 'Añadir a las mías', b_afegides: 'Ya la tienes', b_totes_af: 'Añadirlas todas', b_aprox: 'aprox.', b_mat: 'materiales',
      b_trobats: '{t} de {n} materiales con precio de tarifa; el resto, precio orientativo', b_ok: '{n} partidas añadidas a las tuyas',
      b_conf: '¿Añadir {n} partidas a las tuyas? Después puedes cambiarlas o borrarlas.', b_desc: 'Partidas ya hechas, con los materiales de las tarifas y las horas. Añade las que quieras y el chat las usará.',
      b_ofi: 'h oficial', b_aju: 'h ayudante', b_mo: 'Mano de obra', b_material: 'Material', b_total: 'Precio por unidad', b_buit: 'Ninguna partida con estas palabras.'},
    en: {b_meves: 'Mine', b_bib: 'Library', b_cerca: 'Search: light point, water heater, boiler, shower tray...', b_totes: 'All trades',
      b_afegeix: 'Add to mine', b_afegides: 'Already yours', b_totes_af: 'Add them all', b_aprox: 'approx.', b_mat: 'materials',
      b_trobats: '{t} of {n} materials priced from price lists; the rest, guide price', b_ok: '{n} items added to yours',
      b_conf: 'Add {n} items to yours? You can change or delete them later.', b_desc: 'Ready-made items with materials from price lists and labour hours. Add the ones you want and the chat will use them.',
      b_ofi: 'h tradesman', b_aju: 'h helper', b_mo: 'Labour', b_material: 'Material', b_total: 'Unit price', b_buit: 'No items with these words.'}
  };
  for (const l in TX) Object.assign(TEXTOS[l] || (TEXTOS[l] = {}), TX[l]);
  const tt = (k, v) => { let s = t(k); for (const x in v || {}) s = s.replace('{' + x + '}', v[x]); return s; };
  let VISTA = 'meves', OFICI = '', Q = '', DADES = null, OBERTA = null;

  function capcal() {
    const pag = document.getElementById('p-partides'); if (!pag || document.getElementById('bibTabs')) return;
    const cap = pag.querySelector('.col > div');
    const tabs = document.createElement('div'); tabs.id = 'bibTabs'; tabs.className = 'bib-tabs';
    tabs.innerHTML = `<button data-v="meves">${esc(t('b_meves'))}</button><button data-v="bib">${esc(t('b_bib'))} <span id="bibN"></span></button>`;
    cap.after(tabs);
    tabs.querySelectorAll('button').forEach(b => b.onclick = () => { VISTA = b.dataset.v; pinta(); });
    const caixa = document.createElement('div'); caixa.id = 'bibCaixa'; caixa.hidden = true;
    caixa.innerHTML = `<p class="mut" style="margin:6px 0 12px">${esc(t('b_desc'))}</p>
      <div class="bib-filtres"><input id="bibQ" placeholder="${esc(t('b_cerca'))}"><div id="bibOficis" class="bib-oficis"></div></div>
      <div class="bib-graella"><div class="card bib-llista" id="bibLlista"></div><div class="card" id="bibDet"></div></div>`;
    tabs.after(caixa);
    let tm; bibQ.oninput = () => { clearTimeout(tm); tm = setTimeout(() => { Q = bibQ.value; carrega(); }, 220); };
  }

  async function carrega() {
    DADES = await api('/api/biblioteca?q=' + encodeURIComponent(Q) + '&ofici=' + encodeURIComponent(OFICI));
    bibN.textContent = DADES.total;
    bibOficis.innerHTML = [['', t('b_totes')], ...DADES.oficis.map(o => [o, o])].map(([v, n]) =>
      `<button class="${v === OFICI ? 'on' : ''}" data-o="${esc(v)}">${esc(n)}</button>`).join('')
      + (JO_PROP() && DADES.partides.some(p => !p.ja_meva) ? `<button class="tot" id="bibTotes">+ ${esc(t('b_totes_af'))} (${DADES.partides.filter(p => !p.ja_meva).length})</button>` : '');
    bibOficis.querySelectorAll('[data-o]').forEach(b => b.onclick = () => { OFICI = b.dataset.o; carrega(); });
    const bt = document.getElementById('bibTotes'); if (bt) bt.onclick = afegeixTotes;
    let cap = '';
    bibLlista.innerHTML = DADES.partides.map(p => {
      const h = p.capitol !== cap ? `<div class="bib-cap">${esc(p.ofici)} · ${esc(p.capitol)}</div>` : ''; cap = p.capitol;
      return h + `<div class="bib-it${OBERTA === p.id ? ' on' : ''}" data-id="${p.id}"><div><b>${esc(p.nom)}</b><div class="mut pet">${p.hores_oficial} ${esc(t('b_ofi'))}${p.hores_ajudant ? ' + ' + p.hores_ajudant + ' ' + esc(t('b_aju')) : ''} · ${p.materials} ${esc(t('b_mat'))}${p.ja_meva ? ' · ✓ ' + esc(t('b_afegides')) : ''}</div></div>
        <div class="bib-preu">≈ ${eur(p.preu_aprox)}<small>/${esc(p.unitat)}</small></div></div>`;
    }).join('') || `<p class="mut" style="padding:14px">${esc(t('b_buit'))}</p>`;
    bibLlista.querySelectorAll('.bib-it').forEach(e => e.onclick = () => obre(e.dataset.id));
    if (!OBERTA && DADES.partides[0] && innerWidth > 860) obre(DADES.partides[0].id);
  }

  const JO_PROP = () => !JO.rol_empresa || JO.rol_empresa === 'propietari';

  async function obre(id) {
    OBERTA = id; document.querySelectorAll('.bib-it').forEach(e => e.classList.toggle('on', e.dataset.id === id));
    bibDet.innerHTML = '<p class="mut">…</p>';
    const mob = innerWidth <= 860; bibDet.classList.toggle('obert', mob);
    if (mob && bibDet.parentNode !== document.body) document.body.appendChild(bibDet);   // a sobre de tot (el contenidor de la pàgina retalla els «fixed»)
    if (!mob && bibDet.parentNode !== bibLlista.parentNode) bibLlista.parentNode.appendChild(bibDet);
    const p = await api('/api/biblioteca/' + id); const ja = DADES && (DADES.partides.find(x => x.id === id) || {}).ja_meva;
    bibDet.innerHTML = (mob ? `<button class="b" id="bibTanca" style="margin-bottom:10px">← ${esc(t('b_bib'))}</button>` : '') + `<div class="mut pet">${esc(p.ofici)} · ${esc(p.capitol)}</div><h3 style="margin:4px 0 10px">${esc(p.nom)}</h3>
      <div class="bib-kpis"><div><small>${esc(t('b_material'))}</small><b>${eur(p.material)}</b></div><div><small>${esc(t('b_mo'))}</small><b>${eur(p.ma_obra)}</b></div><div class="t"><small>${esc(t('b_total'))}</small><b>${eur(p.preu)}</b></div></div>
      <p class="mut pet" style="margin:8px 0">${p.hores_oficial} ${esc(t('b_ofi'))}${p.hores_ajudant ? ' + ' + p.hores_ajudant + ' ' + esc(t('b_aju')) : ''} · ${esc(tt('b_trobats', {t: p.trobats, n: p.total_materials}))}</p>
      ${p.components ? `<table class="bib-mat"><tbody>${p.components.map(c => `<tr><td>${esc(c.art)}<div class="mut pet">${esc(c.font || '')}</div></td><td style="text-align:right">${+c.q.toFixed(2)}</td><td style="text-align:right;white-space:nowrap">${eur(c.p)}</td></tr>`).join('')}</tbody></table>` : ''}
      ${p.nota ? `<p class="mut pet">${esc(p.nota)}</p>` : ''}
      ${JO_PROP() ? `<button class="b ple" style="margin-top:12px" ${ja ? 'disabled' : ''} id="bibAf">${esc(t(ja ? 'b_afegides' : 'b_afegeix'))}</button>` : ''}`;
    const tc = document.getElementById('bibTanca'); if (tc) tc.onclick = () => bibDet.classList.remove('obert');
    const b = document.getElementById('bibAf');
    if (b && !ja) b.onclick = async () => { b.disabled = true; const r = await api('/api/biblioteca/importa', {method: 'POST', body: {ids: [id]}});
      toast(tt('b_ok', {n: r.afegides})); b.textContent = t('b_afegides'); await carrega(); };
  }

  async function afegeixTotes() {
    const n = DADES.partides.filter(p => !p.ja_meva).length; if (!n || !confirm(tt('b_conf', {n}))) return;
    const bt = document.getElementById('bibTotes'); bt.disabled = true; bt.textContent = '…';
    const r = await api('/api/biblioteca/importa', {method: 'POST', body: {ids: DADES.partides.filter(p => !p.ja_meva).map(p => p.id)}});
    toast(tt('b_ok', {n: r.afegides})); await carrega();
  }

  function pinta() {
    capcal();
    document.querySelectorAll('#bibTabs button').forEach(b => b.classList.toggle('on', b.dataset.v === VISTA));
    const pag = document.getElementById('p-partides'); const graella = pag.querySelector('.col > div[style*="grid-template-columns"]');
    if (graella) graella.hidden = VISTA !== 'meves';
    bibCaixa.hidden = VISTA !== 'bib';
    if (VISTA === 'bib') carrega(); else window._carregaPartidesOrig && _carregaPartidesOrig();
  }

  window._carregaPartidesOrig = carregaPartides;
  carregaPartides = async function () { capcal(); await _carregaPartidesOrig(); if (!PARTS.length && VISTA === 'meves' && !window._bibVist) { window._bibVist = 1; VISTA = 'bib'; } pinta2(); };
  function pinta2() {
    document.querySelectorAll('#bibTabs button').forEach(b => b.classList.toggle('on', b.dataset.v === VISTA));
    const graella = document.querySelector('#p-partides .col > div[style*="grid-template-columns"]');
    if (graella) graella.hidden = VISTA !== 'meves'; bibCaixa.hidden = VISTA !== 'bib';
    if (VISTA === 'bib') carrega();
  }
  api('/api/biblioteca?q=__res__').then(d => { const n = document.getElementById('bibN'); if (n) n.textContent = d.total; }).catch(() => {});
})();
