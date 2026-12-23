"""Connector del model d'IA. Per defecte local (Ollama); opcionalment API (Anthropic) o Azure OpenAI (Microsoft Foundry).
Sense SDK: crides HTTP directes, perquè l'app no depengui de res extern per arrencar."""
import base64, json, time, urllib.request, urllib.error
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

def _url_azure(desplegament=None):
    dep = desplegament or config.AZURE_OPENAI_DEPLOYMENT
    base = config.AZURE_OPENAI_ENDPOINT.rstrip('/')
    if base.endswith('/openai/v1'): base = base[:-len('/openai/v1')]
    if config.AZURE_OPENAI_API_VERSION:
        return f"{base}/openai/deployments/{dep}/chat/completions?api-version={config.AZURE_OPENAI_API_VERSION}"
    return f"{base}/openai/v1/chat/completions"

def _cos_azure(msgs, json_mode, temperatura, desplegament=None):
    cos = {'model': desplegament or config.AZURE_OPENAI_DEPLOYMENT, 'messages': msgs, 'max_completion_tokens': 4096}
    if temperatura is not None: cos['temperature'] = temperatura
    if config.AZURE_OPENAI_RAONAMENT: cos['reasoning_effort'] = config.AZURE_OPENAI_RAONAMENT
    if json_mode: cos['response_format'] = {'type': 'json_object'}
    return cos

def _azure(sistema, missatges, json_mode, temperatura, desplegament=None):
    if not (config.AZURE_OPENAI_ENDPOINT and config.AZURE_OPENAI_API_KEY):
        raise ErrorLLM("Falten AZURE_OPENAI_ENDPOINT i AZURE_OPENAI_API_KEY al .env")
    sis = sistema or ''
    if isinstance(json_mode, dict):   # Ollama rep l'esquema a part; aquí va dins de les instruccions
        sis += '\n\nRespon NOMÉS amb un objecte JSON que segueixi aquest esquema:\n' + json.dumps(json_mode, ensure_ascii=False)
    elif json_mode:
        sis += '\n\nRespon NOMÉS amb un objecte JSON.'
    msgs = ([{'role': 'system', 'content': sis}] if sis else []) + missatges
    cos = _cos_azure(msgs, json_mode, temperatura, desplegament)
    esperes = [2, 5, 10]   # 429 (massa peticions) o error passatger d'Azure: s'espera i es torna a provar
    for _ in range(3 + len(esperes)):   # alguns models (gpt-5...) no accepten temperature o reasoning_effort: es treu i es torna a provar
        req = urllib.request.Request(_url_azure(desplegament), data=json.dumps(cos).encode(),
                                     headers={'Content-Type': 'application/json', 'api-key': config.AZURE_OPENAI_API_KEY})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                d = json.loads(r.read())
            return (d.get('choices') or [{}])[0].get('message', {}).get('content') or ''
        except urllib.error.HTTPError as e:
            cos_err = e.read().decode('utf-8', 'replace')
            tret = [k for k in ('temperature', 'reasoning_effort') if k in cos and k in cos_err]
            if e.code == 400 and tret:
                for k in tret: cos.pop(k)
                continue
            if e.code in (408, 429, 500, 502, 503, 504) and esperes:
                try: w = min(20.0, float(e.headers.get('retry-after') or 0)) or esperes[0]
                except Exception: w = esperes[0]
                esperes.pop(0); time.sleep(w); continue
            raise ErrorLLM(f"Azure OpenAI ha respost {e.code}: {cos_err[:300]}")
        except Exception as e:
            if esperes and isinstance(e, (TimeoutError, ConnectionError, urllib.error.URLError, OSError)):
                time.sleep(esperes.pop(0)); continue
            raise ErrorLLM(f"No s'ha pogut parlar amb Azure OpenAI: {e}")
    raise ErrorLLM("Azure OpenAI no ha acceptat la petició")

def xat(missatges, sistema='', json_mode=False, proveidor=None, temperatura=0.2, desplegament=None):
    """missatges = [{'role': 'user'|'assistant', 'content': str}] -> text de resposta"""
    p = proveidor or config.LLM_PROVEIDOR
    if p == 'anthropic':
        if not config.ANTHROPIC_API_KEY:
            raise ErrorLLM("Falta ANTHROPIC_API_KEY per fer servir l'API")
        r = _post('https://api.anthropic.com/v1/messages',
                  {'model': config.ANTHROPIC_MODEL, 'max_tokens': 4096, 'system': sistema, 'messages': missatges, 'temperature': temperatura},
                  {'x-api-key': config.ANTHROPIC_API_KEY, 'anthropic-version': '2023-06-01'})
        return ''.join(b.get('text', '') for b in r.get('content', []))
    if p == 'azure_openai':
        return _azure(sistema, missatges, json_mode, temperatura, desplegament)
    msgs = ([{'role': 'system', 'content': sistema}] if sistema else []) + missatges
    cos = {'model': config.OLLAMA_MODEL, 'messages': msgs, 'stream': False, 'options': {'temperature': temperatura}}
    if json_mode: cos['format'] = json_mode if isinstance(json_mode, dict) else 'json'   # esquema JSON (Ollama >= 0.5)
    cos['think'] = False
    cos['keep_alive'] = '60m'   # el model es queda carregat: la primera ordre és lenta, les següents no
    r = _post(config.OLLAMA_URL.rstrip('/') + '/api/chat', cos, {})
    return r.get('message', {}).get('content', '')

def mira(imatge, mime, text, sistema='', json_mode=True, proveidor=None):
    """Envia una imatge (bytes) i una pregunta a un model que llegeix imatges. Retorna el text de la resposta."""
    p = proveidor or config.LLM_PROVEIDOR
    b64 = base64.b64encode(imatge).decode()
    if p == 'azure_openai':
        cont = [{'type': 'text', 'text': text}, {'type': 'image_url', 'image_url': {'url': f'data:{mime};base64,{b64}', 'detail': 'high'}}]
        return _azure(sistema, [{'role': 'user', 'content': cont}], json_mode, 0.1, config.AZURE_OPENAI_DEPLOYMENT_VISIO)
    if p == 'anthropic':
        if not config.ANTHROPIC_API_KEY:
            raise ErrorLLM("Falta ANTHROPIC_API_KEY per fer servir l'API")
        cont = [{'type': 'image', 'source': {'type': 'base64', 'media_type': mime, 'data': b64}}, {'type': 'text', 'text': text}]
        r = _post('https://api.anthropic.com/v1/messages',
                  {'model': config.ANTHROPIC_MODEL, 'max_tokens': 4096, 'system': sistema, 'messages': [{'role': 'user', 'content': cont}]},
                  {'x-api-key': config.ANTHROPIC_API_KEY, 'anthropic-version': '2023-06-01'})
        return ''.join(b.get('text', '') for b in r.get('content', []))
    raise ErrorLLM("Per llegir fotos cal el model del núvol (Azure OpenAI o Claude): el model local no en sap.")

def estat():
    """Comprova si el model configurat respon (per al panell d'admin)."""
    p = config.LLM_PROVEIDOR
    if p == 'anthropic':
        return {'proveidor': p, 'model': config.ANTHROPIC_MODEL, 'ok': bool(config.ANTHROPIC_API_KEY)}
    if p == 'azure_openai':
        return {'proveidor': p, 'model': config.AZURE_OPENAI_DEPLOYMENT,
                'ok': bool(config.AZURE_OPENAI_ENDPOINT and config.AZURE_OPENAI_API_KEY)}
    try:
        with urllib.request.urlopen(config.OLLAMA_URL.rstrip('/') + '/api/tags', timeout=3) as r:
            models = [m['name'] for m in json.loads(r.read()).get('models', [])]
        return {'proveidor': p, 'model': config.OLLAMA_MODEL, 'ok': config.OLLAMA_MODEL in models, 'disponibles': models}
    except Exception as e:
        return {'proveidor': p, 'model': config.OLLAMA_MODEL, 'ok': False, 'error': str(e)}
