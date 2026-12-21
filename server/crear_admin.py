"""Crea (o restableix) l'usuari administrador.  Ús: python -m server.crear_admin correu@exemple.com"""
import sys
from . import db
db.inicia()
email = sys.argv[1] if len(sys.argv) > 1 else input('Correu de l\'administrador: ')
pw = sys.argv[2] if len(sys.argv) > 2 else db.contrasenya_aleatoria()
u = db.q("SELECT id FROM usuaris WHERE email=?", (email,), un=True)
if u: db.q("UPDATE usuaris SET hash=?, rol='admin', actiu=1, canvia_pw=1, totp=NULL, totp_nou=NULL, totp_pas=0, totp_recuperacio=NULL WHERE id=?", (db.hash_pw(pw), u['id']))
else: db.q("INSERT INTO usuaris(email, nom, hash, rol, configurat, canvia_pw) VALUES (?,?,?,'admin',1,1)", (email, 'Administrador', db.hash_pw(pw)))
print(f"Administrador: {email}\nContrasenya: {pw}")
