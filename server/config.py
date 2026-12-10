"""Configuració de l'app (tot via variables d'entorn o fitxer .env, cap servei extern obligatori)."""
import os, re, secrets
ARREL = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DADES = os.path.join(ARREL, 'dades')

def _env_file():
    p = os.path.join(ARREL, '.env')
    if os.path.exists(p):
        for l in open(p, encoding='utf-8'):
            l = l.strip()
            if l and not l.startswith('#') and '=' in l:
                k, v = l.split('=', 1)
                v = re.split(r'\s+#', v, 1)[0]  # treu comentaris al final de línia
                os.environ.setdefault(k.strip(), v.strip().strip('"\''))
_env_file()
# Carpeta de dades privades (catàlegs, preus, base de dades, PDF). Mai es puja al repositori.
DADES = os.path.abspath(os.environ.get('DADES_DIR') or DADES)

def _secret():
    p = os.path.join(DADES, '.secret')
    if not os.path.exists(p):
        os.makedirs(DADES, exist_ok=True); open(p, 'w').write(secrets.token_hex(32))
    return open(p).read().strip()

SECRET = os.environ.get('APP_SECRET') or _secret()
DB_APP = os.path.join(DADES, 'app.db')
# Model d'IA: 'ollama' (local, per defecte) o 'anthropic' (API opcional)
LLM_PROVEIDOR = os.environ.get('LLM_PROVEIDOR', 'ollama')
OLLAMA_URL = os.environ.get('OLLAMA_URL', 'http://localhost:11434')
OLLAMA_MODEL = os.environ.get('OLLAMA_MODEL', 'qwen3:4b')
ANTHROPIC_API_KEY = os.environ.get('ANTHROPIC_API_KEY', '')
ANTHROPIC_MODEL = os.environ.get('ANTHROPIC_MODEL', 'claude-sonnet-5-5')
# Azure OpenAI (Microsoft Foundry): LLM_PROVEIDOR=azure_openai
AZURE_OPENAI_ENDPOINT = os.environ.get('AZURE_OPENAI_ENDPOINT', '')       # https://<recurs>.openai.azure.com o https://<recurs>.services.ai.azure.com
AZURE_OPENAI_API_KEY = os.environ.get('AZURE_OPENAI_API_KEY', '')
AZURE_OPENAI_DEPLOYMENT = os.environ.get('AZURE_OPENAI_DEPLOYMENT', 'cervell')
AZURE_OPENAI_DEPLOYMENT_INTERPRET = os.environ.get('AZURE_OPENAI_DEPLOYMENT_INTERPRET', '')   # model més potent per entendre les ordres (buit = el mateix 'cervell')
AZURE_OPENAI_DEPLOYMENT_VISIO = os.environ.get('AZURE_OPENAI_DEPLOYMENT_VISIO', '')   # model que llegeix imatges (buit = el mateix 'cervell')
AZURE_OPENAI_API_VERSION = os.environ.get('AZURE_OPENAI_API_VERSION', '')  # buit = API v1; si no, p. ex. 2024-10-21
AZURE_OPENAI_RAONAMENT = os.environ.get('AZURE_OPENAI_RAONAMENT', '')      # models gpt-5: minimal/low/medium (buit = no s'envia)
# Correu del formulari de contacte (opcional; si no hi és, només es desa a la base de dades)
SMTP_HOST = os.environ.get('SMTP_HOST', ''); SMTP_PORT = int(os.environ.get('SMTP_PORT', '587'))
SMTP_USER = os.environ.get('SMTP_USER', ''); SMTP_PASS = os.environ.get('SMTP_PASS', '')
CONTACTE_DESTI = os.environ.get('CONTACTE_DESTI', '')

# Multiusuari: id de l'usuari propietari de les fonts privades (base de preus, partides, històric). Buit = ús local, sense filtre.
PROPIETARI_ID = os.environ.get('PROPIETARI_ID', '').strip()
