from server.agents import flux


def test_iva_i_telefon():
    assert flux.regles("posa l'IVA al 10%") == [{'op': 'iva', 'iva': 10}]
    assert flux.regles('iva reduït') == [{'op': 'iva', 'iva': 10}]
    assert flux.regles('el telèfon del client és 600 12 34 56') == [{'op': 'client', 'telefon': '600123456'}]
    assert flux.regles('el NIF del client és 12345678Z') == [{'op': 'client', 'nif': '12345678Z'}]
    assert flux.regles('fes-li un 10% de descompte')[0]['op'] == 'descompte_global'


def test_veu_i_quantitats():
    assert flux.neteja_veu('vale apunta canviar el termo el termo de cent litres') == 'canviar el termo de 100 litres'
    assert flux.combina([{'op': 'quantitat', 'quin': '1.1', 'quantitat': 6}], flux.regles('millor 6'), ordre='millor 6') == [{'op': 'quantitat', 'quin': '1.1', 'quantitat': 6}]
    o = 'no, que siguin 5 endolls'
    r = flux.combina([{'op': 'quantitat', 'quin': '2.1', 'quantitat': 5}, {'op': 'quantitat', 'quin': 'ma_obra.oficial', 'quantitat': 3.33}], flux.regles(o), ordre=o)
    assert not any(str(a.get('quin', '')).startswith('ma_obra') for a in r)
