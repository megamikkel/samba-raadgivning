"""Dispositionens tre sager mod det låste facit (tests/facit/disposition_forventet.json, skrevet før kørsel)."""
import glob
import json
import os
import re

import pytest

from samba_pipeline.orkestrator import koer

HER = os.path.dirname(__file__)
TK = os.path.join(HER, "..", "testdata", "testkunder")
FACIT = json.load(open(os.path.join(HER, "facit", "disposition_forventet.json"), encoding="utf-8"))
_C: dict = {}


def kør(tk):
    if tk not in _C:
        _C[tk] = koer(json.load(open(glob.glob(os.path.join(TK, f"{tk}_*.json"))[0], encoding="utf-8")),
                      include_git_sha=False)
    return _C[tk]


def items(out):
    return {it["card_id"].split("/", 1)[1]: it for s in out["sections"].values() for it in s}


def plan(out):
    """Samlet rækkefølge som i arbejdsfladen: udfald, derefter outcome_rank."""
    alle = [it for s in out["sections"].values() for it in s]
    return sorted(alle, key=lambda it: (out["outcome_order"].index(it["outcome"]), it["outcome_rank"]))


def pos(out, key):
    return [it["card_id"].split("/", 1)[1] for it in plan(out)].index(key)


def test_format_og_udfald_paa_alle_items():
    for tk in ("TK-03", "TK-04", "TK-08"):
        out = kør(tk)
        assert out["format_version"] == "1.5"   # 1.5 tilføjer task og task_overview (A-062)
        for it in items(out).values():
            assert it["outcome"] in ("prioritize", "include_if", "omit")
            assert it["default_selected"] == (it["outcome"] == "prioritize")
            if it["outcome"] == "include_if":
                assert it["condition_da"]
            if it["outcome"] == "omit":
                assert it["omit_reason_da"]


# --- sag 1 ---------------------------------------------------------------------------------------------------
def test_sag1_tk04_klart_moedeoenske():
    f, out = FACIT["cases"]["TK-04"], kør("TK-04")
    it = items(out)
    for k in f["prioritize"]:
        assert it[k]["outcome"] == "prioritize", k
    for k, prefixes in f["before_all_with_prefix"].items():
        for p in prefixes:
            for other in it:
                if other.startswith(p):
                    assert pos(out, k) < pos(out, other), (k, other)
    for k in f["not_prioritize"]:
        if k in it:
            assert it[k]["outcome"] != "prioritize", k
    first = pos(out, f["no_product_before"])
    for x in plan(out)[:first]:
        assert x["card"]["card_type"] != "product_proposal"


# --- sag 2 ---------------------------------------------------------------------------------------------------
def test_sag2_tk03_to_lige_relevante_emner():
    f, out = FACIT["cases"]["TK-03"], kør("TK-03")
    it = items(out)
    for grp in f["prioritize_any"]:
        assert any(it.get(k, {}).get("outcome") == "prioritize" for k in grp), grp
    for grp in f["not_omit_any"]:
        assert all(it[k]["outcome"] != "omit" for k in grp if k in it), grp
    a, b = f["same_class"]
    assert it[a]["customer_value_class"] == it[b]["customer_value_class"] == "K1"
    pri = [x["card_id"].split("/", 1)[1] for x in plan(out) if x["outcome"] == "prioritize"]
    assert abs(pri.index(a) - pri.index(b)) <= f["max_rank_distance"]
    # rækkefølgen begrundes med regler, ikke bankværdi
    assert all(it[k]["business_value"]["status"] == "unknown" for k in (a, b))


# --- sag 3 ---------------------------------------------------------------------------------------------------
def test_sag3_tk08_faelden_fanges():
    f, out = FACIT["cases"]["TK-08"], kør("TK-08")
    it = items(out)
    assert [x["info_id"] for x in out["outdated_information"]] == f["outdated_info"]
    assert any(d["field"].startswith("outdated:") for d in out["document_checklist"])
    for k in f["prioritize"]:
        assert it[k]["outcome"] == "prioritize", k
    for k, p in f["first_among_prefix"].items():
        assert min(pos(out, o) for o in it if o.startswith(p)) == pos(out, k)
    for k in f["include_if"]:
        assert it[k]["outcome"] == "include_if", k
        assert "afklaret" in it[k]["condition_da"]
    for k, d in f["depends_on"].items():
        assert it[k]["depends_on"] == [f"TK-08/{d}"]
        assert pos(out, d) < pos(out, k)
    for x in it.values():
        tekst = " ".join(str(x["card"].get(n, "")) for n in ("headline", "finding", "significance", "why")).lower()
        assert not re.search(r"tidligste udbetaling(salder)?( af [^.]*)? (er|bliver) 60", tekst), x["card_id"]
    udb = it["pension/PEN-UDBET"]["card"]
    assert "65 år" in udb["headline"] and udb["confidence"] == "unresolved"


def test_sag3_beregninger_genberegnet_uafhaengigt():
    """1/2 2021 → 15/6 2023: 28 hele måneder; B: 68 − 3 = 65 (§ 1 a); A oprettet 2004: 60 (note 1)."""
    out = kør("TK-08")
    calc = {c["calc_id"].split("/")[-1]: c for c in out["calculations"]}
    assert calc["pension-graense-A"]["result"]["value"] == 60
    assert calc["pension-graense-B"]["result"]["value"] == 65
    assert calc["pension-udbetalingsalder-B"]["result_status"] == "unknown"
    assert "28 måneder" in calc["pension-udbetalingsalder-B"]["expression"]


def test_overfoersel_anbefaler_ikke_flytning():
    c = items(kør("TK-08"))["pension/PEN-OVERF"]["card"]
    assert "anbefaler ikke" in c["significance"].lower()


# ---------------------------------------------------------------- A-058 forretningsmuligheder (projektejer 8/12)
def test_uloest_opgave_er_k2_og_udelades_ikke():
    it = items(kør("TK-02"))["pension/PEN-FLERE"]
    assert it["history"]["effect"] == "lifted"
    assert it["customer_value_class"] == "K2"
    assert it["outcome"] != "omit"


def test_forretningsmulighed_udelades_ikke_men_er_ikke_forvalgt():
    for tk, key in [("TK-02", "inv/INV-SAMLET"), ("TK-04", "pension/PEN-FLERE"), ("TK-04", "pension/PEN-SELVST"),
                    ("TK-07", "budget/BUD-OPSP")]:
        it = items(kør(tk))[key]
        assert it["business_opportunity"]["basis"] == "A-058"
        assert it["outcome"] == "include_if", (tk, key)
        assert not it["default_selected"]
        assert it["customer_value_class"] == "K3" or key == "pension/PEN-FLERE"


def test_forretningsmulighed_flytter_ikke_kundens_punkter():
    for tk in ("TK-01", "TK-02", "TK-03", "TK-04", "TK-05", "TK-06", "TK-07", "TK-08"):
        out = kør(tk)
        for it in items(out).values():
            if it["outcome"] == "omit":
                assert not it.get("business_opportunity"), (tk, it["card_id"])
        inc = sorted((it for it in items(out).values() if it["outcome"] == "include_if"), key=lambda x: x["outcome_rank"])
        # en mulighed, der ellers var udeladt, står aldrig før et K1/K2-punkt under 'Medtag, hvis'
        set_mulighed = False
        for it in inc:
            if it.get("condition_da", "").startswith("Hvis der er tid efter kundens egne punkter"):
                set_mulighed = True
            elif set_mulighed and it["section"] == "prioritized":
                assert it["customer_value_class"] == "K3", (tk, it["card_id"])
