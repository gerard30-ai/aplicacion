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
            _model = WhisperModel(MODEL, device='auto', compute_type='int8')
    with tempfile.NamedTemporaryFile(suffix='.webm', delete=False) as f:
        f.write(dades); p = f.name
    try:
        segs, _ = _model.transcribe(p, language=idioma, vad_filter=True,
                                    initial_prompt="Pressupost d'instal·lació: cable, endolls, Efapel, Chint, Saltoki, magnetotèrmic, split, caldera.")
        return ' '.join(s.text.strip() for s in segs).strip()
    finally:
        os.remove(p)
