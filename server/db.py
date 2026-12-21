"""Base de dades de l'app (SQLite, un sol fitxer: dades/app.db)."""
import sqlite3, json, hashlib, secrets, threading
from .config import DB_APP

_lock = threading.Lock()
ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuaris(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, nom TEXT, empresa TEXT,
  hash TEXT NOT NULL, rol TEXT NOT NULL DEFAULT 'client', actiu INT NOT NULL DEFAULT 1,
  configurat INT NOT NULL DEFAULT 0, creat TEXT DEFAULT (datetime('now')), ultim_acces TEXT);
CREATE TABLE IF NOT EXISTS configuracions(usuari_id INTEGER PRIMARY KEY REFERENCES usuaris(id), dades TEXT, actualitzat TEXT DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS contactes(id INTEGER PRIMARY KEY, nom TEXT, email TEXT, telefon TEXT, empresa TEXT, missatge TEXT,
  llegit INT DEFAULT 0, creat TEXT DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS pressupostos(id INTEGER PRIMARY KEY, usuari_id INTEGER REFERENCES usuaris(id), numero TEXT, client TEXT,
  obra TEXT, estat TEXT DEFAULT 'esborrany', dades TEXT, total REAL, creat TEXT DEFAULT (datetime('now')), actualitzat TEXT DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS execucions(id INTEGER PRIMARY KEY, usuari_id INTEGER, pressupost_id INTEGER, ordre TEXT,
  estat TEXT DEFAULT 'en_curs', inici TEXT DEFAULT (strftime('%Y-%m-%d %H:%M:%f','now')), fi TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS passos(id INTEGER PRIMARY KEY, execucio_id INTEGER REFERENCES execucions(id), agent TEXT, estat TEXT,
  inici TEXT DEFAULT (strftime('%Y-%m-%d %H:%M:%f','now')), fi TEXT, entrada TEXT, sortida TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS partides(id INTEGER PRIMARY KEY, usuari_id INTEGER REFERENCES usuaris(id), nom TEXT NOT NULL, unitat TEXT DEFAULT 'ud',
  components TEXT DEFAULT '[]', hores_oficial REAL DEFAULT 0, hores_ajudant REAL DEFAULT 0, notes TEXT,
  creat TEXT DEFAULT (datetime('now')), actualitzat TEXT DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY, execucio_id INTEGER, agent TEXT, nivell TEXT, missatge TEXT,
  moment TEXT DEFAULT (strftime('%Y-%m-%d %H:%M:%f','now')));
"""

def con():
    c = sqlite3.connect(DB_APP, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA journal_mode=WAL'); c.execute('PRAGMA foreign_keys=ON')
    return c

def inicia():
    with con() as c:
        c.executescript(ESQUEMA)
        # multiempresa: empresa_id = id del propietari (clau de les dades de l'empresa); rol_empresa = propietari|oficial|ajudant
        ucols = [r[1] for r in c.execute('PRAGMA table_info(usuaris)')]
        if 'empresa_id' not in ucols: c.execute('ALTER TABLE usuaris ADD COLUMN empresa_id INTEGER')
        if 'rol_empresa' not in ucols: c.execute("ALTER TABLE usuaris ADD COLUMN rol_empresa TEXT NOT NULL DEFAULT 'propietari'")
        if 'canvia_pw' not in ucols: c.execute('ALTER TABLE usuaris ADD COLUMN canvia_pw INTEGER NOT NULL DEFAULT 0')   # contrasenya provisional: cal canviar-la en entrar
        for col, tip in (('totp', 'TEXT'), ('totp_nou', 'TEXT'), ('totp_pas', 'INTEGER DEFAULT 0'), ('totp_recuperacio', 'TEXT')):   # doble factor
            if col not in ucols: c.execute(f'ALTER TABLE usuaris ADD COLUMN {col} {tip}')
        c.execute("UPDATE usuaris SET empresa_id=id WHERE empresa_id IS NULL")
        cols = [r[1] for r in c.execute('PRAGMA table_info(execucions)')]
        if 'resposta' not in cols: c.execute('ALTER TABLE execucions ADD COLUMN resposta TEXT')

def q(sql, args=(), un=False):
    with _lock, con() as c:
        cur = c.execute(sql, args)
        if sql.lstrip().upper().startswith(('INSERT', 'UPDATE', 'DELETE')):
            return cur.lastrowid
        rows = [dict(r) for r in cur.fetchall()]
        return (rows[0] if rows else None) if un else rows

# --- contrasenyes (scrypt, sense dependències) ---
def hash_pw(pw: str) -> str:
    salt = secrets.token_bytes(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${h.hex()}"

def check_pw(pw: str, stored: str) -> bool:
    try:
        _, s, h = stored.split('$')
        return secrets.compare_digest(hashlib.scrypt(pw.encode(), salt=bytes.fromhex(s), n=2**14, r=8, p=1).hex(), h)
    except Exception:
        return False

def contrasenya_aleatoria():
    alf = 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    return '-'.join(''.join(secrets.choice(alf) for _ in range(4)) for _ in range(3))
