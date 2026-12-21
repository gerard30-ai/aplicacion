// Factura amb un clic: quan el client accepta el pressupost, «Fes la factura» la prepara amb les mateixes línies.
// Una factura emesa no s'esborra: si hi ha un error es fa una rectificativa.
Object.assign(TEXTOS.ca, {
  fac_fes: 'Fes la factura', fac_veure: 'Veure la factura', factures: 'Factures', fac_titol: 'Factura del pressupost', fac_client: 'A qui la fas',
  fac_nom: 'Nom o empresa', fac_nif: 'NIF o DNI', fac_adreca: 'Adreça', fac_poblacio: 'Codi postal i població', fac_linies: 'Què cobres',
  fac_concepte: 'Concepte', fac_import: 'Import', fac_afegeix: 'Afegeix una línia', fac_iva: 'IVA', fac_iva21: '21 % (normal)', fac_iva10: '10 % (reforma d\'un habitatge)',
  fac_base: 'Base', fac_total: 'Total', fac_emet: 'Fes la factura', fac_avis: 'Un cop feta, no es pot esborrar. Si t\'equivoques, es fa una factura de rectificació.',
  fac_feta: 'Factura {c} feta', fac_envia: 'Envia-la per WhatsApp', fac_pdf: 'Obre el PDF', fac_falta_emp: 'Abans, posa el nom, el NIF i l\'adreça de la teva empresa a «Preguntes d\'inici».',
  fac_cap: 'Encara no has fet cap factura. Quan un client accepti un pressupost, prem «Fes la factura».', fac_pendent: 'Per cobrar', fac_cobrada: 'Cobrada', fac_rectificada: 'Rectificada',
  fac_rectificativa: 'Rectificació', fac_marca_cobrada: 'Ja l\'he cobrat', fac_marca_pendent: 'No està cobrada', fac_rectifica: 'Rectifica', fac_motiu: 'Per què la rectifiques? (ex.: error en el preu)',
  fac_per_cobrar: 'Factures per cobrar', fac_per_cobrar_d: 'Fa més de 15 dies que les vas enviar.', fac_dies: 'fa {d} dies', fac_total_pendent: 'Pendent de cobrar',
  fac_msg: 'Hola{c}, t\'envio la factura {n}{e}: {t}. Gràcies!', fac_no_acceptat: 'Per fer la factura, primer posa el pressupost a «Acceptat».',
  fac_aeat: 'Registre de facturació preparat (Verifactu). De moment no s\'envia res a Hisenda.'
});
Object.assign(TEXTOS.es, {
  fac_fes: 'Hacer la factura', fac_veure: 'Ver la factura', factures: 'Facturas', fac_titol: 'Factura del presupuesto', fac_client: 'A quién la haces',
  fac_nom: 'Nombre o empresa', fac_nif: 'NIF o DNI', fac_adreca: 'Dirección', fac_poblacio: 'Código postal y población', fac_linies: 'Qué cobras',
  fac_concepte: 'Concepto', fac_import: 'Importe', fac_afegeix: 'Añadir una línea', fac_iva: 'IVA', fac_iva21: '21 % (normal)', fac_iva10: '10 % (reforma de vivienda)',
  fac_base: 'Base', fac_total: 'Total', fac_emet: 'Hacer la factura', fac_avis: 'Una vez hecha, no se puede borrar. Si te equivocas, se hace una factura rectificativa.',
  fac_feta: 'Factura {c} hecha', fac_envia: 'Enviarla por WhatsApp', fac_pdf: 'Abrir el PDF', fac_falta_emp: 'Antes, pon el nombre, el NIF y la dirección de tu empresa en «Preguntas iniciales».',
  fac_cap: 'Aún no has hecho ninguna factura. Cuando un cliente acepte un presupuesto, pulsa «Hacer la factura».', fac_pendent: 'Por cobrar', fac_cobrada: 'Cobrada', fac_rectificada: 'Rectificada',
  fac_rectificativa: 'Rectificativa', fac_marca_cobrada: 'Ya la he cobrado', fac_marca_pendent: 'No está cobrada', fac_rectifica: 'Rectificar', fac_motiu: '¿Por qué la rectificas? (ej.: error en el precio)',
  fac_per_cobrar: 'Facturas por cobrar', fac_per_cobrar_d: 'Hace más de 15 días que las enviaste.', fac_dies: 'hace {d} días', fac_total_pendent: 'Pendiente de cobro',
  fac_msg: 'Hola{c}, te envío la factura {n}{e}: {t}. ¡Gracias!', fac_no_acceptat: 'Para hacer la factura, primero pon el presupuesto en «Aceptado».',
  fac_aeat: 'Registro de facturación preparado (Verifactu). De momento no se envía nada a Hacienda.'
});
Object.assign(TEXTOS.en, {
  fac_fes: 'Make the invoice', fac_veure: 'See the invoice', factures: 'Invoices', fac_titol: 'Invoice for this quote', fac_client: 'Bill to',
  fac_nom: 'Name or company', fac_nif: 'Tax ID', fac_adreca: 'Address', fac_poblacio: 'Postcode and town', fac_linies: 'What you charge',
  fac_concepte: 'Item', fac_import: 'Amount', fac_afegeix: 'Add a line', fac_iva: 'VAT', fac_iva21: '21 % (standard)', fac_iva10: '10 % (home renovation)',
  fac_base: 'Net', fac_total: 'Total', fac_emet: 'Make the invoice', fac_avis: 'Once made, it cannot be deleted. If you make a mistake, a correcting invoice is made.',
  fac_feta: 'Invoice {c} made', fac_envia: 'Send it by WhatsApp', fac_pdf: 'Open the PDF', fac_falta_emp: 'First add your company name, tax ID and address in «Setup questions».',
  fac_cap: 'No invoices yet. When a client accepts a quote, press «Make the invoice».', fac_pendent: 'Unpaid', fac_cobrada: 'Paid', fac_rectificada: 'Corrected',
  fac_rectificativa: 'Correction', fac_marca_cobrada: 'Mark as paid', fac_marca_pendent: 'Mark as unpaid', fac_rectifica: 'Correct', fac_motiu: 'Why are you correcting it? (e.g. wrong price)',
  fac_per_cobrar: 'Invoices to collect', fac_per_cobrar_d: 'Sent more than 15 days ago.', fac_dies: '{d} days ago', fac_total_pendent: 'Unpaid total',
  fac_msg: 'Hi{c}, here is invoice {n}{e}: {t}. Thanks!', fac_no_acceptat: 'To invoice, first set the quote to «Accepted».',
  fac_aeat: 'Invoice register ready (Verifactu). Nothing is sent to the tax office for now.'
});
ICONES.receipt = '<path d="M4 2v20l3-2 3 2 3-2 3 2 3-2 1 .7V2l-1 .7-3-2-3 2-3-2-3 2-3-2z"/><path d="M8 8h8M8 12h8M8 16h5"/>';

const esProp = () => (JO.rol_empresa || 'propietari') === 'propietari';
let FAC = null;   // esborrany obert

function actualitzaFac() {
  if (!window.facBtn) return;
  const ok = P && esProp() && P.estat === 'acceptat';
  facBtn.hidden = !ok; if (window.menuFac) menuFac.style.display = JO && esProp() ? '' : 'none';
  if (ok) facBtn.innerHTML = `${ic('receipt')}<span>${esc(t('fac_fes'))}</span>`;
}

async function obreFactura() {
  if (!P) return;
  if (P.estat !== 'acceptat') { toast(t('fac_no_acceptat'), 4000); return; }
  try { FAC = await api(`/api/pressupostos/${P.id}/factura`); } catch (x) { toast(x.message); return; }
  if (FAC.ja) { window.open(`/api/factures/${FAC.ja.id}/pdf`, '_blank'); return; }
  pintaFactura(); facFons.classList.add('obert');
}

function totalsFac() {
  const base = FAC.linies.reduce((a, l) => a + (parseFloat(String(l.import).replace(',', '.')) || 0), 0);
  const iva = Math.round(base * FAC.iva_pct) / 100; return {base, iva, total: base + iva};
}

function pintaFactura() {
  const e = FAC.emissor, c = FAC.client, falta = !e.nom || !e.nif || !e.adreca;
  const camp = (k, et, extra = '') => `<label style="margin:12px 0 6px">${esc(t(et))}</label><input data-c="${k}" value="${esc(c[k] || '')}" ${extra} style="font-size:18px;padding:12px 14px">`;
  facCos.innerHTML = `
    ${falta ? `<div class="avis">${ic('alert')}<div>${esc(t('fac_falta_emp'))} <a href="/configuracio" style="font-weight:700">${esc(t('preguntes_inici') || 'Preguntes d\'inici')}</a></div></div>` : ''}
    <div class="sec"><h5>${esc(t('fac_client'))}</h5>
      ${camp('nom', 'fac_nom', 'autocomplete="off"')}${camp('nif', 'fac_nif', 'autocapitalize="characters" autocomplete="off"')}${camp('adreca', 'fac_adreca')}${camp('poblacio', 'fac_poblacio')}</div>
    <div class="sec"><h5>${esc(t('fac_linies'))}</h5>
      <div id="facLin">${FAC.linies.map((l, i) => `<div class="fila" style="gap:8px;margin:8px 0">
        <input data-l="${i}" data-k="concepte" value="${esc(l.concepte)}" style="flex:1;font-size:17px;padding:11px 12px">
        <input data-l="${i}" data-k="import" value="${String(l.import).replace('.', ',')}" inputmode="decimal" style="width:120px;text-align:right;font-size:17px;padding:11px 12px">
        <button class="b ico" type="button" onclick="FAC.linies.splice(${i},1);pintaFactura()" aria-label="Treu">${ic('trash')}</button></div>`).join('')}</div>
      <button class="b vora" type="button" onclick="FAC.linies.push({concepte:'',import:0});pintaFactura()">${ic('plus')}<span>${esc(t('fac_afegeix'))}</span></button></div>
    <div class="sec"><h5>${esc(t('fac_iva'))}</h5>
      <div class="idiomes" style="grid-template-columns:1fr 1fr">${[21, 10].map(v => `<button type="button" class="${FAC.iva_pct === v ? 'act' : ''}" onclick="FAC.iva_pct=${v};pintaFactura()">${esc(t('fac_iva' + v))}</button>`).join('')}</div>
      ${FAC.iva_pct === 10 ? `<p class="desc" style="margin-top:10px">${esc(FAC.avis_iva10)}</p>${FAC.material_pct > 40 ? `<div class="avis" style="margin-top:8px">${ic('alert')}<div>${esc(FAC.avisos[0] || '')}</div></div>` : ''}` : ''}</div>
    <div class="sec"><div id="facTot"></div><p class="desc" style="margin-top:12px">${esc(t('fac_avis'))}</p>
      <button class="b ple" type="button" id="facEmet" style="width:100%;justify-content:center;min-height:56px;font-size:18px" ${falta ? 'disabled' : ''}>${ic('receipt')}<span>${esc(t('fac_emet'))}</span></button>
      <p class="desc" style="margin-top:10px;font-size:12.5px">${esc(t('fac_aeat'))}</p></div>`;
  facCos.querySelectorAll('[data-c]').forEach(i => i.oninput = () => { FAC.client[i.dataset.c] = i.value; });
  facCos.querySelectorAll('[data-l]').forEach(i => i.oninput = () => { FAC.linies[i.dataset.l][i.dataset.k] = i.value; totalFac(); });
  facEmet.onclick = emetFactura; totalFac();
}
function totalFac() {
  const x = totalsFac();
  facTot.innerHTML = `<div class="fila"><span>${esc(t('fac_base'))}</span><b class="tab">${eur(x.base)}</b></div>
    <div class="fila"><span>${esc(t('fac_iva'))} ${FAC.iva_pct} %</span><b class="tab">${eur(x.iva)}</b></div>
    <div class="fila" style="font-size:20px"><span>${esc(t('fac_total'))}</span><b class="tab">${eur(x.total)}</b></div>`;
}
async function emetFactura() {
  facEmet.disabled = true;
  try {
    const f = await api(`/api/pressupostos/${P.id}/factura`, {method: 'POST', body: {client: FAC.client, linies: FAC.linies, iva_pct: FAC.iva_pct}});
    const cli = (FAC.client.nom || '').split(' ')[0], emp = EMP.nom || JO.empresa || '';
    const text = t('fac_msg', {c: cli ? ' ' + cli : '', n: f.codi, e: emp ? ' de ' + emp : '', t: eur(f.total)});
    facCos.innerHTML = `<div style="text-align:center;padding:26px 10px 10px">
      <div style="width:72px;height:72px;border-radius:50%;margin:0 auto 14px;display:grid;place-items:center;background:color-mix(in srgb,var(--ok) 15%,transparent);color:var(--ok)">${ic('check')}</div>
      <h3 style="margin:0 0 6px">${esc(t('fac_feta', {c: f.codi}))}</h3><p class="desc">${esc(eur(f.total))} · ${esc(FAC.client.nom)}</p>
      <div style="display:grid;gap:10px;margin-top:18px">
        <a class="b ple" style="justify-content:center;min-height:54px;font-size:17px" target="_blank" href="/api/factures/${f.id}/pdf">${ic('doc')}<span>${esc(t('fac_pdf'))}</span></a>
        <a class="b vora" style="justify-content:center;min-height:54px;font-size:17px" target="_blank" href="https://wa.me/?text=${encodeURIComponent(text)}">${ic('send')}<span>${esc(t('fac_envia'))}</span></a></div></div>`;
    toast(t('fac_feta', {c: f.codi}));
  } catch (x) { toast(x.message, 6000); facEmet.disabled = false; }
}
function tancaFactura() { facFons.classList.remove('obert'); actualitzaFac(); }

// ---------- pàgina «Factures» ----------
const pillFac = e => `<span class="pill ${e === 'cobrada' ? 'acceptat' : e === 'rectificada' || e === 'rectificativa' ? 'rebutjat' : 'truca'}">${esc(t({cobrada: 'fac_cobrada', rectificada: 'fac_rectificada', rectificativa: 'fac_rectificativa'}[e] || 'fac_pendent'))}</span>`;
async function carregaFactures() {
  const fs = await api('/api/factures'), pend = fs.filter(f => f.estat === 'pendent');
  facKpi.innerHTML = `<div class="kpi gran"><small>${esc(t('fac_total_pendent'))}</small><b class="tab">${eur(pend.reduce((a, f) => a + f.total, 0))}</b></div>
    <div class="kpi"><small>${esc(t('fac_pendent'))}</small><b>${pend.length}</b></div><div class="kpi"><small>${esc(t('fac_cobrada'))}</small><b>${fs.filter(f => f.estat === 'cobrada').length}</b></div>`;
  facLlista.innerHTML = fs.length ? fs.map(f => `<div class="tj ${f.estat === 'pendent' && f.dies > 15 ? 'avisa' : ''}" style="cursor:default">
      <span class="num">${esc(f.codi.replace(/^([FR])-\d\d-0*/, '$1'))}</span>
      <span class="tx"><b>${esc(f.client || '—')}</b><small>${esc(f.codi)} · ${esc(t('fac_dies', {d: f.dies}))}${f.motiu ? ' · ' + esc(f.motiu) : ''}</small></span>
      <span class="dr"><b class="tab">${eur(f.total)}</b>${pillFac(f.estat)}</span></div>
    <div class="fila" style="justify-content:flex-end;gap:8px;margin:-4px 0 14px;flex-wrap:wrap">
      <a class="b vora" target="_blank" href="/api/factures/${f.id}/pdf">${ic('doc')}<span>PDF</span></a>
      ${f.serie === 'F' && f.estat !== 'rectificada' ? `<button class="b vora" onclick="marcaFac(${f.id},'${f.estat === 'cobrada' ? 'pendent' : 'cobrada'}')">${ic(f.estat === 'cobrada' ? 'x' : 'check')}<span>${esc(t(f.estat === 'cobrada' ? 'fac_marca_pendent' : 'fac_marca_cobrada'))}</span></button>
        <button class="b vora" onclick="rectificaFac(${f.id})">${ic('edit')}<span>${esc(t('fac_rectifica'))}</span></button>` : ''}</div>`).join('')
    : `<p class="mut" style="text-align:center;margin:60px 0">${esc(t('fac_cap'))}</p>`;
}
async function marcaFac(id, estat) { try { await api(`/api/factures/${id}`, {method: 'PATCH', body: {estat}}); carregaFactures(); pintaCobrar(); } catch (x) { toast(x.message); } }
async function rectificaFac(id) {
  const motiu = prompt(t('fac_motiu')); if (!motiu) return;
  try { const r = await api(`/api/factures/${id}/rectifica`, {method: 'POST', body: {motiu}}); toast(t('fac_feta', {c: r.codi})); window.open(`/api/factures/${r.id}/pdf`, '_blank'); carregaFactures(); }
  catch (x) { toast(x.message, 5000); }
}

// ---------- inici: factures per cobrar ----------
async function pintaCobrar() {
  const el = document.getElementById('perCobrar'); if (!el || !esProp()) return;
  let fs = []; try { fs = (await api('/api/factures')).filter(f => f.estat === 'pendent' && f.dies > 15).slice(0, 3); } catch (x) {}
  el.innerHTML = fs.length ? `<section class="blc"><h3>${ic('receipt')}<span>${esc(t('fac_per_cobrar'))}</span></h3><p class="mut">${esc(t('fac_per_cobrar_d'))}</p>
    ${fs.map(f => `<button type="button" class="tj avisa" onclick="pagina('factures')"><span class="num">${esc(f.codi.replace(/^F-\d\d-0*/, 'F'))}</span><span class="tx"><b>${esc(f.client)}</b><small>${esc(t('fac_dies', {d: f.dies}))}</small></span><span class="dr"><b class="tab">${eur(f.total)}</b>${pillFac('pendent')}</span></button>`).join('')}</section>` : '';
}

document.addEventListener('DOMContentLoaded', () => {});
(function () {
  const fons = document.createElement('div'); fons.className = 'fons'; fons.id = 'facFons';
  fons.onclick = e => { if (e.target === fons) tancaFactura(); };
  fons.innerHTML = `<div class="modal" style="width:min(620px,96vw)"><div class="modal-cap"><h3>${esc(t('fac_titol'))}</h3><button class="b ico" type="button" onclick="tancaFactura()" aria-label="Tanca">${ic('x')}</button></div><div id="facCos"></div></div>`;
  document.body.append(fons);
  if (window.facBtn) { facBtn.onclick = obreFactura; facBtn.removeAttribute('title'); }
})();
