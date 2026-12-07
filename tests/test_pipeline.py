"""End-to-end: TK-01–TK-07 gennem hele kæden (AB-040).

Facit-tabellen er testkundernes expected_observations (README §6, kontrolleret blindt 7/12) omsat til kort-ID,
forventet status og de tal, kortets tekst skal indeholde. Afvigelser fra testkundernes facit er markeret med
en kommentar og begrundet i PIPELINE.md §Facit.
"""
import copy
import glob
import json
import os
from datetime import date

import pytest

from samba_agenter import kvalitet, moedeindgang
from samba_pipeline import koer
from samba_prioritering import motor

TK = os.path.join(os.path.dirname(__file__), "..", "testdata", "testkunder")
FILES = sorted(glob.glob(os.path.join(TK, "TK-*.json")))


def sag(tk):
    return json.load(open(next(f for f in FILES if os.path.basename(f).startswith(tk)), encoding="utf-8"))


@pytest.fixture(scope="module")
def out():
    return {os.path.basename(f)[:5]: koer(json.load(open(f, encoding="utf-8")), include_git_sha=False) for f in FILES}


def kort(o):
    return {it["card"]["card_id"].split("/", 1)[1]: (s, it) for s, lst in o["sections"].items() for it in lst}


# (testkunde, kort, forventet confidence, tekst der skal stå i fundet/overskriften)
FACIT = [
    ("TK-01", "budget/BUD-RAAD", "conditional", ["3.444"]),
    ("TK-01", "budget/BUD-DOK", "unresolved", ["5.656", "4.200", "1.456"]),
    ("TK-01", "lov/L-002", "sufficient", ["uanset beløb"]),
    ("TK-01", "need/kredit-buffer/pf/LSB.KREDIT.KASSEKREDIT", "unresolved", []),
    ("TK-02", "lov/L-003", "unresolved", ["legitimation"]),
    ("TK-02", "budget/BUD-MEDL", "unresolved", ["hæfter"]),
    ("TK-02", "budget/BUD-GAELD", "conditional", ["90.320", "74.000", "49.000"]),
    ("TK-02", "pension/PEN-FLERE", "unresolved", ["289.300"]),
    ("TK-03", "budget/BUD-NETTO", "unresolved", ["64.900", "53.000"]),
    ("TK-03", "bolig/BOL-RENTE", "unresolved", ["3,25", "896.000"]),
    ("TK-03", "inv/INV-ANDEL", "conditional", ["100,0 %", "inden for rammen", "101.840"]),
    ("TK-03", "skat/DQ-01", "unresolved", ["Sverige"]),
    ("TK-03", "skat/OPT-02", "unresolved", ["skattepligtige"]),
    ("TK-03", "skat/OPT-04", "conditional", ["134.000"]),
    ("TK-03", "skat/OPT-05", None, ["11.201"]),                  # F-007: var 9.471
    ("TK-03", "skat/OPT-07", "conditional", ["6.000"]),          # facit: sufficient; antal børn er kundeoplyst (F-012)
    ("TK-04", "bolig/BOL-AFDRAG", "unresolved", ["1/10 2027"]),
    ("TK-04", "budget/BUD-SELVST", "unresolved", ["mangler, ikke 0"]),
    ("TK-04", "budget/BUD-NETTO", "conditional", ["samlevers"]),
    ("TK-04", "inv/INV-ANDEL", "conditional", ["85,0 %", "15,0 procentpoint over"]),
    ("TK-04", "inv/INV-KONC-DK0062498333", None, ["51,0 %"]),
    ("TK-04", "pension/PEN-SELVST", "unresolved", ["12.000"]),
    ("TK-04", "skat/OPT-04", "conditional", ["Samlevende"]),
    ("TK-04", "skat/OPT-05", None, ["13.112"]),                  # F-007: var 12.932
    ("TK-04", "skat/OPT-07", "conditional", ["6.000"]),
    ("TK-05", "inv/INV-ANDEL", "conditional", ["100,0 %", "30,0 procentpoint over", "horisonten kan være kort"]),
    ("TK-05", "pension/PEN-STOP", "unresolved", ["64-årig"]),
    ("TK-05", "budget/BUD-RAAD", "conditional", ["13.052", "indkomstfaldet"]),
    ("TK-05", "skat/OPT-09", "conditional", ["64.200"]),
    ("TK-06", "lov/L-001", "sufficient", ["2026-12-11"]),
    ("TK-06", "bolig/BOL-FORBEH", "unresolved", ["ingen slutdato"]),
    ("TK-06", "bolig/BOL-DEPON", "sufficient", ["212.500", "2026-12-18"]),
    ("TK-06", "bolig/BOL-PROVENU", "conditional", ["1.045.000", "aftalt-betinget", "ikke disponibelt"]),
    ("TK-06", "bolig/BOL-STRESS", "conditional", ["2.396.000", "541.000"]),
    ("TK-06", "bolig/BOL-UDB", "conditional", ["212.500", "180.000", "32.500"]),
    ("TK-06", "budget/BUD-DOBB", "unresolved", ["31 dage", "6 måneder"]),
    ("TK-06", "bolig/BOL-DOK", "unresolved", ["indfrielsestilbud", "elinstallationsrapport", "tingbogsattest"]),
    ("TK-06", "skat/OPT-06", "conditional", ["12.090"]),
    ("TK-06", "skat/OPT-05", None, ["8.606", "7.128", "15.734"]),
    ("TK-06", "skat/OPT-07", "conditional", ["0 kr."]),
    ("TK-07", "inv/INV-ANDEL", "conditional", ["78,4 %", "18,4 procentpoint over", "79,6 %"]),
    ("TK-07", "inv/INV-KONC-XF-MEDICO", None, ["29,2 %", "anbefaler ikke salg"]),
    ("TK-07", "inv/INV-SALG", "conditional", ["+210.000", "+360.000", "−50.000", "−5.000", "232.740"]),
    ("TK-07", "inv/INV-EGNET", "unresolved", ["2023"]),
    ("TK-07", "budget/BUD-OPSP", "conditional", ["310.000", "100.000"]),
    ("TK-07", "skat/OPT-01", "conditional", ["664.480", "23.280"]),
    ("TK-07", "skat/OPT-02", None, ["66.200"]),
    ("TK-07", "skat/OPT-03", "conditional", ["232.740", "219.300", "13.440"]),
]


@pytest.mark.parametrize("tk,cid,conf,tal", FACIT, ids=[f"{a}:{b}" for a, b, *_ in FACIT])
def test_facit(out, tk, cid, conf, tal):
    k = kort(out[tk])
    assert cid in k, f"{cid} mangler; har {sorted(k)}"
    c = k[cid][1]["card"]
    if conf:
        assert c["confidence"] == conf
    tekst = c["headline"] + " " + c.get("finding", "") + " " + json.dumps(c.get("deadline"), ensure_ascii=False)
    for t in tal:
        assert t in tekst, (t, tekst)


# --- Sektioner (P-22 §8 med F-036-korrektion) ----------------------------------------------------
def test_sektioner_haandter_foerst(out):
    hf = {tk: [it["card"]["card_id"].split("/", 1)[1] for it in o["sections"]["handle_first"]] for tk, o in out.items()}
    assert hf["TK-06"] == ["lov/L-001", "bolig/BOL-DEPON", "bolig/BOL-FORBEH"]     # tidligste frist først
    assert hf["TK-07"] == ["lov/L-004"]       # AB-004: egnethed øverst
    assert hf["TK-02"] == ["lov/L-003"]       # legitimation blokerer ny aftale
    assert hf["TK-01"] == [] and hf["TK-05"] == []


def test_uafklarede_kort_staar_under_kraever_afklaring(out):
    for o in out.values():
        for it in o["sections"]["prioritized"]:
            assert it["card"]["confidence"] != "unresolved"
            assert it["card"].get("recommendation_status") in (None, "ready")


def test_hoejst_tre_fremhaevede_prioriterede(out):
    for o in out.values():
        assert sum(1 for it in o["sections"]["prioritized"] if it["default_selected"]) <= 3


def test_hvert_kort_har_2_3_begrundelser_og_kan_vaelges(out):
    for o in out.values():
        for lst in o["sections"].values():
            for it in lst:
                assert 1 <= len(it["priority_reasons"]) <= 3
                assert isinstance(it["default_selected"], bool)
                assert it["advisory_priority_score"]["score_status"] == "provisional"


# --- Kvalitetsport ----------------------------------------------------------------------------------
def test_alle_kort_validerer_og_tal_har_reference(out):
    V = kvalitet.V()
    for o in out.values():
        calcs = {c["calc_id"] for c in o["calculations"]}
        for lst in o["sections"].values():
            for it in lst:
                assert not list(V["card"].iter_errors(it["card"])), it["card"]["card_id"]
                for a in it["card"].get("amounts", []):
                    assert a in calcs or a.startswith(it["card"]["customer_case_id"] + "/"), a
        for c in o["calculations"]:
            assert not list(V["information"].iter_errors(c)), c["calc_id"]
        for li in o["legal_instances"]:
            assert not list(V["legal"].iter_errors(li)), li["legal_instance_id"]
        for n in o["needs"]:
            assert not list(V["handover"].iter_errors(n)), n["need_id"]


def test_ingen_sufficient_paa_kundeoplyst_input(out):
    """F-012: et kort, hvis tal bygger på kundeoplyste input, er højst betinget."""
    for o in out.values():
        for lst in o["sections"].values():
            for it in lst:
                if it["data_basis"]["customer_stated"] and it["card"]["card_type"] == "observation":
                    assert it["card"]["confidence"] != "sufficient", it["card"]["card_id"]


def test_referentiel_integritet(out):
    for o in out.values():
        ids = {it["card"]["card_id"] for lst in o["sections"].values() for it in lst}
        needs = {n["need_id"] for n in o["needs"]}
        for lst in o["sections"].values():
            for it in lst:
                c = it["card"]
                for n in c.get("need_source_cards", []):
                    assert n in ids
                for e in c["evidence_refs"]:
                    if e["ref_type"] == "card":
                        assert e["ref_id"] in ids, e
                    if e["ref_type"] == "need":
                        assert e["ref_id"] in needs


def test_forbudt_formulering_tilbageholdes():
    s = sag("TK-07")
    o = koer(s, include_git_sha=False)
    assert not [q for q in o["quality_log"] if q["check"] == "forbidden_statement"]
    from samba_agenter.kort import Builder
    from samba_agenter.opslag import Kundedata
    k = Kundedata(s["information"], "TK-07")
    b = Builder(k, s["meeting"], "2026-12-14T07:00:00+01:00")
    b.domain, b.prefix = "investment", "inv"
    b.card("X", kind="finding", headline="Du bør sælge Medico", need="x", finding="x", significance="x",
           question="x?", why="x", evidence=[], amounts=[], missing=[])
    ok, log, _ = kvalitet.kontroller(b.cards, [], k, moedeindgang.fortolk(s["meeting"]["request_text"]))
    assert ok == [] and log[-1]["check"] == "forbidden_statement"


# --- Konflikt og adgang (RT-03, RT-22) ------------------------------------------------------------
def test_RT03_modstridende_indkomst_giver_konfliktkort():
    s = sag("TK-07")
    src = next(r for r in s["information"] if r["concept"] == "income.gross_monthly")
    c1 = copy.deepcopy(src)
    c1["info_id"] += "/konflikt"
    c1["value"] = src["value"] * 0.6
    s["information"].append(c1)
    o = koer(s, include_git_sha=False)
    k = kort(o)
    assert "kvalitet/KONFLIKT-income.gross_monthly" in k
    assert "skat/OPT-01" not in k          # ingen skatteberegning på én af to modstridende lønninger


def test_RT22_partnerdata_uden_adgang():
    s = sag("TK-06")
    for x in s["information"]:
        if x.get("subject") == "person:b":
            x.pop("access_basis", None)
    o = koer(s, include_git_sha=False)
    k = kort(o)
    assert "kvalitet/ADGANG-PARTNER" in k
    assert not [c for c in o["calculations"] if "partner" in c["calc_id"]]
    assert "consent.partner_data" in {d["field"] for d in o["document_checklist"]}


# --- Mødeindgang (F-016) ------------------------------------------------------------------------------
def test_relation_er_ens_for_samme_emne(out):
    for o in out.values():
        direct = set(o["meeting"]["topics"]["direct_topics"])
        for lst in o["sections"].values():
            for it in lst:
                c = it["card"]
                assert c["meeting_request_link"]["relation"] == ("direct" if moedeindgang.kort_emner(c) & direct else "indirect")


def test_TK04_skattekort_er_ikke_direkte_uden_relation(out):
    for s_, it in kort(out["TK-04"]).values():
        c = it["card"]
        if c["source_agent"] == "tax" and "BOLIG" not in c["facets"]:
            assert c["meeting_request_link"]["relation"] == "indirect"


# --- Prioriteringsmotor: egenskabstest mod bankdominans (F-036) -------------------------------------------
def test_bankvaerdi_flytter_aldrig_et_kort_paa_tvaers_af_klasser(out):
    cards = [it["card"] for lst in out["TK-07"]["sections"].values() for it in lst]
    base = motor.prioriter(cards, date(2026, 12, 14), direct_topics=["investment", "pension"])
    for target in cards:
        bv = {c["card_id"]: 0 for c in cards}
        bv[target["card_id"]] = 100
        pr = motor.prioriter(cards, date(2026, 12, 14), bv, direct_topics=["investment", "pension"])
        for s in motor.SEKTIONER:
            b = [(i["customer_value_class"], i["card_id"]) for i in base["sections"][s]]
            p = [(i["customer_value_class"], i["card_id"]) for i in pr["sections"][s]]
            assert [x[0] for x in b] == [x[0] for x in p]           # klassernes rækkefølge er uændret
            assert {x[1] for x in b} == {x[1] for x in p}           # ingen sektionsskift


# --- Determinisme ---------------------------------------------------------------------------------------
def test_deterministisk():
    s = sag("TK-06")
    a, b = koer(s, include_git_sha=False), koer(copy.deepcopy(s), include_git_sha=False)
    assert a["content_hash"] == b["content_hash"]
    assert json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
