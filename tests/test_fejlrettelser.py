"""Regressionstests for revisionens fund F-001–F-007, F-010, F-011 og F-014 (AB-001–AB-003, red team RT-xx).

Hvert facit er regnet i hånden i revisionen (audit/bilag/blind_calc.md og redteam.py) og genberegnet her.
"""
import copy
import json
import os
import signal
import time
from decimal import Decimal as D

import pytest

from samba_agenter import skatteagent
from samba_motor import bolig, budget, investering, kredit, pension, realkredit, skat

TK = os.path.join(os.path.dirname(__file__), "..", "testdata", "testkunder")


def load(n):
    return json.load(open(os.path.join(TK, n), encoding="utf-8"))


def run_tax(fn, info=None, req=None):
    d = load(fn)
    m = dict(d["meeting"])
    if req:
        m["request_text"] = req
    return skatteagent.analyser(info if info is not None else d["information"], m, d["testkunde_id"],
                                "2026-12-07T12:00:00+01:00")


# --- F-001 / RT-24: ydelsen må ikke falde, når belåningen stiger -------------------------------------
def test_F001_belaaning_over_laanegraensen_giver_unknown():
    p80 = realkredit.standard_payment(D(2400000), D(3000000))
    p120 = realkredit.standard_payment(D(2400000), D(2000000))
    assert p80.known and p80.value == D(12953)
    assert p120.status == "unknown" and p120.details["over_loan_limit"] is True
    assert realkredit.standard_payment(D(100), D(0)).status == "unknown"   # F-006: værdi 0


def test_F001_ydelsen_er_monoton_op_til_graensen():
    vals = [realkredit.standard_payment(D(2000000), D(v)).value for v in (5000000, 4000000, 3000000, 2500000)]
    assert vals == sorted(vals)


# --- F-002 / RT-23: omvendt periode -----------------------------------------------------------------
def test_F002_tidslinje_med_slut_foer_start_returnerer_hurtigt():
    t = time.time()
    r = pension.timeline(D(100), (2027, 5), (2027, 1), [], D(10), D(0))
    assert r.status == "unknown" and time.time() - t < 0.1


# --- F-003 / RT-10: tidligste måned for et mål ----------------------------------------------------
def test_F003_tidligste_maaned_for_bilkoeb_er_8():
    h = budget.Household(D(40000), D(25000), D(5000), D(150000), D(30000))
    goals = [budget.Goal("ferie", D(20000), 24), budget.Goal("bil", D(150000), 12)]
    # 150.000 − 50.000 investeret = 100.000; reserve 30.000; bil i måned 8: 150.000 − 8 × 10.000 = 70.000 fra i dag
    assert budget.earliest_month(h, goals, "bil", D(50000)).value == 8


def test_F003_ukendt_maal_giver_unknown():
    h = budget.Household(D(40000), D(25000), D(5000), D(150000), D(30000))
    assert budget.earliest_month(h, [], "bil", D(0)).status == "unknown"


# --- F-004 / RT-09: negativt opsparingsrum -----------------------------------------------------------
def test_F004_negativt_opsparingsrum_giver_aldrig_hoejere_loft_uden_maal():
    h = budget.Household(D(25000), D(22000), D(6000), D(80000), D(20000))
    r0 = budget.lump_sum_cap(h, [])
    r1 = budget.lump_sum_cap(h, [budget.Goal("x", D(0), 12)])
    assert r0.status == r1.status == "unknown" and r0.details["negative_savings_room"] is True


def test_F004_positivt_rum_uaendret_RT08():
    h = budget.Household(D(30000), D(20000), D(8000), D(20000), D(50000))
    assert budget.lump_sum_cap(h, [budget.Goal("bil", D(100000), 6)]).value == D(-118000)


# --- F-005 / RT-29: tom gældsliste -------------------------------------------------------------------
def test_F005_tom_gaeldsliste_er_ikke_nul_gaeld():
    r = kredit.debt_factor(kredit.CreditHousehold(None, {}, None, None, gross_income_after_own_pension=D(500000)))
    assert r.status == "unknown" and r.value is None


def test_F005_dokumenteret_ingen_gaeld_giver_0():
    r = kredit.debt_factor(kredit.CreditHousehold(None, {}, None, None, gross_income_after_own_pension=D(500000),
                                                  no_other_debt_documented=True))
    assert r.known and r.value == D("0.00")


def test_F005_indkomst_0_giver_unknown():
    r = kredit.debt_factor(kredit.CreditHousehold(None, {}, None, None, gross_income_after_own_pension=D(0),
                                                  debts={"x": D(1)}))
    assert r.status == "unknown"


# --- F-006 / RT-11: ingen ufangede undtagelser ---------------------------------------------------------
def test_F006_ukendt_byggekategori():
    assert bolig.build_buffer("garage", D(100000)).status == "unknown"
    assert bolig.build_buffer("renovation_extension", D(400000)).value == D(40000)


@pytest.mark.parametrize("call", [
    lambda: investering.profile_gap(investering.look_through([investering.Position("a", D(1), D(50))]), "Findes ikke"),
    lambda: investering.look_through([]),
    lambda: pension.monthly_saving_need(D(100), D(0), (2026, 1), (2025, 1), D(0)),
    lambda: pension.earliest_payout_age("x", [{"agreement_id": "x", "kind": "agreement_terms"}]),
    lambda: kredit.disposable_drop(kredit.Result(D(0), "x"), kredit.Result(D(0), "x")),
    lambda: realkredit.refinance(D(1), D(1), 0, D(100), D(0), D(1)),
    lambda: bolig.stressed_net(D(1), "ukendt", D(0), D(0)),
])
def test_F006_kanttilfaelde_kaster_ikke(call):
    r = call()
    assert r.status in ("unknown", "calculated", "interval_only")


# --- F-007 / BK-76: rentefradrag ved positiv nettokapitalindkomst ---------------------------------------
def test_F007_rentefradrag_ved_positiv_nki_svarer_til_to_personskat_koersler():
    s = skat.Satser("2026")
    r = skat.rentefradrag_vaerdi(D(10000), D(25), D(0), s, anden_nki=D(20000))
    a = skat.personskat(skat.Person(loen_am=D(400000), nki=D(20000), kommune_pct=D(25), kirke_pct=D(0)), s)
    b = skat.personskat(skat.Person(loen_am=D(400000), nki=D(10000), kommune_pct=D(25), kirke_pct=D(0)), s)
    assert r.value == D(3701) == a.value - b.value


# --- F-010 / RT-15: én skatteværdi ved salg ---------------------------------------------------------
def test_F010_salgsscenarie_bruger_skattemotoren():
    s = skat.Satser("2026")
    sale = investering.sale_scenario([(D(500000), D(200000))], D(500), s, D(0))
    assert sale.details["tax"] == skat.aktieskat(D(300000), s).value
    assert "A-041" not in sale.parameters


def test_F010_ukendt_anden_aktieindkomst_giver_ingen_skat():
    r = investering.sale_scenario([(D(500000), D(200000))], D(0), skat.Satser("2026"), None)
    assert r.status == "unknown" and r.details["gain"] == D(300000)


# --- F-011 / RT-01: manglende nettokapitalindkomst ------------------------------------------------------
def test_F011_manglende_nki_er_afgoerende_mangel():
    d = load("TK-07_OPFUNDET.json")
    info = [r for r in d["information"] if r["concept"] != "tax.net_capital_income"]
    cards, calcs = run_tax("TK-07_OPFUNDET.json", info)
    miss = {m["field"] for c in cards for m in c["missing_fields"] if m["decisive"]}
    assert "tax.net_capital_income" in miss
    assert not any(c["card_id"].endswith("OPT-01") for c in cards)


# --- F-014 / RT-22: partnerdata uden adgangsgrundlag --------------------------------------------------
def test_F014_partnerdata_uden_adgang_bruges_ikke():
    d = load("TK-06_OPFUNDET.json")
    info = copy.deepcopy(d["information"])
    for x in info:
        if x.get("subject") in ("person:b", "person:partner"):
            x.pop("access_basis", None)
    cards, calcs = run_tax("TK-06_OPFUNDET.json", info)
    assert not [c for c in calcs if "partner" in c["calc_id"]]
    assert "person:b" not in json.dumps(cards)


def test_F014_med_adgang_bruges_partnerdata():
    cards, calcs = run_tax("TK-06_OPFUNDET.json")
    assert [c for c in calcs if "partner" in c["calc_id"]]
