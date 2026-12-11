"""Cercador local del catàleg (BM25 sobre SQLite FTS5 + prioritat de font)."""
import json, os, re, sqlite3
from .text import termes_consulta, normalitza, MARQUES
PREFIX = {v: k for k, v in MARQUES.items()}   # marca -> prefix de Saltoki (chint -> ktc)
from .index import DB

class Cercador:
    def __init__(self, db_path=DB):
        self.db = sqlite3.connect(db_path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.prio = {r['id']: r['prioritat'] for r in self.db.execute("SELECT id, prioritat FROM fonts")}

    def _match(self, grups, prefix=True):
        parts = []
        for g in grups:
            alt = [(f'"{t}"*' if prefix and len(t) >= 3 and not t[0].isdigit() else f'"{t}"') for t in g]
            parts.append('(' + ' OR '.join(alt) + ')')
        return ' AND '.join(parts)

    def cerca(self, q, n=10, font=None, tipus=None, nomes_amb_preu=True, prefereix=(), excloure_fonts=()):
        grups = termes_consulta(q)
        if not grups: return []
        res = []; reserva = []
        ex_sql = (" AND a.font NOT IN (" + ','.join('?' * len(excloure_fonts)) + ")") if excloure_fonts else ""
        ex_args = list(excloure_fonts)
        # 1) tots els termes; 2) si no hi ha res, relaxa traient l'últim terme cada cop
        variants = [grups] + [grups[:i] + grups[i + 1:] for i in range(len(grups) - 1, 0, -1)] if len(grups) >= 3 else [grups]   # 2) si no, treu UN terme (el que sigui: «endoll doble estanc» -> sense «doble»)
        variants += [grups[:k] for k in range(len(grups) - 1, max(0, len(grups) - 3), -1)]   # 3) si encara no, treu els últims
        for gs in variants:
            if reserva and len(gs) < len(grups) - 1: break   # amb la reserva no es relaxa més d'un terme (seria una altra peça)
            sql = """SELECT a.*, bm25(idx, 1.0, 0.3) AS score FROM idx JOIN articles a ON a.id = idx.rowid LEFT JOIN fonts f ON f.id = a.font
                     WHERE idx MATCH ?""" + (" AND a.font = ?" if font else "") + (" AND a.tipus = ?" if tipus else "") + ex_sql + \
                  (" AND a.pvp IS NOT NULL AND a.pvp > 0" if nomes_amb_preu else "") + " ORDER BY score - 1.5 * COALESCE(f.prioritat, 1) LIMIT " + str(max(200, n * 2))
            args = [self._match(gs)] + ([font] if font else []) + ([tipus] if tipus else []) + ex_args
            res = self.db.execute(sql, args).fetchall()
            if res and any(self.prio.get(r['font'], 1) > -5 for r in res): break
            reserva = reserva or res; res = []   # només hi ha fonts de reserva (Escoda): prova si relaxant surt una font millor
        res = res or reserva
        if not res:   # res amb tots els números: busca només per paraules i deixa a dalt els que porten més números de la petició
            parau = [g for g in grups if not any(t.isdigit() or re.fullmatch(r'\d+p?\d*', t) for t in g)]
            nums = [t for g in grups for t in g if t.isdigit()]
            if parau and nums:
                sql = ("SELECT a.*, bm25(idx, 1.0, 0.3) AS score FROM idx JOIN articles a ON a.id = idx.rowid LEFT JOIN fonts f ON f.id = a.font WHERE idx MATCH ?"
                       + (" AND a.font = ?" if font else "") + (" AND a.tipus = ?" if tipus else "") + ex_sql
                       + (" AND a.pvp IS NOT NULL AND a.pvp > 0" if nomes_amb_preu else "") + " ORDER BY score - 1.5 * COALESCE(f.prioritat, 1) LIMIT 400")
                cand = []
                for k in range(len(parau), 0, -1):   # si encara no hi ha res, treu paraules des del final
                    args = [self._match(parau[:k])] + ([font] if font else []) + ([tipus] if tipus else []) + ex_args
                    cand = self.db.execute(sql, args).fetchall()
                    if cand: break
                def n_ok(r):
                    d = set(normalitza(r['descripcio']).split()); return sum(1 for t in nums if t in d)
                res = [r for r in sorted(cand, key=lambda r: -n_ok(r)) if n_ok(r) >= max(1, len(nums) - 1)][:200]
        out = []
        for r in res:
            d = dict(r)
            d['extra'] = json.loads(d['extra'] or '{}')
            punt = -d.pop('score') + 1.5 * self.prio.get(d['font'], 1)
            paraules = [w for w in normalitza(d['descripcio']).split() if w not in ('ml', 'ud', 'm2')][:3]
            if any(w.startswith(t) for t in grups[0] for w in paraules[:2]): punt += 2.5   # l'article ÉS el que es busca
            if prefereix:
                txt = ' ' + normalitza(d['descripcio']) + ' '
                if any(f' {m} ' in txt or (PREFIX.get(m) and txt.startswith(' ' + PREFIX[m] + ' ')) for m in prefereix): punt += 1.5
            d['puntuacio'] = round(punt, 3)
            out.append(d)
        out.sort(key=lambda d: (-round(d['puntuacio'], 2), d.get('pvp') or 1e9))   # a igual rellevància, el més econòmic primer (una «caixa estanca» sense mida no és la de 54 mòduls)
        bons = [d for d in out if self.prio.get(d['font'], 1) > -5]   # fonts de reserva (prioritat <= -5, p. ex. Escoda): només quan no hi ha prou res millor
        if len(bons) >= min(n, 3): out = bons
        return out[:n]

    def per_ref(self, refs):
        """Article exacte per referència o codi (el primer de la llista que existeixi amb preu)."""
        for r in refs:
            row = self.db.execute("SELECT * FROM articles WHERE (ref = ? OR codi = ?) AND pvp > 0 ORDER BY id LIMIT 1", (r, r)).fetchone()
            if row:
                d = dict(row); d['extra'] = json.loads(d['extra'] or '{}'); return d
        return None

    def recarrega(self):
        self.prio = {r['id']: r['prioritat'] for r in self.db.execute("SELECT id, prioritat FROM fonts")}

    def fonts(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM fonts ORDER BY prioritat DESC")]

if __name__ == '__main__':
    import sys
    c = Cercador()
    for r in c.cerca(' '.join(sys.argv[1:]) or 'cable 3x2,5'):
        print(f"{r['puntuacio']:7.2f} {r['font']:16} {r['pvp'] or 0:9.2f}  {r['descripcio'][:70]}  [{r['ref']}]")
