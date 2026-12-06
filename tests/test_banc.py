from server.banc.ordres import BANC
from server.banc.__main__ import executa

def test_banc_te_100_ordres():
    assert len(BANC) >= 100 and len({o for o, _ in BANC}) == len(BANC)

def test_banc_regles_90_per_cent_i_res_inventat(capsys):
    taxa, inventats = executa(regles=True)
    assert taxa >= 0.90 and inventats == 0
