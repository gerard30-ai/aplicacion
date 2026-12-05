"""Motor del flux d'agents: cada agent és un pas que es registra (estat, temps, entrada/sortida, error, logs)
perquè el panell d'admin el pugui seguir en temps real."""
import json, time, traceback, threading, queue
from .. import db

# Definició del flux (l'ordre és el del panell)
AGENTS = [
    {'id': 'interpret',  'nom': 'Intèrpret',   'desc': "Entén l'ordre (veu o text) i en treu client, obra i feines"},
    {'id': 'cercador',   'nom': 'Cercador',    'desc': 'Busca cada material al catàleg (RAG propi)'},
    {'id': 'calculista', 'nom': 'Calculista',  'desc': "Quantitats, hores d'oficial/ajudant i preus"},
    {'id': 'redactor',   'nom': 'Redactor',    'desc': 'Munta partides i línies amb el format de l\'empresa'},
    {'id': 'revisor',    'nom': 'Revisor',     'desc': 'Comprova regles: sense descomptes, 15 % subcontractes, condicions'},
    {'id': 'maquetador', 'nom': 'Maquetador',  'desc': 'Genera el PDF client i el detall intern'},
]

# subscriptors en temps real (panell d'admin i vista prèvia): cues per execució o globals
_subs = []
_subs_lock = threading.Lock()

def subscriu():
    qq = queue.Queue(); 
    with _subs_lock: _subs.append(qq)
    return qq

def dessubscriu(qq):
    with _subs_lock:
        if qq in _subs: _subs.remove(qq)

def _emet(ev):
    with _subs_lock:
        for qq in list(_subs): qq.put(ev)

class Execucio:
    def __init__(self, usuari_id, ordre, pressupost_id=None, on_event=None):
        self.on_event = on_event
        self.id = db.q("INSERT INTO execucions(usuari_id, ordre, pressupost_id) VALUES (?,?,?)", (usuari_id, ordre, pressupost_id))
        self.usuari_id = usuari_id
        self._e({'tipus': 'execucio', 'id': self.id, 'estat': 'en_curs', 'usuari_id': usuari_id})

    def _e(self, ev):
        _emet(ev)
        if self.on_event: self.on_event(ev)

    def emet_client(self, ev):
        if self.on_event: self.on_event(ev)

    def log(self, agent, missatge, nivell='info'):
        db.q("INSERT INTO logs(execucio_id, agent, nivell, missatge) VALUES (?,?,?,?)", (self.id, agent, nivell, missatge))
        self._e({'tipus': 'log', 'execucio': self.id, 'agent': agent, 'nivell': nivell, 'missatge': missatge})

    def pas(self, agent, funcio, entrada):
        pid = db.q("INSERT INTO passos(execucio_id, agent, estat, entrada) VALUES (?,?,?,?)",
                   (self.id, agent, 'treballant', json.dumps(entrada, ensure_ascii=False, default=str)[:20000]))
        self._e({'tipus': 'pas', 'execucio': self.id, 'agent': agent, 'estat': 'treballant'})
        t0 = time.time()
        try:
            sortida = funcio(entrada, self)
            db.q("UPDATE passos SET estat='fet', fi=strftime('%Y-%m-%d %H:%M:%f','now'), sortida=? WHERE id=?",
                 (json.dumps(sortida, ensure_ascii=False, default=str)[:50000], pid))
            self._e({'tipus': 'pas', 'execucio': self.id, 'agent': agent, 'estat': 'fet', 'segons': round(time.time() - t0, 2), 'sortida': sortida})
            return sortida
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
            db.q("UPDATE passos SET estat='error', fi=strftime('%Y-%m-%d %H:%M:%f','now'), error=? WHERE id=?",
                 (err + '\n' + traceback.format_exc()[-3000:], pid))
            self.log(agent, err, 'error')
            self._e({'tipus': 'pas', 'execucio': self.id, 'agent': agent, 'estat': 'error', 'error': err})
            raise

    def acaba(self, error=None):
        db.q("UPDATE execucions SET estat=?, fi=strftime('%Y-%m-%d %H:%M:%f','now'), error=? WHERE id=?",
             ('error' if error else 'fet', error, self.id))
        self._e({'tipus': 'execucio', 'id': self.id, 'estat': 'error' if error else 'fet', 'error': error})
