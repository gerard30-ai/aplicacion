"""Analitza pressupostos i factures d'exemple d'una empresa per copiar-ne l'estil:
condicions, partides habituals, preus de mà d'obra, idioma i dades de l'empresa. Tot en local."""
import json, re, os
from collections import Counter

def text_pdf(path):
    try:
        from pypdf import PdfReader
        return '\n'.join((p.extract_text() or '') for p in PdfReader(path).pages)
    except Exception:
        return ''

def text_fitxer(path):
    p = path.lower()
    if p.endswith('.pdf'): return text_pdf(path)
    if p.endswith(('.xlsx', '.xls', '.csv')):
        try:
            import pandas as pd
            df = pd.read_csv(path, dtype=str) if p.endswith('.csv') else pd.concat(pd.read_excel(path, sheet_name=None, dtype=str).values())
            return df.fillna('').to_string(max_rows=400)
        except Exception:
            return ''
    if p.endswith('.txt'): return open(path, encoding='utf-8', errors='ignore').read()
    return ''

def heuristica(textos):
    tot = '\n'.join(textos); linies = [l.strip() for l in tot.splitlines() if l.strip()]
    r = {}
    cond = [l for l in linies if re.search(r'(VALIDE[SZ]A|% ?A LA FIRMA|% ?AL FINALI|% ?A L.INICI|% ?AL INICIO|FORMA DE PAGAMENT|FORMA DE PAGO|GARANT)', l, re.I)]
    if cond: r['condicions'] = list(dict.fromkeys(cond))[:8]
    mo = re.findall(r'(OFICIAL|OPERARI|AJUDANT|AYUDANTE|PE[OÓ]N?)\D{0,30}?(\d{2}(?:[.,]\d{1,2})?)\s*(?:€|EUR)\s*/?\s*H', tot, re.I)
    for qui, preu in mo:
        k = 'preu_ajudant' if qui.upper().startswith(('AJUD', 'AYUD', 'PE')) else 'preu_oficial'
        r.setdefault(k, float(preu.replace(',', '.')))
    # capçalera de partida: NOM EN MAJÚSCULES seguit del total ("PALETERIA  2.940,00")
    caps = Counter(m.group(1).strip() for l in linies
                   for m in [re.fullmatch(r"([A-ZÀ-ÚÇ'·\s/&\-\.]{3,45}?)\s+(\d{1,3}(?:\.\d{3})*,\d{2})", l)] if m)
    comuns = {'TOTAL', 'BASE IMPONIBLE', 'BASE IMPOSABLE', 'IVA', 'BRUT', 'BRUTO'}
    r['partides_habituals'] = [c for c, _ in caps.most_common(20) if c not in comuns][:12]
    ca = len(re.findall(r'\b(pressupost|quantitat|validesa|treballs|instal·laci)', tot, re.I))
    es = len(re.findall(r'\b(presupuesto|cantidad|validez|trabajos|instalaci[oó]n)', tot, re.I))
    if ca or es: r['idioma'] = 'ca' if ca >= es else 'es'
    m = re.search(r'\b([A-HJ-NP-SUVW]\d{7}[0-9A-J]|\d{8}[A-Z])\b', tot)
    if m: r['nif'] = m.group(1)
    nums = [int(n) for n in re.findall(r'(?:Pressupost|Presupuesto)\s*N[ºo°]?\s*:?\s*(\d{1,6})', tot, re.I)]
    if nums: r['ultim_numero'] = max(nums)
    r['dte_habitual'] = 'sense descomptes' if not re.search(r'\b(\d{1,2}),00\s*%?\s*\d', tot) else 'revisar'
    return r

SIST = """Analitzes pressupostos i factures d'una empresa d'instal·lacions per copiar-ne l'estil. Retorna NOMÉS JSON:
{"condicions": [str], "partides_habituals": [str], "preu_oficial": num|null, "preu_ajudant": num|null, "idioma": "ca"|"es",
 "format": "per partides amb total"|"per línies amb preu", "notes": str}"""

def analitza(paths, llm=None):
    textos = [t for t in (text_fitxer(p) for p in paths) if t.strip()]
    r = heuristica(textos)
    r['fitxers'] = [os.path.basename(p) for p in paths]; r['amb_text'] = len(textos)
    if llm and textos:
        try:
            mostra = '\n\n---\n\n'.join(t[:3500] for t in textos[:4])
            out = llm.xat([{'role': 'user', 'content': mostra}], sistema=SIST, json_mode=True)
            m = json.loads(re.search(r'\{.*\}', out, re.S).group(0))
            for k, v in m.items():
                if v not in (None, '', []): r[k] = v
            r['via'] = 'model'
        except Exception as e:
            r['via'] = f'regles ({str(e)[:80]})'
    return r
