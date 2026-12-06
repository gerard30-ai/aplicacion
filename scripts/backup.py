"""Còpia de seguretat de les dades de l'app (base de dades coherent + fitxers de clients). Es pot posar al cron cada nit:
    python scripts/backup.py [destí]      (per defecte ./copies; guarda les 14 últimes)
El catàleg (cataleg.db) no es copia: es torna a construir. La còpia ha de sortir del servidor (disc a part o Azure Blob): vegeu deploy/DESPLEGAMENT.md."""
import os, shutil, sqlite3, sys, tempfile, time, zipfile
ARREL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADES = os.path.abspath(os.environ.get('DADES_DIR') or os.path.join(ARREL, 'dades'))

def copia(desti, mantén=14):
    os.makedirs(desti, exist_ok=True); nom = os.path.join(desti, time.strftime('dades_%Y%m%d_%H%M%S.zip'))
    with tempfile.TemporaryDirectory() as tmp:
        origen = os.path.join(DADES, 'app.db'); db_copia = os.path.join(tmp, 'app.db')
        s = sqlite3.connect(origen); d = sqlite3.connect(db_copia); s.backup(d); d.close(); s.close()   # còpia coherent amb el servidor en marxa
        with zipfile.ZipFile(nom, 'w', zipfile.ZIP_DEFLATED) as z:
            z.write(db_copia, 'app.db')
            for sub in ('usuaris', 'pressupostos', 'plantilles'):
                for r, _, fs in os.walk(os.path.join(DADES, sub)):
                    for f in fs:
                        if f == 'cataleg.db': continue
                        z.write(os.path.join(r, f), os.path.relpath(os.path.join(r, f), DADES))
    vells = sorted(f for f in os.listdir(desti) if f.startswith('dades_') and f.endswith('.zip'))[:-mantén]
    for v in vells: os.remove(os.path.join(desti, v))
    return nom

if __name__ == '__main__':
    print(copia(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ARREL, 'copies')))
