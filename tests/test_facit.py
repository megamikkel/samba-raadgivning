"""Facittests fra overdragelsen (plan v0.3, fase 2). Alle data er fiktive."""
import json
import os
from datetime import date
from decimal import Decimal as D

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

from samba_motor import bolig, budget, investering, kalender, pension
from samba_motor.core import Parameters

# --- Fristkalender (BOL, acceptkriterier) ---------------------------------------------

def test_sjette_hverdag_efter_7_december_2026():
    r = kalender.add_weekdays(date(2026, 12, 7), 6)
    assert r.value == "2026-12-15" and "A-045" in r.parameters


def test_ukendt_start_giver_ingen_slutdato():
    r = kalender.add_weekdays(None, 6)
    assert r.status == "unknown" and r.value is None and "muligvis i gang" in r.expression


def test_helligdage_2027():
    hd = kalender.holidays(2027)
    assert date(2027, 3, 26) in hd and date(2027, 3, 29) in hd   # langfredag, 2. påskedag
    assert date(2027, 6, 5) in hd                                # grundlovsdag (A-045)
    assert "Store bededag" not in hd.values()                    # afskaffet fra 2024


def test_grundlovsdag_springes_over():
    # Fredag 4/6 2027 + 1 hverdag: lørdag 5/6 er grundlovsdag og lørdag; mandag 7/6
    assert kalender.add_weekdays(date(2027, 6, 4), 1).value == "2027-06-07"
    # Torsdag 4/6 2026 + 1 hverdag: fredag 5/6 2026 er grundlovsdag -> mandag 8/6
    assert kalender.add_weekdays(date(2026, 6, 4), 1).value == "2026-06-08"


# --- Investering · Anne -------------------------------------------------------------

ANNE = [investering.Position("Ren aktiefond", D(140000), D(100)),
        investering.Position("Blandet fond", D(200000), D(65)),
        investering.Position("Ren obligationsfond", D(60000), D(0))]


def test_look_through_675():
    r = investering.look_through(ANNE)
    assert r.value == D("67.5") and r.details["equity_exposure"] == D(270000)


def test_profilafvigelse_75_procentpoint():
    g = investering.profile_gap(investering.look_through(ANNE), "Moderat")
    assert g.value == D("7.5") and g.details["position"] == "over" and g.parameters == ["A-040"]


def test_interval_35_85_ved_manglende_fondsfordeling():
    pos = [ANNE[0], investering.Position("Blandet fond", D(200000), None), ANNE[2]]
    r = investering.look_through(pos)
    assert r.status == "interval_only" and r.interval == (D(35), D(85)) and r.value is None
    g = investering.profile_gap(r, "Moderat")
    assert g.status == "unknown" and g.details["crosses_limit"] is True


def test_salgsscenarie_390000():
    # AB-003/F-010: én skatteværdi fra skattemotoren i stedet for A-041's faste reserve på 10.000
    from samba_motor.skat import Satser
    r = investering.sale_scenario([(D(140000), D(120000)), (D(200000), D(180000)), (D(60000), D(60000))],
                                  D(0), Satser("2026"), D(0))
    assert r.value == D(389200) and r.details["gain"] == D(40000) and r.details["tax"] == D(10800)


# --- Budget · Liv og Bo -------------------------------------------------------------

HH = budget.Household(D(40000), D(18000), D(17000), D(200000), D(30000))


def goals(bil_month):
    return [budget.Goal("bolig", D(60000), 6, earmarked=D(20000)), budget.Goal("bil", D(120000), bil_month)]


def test_raadighed_og_opsparingsrum():
    assert budget.disposable_actual(HH).value == D(22000)
    assert budget.savings_room(HH).value == D(5000)


def test_loft_140000_ved_sen_bil():
    r = budget.lump_sum_cap(HH, goals(30))
    assert r.value == D(140000) and r.details["hold_today"] == D(60000)
    bolig_row = r.details["rows"][0]
    assert bolig_row["from_today"] == D(30000) and bolig_row["beyond_earmark"] == D(10000)


def test_loft_80000_ved_tidlig_bil():
    r = budget.lump_sum_cap(HH, goals(18))
    assert r.value == D(80000) and r.details["hold_today"] == D(120000)
    assert r.details["rows"][1]["from_today"] == D(60000)


def test_tidligste_bilmaaned_26():
    assert budget.earliest_month(HH, goals(30), "bil", D(120000)).value == 26  # februar 2029


def test_ukendt_bildato_giver_ukendt_loft():
    r = budget.lump_sum_cap(HH, goals(None))
    assert r.status == "unknown" and r.value is None and "betalingsdato: bil" in r.missing


# --- Pension · Anne og Bo -----------------------------------------------------------

def streams(rate_start=(2030, 1), rate=D(8000)):
    s = [pension.Stream("Bos løn", D(20000), (2029, 1), (2034, 12)),
         pension.Stream("Varige pensioner", D(31000), (2035, 1), None)]
    if rate_start:
        s.append(pension.Stream("Annes rate", rate, rate_start, (2039, 12)))
    return s


def run(**kw):
    return pension.timeline(D(400000), (2029, 1), (2061, 12), streams(**kw), D(30000), D(100000))


def test_test_a_laveste_saldo_160000_dec_2034():
    r = run()
    p = r.details["path"]
    assert r.value == D(160000) and r.details["lowest_month"] == "2034-12"
    assert p["2029-12"] == D(280000) and p["2039-12"] == D(700000) and p["2061-12"] == D(964000)
    assert r.details["required_at_start"] == D(340000) and r.details["margin_over_reserve"] == D(60000)


def test_foelsomhed_forbrug_plus_1000_giver_88000():
    r = pension.timeline(D(400000), (2029, 1), (2061, 12), streams(), D(31000), D(100000))
    assert r.value == D(88000)


def test_foelsomhed_rate_minus_10_procent_giver_112000():
    r = pension.timeline(D(400000), (2029, 1), (2061, 12), streams(rate=D(7200)), D(30000), D(100000))
    assert r.value == D(112000)


def test_test_b_uden_rate_reserven_naas_juni_2031():
    r = pension.timeline(D(400000), (2029, 1), (2034, 12), streams(rate_start=None), D(30000), D(100000))
    assert r.details["path"]["2029-12"] == D(280000)
    assert r.details["path"]["2031-06"] == D(100000)
    assert r.details["last_month_at_reserve"] == "2031-06" and r.details["first_month_below_reserve"] == "2031-07"


def test_jobskifte_232000_mod_40000_forskel_192000():
    g1 = pension.timeline(D(400000), (2029, 1), (2031, 12), streams(), D(30000), D(100000))
    n1 = pension.timeline(D(400000), (2029, 1), (2031, 12), streams(rate_start=(2032, 1)), D(30000), D(100000))
    a, b = g1.details["path"]["2031-12"], n1.details["path"]["2031-12"]
    assert (a, b, a - b) == (D(232000), D(40000), D(192000))


def test_ukendt_rate_giver_ukendt():
    r = pension.timeline(D(400000), (2029, 1), (2034, 12), streams(rate=None), D(30000), D(100000))
    assert r.status == "unknown" and r.value is None


# --- Bolig ---------------------------------------------------------------------------

def test_provenu_800_700_600():
    assert bolig.seller_net(D(2600000), D(1700000), D(100000)).value == D(800000)
    assert bolig.seller_net(D(2500000), D(1700000), D(100000)).value == D(700000)
    assert bolig.seller_net(D(2400000), D(1700000), D(100000)).value == D(600000)


def test_stresstest_280000():
    r = bolig.stressed_net(D(2600000), "owner_home", D(1700000), D(100000))
    assert r.value == D(280000) and r.parameters == ["A-020"]


def test_lavere_kontrolvurdering_bruges():
    r = bolig.stressed_net(D(2600000), "owner_home", D(1700000), D(100000), control_valuation=D(2000000))
    assert r.value == D(200000)


def test_betinget_salgsaftale_intet_disponibelt():
    r = bolig.proceeds_status(bolig.ProceedsEvidence(True, True, True))
    assert r.value is None and r.details["proceeds_status"] == "agreed_conditional"
    assert "Intet beløb dokumenteret som disponibelt" in r.expression


def test_frigivelsesbilag_giver_disponibelt():
    r = bolig.proceeds_status(bolig.ProceedsEvidence(release_voucher={"amount": 650000, "booking_date": "2027-04-01", "receiving_account": "fiktiv"}))
    assert r.value == D(650000) and r.details["proceeds_status"] == "available"


def test_frigivelsesbilag_uden_konto_er_ikke_nok():
    r = bolig.proceeds_status(bolig.ProceedsEvidence(signed_agreement=True, release_voucher={"amount": 650000, "booking_date": "2027-04-01", "receiving_account": None}))
    assert r.value is None


def test_byggebuffer_62000_ramme_682000():
    r = bolig.build_buffer("renovation_extension", D(620000))
    assert r.value == D(62000) and r.details["frame"] == D(682000)


def test_byggebuffer_uden_kategori_beregnes_ikke():
    assert bolig.build_buffer(None, D(620000)).status == "unknown"


def test_byggesagkyndig_graense():
    assert bolig.expert_required(D(620000)).value is True
    assert bolig.expert_required(D(400000)).value is False
    assert bolig.expert_required(D(500000)).status == "unknown"   # R-B09


def test_tagscenarier():
    d = bolig.payment_scenarios(D(620000), D(350000), D(200000)).details
    assert (d["own_payment_shortfall"], d["full_loan_net"], d["combination_rest"], d["combination_balance_left"]) == \
           (D(270000), D(620000), D(420000), D(150000))


def test_31_dages_overlap():
    assert bolig.overlap_days(date(2027, 3, 1), date(2027, 4, 1)).value == 31


# --- Antagelser og kontrakter -------------------------------------------------------

def test_aendret_antagelse_slaar_kun_igennem_paa_afhaengige():
    p = Parameters(overrides={"A-020": {"haircut_pct_owner_home": "25"}})
    assert bolig.stressed_net(D(2600000), "owner_home", D(1700000), D(100000), params=p).value == D(150000)
    assert bolig.seller_net(D(2600000), D(1700000), D(100000)).value == D(800000)
    assert bolig.build_buffer("renovation_extension", D(620000), params=p).value == D(62000)


SCHEMA_DIR = os.path.join(os.path.dirname(__file__), "..", "kontrakter", "schema")


@pytest.fixture(scope="module")
def calc_validator():
    reg = Registry()
    schemas = {}
    for f in os.listdir(SCHEMA_DIR):
        s = json.load(open(os.path.join(SCHEMA_DIR, f)))
        schemas[f] = s
        reg = reg.with_resource(s["$id"], Resource.from_contents(s)).with_resource(f, Resource.from_contents(s))
    return Draft202012Validator(schemas["information.schema.json"], registry=reg, format_checker=FormatChecker())


@pytest.mark.parametrize("res", [
    lambda: bolig.stressed_net(D(2600000), "owner_home", D(1700000), D(100000)),
    lambda: investering.look_through([ANNE[0], investering.Position("x", D(200000), None), ANNE[2]]),
    lambda: budget.lump_sum_cap(HH, goals(None)),
    lambda: kalender.add_weekdays(date(2026, 12, 7), 6),
])
def test_resultater_er_gyldige_beregningsposter(calc_validator, res):
    rec = res().to_calculation(calc_id="T/1", customer_case_id="T", engine="test", formula_ref="f", scenario_id="s", inputs=["T/info/1"])
    errs = list(calc_validator.iter_errors(rec))
    assert not errs, [e.message for e in errs]


# --- Supplerende motorer (syntetiske tal, hvor overdragelsen ikke har facit) ----------

def test_delvis_frigivelse_450_150():
    r = bolig.proceeds_split(D(600000), D(450000))
    assert r.value == D(450000) and r.details["retained_not_available"] == D(150000)


def test_ingen_frigivelse_er_ikke_disponibel():
    assert bolig.proceeds_split(D(600000), None).value == D(0)


def test_koebers_kontantbehov_syntetisk():
    r = bolig.buyer_cash_need({"købesum": D(3000000), "afgifter": D(40000)}, D(2400000))
    assert r.value == D(640000)
    assert bolig.buyer_cash_need({"købesum": D(3000000), "afgifter": None}, D(2400000)).status == "unknown"


def test_mellemfinansiering_syntetisk():
    flows = [(date(2027, 3, 1), D(-500000), "nyt hus: restkøbesum"),
             (date(2027, 3, 31), D(-20000), "to boligers drift"),
             (date(2027, 4, 1), D(450000), "frigivet provenu")]
    r = bolig.interim_financing(D(100000), flows)
    assert r.value == D(420000) and r.details["lowest_date"] == "2027-03-31"


def test_opsparingsbehov_to_starttidspunkter():
    a = pension.monthly_saving_need(D(240000), D(0), (2027, 1), (2028, 12), D(0))
    b = pension.monthly_saving_need(D(240000), D(0), (2028, 1), (2028, 12), D(0))
    assert (a.value, b.value) == (D(10000), D(20000))
    assert pension.monthly_saving_need(D(240000), D(0), (2027, 1), (2028, 12), D(2)).status == "unknown"


DOCS = [{"document_id": "P1", "agreement_id": "G1", "kind": "forecast", "earliest_age": 60, "date": "2026-12-07"},
        {"document_id": "N1", "agreement_id": "N1", "kind": "agreement_terms", "earliest_age": 65, "date": "2026-12-07"},
        {"document_id": "G2", "agreement_id": "G1", "kind": "provider_confirmation", "earliest_age": 60, "date": "2026-12-08"}]


def test_jobskifte_trin1_prognose_dokumenterer_ikke_retten():
    assert pension.earliest_payout_age("G1", DOCS[:2]).status == "unknown"


def test_jobskifte_trin2_kun_g1_faar_60_aarsret():
    assert pension.earliest_payout_age("G1", DOCS).value == D(60)
    assert pension.earliest_payout_age("N1", DOCS).value == D(65)
