"""Empresa de demostració, sense cap dada real: «Instal·lacions Exemple».
Ús:  python -m server.demo            (crea o reinicia l'usuari demo@exemple.cat i n'escriu la contrasenya)
Fa servir només les tarifes públiques (PVP); cap preu net, descompte ni pressupost de ningú."""
import json, secrets
from . import db

EMPRESA = {'nom': 'INSTAL·LACIONS EXEMPLE SL', 'adreca': "C/ de l'Ofici 3, 08000 Barcelona", 'telefon': '930 000 000',
           'email': 'hola@exemple.cat', 'nif': 'B00000000', 'color': '#0b5563'}
CONFIG = {'empresa': EMPRESA, 'idioma': 'ca', 'iva': 21, 'preu_oficial': 38, 'preu_ajudant': 25, 'preu_parella': 63,
          'recarrec_material': 0, 'marques': {'mecanismes': 'Simon', 'proteccions': 'Hager', 'aire': 'Mitsubishi'},
          'condicions': ['Validesa de l’oferta: 30 dies.', '50 % a l’acceptació i 50 % en acabar la feina.', 'Garantia de 2 anys en mà d’obra i la del fabricant en els aparells.']}

def crea(email='demo@exemple.cat'):
    db.inicia(); pw = secrets.token_urlsafe(9)
    u = db.q("SELECT id FROM usuaris WHERE email=?", (email,), un=True)
    if u: uid = u['id']; db.q("UPDATE usuaris SET hash=?, actiu=1, configurat=1 WHERE id=?", (db.hash_pw(pw), uid))
    else:
        uid = db.q("INSERT INTO usuaris(email, nom, empresa, hash, configurat) VALUES (?,?,?,?,1)", (email, 'Demo', EMPRESA['nom'], db.hash_pw(pw)))
        try: db.q("UPDATE usuaris SET empresa_id=?, rol_empresa='propietari' WHERE id=?", (uid, uid))
        except Exception: pass
    db.q("INSERT OR REPLACE INTO configuracions(usuari_id, dades) VALUES (?,?)", (uid, json.dumps(CONFIG, ensure_ascii=False)))
    return uid, pw

if __name__ == '__main__':
    uid, pw = crea()
    print(f"Empresa de demostració a punt (usuari {uid}).\nEntra a /login amb demo@exemple.cat i la contrasenya: {pw}")
