"""Connector del model d'IA. Per defecte local (Ollama); opcionalment API (Anthropic).
Sense SDK: crides HTTP directes, perquè l'app no depengui de res extern per arrencar."""
import json, urllib.request
from .. import config

class ErrorLLM(Exception):
    pass

def _post(url, cos, capcaleres, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(cos).encode(), headers={'Content-Type': 'application/json', **capcaleres})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:
        raise ErrorLLM(f"No s'ha pogut parlar amb el model ({url}): {e}")

def xat(missatges, sistema='', json_mode=False, proveidor=None, temperatura=0.2):
    """missatges = [{'role': 'user'|'assistant', 'content': str}] -> text de resposta"""
    p = proveidor or config.LLM_PROVEIDOR
    if p == 'anthropic':
        if not config.ANTHROPIC_API_KEY:
            raise ErrorLLM("Falta ANTHROPIC_API_KEY per fer servir l'API")
        r = _post('https://api.anthropic.com/v1/messages',
                  {'model': config.ANTHROPIC_MODEL, 'max_tokens': 4096, 'system': sistema, 'messages': missatges, 'temperature': temperatura},
                  {'x-api-key': config.ANTHROPIC_API_KEY, 'anthropic-version': '2023-06-01'})
        return ''.join(b.get('text', '') for b in r.get('content', []))
    msgs = ([{'role': 'system', 'content': sistema}] if sistema else []) + missatges
    cos = {'model': config.OLLAMA_MODEL, 'messages': msgs, 'stream': False, 'options': {'temperature': temperatura}}
    if json_mode: cos['format'] = json_mode if isinstance(json_mode, dict) else 'json'   # esquema JSON (Ollama >= 0.5)
    cos['think'] = False
    cos['keep_alive'] = '60m'   # el model es queda carregat: la primera ordre és lenta, les següents no
    r = _post(config.OLLAMA_URL.rstrip('/') + '/api/chat', cos, {})
    return r.get('message', {}).get('content', '')

def estat():
    """Comprova si el model configurat respon (per al panell d'admin)."""
    p = config.LLM_PROVEIDOR
    if p == 'anthropic':
        return {'proveidor': p, 'model': config.ANTHROPIC_MODEL, 'ok': bool(config.ANTHROPIC_API_KEY)}
    try:
        with urllib.request.urlopen(config.OLLAMA_URL.rstrip('/') + '/api/tags', timeout=3) as r:
            models = [m['name'] for m in json.loads(r.read()).get('models', [])]
        return {'proveidor': p, 'model': config.OLLAMA_MODEL, 'ok': config.OLLAMA_MODEL in models, 'disponibles': models}
    except Exception as e:
        return {'proveidor': p, 'model': config.OLLAMA_MODEL, 'ok': False, 'error': str(e)}
