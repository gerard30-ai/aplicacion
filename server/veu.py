"""Transcripció de veu local amb Whisper (faster-whisper). Res surt de l'ordinador.
Instal·lar:  pip install faster-whisper   (model per defecte 'small', ~500 MB, es baixa el primer cop)"""
import os, tempfile, threading
MODEL = os.environ.get('WHISPER_MODEL', 'small')
_model, _lock = None, threading.Lock()

def disponible():
    try:
        import faster_whisper  # noqa
        return True
    except ImportError:
        return False

def transcriu(dades: bytes, idioma=None) -> str:
    global _model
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
