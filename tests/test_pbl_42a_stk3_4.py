"""PBL § 42 A, stk. 3-4 (LBK 1243/2024, læst i Retsinformation 8/12 2026)."""
from decimal import Decimal as D

from samba_motor.pension import payout_age_after_transfer as f


def test_stk4_lille_hel_ordning_fastholder_modtagendes_lavere_graense():
    r = f(D(65), D(60), "2010-01-01", "2026-03-01", None, None, whole_agreement=True, amount=D(50000), from_created="2019-05-01")
    assert r.value == 60 and "stk. 4" in r.expression


def test_stk4_beloeb_over_graensen_giver_stk1():
    r = f(D(65), D(60), "2010-01-01", "2026-03-01", None, None, whole_agreement=True, amount=D(56301), from_created="2019-05-01")
    assert r.value == 65 and "stk. 1" in r.expression


def test_stk4_delvis_overfoersel_giver_stk1():
    r = f(D(65), D(60), "2010-01-01", "2026-03-01", None, None, whole_agreement=False, amount=D(10000))
    assert r.value == 65


def test_stk4_2pkt_ordning_fra_2024_med_overfoerte_midler():
    r = f(D(65), D(60), "2010-01-01", "2026-03-01", None, None, whole_agreement=True, amount=D(20000),
          from_created="2024-02-01", from_has_transferred_funds=True)
    assert r.value == 65


def test_stk4_ukendt_beloeb_giver_begge_udfald():
    r = f(D(65), D(60), "2010-01-01", "2026-03-01", None, None, from_created="2019-05-01")
    assert r.value is None and r.details["if_small"] == 60 and r.details["otherwise"] == 65


def test_stk4_andet_aar_kun_2010_beloeb_som_sikker_graense():
    assert f(D(65), D(60), "2010-01-01", "2025-03-01", None, None, whole_agreement=True, amount=D(40000),
             from_created="2019-05-01").value == 60
    r = f(D(65), D(60), "2010-01-01", "2025-03-01", None, None, whole_agreement=True, amount=D(45000), from_created="2019-05-01")
    assert r.value is None and any("reguleret grundbeløb" in m for m in r.missing)


def test_stk3_1pkt_pengeinstitut_samme_betingelser_som_stk2():
    r = f(D(60), D(65), "2021-02-01", "2021-08-01", False, False, kind="stk3_pengeinstitut")
    assert r.value == 60 and "stk. 3" in r.expression
    r = f(D(60), D(65), "2021-02-01", "2023-06-15", False, False, kind="stk3_pengeinstitut")
    assert r.value == 65


def test_stk3_2pkt_kraever_17b():
    assert f(D(60), D(65), "2021-02-01", "2021-08-01", False, False, kind="stk3_samme_institut").value is None
    assert f(D(60), D(65), "2021-02-01", "2021-08-01", False, False, kind="stk3_samme_institut", may_create_17b=False).value == 65
    assert f(D(60), D(65), "2021-02-01", "2021-08-01", False, False, kind="stk3_samme_institut", may_create_17b=True).value == 60


def test_ukendt_overfoerselstype():
    assert f(D(60), D(65), "2021-02-01", "2021-08-01", False, False, kind="udbetaling").value is None
