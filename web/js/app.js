const AG = ['interpret', 'cercador', 'calculista', 'redactor', 'revisor', 'maquetador'];
llums.innerHTML = AG.map(a => `<span id="ll-${a}" title="${a}"></span>`).join('');
api('/api/jo').then(u => qui.textContent = u.empresa || u.email).catch(() => location.href = '/login');
document.querySelectorAll('.pestanyes button').forEach(b => b.onclick = () => {
  document.querySelectorAll('.pestanyes button').forEach(x => x.classList.toggle('act', x === b));
  document.getElementById('p-xat').style.display = b.dataset.p === 'xat' ? '' : 'none';
  document.getElementById('p-cataleg').style.display = b.dataset.p === 'cataleg' ? 'grid' : 'none';
});
function msg(t, qui = 'ia') { const e = document.createElement('div'); e.className = 'm ' + qui; e.textContent = t; msgs.append(e); msgs.scrollTop = 1e9; return e; }
function estatBolaSet(c, t) { bola.className = 'bola ' + c; estatBola.textContent = t; }

async function envia(ordre) {
  msg(ordre, 'jo'); estatBolaSet('pensa', 'Els agents hi treballen...');
  AG.forEach(a => document.getElementById('ll-' + a).className = '');
  let i = 0; const anim = setInterval(() => { AG.forEach((a, k) => document.getElementById('ll-' + a).className = k < i ? 'fet' : k === i ? 'treballant' : ''); i = Math.min(i + 1, 2); }, 500);
  try {
    const d = await api('/api/ordre', {method: 'POST', body: {ordre}}); clearInterval(anim);
    AG.forEach(a => document.getElementById('ll-' + a).className = d.resultat ? 'fet' : '');
    if (!d.resultat) { msg('Hi ha hagut un error. L\'administrador el pot veure al registre.'); estatBolaSet('', 'Error'); return; }
    pinta(d.resultat); const n = d.resultat.linies.length;
    msg(`He trobat ${n} article${n === 1 ? '' : 's'}. Base provisional: ${eur(d.resultat.base)}. Revisa'ls a la vista prèvia.`);
    estatBolaSet('', 'Llest. Pots afegir o canviar coses.');
  } catch (x) { clearInterval(anim); msg(x.message); estatBolaSet('', 'Error'); }
}
function pinta(r) {
  full.innerHTML = `<div style="display:flex;justify-content:space-between"><b style="font-size:16px">PRESSUPOST · esborrany</b><span class="mut">${new Date().toLocaleDateString('ca-ES')}</span></div>
  <p class="mut">${esc(r.client || 'Client per definir')} · ${esc(r.obra || '')}</p>
  <table style="margin-top:18px"><thead><tr><th>Article</th><th style="text-align:right">Quant.</th><th style="text-align:right">Preu</th><th style="text-align:right">Import</th></tr></thead><tbody>
  ${r.linies.map((l, k) => `<tr class="lin" style="animation-delay:${k * .12}s"><td>${esc(l.art)}</td><td style="text-align:right">${l.q}</td><td style="text-align:right">${eur(l.p)}</td><td style="text-align:right">${eur(l.import)}</td></tr>`).join('')}
  ${r.import_ma_obra ? `<tr class="lin"><td>MÀ D'OBRA</td><td style="text-align:right">1</td><td></td><td style="text-align:right">${eur(r.import_ma_obra)}</td></tr>` : ''}
  </tbody></table><p style="text-align:right;font-size:15px;margin-top:18px"><b>Base imposable: ${eur(r.base)}</b><br><span class="mut">IVA 21 %: ${eur(r.base * .21)} · Total: ${eur(r.base * 1.21)}</span></p>`;
}
f.onsubmit = e => { e.preventDefault(); const t = txt.value.trim(); if (t) { txt.value = ''; envia(t); } };

// --- veu: es grava al navegador i es transcriu al servidor (Whisper local) ---
let rec, trossos = [], ctx, an;
mic.onclick = async () => {
  if (rec && rec.state === 'recording') { rec.stop(); return; }
  try {
    const s = await navigator.mediaDevices.getUserMedia({audio: true});
    ctx = new AudioContext(); an = ctx.createAnalyser(); ctx.createMediaStreamSource(s).connect(an); const buf = new Uint8Array(an.fftSize);
    rec = new MediaRecorder(s); trossos = [];
    rec.ondataavailable = e => trossos.push(e.data);
    rec.onstop = async () => { s.getTracks().forEach(t => t.stop()); mic.classList.remove('on'); estatBolaSet('pensa', 'Transcrivint...');
      const fd = new FormData(); fd.append('audio', new Blob(trossos, {type: rec.mimeType}), 'veu.webm');
      try { const r = await fetch('/api/veu', {method: 'POST', body: fd}); const d = await r.json(); if (!r.ok) throw new Error(d.detail);
        if (d.text) envia(d.text); else estatBolaSet('', 'No t\'he sentit bé, torna-ho a provar'); }
      catch (x) { msg(x.message); estatBolaSet('', 'Escriu l\'ordre mentre no hi hagi veu'); } };
    rec.start(); mic.classList.add('on'); estatBolaSet('escolta', 'T\'escolto... prem un altre cop per acabar');
    (function n2() { if (rec.state === 'recording') { an.getByteTimeDomainData(buf); let m = 0; for (const v of buf) m = Math.max(m, Math.abs(v - 128)); bola.style.setProperty('--nivell', 1 + m / 160); requestAnimationFrame(n2); } else bola.style.setProperty('--nivell', 1); })();
  } catch (x) { msg('No puc fer servir el micròfon: ' + x.message); }
};

// --- catàleg ---
let tC; cq.oninput = () => { clearTimeout(tC); tC = setTimeout(async () => {
  if (cq.value.trim().length < 2) { cres.innerHTML = ''; return; }
  const d = await api('/api/cerca?n=30&q=' + encodeURIComponent(cq.value));
  cres.innerHTML = d.resultats.map(r => `<tr><td>${esc(r.descripcio)}<div class="mut pet">${esc(r.categoria || '')}</div></td><td class="pet">${esc(r.ref || r.codi)}</td><td><span class="xip">${esc(r.font)}</span></td><td style="text-align:right;white-space:nowrap">${eur(r.pvp)}</td></tr>`).join('') || '<tr><td colspan=4 class="mut">Sense resultats</td></tr>';
}, 200); };
api('/api/fonts').then(f => cfonts.textContent = f.map(x => `${x.nom}: ${x.n.toLocaleString('ca-ES')}`).join(' · '));
