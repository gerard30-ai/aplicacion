"""Proves del connector Azure OpenAI sense xarxa (es simula el servidor)."""
import io, json, urllib.error
from server import config
from server.agents import llm

class Resp(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False

def _prepara(monkeypatch, crides, respostes):
    monkeypatch.setattr(config, 'AZURE_OPENAI_ENDPOINT', 'https://prova.openai.azure.com/')
    monkeypatch.setattr(config, 'AZURE_OPENAI_API_KEY', 'clau-falsa')
    monkeypatch.setattr(config, 'AZURE_OPENAI_DEPLOYMENT', 'cervell')
    monkeypatch.setattr(config, 'AZURE_OPENAI_API_VERSION', '')
    monkeypatch.setattr(config, 'AZURE_OPENAI_RAONAMENT', '')
    def obre(req, timeout=0):
        crides.append((req.full_url, json.loads(req.data), dict(req.headers)))
        r = respostes.pop(0)
        if isinstance(r, Exception): raise r
        return Resp(json.dumps(r).encode())
    monkeypatch.setattr(llm.urllib.request, 'urlopen', obre)

def test_crida_v1_amb_esquema(monkeypatch):
    crides = []
    _prepara(monkeypatch, crides, [{'choices': [{'message': {'content': '{"accions": []}'}}]}])
    out = llm.xat([{'role': 'user', 'content': 'hola'}], sistema='SIST', json_mode={'type': 'object'}, proveidor='azure_openai')
    assert out == '{"accions": []}'
    url, cos, caps = crides[0]
    assert url == 'https://prova.openai.azure.com/openai/v1/chat/completions'
    assert cos['model'] == 'cervell' and cos['response_format'] == {'type': 'json_object'}
    assert 'esquema' in cos['messages'][0]['content'] and caps.get('Api-key') == 'clau-falsa'

def test_treu_temperature_si_el_model_no_la_vol(monkeypatch):
    crides = []
    err = urllib.error.HTTPError('u', 400, 'bad', {}, io.BytesIO(b'Unsupported value: temperature'))
    _prepara(monkeypatch, crides, [err, {'choices': [{'message': {'content': 'ok'}}]}])
    assert llm.xat([{'role': 'user', 'content': 'x'}], proveidor='azure_openai') == 'ok'
    assert 'temperature' in crides[0][1] and 'temperature' not in crides[1][1]

def test_url_amb_api_version(monkeypatch):
    monkeypatch.setattr(config, 'AZURE_OPENAI_ENDPOINT', 'https://r.services.ai.azure.com')
    monkeypatch.setattr(config, 'AZURE_OPENAI_DEPLOYMENT', 'cervell')
    monkeypatch.setattr(config, 'AZURE_OPENAI_API_VERSION', '2024-10-21')
    assert llm._url_azure() == 'https://r.services.ai.azure.com/openai/deployments/cervell/chat/completions?api-version=2024-10-21'
