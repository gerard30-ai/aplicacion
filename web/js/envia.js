// «Envia-ho al client»: tria WhatsApp, correu o PDF. El PDF és el del client, amb el format propi de l'empresa.
// Res s'envia sense que l'instal·lador premi el botó final.
Object.assign(TEXTOS.ca, {
  env_titol: 'Envia el pressupost {n}', env_tel: 'Mòbil del client', env_mail: 'Correu del client', env_msg: 'Missatge',
  env_wa: 'WhatsApp', env_wa_d: 'Amb el PDF', env_mail_b: 'Correu', env_mail_d: 'Amb el PDF adjunt', env_pdf: 'Descarrega el PDF', env_pdf_d: 'Per enviar-lo com vulguis',
  env_falta_tel: 'Posa el mòbil del client.', env_falta_mail: 'Posa el correu del client.',
  env_wa_pc: 'He obert el WhatsApp i he baixat el PDF. Arrossega el PDF al xat del client i prem enviar.',
  env_gm_pc: 'He obert el Gmail i he baixat el PDF. Arrossega el PDF al correu i prem enviar.',
  env_mail_ok: 'Correu enviat a {a} amb el PDF.', env_confirma: 'Envia el correu a {a} ara?',
  env_connecta: 'Si connectes el teu correu a Ajustos, l\'app l\'envia sola amb el PDF adjunt.',
  correu_t: 'El teu correu', correu_d: 'Per enviar els pressupostos des de l\'app, amb el PDF adjunt.', correu_adr: 'El teu correu', correu_pw: 'Contrasenya d\'aplicació',
  correu_ajuda: 'Amb Gmail no serveix la contrasenya de sempre: crea una «contrasenya d\'aplicació» (16 lletres).', correu_com: 'Com es fa', correu_connecta: 'Connecta', correu_treu: 'Desconnecta',
  correu_ok: 'Connectat: {a}', correu_provant: 'Provant…'
});
Object.assign(TEXTOS.es, {
  env_titol: 'Enviar el presupuesto {n}', env_tel: 'Móvil del cliente', env_mail: 'Correo del cliente', env_msg: 'Mensaje',
  env_wa: 'WhatsApp', env_wa_d: 'Con el PDF', env_mail_b: 'Correo', env_mail_d: 'Con el PDF adjunto', env_pdf: 'Descargar el PDF', env_pdf_d: 'Para enviarlo como quieras',
  env_falta_tel: 'Pon el móvil del cliente.', env_falta_mail: 'Pon el correo del cliente.',
  env_wa_pc: 'He abierto WhatsApp y he descargado el PDF. Arrastra el PDF al chat del cliente y pulsa enviar.',
  env_gm_pc: 'He abierto Gmail y he descargado el PDF. Arrastra el PDF al correo y pulsa enviar.',
  env_mail_ok: 'Correo enviado a {a} con el PDF.', env_confirma: '¿Enviar el correo a {a} ahora?',
  env_connecta: 'Si conectas tu correo en Ajustes, la app lo envía sola con el PDF adjunto.',
  correu_t: 'Tu correo', correu_d: 'Para enviar los presupuestos desde la app, con el PDF adjunto.', correu_adr: 'Tu correo', correu_pw: 'Contraseña de aplicación',
  correu_ajuda: 'Con Gmail no sirve la contraseña de siempre: crea una «contraseña de aplicación» (16 letras).', correu_com: 'Cómo se hace', correu_connecta: 'Conectar', correu_treu: 'Desconectar',
  correu_ok: 'Conectado: {a}', correu_provant: 'Probando…'
});
Object.assign(TEXTOS.en, {
  env_titol: 'Send quote {n}', env_tel: "Client's mobile", env_mail: "Client's email", env_msg: 'Message',
  env_wa: 'WhatsApp', env_wa_d: 'With the PDF', env_mail_b: 'Email', env_mail_d: 'With the PDF attached', env_pdf: 'Download the PDF', env_pdf_d: 'To send it your way',
  env_falta_tel: "Add the client's mobile.", env_falta_mail: "Add the client's email.",
  env_wa_pc: "I opened WhatsApp and downloaded the PDF. Drag the PDF into the client's chat and press send.",
  env_gm_pc: 'I opened Gmail and downloaded the PDF. Drag the PDF into the email and press send.',
  env_mail_ok: 'Email sent to {a} with the PDF.', env_confirma: 'Send the email to {a} now?',
  env_connecta: 'Connect your email in Settings and the app sends it with the PDF attached.',
  correu_t: 'Your email', correu_d: 'To send quotes from the app, with the PDF attached.', correu_adr: 'Your email', correu_pw: 'App password',
  correu_ajuda: 'With Gmail your normal password does not work: create an «app password» (16 letters).', correu_com: 'How', correu_connecta: 'Connect', correu_treu: 'Disconnect',
  correu_ok: 'Connected: {a}', correu_provant: 'Testing…'
});
ICONES.wa = '<path d="M3.5 20.5 5 16a8.5 8.5 0 1 1 3.2 3.1z"/><path d="M9 8.5c0 3.5 3 6.5 6.5 6.5l1-1.6-2-1-1 .8c-1.2-.5-2.2-1.5-2.7-2.7l.8-1-1-2z"/>';
ICONES.mail = '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>';

const mobil = () => matchMedia('(pointer:coarse)').matches || /Android|iPhone|iPad/i.test(navigator.userAgent);
let ENV = null;

async function enviaClient() {
  if (!P) return;
  try {
    const [r, c] = await Promise.all([api(`/api/pressupostos/${P.id}/enllac`, {method: 'POST'}), api('/api/correu').catch(() => ({}))]);
    const url = r.url && r.url.startsWith('http') ? r.url : location.origin + '/p/' + r.token;
    const cli = P.client || ((P.dades || {}).client || [])[0] || '', emp = EMP.nom || JO.empresa || '';
    const nom = cli ? ' ' + cli.split(' ')[0].charAt(0) + cli.split(' ')[0].slice(1).toLowerCase() : '';
    ENV = {url, correu: c, tel: (P.dades || {}).telefons || '', mail: (P.dades || {}).email || '',
      text: t('envia_msg', {c: nom, n: P.numero, e: emp ? ' de ' + emp : '', u: url})};
  } catch (x) { toast(x.message); return; }
  pintaEnvia(); envFons.classList.add('obert');
}

function pintaEnvia() {
  const opc = (id, i, tit, d) => `<button type="button" class="env-op" id="${id}">${ic(i)}<span><b>${esc(t(tit))}</b><small>${esc(t(d))}</small></span></button>`;
  envCos.innerHTML = `
    <div class="sec"><div class="g2">
      <div><label>${esc(t('env_tel'))}</label><input id="envTel" type="tel" inputmode="tel" autocomplete="off" value="${esc(ENV.tel)}"></div>
      <div><label>${esc(t('env_mail'))}</label><input id="envMail" type="email" inputmode="email" autocomplete="off" value="${esc(ENV.mail)}"></div></div>
      <label style="margin-top:12px">${esc(t('env_msg'))}</label><textarea id="envTxt" rows="3">${esc(ENV.text)}</textarea></div>
    <div class="sec env-ops">${opc('envWa', 'wa', 'env_wa', 'env_wa_d')}${opc('envMl', 'mail', 'env_mail_b', 'env_mail_d')}${opc('envPdf', 'download', 'env_pdf', 'env_pdf_d')}
      ${!ENV.correu.configurat && !mobil() ? `<p class="desc" style="margin:4px 2px 0">${esc(t('env_connecta'))}</p>` : ''}</div>`;
  envWa.onclick = () => enviaVia('wa'); envMl.onclick = () => enviaVia('mail'); envPdf.onclick = () => enviaVia('pdf');
}

function telWa(s) {
  let d = String(s || '').replace(/\D/g, '');
  if (d.startsWith('00')) d = d.slice(2);
  if (d.length === 9 && /^[6-9]/.test(d)) d = '34' + d;   // mòbil espanyol sense prefix
  return d;
}
const nomPdf = () => `Pressupost ${P.numero}${P.client ? ' - ' + P.client : ''}.pdf`.replace(/[\\/:*?"<>|]/g, '');
async function pdfBlob() { const r = await fetch(`/api/pressupostos/${P.id}/pdf/client`, {credentials: 'same-origin'}); if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || 'PDF'); return r.blob(); }
function baixa(b) { const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = nomPdf(); document.body.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000); }

async function desaContacte() {
  const tel = envTel.value.trim(), mail = envMail.value.trim();
  if (tel === ENV.tel && mail === ENV.mail) return;
  const r = await api(`/api/pressupostos/${P.id}/contacte`, {method: 'POST', body: {telefon: tel, email: mail}});
  ENV.tel = r.telefon; ENV.mail = r.email; P.dades.telefons = r.telefon; P.dades.email = r.email;
}
async function marcaEnviat() { if (P.estat === 'esborrany') { estatP.value = 'entregat'; await canviaEstat(); } }

async function enviaVia(via) {
  const text = envTxt.value.trim();
  try {
    if (via === 'pdf') { baixa(await pdfBlob()); return; }
    if (via === 'wa' && !envTel.value.trim() && !mobil()) { toast(t('env_falta_tel')); envTel.focus(); return; }
    if (via === 'mail' && !envMail.value.trim() && !(mobil() && !ENV.correu.configurat)) { toast(t('env_falta_mail')); envMail.focus(); return; }
    await desaContacte();
    // correu des de l'app, amb el PDF adjunt
    if (via === 'mail' && ENV.correu.configurat) {
      if (!confirm(t('env_confirma', {a: ENV.mail}))) return;
      envMl.disabled = true;
      try { await api(`/api/pressupostos/${P.id}/envia-correu`, {method: 'POST', body: {a: ENV.mail, missatge: text}}); }
      finally { envMl.disabled = false; }
      if (P.estat === 'esborrany') { P.estat = 'entregat'; estatP.value = 'entregat'; carregaLlista(); }
      toast(t('env_mail_ok', {a: ENV.mail}), 5000); tancaEnvia(); return;
    }
    const blob = await pdfBlob(), fitx = new File([blob], nomPdf(), {type: 'application/pdf'});
    // mòbil: el PDF va adjunt; el telèfon tria WhatsApp, Gmail...
    if (mobil() && navigator.canShare && navigator.canShare({files: [fitx]})) {
      try { await navigator.share({files: [fitx], text, title: `${t('pressupost')} ${P.numero}`}); await marcaEnviat(); tancaEnvia(); }
      catch (x) { if (x.name !== 'AbortError') throw x; }
      return;
    }
    // ordinador: s'obre WhatsApp o Gmail amb el missatge i es baixa el PDF per arrossegar-lo
    baixa(blob);
    if (via === 'wa') window.open(`https://wa.me/${telWa(ENV.tel)}?text=${encodeURIComponent(text)}`, '_blank');
    else window.open(`https://mail.google.com/mail/?view=cm&fs=1&to=${encodeURIComponent(ENV.mail)}&su=${encodeURIComponent(t('pressupost') + ' ' + P.numero)}&body=${encodeURIComponent(text)}`, '_blank');
    await marcaEnviat(); toast(t(via === 'wa' ? 'env_wa_pc' : 'env_gm_pc'), 8000); tancaEnvia();
  } catch (x) { toast(x.message, 6000); }
}
function tancaEnvia() { envFons.classList.remove('obert'); }

// ---------- Ajustos: connectar el correu de l'empresa ----------
async function pintaCorreu() {
  const s = document.getElementById('secCorreu'); if (!s) return;
  const c = await api('/api/correu').catch(() => ({}));
  s.innerHTML = `<h5>${esc(t('correu_t'))}</h5><p class="desc">${esc(t('correu_d'))}</p>` + (c.configurat
    ? `<div class="fila"><span>${ic('check')} ${esc(t('correu_ok', {a: c.adreca}))}</span><button class="b vora" type="button" onclick="treuCorreu()">${esc(t('correu_treu'))}</button></div>`
    : `<label>${esc(t('correu_adr'))}</label><input id="cAdr" type="email" autocomplete="off" placeholder="nom@gmail.com">
       <label style="margin-top:10px">${esc(t('correu_pw'))}</label><input id="cPw" type="password" autocomplete="new-password">
       <p class="desc" style="margin-top:8px">${esc(t('correu_ajuda'))} <a href="https://myaccount.google.com/apppasswords" target="_blank" rel="noopener" style="font-weight:700">${esc(t('correu_com'))}</a></p>
       <button class="b ple" type="button" id="cBtn" onclick="connectaCorreu()">${esc(t('correu_connecta'))}</button>`);
}
async function connectaCorreu() {
  cBtn.disabled = true; cBtn.textContent = t('correu_provant');
  try { await api('/api/correu', {method: 'PUT', body: {adreca: cAdr.value, contrasenya: cPw.value}}); pintaCorreu(); }
  catch (x) { toast(x.message, 7000); cBtn.disabled = false; cBtn.textContent = t('correu_connecta'); }
}
async function treuCorreu() { await api('/api/correu', {method: 'DELETE'}); pintaCorreu(); }

(function () {
  const fons = document.createElement('div'); fons.className = 'fons'; fons.id = 'envFons';
  fons.onclick = e => { if (e.target === fons) tancaEnvia(); };
  fons.innerHTML = `<div class="modal" style="width:min(560px,96vw)"><div class="modal-cap"><h3 id="envTit"></h3><button class="b ico" type="button" onclick="tancaEnvia()" aria-label="Tanca">${ic('x')}</button></div><div id="envCos"></div></div>`;
  document.body.append(fons);
  const st = document.createElement('style');
  st.textContent = `.env-ops{display:grid;gap:10px}.env-op{display:flex;align-items:center;gap:14px;width:100%;text-align:left;padding:16px 18px;min-height:64px;border:1.5px solid var(--line);border-radius:14px;background:var(--paper);color:var(--fg);font:inherit;cursor:pointer}
    .env-op:hover{border-color:var(--petroli,var(--accent))}.env-op svg{width:26px;height:26px;flex:none}.env-op b{display:block;font-size:18px}.env-op small{color:var(--mut);font-size:14.5px}
    #envCos .g2{display:grid;grid-template-columns:1fr 1fr;gap:10px}#envCos input,#envCos textarea{font-size:17px}@media(max-width:600px){#envCos .g2{grid-template-columns:1fr}}`;
  document.head.append(st);
  const vell = window.obreAjustos;
  if (vell) window.obreAjustos = function () { vell(); if (JO && (JO.rol_empresa || 'propietari') === 'propietari') pintaCorreu(); };
})();
const _obreEnv = enviaClient;
enviaClient = async function () { await _obreEnv(); if (window.envTit && P) envTit.textContent = t('env_titol', {n: P.numero}); };
