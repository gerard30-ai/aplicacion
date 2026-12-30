// Veu (30/12): un toc i parla. El text va sortint a la caixa mentre parles (Azure Speech en directe; si no, el
// reconeixement del navegador; si no, la gravació amb Whisper d'abans). S'atura sol amb 2 s de silenci o amb un
// altre toc, i s'envia sol. Resposta parlada (Azure, veu catalana) si està activada a Ajustos. «Conversa seguida»
// (mode furgoneta): després de respondre torna a escoltar sol; «prou» o «para» ho atura.
(function () {
const L = {ca: {parla: 'Parla', escolto: 'T\'escolto…', acaba: 'Atura', envio: 'Ho envio…', seguida: 'Conversa seguida (mans lliures)',
    seguida_d: 'Quan calles 2 segons ho envio sol i, després de respondre, torno a escoltar. Digues «prou» per parar.', parla_r: 'Resposta parlada', no_sentit: 'No t\'he sentit. Torna a tocar i parla.', llengua: 'Idioma quan parles', llengua_d: 'Si parles en català, deixa-ho en Català.', auto: 'Automàtic'},
  es: {parla: 'Habla', escolto: 'Te escucho…', acaba: 'Parar', envio: 'Lo envío…', seguida: 'Conversación seguida (manos libres)',
    seguida_d: 'Cuando callas 2 segundos lo envío solo y, tras responder, vuelvo a escuchar. Di «basta» para parar.', parla_r: 'Respuesta hablada', no_sentit: 'No te he oído. Vuelve a tocar y habla.', llengua: 'Idioma al hablar', llengua_d: 'Si hablas en castellano, elige Castellano.', auto: 'Automático'},
  en: {parla: 'Talk', escolto: 'Listening…', acaba: 'Stop', envio: 'Sending…', seguida: 'Hands-free conversation',
    seguida_d: 'After 2 s of silence I send it and, after answering, listen again. Say “stop” to end.', parla_r: 'Spoken answer', no_sentit: 'I didn\'t hear you. Tap and talk again.', llengua: 'Speech language', llengua_d: 'Pick the language you speak.', auto: 'Automatic'}};
const tl = k => (L[IDIOMA] || L.ca)[k];
const PARAULES = ['quadre nou', 'quadre elèctric', 'endolls a la cuina', 'diferencial', 'diferencials', 'magnetotèrmic', 'magnetotèrmics', 'IGA', 'regata', 'regates', 'termo', 'escalfador', 'caldera', 'split', 'frigories',
  'Efapel', 'Chint', 'Kosner', 'Schneider', 'Hager', 'Simon', 'Niessen', 'Daikin', 'Saunier Duval', 'Junkers', 'endoll', 'endolls', 'punt de llum', 'punts de llum',
  'quadre elèctric', 'butlletí', 'CIE', 'pressupost', 'aerotèrmia', 'plaques solars', 'inversor', 'multicapa', 'latiguillo', 'aixeta', 'monocomandament', 'plat de dutxa',
  'mampara', 'vàter', 'cisterna', 'desguàs', 'presa de terra', 'derivació individual', 'comptador', 'interruptor', 'commutador', 'downlight', 'downlights', 'pantalla estanca'];
const llenguaVeu = () => ({ca: 'ca-ES', es: 'es-ES', auto: 'auto'})[localStorage.getItem('veu_idioma') || 'ca'] || 'ca-ES';
const micVell = mic.onclick;
const posaEtiqueta = () => mic.setAttribute('data-lbl', actiu ? tl('acaba') : tl('parla'));
let actiu = null, tok = null, sdkOk = null;
new MutationObserver(posaEtiqueta).observe(mic, {childList: true});
posaEtiqueta();

async function testimoni() {
  if (tok && tok.fins > Date.now()) return tok;
  const d = await api('/api/veu/directe').catch(() => ({}));
  if (!d.token) return null;
  return tok = {...d, fins: Date.now() + 7 * 60000};
}
function carregaSDK() {
  if (window.SpeechSDK) return Promise.resolve(true);
  if (sdkOk === false) return Promise.resolve(false);
  return new Promise(ok => { const s = document.createElement('script'); s.src = '/static/vendor/speech/speech-sdk.min.js';
    s.onload = () => ok(sdkOk = !!window.SpeechSDK); s.onerror = () => ok(sdkOk = false); document.head.append(s); });
}

// ---------- escolta: comú als dos motors ----------
function comença(atura) {
  const base = txt.value.trim() ? txt.value.trim() + ' ' : '';
  let finals = '', ultim = Date.now(), tancat = false;
  const t0 = Date.now();
  mic.classList.add('on'); mic.innerHTML = ic('stop'); f.classList.add('escolta'); estatBolaSet('escolta', tl('escolto'));
  const mostra = parcial => { txt.value = base + finals + (parcial || ''); txt.classList.toggle('parcial', !!parcial); ajusta(); txt.scrollTop = 1e9; };
  const rellotge = setInterval(() => {   // com a l'app de Claude: el silenci no envia. Només en mans lliures: 2 s de silenci = envia
    const res = (finals + (actiu && actiu.parcial || '')).trim();
    if (seguida() && res && Date.now() - ultim > 2000) acaba(true);
    else if (!res && Date.now() - t0 > (seguida() ? 9000 : 20000)) acaba(false);
    else if (res && Date.now() - ultim > 90000) acaba(false);   // oblidat obert
  }, 200);
  const acaba = async envia => {
    if (tancat) return; tancat = true; clearInterval(rellotge);
    const parcial = actiu && actiu.parcial || ''; actiu = null;
    try { await atura(); } catch (e) {}
    if (parcial && !finals.endsWith(parcial)) finals += parcial;
    mostra(''); mic.classList.remove('on'); mic.innerHTML = ic('mic'); f.classList.remove('escolta'); posaEtiqueta();
    const tot = txt.value.trim();
    if (!finals.trim()) { estatBolaSet('', tl('no_sentit')); if (!envia && seguida()) aturaSeguida(); return; }
    if (seguida() && /^(prou|para|parar|basta|stop|surt|ja està|ya está|ja esta|ya esta)[.!]?$/i.test(finals.trim())) { txt.value = base.trim(); ajusta(); aturaSeguida(); estatBolaSet('', t('llest')); return; }
    if (envia && tot) { estatBolaSet('pensa', tl('envio')); f.requestSubmit(); }
    else estatBolaSet('', t('revisa_envia'));
  };
  actiu = {acaba, parcial: '', posaParcial: p => { actiu.parcial = p; ultim = Date.now(); mostra(p); },
    posaFinal: x => { if (x) finals += x.trim() + ' '; if (actiu) actiu.parcial = ''; ultim = Date.now(); mostra(''); }};
  posaEtiqueta();
  return actiu;
}

async function ambAzure() {
  const [tk, ok] = await Promise.all([testimoni(), carregaSDK()]);
  if (!tk || !ok) return false;
  const S = window.SpeechSDK;
  const cfg = S.SpeechConfig.fromAuthorizationToken(tk.token, tk.regio);
  cfg.setProperty(S.PropertyId.Speech_SegmentationSilenceTimeoutMs, '900');
  // idioma del dictat (Ajustos): català fix per defecte (la detecció automàtica confonia el català amb el castellà)
  const mode = llenguaVeu();
  const audio = micSel.value ? S.AudioConfig.fromMicrophoneInput(micSel.value) : S.AudioConfig.fromDefaultMicrophoneInput();
  let r;
  if (mode === 'auto') r = S.SpeechRecognizer.FromConfig(cfg, S.AutoDetectSourceLanguageConfig.fromLanguages(['ca-ES', 'es-ES']), audio);
  else { cfg.speechRecognitionLanguage = mode; r = new S.SpeechRecognizer(cfg, audio); }
  if (localStorage.getItem("veu_frases") !== "0") try { const pl = S.PhraseListGrammar.fromRecognizer(r); PARAULES.forEach(x => pl.addPhrase(x)); } catch (e) {}
  const a = comença(() => new Promise(ok => r.stopContinuousRecognitionAsync(() => { r.close(); ok(); }, () => { r.close(); ok(); })));
  r.recognizing = (_, e) => actiu === a && a.posaParcial(e.result.text);
  r.recognized = (_, e) => { if (actiu === a && e.result.reason === S.ResultReason.RecognizedSpeech) a.posaFinal(e.result.text); };
  r.canceled = (_, e) => { if (actiu !== a) return; diagVeu({motiu: 'azure directe', error: String(e.errorDetails || e.reason).slice(0, 80)}); tok = null; a.acaba(seguida()); };
  await new Promise((ok, ko) => r.startContinuousRecognitionAsync(ok, ko)).catch(x => { diagVeu({motiu: 'azure inici', error: String(x).slice(0, 80)}); a.acaba(false); });
  return true;
}

function ambNavegador() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition; if (!SR) return false;
  const r = new SR(); r.lang = llenguaVeu() === 'auto' ? 'ca-ES' : llenguaVeu(); r.interimResults = true; r.continuous = true;
  const a = comença(() => new Promise(ok => { r.onend = ok; try { r.stop(); } catch (e) { ok(); } setTimeout(ok, 1500); }));
  r.onresult = e => { let p = ''; for (let i = e.resultIndex; i < e.results.length; i++) { const x = e.results[i]; if (x.isFinal) a.posaFinal(x[0].transcript); else p += x[0].transcript; } if (p) a.posaParcial(p); };
  r.onerror = e => { diagVeu({motiu: 'navegador', error: e.error}); if (actiu === a) a.acaba(e.error !== 'not-allowed'); };
  r.onend = () => { if (actiu === a) { try { r.start(); } catch (e) { a.acaba(seguida()); } } };
  try { r.start(); } catch (e) { a.acaba(false); return false; }
  return true;
}

// Enter mentre dictes = atura (el text queda a la caixa); el segon Enter envia. El botó d'enviar atura i envia.
txt.addEventListener('keydown', e => { if (actiu && e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); e.stopImmediatePropagation(); actiu.acaba(false); } }, true);
env.addEventListener('click', async e => { if (!actiu) return; e.preventDefault(); e.stopImmediatePropagation(); await actiu.acaba(false); if (txt.value.trim()) f.requestSubmit(); }, true);
mic.onclick = async ev => {
  if (actiu) return actiu.acaba(false);   // tocar el micro: atura i deixa el text per revisar
  if (typeof rec !== 'undefined' && rec && rec.state === 'recording') return micVell.call(mic, ev);
  if (ocupat) return;
  if (!window.isSecureContext) return micVell.call(mic, ev);   // sense https el navegador no deixa fer servir el micro
  speechSynthesis && speechSynthesis.cancel(); atura_veu();
  if (await ambAzure()) return;
  if (ambNavegador()) return;
  micVell.call(mic, ev);
};

// ---------- resposta parlada (Azure; si no, la veu del navegador) ----------
let so = null;
function atura_veu() { if (so) { so.pause(); so = null; } }
const diuVell = diu;
diu = function (text, sempre) {
  if ((!parla.checked && !sempre && !seguida()) || !text) { seguentTorn(); return; }
  const curt = String(text).split(/(?<=[.!?])\s+/).slice(0, 2).join(' ').replace(/€/g, ' euros').slice(0, 400);
  fetch('/api/veu/parla', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({text: curt, idioma: IDIOMA})})
    .then(r => { if (!r.ok) throw 0; return r.blob(); })
    .then(b => { atura_veu(); so = new Audio(URL.createObjectURL(b)); so.onended = () => { so = null; seguentTorn(); }; return so.play(); })
    .catch(() => { diuVell(curt, true); seguentTorn(1500 + curt.length * 60); });
};

// ---------- conversa seguida (mode furgoneta) ----------
const seguida = () => localStorage.getItem('veu_seguida') === '1';
let tornT;
function seguentTorn(espera = 600) { clearTimeout(tornT); if (!seguida()) return; tornT = setTimeout(() => { if (seguida() && !actiu && !ocupat && !document.getElementById('xnVisor')) mic.click(); }, espera); }
function aturaSeguida() { clearTimeout(tornT); }
window.aturaSeguida = aturaSeguida;
// les preguntes que es responen sense IA (agenda...) també es llegeixen
new MutationObserver(ms => { if (!seguida() && !parla.checked) return;
  for (const m of ms) for (const n of m.addedNodes) if (n.classList && n.classList.contains('xn-q')) { const tx = n.innerText.split('\n').filter(Boolean).slice(0, 4).join('. '); diu(tx, true); } })
  .observe(msgs, {childList: true});

// ---------- Ajustos: resposta parlada i conversa seguida ----------
function ajustosVeu() {
  if (document.getElementById('ajSeguida')) return;
  const fila = parla.closest('.fila'); if (!fila) return;
  const e = document.createElement('div'); e.className = 'fila'; e.style.margin = '0 0 14px';
  e.innerHTML = `<div><div>${esc(tl('seguida'))}</div><div class="desc" style="margin:0">${esc(tl('seguida_d'))}</div></div><label class="interruptor"><input type="checkbox" id="ajSeguida"><span></span></label>`;
  fila.after(e);
  const li = document.createElement('div'); li.style.margin = '0 0 14px';
  const op = [['ca', 'Català'], ['es', 'Castellano'], ['auto', tl('auto')]], act = localStorage.getItem('veu_idioma') || 'ca';
  li.innerHTML = `<div>${esc(tl('llengua'))}</div><div class="desc" style="margin:0 0 8px">${esc(tl('llengua_d'))}</div><div class="idiomes" id="ajVeuLl">${op.map(([k, n]) => `<button type="button" data-vl="${k}" class="${k === act ? 'act' : ''}">${esc(n)}</button>`).join('')}</div>`;
  e.after(li);
  li.onclick = ev => { const b = ev.target.closest('[data-vl]'); if (!b) return; localStorage.setItem('veu_idioma', b.dataset.vl); li.querySelectorAll('[data-vl]').forEach(x => x.classList.toggle('act', x === b)); };
  ajSeguida.checked = seguida(); ajSeguida.onchange = () => { localStorage.setItem('veu_seguida', ajSeguida.checked ? '1' : '0'); if (!ajSeguida.checked) aturaSeguida(); };
}
const _oa = obreAjustos; obreAjustos = function () { _oa(); ajustosVeu(); ajSeguida && (ajSeguida.checked = seguida()); };
})();
