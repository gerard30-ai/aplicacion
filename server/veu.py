"""Transcripció de veu local amb Whisper (faster-whisper). Res surt de l'ordinador.
Instal·lar:  pip install faster-whisper   (model per defecte 'small', ~500 MB, es baixa el primer cop)"""
import os, tempfile, threading
MODEL = os.environ.get('WHISPER_MODEL', 'small')
_model, _lock = None, threading.Lock()

def azure_actiu():
    return bool(os.environ.get('AZURE_SPEECH_KEY') and (os.environ.get('AZURE_SPEECH_REGION') or os.environ.get('AZURE_SPEECH_ENDPOINT')))

def transcriu_azure(dades: bytes, idioma='ca-ES') -> str:
    """Azure AI Speech, transcripció ràpida (REST). Català = ca-ES. La clau només és a l'entorn (.env), mai al codi."""
    import json, uuid, urllib.request
    base = (os.environ.get('AZURE_SPEECH_ENDPOINT') or f"https://{os.environ['AZURE_SPEECH_REGION']}.api.cognitive.microsoft.com").rstrip('/')
    b = uuid.uuid4().hex
    loc = {'ca': 'ca-ES', 'es': 'es-ES', 'en': 'en-GB'}.get(idioma or 'ca', idioma or 'ca-ES')
    locs = [loc] + ([l for l in ('es-ES',) if l != loc] if loc == 'ca-ES' else [])   # els instal·ladors barregen català i castellà
    defin = json.dumps({'locales': locs, 'profanityFilterMode': 'None'})
    cos = (f'--{b}\r\nContent-Disposition: form-data; name="definition"\r\nContent-Type: application/json\r\n\r\n{defin}\r\n'
           f'--{b}\r\nContent-Disposition: form-data; name="audio"; filename="a.webm"\r\nContent-Type: audio/webm\r\n\r\n').encode() + dades + f'\r\n--{b}--\r\n'.encode()
    req = urllib.request.Request(base + '/speechtotext/transcriptions:transcribe?api-version=2024-11-15', data=cos,
                                 headers={'Ocp-Apim-Subscription-Key': os.environ['AZURE_SPEECH_KEY'], 'Content-Type': f'multipart/form-data; boundary={b}'})
    with urllib.request.urlopen(req, timeout=60) as r: res = json.loads(r.read())
    return ' '.join(x.get('text', '') for x in res.get('combinedPhrases', [])).strip()

def disponible():
    if azure_actiu(): return True
    try:
        import faster_whisper  # noqa
        return True
    except ImportError:
        return False

def transcriu(dades: bytes, idioma=None) -> str:
    global _model
    if azure_actiu():
        try: return transcriu_azure(dades, idioma or 'ca')
        except Exception as e:   # si Azure falla i hi ha Whisper local, es fa servir
            print('Azure Speech ha fallat:', str(e)[:120])
            try: import faster_whisper  # noqa
            except ImportError: raise
    from faster_whisper import WhisperModel
    with _lock:
        if _model is None:
            dev = os.environ.get('WHISPER_DEVICE', 'auto')
            try:
                _model = WhisperModel(MODEL, device=dev, compute_type='int8')
            except Exception:
                if dev == 'cpu': raise
                _model = WhisperModel(MODEL, device='cpu', compute_type='int8')   # sense CUDA (DLL) -> CPU
    with tempfile.NamedTemporaryFile(suffix='.webm', delete=False) as f:
        f.write(dades); p = f.name
    kw = dict(language=idioma, vad_filter=True, beam_size=1,
              initial_prompt="Pressupost d'instal·lació: cable, endolls, Efapel, Chint, Saltoki, magnetotèrmic, diferencial, split, caldera.")
    try:
        try:
            segs = list(_model.transcribe(p, **kw)[0])
        except RuntimeError as e:   # error de CUDA en temps d'execució (cuBLAS/cuDNN que falten): passa a CPU
            if 'cu' not in str(e).lower(): raise
            with _lock:
                _model = WhisperModel(MODEL, device='cpu', compute_type='int8')
            segs = list(_model.transcribe(p, **kw)[0])
        return ' '.join(x.text.strip() for x in segs).strip()
    finally:
        os.remove(p)


# ---------- veu en directe (el navegador parla amb Azure amb un testimoni de 10 min; la clau no surt mai del servidor) ----------
_tok = {'t': '', 'fins': 0}
def regio(): return os.environ.get('AZURE_SPEECH_REGION', '')

def testimoni() -> dict:
    """Testimoni curt d'Azure Speech per al dictat en directe. Es reutilitza 8 minuts."""
    import time, urllib.request
    if not (os.environ.get('AZURE_SPEECH_KEY') and regio()): return {}
    if _tok['fins'] > time.time(): return {'token': _tok['t'], 'regio': regio()}
    req = urllib.request.Request(f"https://{regio()}.api.cognitive.microsoft.com/sts/v1.0/issueToken", data=b'', method='POST',
                                 headers={'Ocp-Apim-Subscription-Key': os.environ['AZURE_SPEECH_KEY'], 'Content-Length': '0'})
    with urllib.request.urlopen(req, timeout=15) as r: t = r.read().decode()
    _tok.update(t=t, fins=time.time() + 480)
    return {'token': t, 'regio': regio()}

VEUS = {'ca': ('ca-ES', 'ca-ES-JoanaNeural'), 'es': ('es-ES', 'es-ES-ElviraNeural'), 'en': ('en-GB', 'en-GB-SoniaNeural')}
def parla(text: str, idioma='ca') -> bytes:
    """Resposta parlada (Azure TTS neuronal). Torna MP3."""
    import urllib.request
    from xml.sax.saxutils import escape
    loc, veu_ = VEUS.get(idioma or 'ca', VEUS['ca'])
    ssml = f"<speak version='1.0' xml:lang='{loc}'><voice name='{veu_}'><prosody rate='-5%'>{escape(text[:700])}</prosody></voice></speak>".encode('utf-8')
    req = urllib.request.Request(f"https://{regio()}.tts.speech.microsoft.com/cognitiveservices/v1", data=ssml, method='POST',
                                 headers={'Ocp-Apim-Subscription-Key': os.environ['AZURE_SPEECH_KEY'], 'Content-Type': 'application/ssml+xml',
                                          'X-Microsoft-OutputFormat': 'audio-24khz-48kbitrate-mono-mp3', 'User-Agent': 'pressupost-per-veu'})
    with urllib.request.urlopen(req, timeout=20) as r: return r.read()
