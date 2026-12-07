"""Facittests for skattemotoren og skatteagenten (VM-F v0.2 §10). Alle data er fiktive.

Facit er regnet i hånden ud fra satserne i parametre/skattesatser.json; udregningen står ved hver test.
"""
import glob
import json
import os
from decimal import Decimal as D

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

from samba_agenter import skatteagent
from samba_motor import skat

S26 = skat.Satser("2026")
P700 = skat.Person(loen_am=D(700000), kommune_pct=D(25), kirke_pct=D("0.7"), nki=D(-30000))


# --- Personskat -----------------------------------------------------------------------------

def test_personskat_700000():
    # AM 56.000; PI 644.000; besk. 63.300 (maks); job 3.100 (maks); SI = 644.000 − 30.000 − 66.400 = 547.600
    # kommune (547.600 − 54.100) × 25 % = 123.375; kirke × 0,7 % = 3.454,5; bund (644.000 − 54.100) × 12,01 % = 70.847
    # mellem (644.000 − 641.200) × 7,5 % = 210; nedslag 30.000 × 8 % = 2.400  ->  251.486
    r = skat.personskat(P700, skat.Satser("2026"))
    assert r.value == D(251486)
    p = r.details["poster"]
    assert (p["am_bidrag"], p["kommuneskat"], p["bundskat"], p["mellemskat"], p["topskat"]) == (
        D(56000), D(123375), D(70847), D(210), D(0))
    assert p["nedslag_negativ_kapital"] == D(-2400)
    assert r.details["personlig_indkomst"] == D(644000)
    assert {"S-02", "S-04", "S-13"} <= set(r.details["kilder"])


@pytest.mark.parametrize("loen,forventet", [(400000, "39.4"), (700000, "49.6"), (900000, "56.5")])
def test_marginalskat_paa_loen(loen, forventet):
    # 400k: 8 + (92 − 12,75) × 25,7 % + 92 × 12,01 % = 39,4 (beskæftigelsesfradrag ikke maks.)
    # 700k: 8 + 92 × (25,7 + 12,01 + 7,5) % = 49,6 (mellemskat);  900k: + 92 × 7,5 % topskat = 56,5
    p = skat.Person(loen_am=D(loen), kommune_pct=D(25), kirke_pct=D("0.7"))
    assert skat.marginalskat(p, skat.Satser("2026")).value == D(forventet)


def test_skatteloft_nedsaetter_mellemskat():
    # 26,3 + 12,01 + 7,5 = 45,81 > 44,57: mellemskat nedsættes 1,24 point -> 2.800 × 6,26 % = 175
    p = skat.Person(loen_am=D(700000), kommune_pct=D("26.3"), kirke_pct=D(0), nki=D(-30000))
    r = skat.personskat(p, skat.Satser("2026"))
    assert r.details["poster"]["mellemskat"] == D(175)
    assert r.details["skatteloft_nedslag_pct"] == D("1.24")


def test_ukendt_loen_giver_ukendt_skat():
    r = skat.personskat(skat.Person(loen_am=None), skat.Satser("2026"))
    assert r.status == "unknown" and r.value is None and "income.gross_yearly" in r.missing


def test_manglende_kommuneskat_bruger_gennemsnit_og_er_betinget():
    r = skat.personskat(skat.Person(loen_am=D(500000)), skat.Satser("2026"))
    assert r.known and r.details["quality"] == "conditional"
    assert r.details["kommune_pct"] == D("25.049") and "tax.municipality_rate" in r.missing


# --- Pension --------------------------------------------------------------------------------

P900 = skat.Person(loen_am=D(900000), kommune_pct=D(25), kirke_pct=D("0.7"))


def test_privat_pension_effekt_900000():
    # PI 828.000 -> 778.000. Top 50.000 × 7,5 % = 3.750; mellem 3.750; bund 50.000 × 12,01 % = 6.005;
    # kommune+kirke (50.000 + ekstra pensionsfradrag 6.000) × 25,7 % = 14.392  ->  27.897 (55,8 %)
    r = skat.privat_pension_effekt(P900, D(50000), skat.Satser("2026"))
    assert r.value == D(27897) and r.details["effektiv_pct"] == D("55.8")
    assert r.details["ekstra_pensionsfradrag"] == D(6000)


def test_loenomlaegning_giver_ingen_am_besparelse():
    # Arbejdsgiverbidrag er AM-pligtige (pensionsinstituttet indeholder 8 %, JV C.A.10.2.2.3.3).
    # Samme indskud efter AM (50.000) via arbejdsgiver eller privat giver samme disponible indkomst.
    r = skat.bruttoloen_vs_privat(P900, D(50000), skat.Satser("2026"))
    assert r.value == D(0)


def test_ratepension_loft_gaelder_arbejdsgiverbidrag_efter_am():
    # 52.080 × 0,92 = 47.913,6; + privat 20.000 = 67.913,6 < 68.700 -> rum 786, ingen overskridelse
    s = skat.Satser("2026")
    r = skat.ratepension_rum(skat.ag_efter_am(D(52080), s), D(20000), s)
    assert skat.rund(r.value) == D(786) and r.details["overskridelse"] == 0


def test_ratepension_rum_skatdk_eksempel():
    # skat.dk (S-12): arbejdsgiver 40.000 kr. -> kunden kan selv indbetale 28.700 kr. i 2026
    assert skat.ratepension_rum(D(40000), D(0), skat.Satser("2026")).value == D(28700)
    over = skat.ratepension_rum(D(60000), D(20000), skat.Satser("2026"))
    assert over.value == 0 and over.details["overskridelse"] == D(11300)


def test_aldersopsparing_T_F01():
    # 30.000 − 9.900 = 20.100 for meget; 20 % afgift = 4.020
    r = skat.aldersopsparing_check(D(30000), False, skat.Satser("2026"))
    assert r.value == D(20100) and r.details["afgift"] == D(4020)
    assert skat.aldersopsparing_check(D(30000), True, skat.Satser("2026")).value == 0
    assert skat.aldersopsparing_check(D(30000), None, skat.Satser("2026")).status == "unknown"


# --- Aktieindkomst ---------------------------------------------------------------------------

def test_aktieskat_120000_T_F04():
    # 79.400 × 27 % + 40.600 × 42 % = 21.438 + 17.052 = 38.490
    assert skat.aktieskat(D(120000), skat.Satser("2026")).value == D(38490)


def test_realisering_over_aarsskiftet():
    # Alt i 2026: 38.490. Delt: 79.400 i 2026 (21.438) + 40.600 i 2027 under grænsen 89.600 (10.962) = 32.400
    r = skat.realiseringsplan(D(120000), D(0), D(0), skat.Satser("2026"), skat.Satser("2027"))
    assert r.value == D(6090) and r.details["skat_delt"] == D(32400) and r.details["aar2_vedtaget"] is True


def test_realisering_med_aftalekolonne_er_markeret_ikke_vedtaget():
    r = skat.realiseringsplan(D(120000), D(0), D(0), skat.Satser("2026"), skat.Satser("2027_aftale"))
    assert r.details["aar2_vedtaget"] is False and r.details["vedtaget"] is False


def test_aegtepar_overfoerer_progressionsgraense():
    # Uden: 150.000 -> 51.090; 20.000 -> 5.400; i alt 56.490
    # Med: grænse 79.400 + 59.400 = 138.800 -> 37.476 + 11.200 × 42 % = 42.180; + 5.400 = 47.580; spar 8.910
    r = skat.aktieskat_par(D(150000), D(20000), skat.Satser("2026"))
    assert r.value == D(47580) and r.details["besparelse"] == D(8910)


def test_aegtepar_negativ_aktieindkomst_modregnes():
    # −30.000 modregnes i ægtefællens 100.000 -> 70.000 under 2 × grænse -> 18.900
    assert skat.aktieskat_par(D(-30000), D(100000), skat.Satser("2026")).value == D(18900)


# --- Renter og ASK ---------------------------------------------------------------------------

def test_rentefradrag_enlig_og_gift():
    # 60.000 × 25,7 % = 15.420 + 50.000 × 8 % = 4.000 -> 19.420; gift: 60.000 × 8 % -> 20.220
    s = skat.Satser("2026")
    assert skat.rentefradrag_vaerdi(D(60000), D(25), D("0.7"), s).value == D(19420)
    assert skat.rentefradrag_vaerdi(D(60000), D(25), D("0.7"), s, gift=True).value == D(20220)


def test_nedslag_beregnes_af_negativ_nettokapitalindkomst():
    # TK-04-lignende: renter 37.832, anden kapitalindkomst +1.500 -> negativ NKI 36.332
    # 37.832 × 26,5 % = 10.025,48 + 36.332 × 8 % = 2.906,56 + 1.500 × 12,01 % bundskat = 180,15 -> 13.112 (F-007)
    s = skat.Satser("2026")
    assert skat.rentefradrag_vaerdi(D(37832), D("25.6"), D("0.9"), s, anden_nki=D(1500)).value == D(13112)
    # Ægtepar: ægtefællens positive kapitalindkomst 14.000 mindsker nedslaget
    r = skat.rentefradrag_vaerdi(D(31664), D("24.9"), D("0.65"), s, gift=True, anden_nki=D(400 + 14000))
    assert r.details["nedslagsgrundlag"] == D(17264)


def test_ask_rum_og_aftaleloft():
    assert skat.ask_rum(D(100000), D(30000), skat.Satser("2026")).value == D(44200)
    r27 = skat.ask_rum(D(100000), D(0), skat.Satser("2027"))
    ra = skat.ask_rum(D(100000), D(0), skat.Satser("2027_aftale"))
    assert r27.value == D(79300) and ra.value == D(157300)
    assert "IKKE vedtaget" in ra.expression and "IKKE" not in r27.expression


def test_ask_mod_frit_depot():
    s = skat.Satser("2026")
    assert skat.ask_vs_frit_depot(D(10000), D(0), s).value == D(1000)          # 27 % − 17 %
    assert skat.ask_vs_frit_depot(D(10000), D(100000), s).value == D(2500)     # 42 % − 17 %


# --- Gaver, børneopsparing, parcelhusregel ----------------------------------------------------

def test_gaveafgift_T_F03_to_givere():
    s = skat.Satser("2026")
    assert skat.gaveafgift([D(75000), D(75000)], "barn", s).value == D(0)
    assert skat.gaveafgift([D(150000)], "barn", s).value == D(10410)          # 69.400 × 15 %
    assert skat.gaveafgift([D(50000)], "svigerbarn", s).value == D(3270)      # 21.800 × 15 %
    assert skat.gaveafgift([D(50000)], "barn", s, tidligere_i_aar=[D(60000)]).value == D(4410)  # 29.400 × 15 %
    assert skat.gaveafgift([D(50000)], "ven", s).status == "unknown"


def test_boerneopsparing_rum():
    assert skat.boerneopsparing_rum(D(2000), D(70000), skat.Satser("2026")).value == D(2000)
    assert skat.boerneopsparing_rum(D(0), D(0), skat.Satser("2026")).value == D(6000)


def test_parcelhusregel():
    assert skat.parcelhusregel(True, D(900), False).value == "opfyldt"
    assert skat.parcelhusregel(True, None, True).value == "opfyldt"
    assert skat.parcelhusregel(True, D(1600), False).value == "kraever_vurdering"
    assert skat.parcelhusregel(False, D(900), False).value == "kraever_vurdering"
    assert skat.parcelhusregel(None, D(900), False).status == "unknown"


def test_2027_befordring_er_ikke_fastsat():
    assert skat.Satser("2027")("befordring_25_120") is None


# --- Skatteagenten ---------------------------------------------------------------------------

SCHEMA_DIR = os.path.join(os.path.dirname(__file__), "..", "kontrakter", "schema")


@pytest.fixture(scope="module")
def validators():
    reg, sch = Registry(), {}
    for f in glob.glob(os.path.join(SCHEMA_DIR, "*.schema.json")):
        s = json.load(open(f, encoding="utf-8"))
        sch[os.path.basename(f)] = s
        res = Resource.from_contents(s)
        reg = reg.with_resource(s["$id"], res).with_resource(os.path.basename(f), res)
    mk = lambda n: Draft202012Validator(sch[n], registry=reg, format_checker=FormatChecker())
    return mk("card.schema.json"), mk("information.schema.json")


def info(case, key, concept, value, unit="DKK", status="customer_stated", subject="person:kunde"):
    src = ({"source_type": "document", "document_id": f"{case}:doc:{key}", "document_date": "2026-11-30"}
           if status == "documented" else {"source_type": "customer_statement"})
    return {"record_type": "information", "contract_version": "2.0", "info_id": f"{case}/{key}",
            "customer_case_id": case, "fictional": True, "concept": concept, "subject": subject, "value": value,
            "unit": unit, "valid": {"as_of": "2026-12-02"}, "source": src, "received_at": "2026-12-02T09:00:00+01:00",
            "status": status}


def kunde_hoej_indkomst(case="TST-SKAT-01"):
    return [
        info(case, "birth_year", "person.birth_year", 1975, "year"),
        info(case, "civil_status", "person.civil_status", "Gift", "text"),
        info(case, "children", "household.children_at_home", 2, "count", subject="household"),
        info(case, "gross", "income.gross_monthly", 75000, "DKK/month", "documented"),
        info(case, "interest", "tax.interest_expenses_yearly", 60000, "DKK/year", "documented"),
        info(case, "nki", "tax.net_capital_income", -60000, "DKK/year", "documented"),  # F-011: skal oplyses
        info(case, "kommune", "tax.municipality_rate", 25, "percent", "documented"),
        info(case, "kirke", "tax.church_rate", 0.7, "percent", "documented"),
        info(case, "tax_res", "kyc.tax_residence", "Danmark", "text", "documented"),
        info(case, "gift", "gift.planned", {"amount_per_giver": [75000, 75000], "relation": "barn"}, "object"),
        info(case, "gain", "tax.planned_share_gain", 120000),
        info(case, "share_ytd", "tax.share_income_ytd", 0),
        info(case, "share_next", "tax.share_income_next_year", 0),
        info(case, "aop", "pension.aldersopsparing_contribution_ytd", 30000),
        info(case, "n7", "pension.within_7_years_of_state_pension_age", False, "boolean"),
        info(case, "pos1", "investment.position.market_value",
             {"isin": "XX0000000001", "asset_class": "Aktier", "instrument_type": "Aktie-ETF", "market_value": 200000},
             "object", subject="account:frit"),
    ]


MEETING = {"meeting_id": "TST-SKAT-01/M1", "request_text": "Vi vil gerne se på rente og pension, og vores datter skal købe bolig."}
NOW = "2026-12-07T15:00:00+01:00"


def test_agent_finder_mulighederne_hos_hoejtlonnet(validators):
    cards, calcs = skatteagent.analyser(kunde_hoej_indkomst(), MEETING, "TST-SKAT-01", NOW)
    ids = {c["card_id"].split("/")[-1] for c in cards}
    assert ids == {"OPT-01", "OPT-02", "OPT-03", "OPT-04", "OPT-05", "OPT-06", "OPT-07", "OPT-08", "OPT-09"}
    by = {c["card_id"].split("/")[-1]: c for c in cards}
    # Facit i kortenes tekst kommer fra motoren
    assert "6.090" in by["OPT-03"]["finding"]
    assert "afgiften 0 kr" in by["OPT-06"]["finding"] and "10.410" in by["OPT-06"]["finding"]
    assert "20.220" in by["OPT-05"]["finding"]
    assert "20.100" in by["OPT-08"]["finding"]
    # Ingen kort uden belæg, ingen rangering, alle tal har beregningsreferencer
    cv, iv = validators
    for c in cards:
        assert not list(cv.iter_errors(c)), c["card_id"]
        assert all(a in {x["calc_id"] for x in calcs} for a in c["amounts"])
    for r in calcs:
        assert not list(iv.iter_errors(r)), r["calc_id"]


def test_agent_pension_mellemskat_kort(validators):
    cards, _ = skatteagent.analyser(kunde_hoej_indkomst(), MEETING, "TST-SKAT-01", NOW)
    c = next(c for c in cards if c["card_id"].endswith("OPT-01"))
    # Løn 900.000: PI 828.000, 186.800 over mellemskattegrænsen; indbetaling = loftet 68.700
    assert "828.000" in c["finding"] and "186.800" in c["finding"] and "68.700" in c["finding"]
    assert c["confidence"] == "conditional"
    assert c["deadline"]["last_time"] == "2026-12-31" and c["deadline"]["status"] == "known"
    assert any(m["field"] == "pension.rate_contribution_yearly" and m["decisive"] for m in c["missing_fields"])


def test_agent_er_deterministisk():
    a = skatteagent.analyser(kunde_hoej_indkomst(), MEETING, "TST-SKAT-01", NOW)
    b = skatteagent.analyser(kunde_hoej_indkomst(), MEETING, "TST-SKAT-01", NOW)
    assert json.dumps(a, default=str, sort_keys=True) == json.dumps(b, default=str, sort_keys=True)


def test_agent_hjemsted_i_konflikt_blokerer_ask(validators):
    case = "TST-SKAT-02"
    tr = info(case, "tax_res", "kyc.tax_residence", "Sverige", "text", "conflicting")
    tr["conflicts_with"] = [f"{case}/gross"]
    recs = [tr, info(case, "gross", "income.gross_monthly", 53000, "DKK/month", "documented"),
            info(case, "pos", "investment.position.market_value",
                 {"asset_class": "Aktier", "instrument_type": "Aktie-ETF", "market_value": 65000}, "object")]
    m = {"meeting_id": f"{case}/M1", "request_text": "Vi vil gerne høre om aktiesparekonto."}
    cards, _ = skatteagent.analyser(recs, m, case, NOW)
    by = {c["card_id"].split("/")[-1]: c for c in cards}
    assert by["DQ-01"]["observation_kind"] == "conflict" and by["DQ-01"]["confidence"] == "unresolved"
    assert by["OPT-02"]["observation_kind"] == "data_gap" and by["OPT-02"]["confidence"] == "unresolved"
    assert by["OPT-02"]["meeting_request_link"]["relation"] == "direct"
    cv, _ = validators
    assert all(not list(cv.iter_errors(c)) for c in cards)


def test_agent_ukendt_loen_giver_ingen_pensionsberegning():
    case = "TST-SKAT-03"
    recs = [info(case, "gross", "income.gross_monthly", None, "DKK/month", "missing")]
    recs[0]["source"] = {"source_type": "none"}
    cards, calcs = skatteagent.analyser(recs, {"meeting_id": f"{case}/M1", "request_text": "Pension"}, case, NOW)
    assert not any(c["card_id"].endswith("OPT-01") for c in cards) and not calcs


TK_DIR = os.path.join(os.path.dirname(__file__), "..", "testdata", "testkunder")


@pytest.mark.skipif(not os.path.isdir(TK_DIR), reason="Testkunderne ligger i projektmappen")
def test_testkunder_forventede_skatteobservationer(validators):
    cv, iv = validators
    forventet = {"TK-03": {"DQ-01": "conflict", "OPT-02": "data_gap", "OPT-04": "finding"},
                 "TK-04": {"OPT-04": "risk_flag"},
                 "TK-05": {"OPT-09": "finding"},
                 "TK-06": {"OPT-06": "finding"},
                 "TK-07": {"OPT-01": "finding", "OPT-02": "finding", "OPT-03": "finding"}}
    facit = {("TK-06", "OPT-06"): ["afgiften 0 kr", "12.090"],
             ("TK-06", "OPT-05"): ["8.606", "7.128", "15.734"],         # a: 26.000 × (25,1 % + 8 %); b: 22.000 × (24,4 % + 8 %)
             ("TK-04", "OPT-05"): ["13.112"],
             ("TK-03", "OPT-05"): ["11.201"],          # (161.200 − 80.600) × 15 %
             ("TK-07", "OPT-03"): ["232.740", "219.300", "13.440"],     # 35.000 + 570.000 aktieindkomst
             ("TK-07", "OPT-01"): ["664.480", "23.280", "rum på ratepension: 786"],  # 744.000 × 0,92 − 20.000
             ("TK-07", "OPT-02"): ["66.200"]}                           # 174.200 − 98.000 − 10.000
    for f in sorted(glob.glob(os.path.join(TK_DIR, "TK-*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        cards, calcs = skatteagent.analyser(d["information"], d["meeting"], d["testkunde_id"], NOW)
        for c in cards:
            assert not list(cv.iter_errors(c)), c["card_id"]
        for r in calcs:
            assert not list(iv.iter_errors(r)), r["calc_id"]
        kinds = {c["card_id"].split("/")[-1]: c["observation_kind"] for c in cards}
        for opt, kind in forventet.get(d["testkunde_id"], {}).items():
            assert kinds.get(opt) == kind, (d["testkunde_id"], opt, kinds)
        tekst = {c["card_id"].split("/")[-1]: c["finding"] for c in cards}
        for (tk, opt), dele in facit.items():
            if tk == d["testkunde_id"]:
                assert all(x in tekst[opt] for x in dele), (tk, opt, tekst[opt])
