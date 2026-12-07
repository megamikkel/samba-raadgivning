"""Samlet risikoprofil (BEK 760 § 9) og oplysningspligter (MiFID II art. 24, stk. 4 og art. 25, stk. 6).

Dispositionens pkt. 2: investeringsprofilen ses i sammenhæng med den samlede risikoprofil, og
oplysningspligterne placeres på de kort, hvor de bliver relevante, ikke som en generel liste.
"""
import glob
import json
import os
import re

import pytest

from samba_pipeline.orkestrator import koer

TK = os.path.join(os.path.dirname(__file__), "..", "testdata", "testkunder")
ALLE = ["TK-01", "TK-02", "TK-03", "TK-04", "TK-05", "TK-06", "TK-07", "TK-08"]
_CACHE: dict = {}


def kør(tk: str) -> dict:
    if tk not in _CACHE:
        s = json.load(open(glob.glob(os.path.join(TK, f"{tk}_*.json"))[0], encoding="utf-8"))
        _CACHE[tk] = koer(s, include_git_sha=False)
    return _CACHE[tk]


def items(out: dict) -> dict:
    return {it["card_id"].split("/", 1)[1]: it for s in out["sections"].values() for it in s}


def regler(it: dict) -> set:
    return {x.rsplit("/", 1)[1] for x in it["card"]["legal"]}


def test_samlet_kort_findes_naar_der_er_depot_og_pension():
    for tk in ["TK-03", "TK-05", "TK-07"]:
        assert "inv/INV-SAMLET" in items(kør(tk)), tk


def test_samlet_kort_viser_interval_naar_pensionens_fordeling_mangler():
    it = items(kør("TK-07"))["inv/INV-SAMLET"]
    c = it["card"]
    assert "mellem 30,9 % og 92,1 %" in c["finding"]
    assert c["confidence"] == "conditional"
    felter = {m["field"] for m in c["missing_fields"]}
    assert {"pension.investment_profile", "investment.loss_capacity"} <= felter
    assert "BEK nr. 760" in c["notes_for_adviser"] and "[verificeres af Compliance]" in c["notes_for_adviser"]


def test_samlet_kort_tal_hænger_sammen_med_beregningen():
    out = kør("TK-03")
    c = items(out)["inv/INV-SAMLET"]["card"]
    total = re.search(r"formuen på ([\d.]+) kr", c["headline"]).group(1).replace(".", "")
    dele = [int(x.replace(".", "")) for x in re.findall(r"([\d.]+) kr\.", c["finding"])]
    assert sum(dele) == int(total)


def test_samlet_kort_anbefaler_ikke_handel():
    for tk in ALLE:
        it = items(kør(tk)).get("inv/INV-SAMLET")
        if it:
            tekst = " ".join(str(it["card"].get(f, "")) for f in ("headline", "finding", "significance", "first_question"))
            assert "Du bør sælge" not in tekst and "Du bør købe" not in tekst


def test_oplysningspligt_kun_paa_direkte_investeringskort():
    for tk in ALLE:
        for cid, it in items(kør(tk)).items():
            r = regler(it)
            if r & {"L-006", "L-007"}:
                assert it["card"]["domain"] == "investment", (tk, cid)
                assert it["card"]["meeting_request_link"]["relation"] == "direct", (tk, cid)


def test_tk04_ingen_oplysningspligt_naar_moedet_handler_om_bolig():
    assert not any(regler(it) & {"L-006", "L-007"} for it in items(kør("TK-04")).values())


@pytest.mark.parametrize("tk", ["TK-03", "TK-05", "TK-07"])
def test_art24_paa_alle_direkte_investeringskort(tk):
    for cid, it in items(kør(tk)).items():
        c = it["card"]
        if c["domain"] == "investment" and c.get("source_agent") == "investment" \
                and c["meeting_request_link"]["relation"] == "direct":
            assert "L-006" in regler(it), cid


def test_art25_kun_ved_mulig_handel():
    it = items(kør("TK-07"))
    assert "L-007" in regler(it["inv/INV-SALG"])
    assert "L-007" not in regler(it["inv/INV-EGNET"])
    assert "L-007" not in regler(it["inv/INV-SAMLET"])


def test_oplysningspligt_er_retsinstans_med_handling():
    out = kør("TK-07")
    li = {x["rule_id"]: x for x in out["legal_instances"]}
    assert "art. 24" not in li["L-006"]["action"]  # handlingen er formuleret som praksis, ikke som citat
    assert "omkostninger" in li["L-006"]["action"]
    assert "erklæring om egnethed" in li["L-007"]["action"]
