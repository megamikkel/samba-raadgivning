"""A-061: pensionens aldre som tidslinje (visuelt opmærksomhedspunkt)."""
import json
from pathlib import Path

from samba_agenter import pensionsalder

OUT = Path(__file__).resolve().parent.parent / "output"


def _pt(tk):
    return json.loads((OUT / f"{tk}.json").read_text(encoding="utf-8"))["pension_timeline"]


def test_tk08_interval_60_eller_65_og_advarsel():
    t = _pt("TK-08")
    e = t["earliest_payout"]
    assert (e["status"], e["low"], e["high"]) == ("range", 60, 65)
    assert t["planned_stop"] == 62 and t["state_pension_age"] == 68 and t["age_now"] == 61
    assert "3 år" in t["attention_da"]
    assert "Stk. 3-4" in e["condition_da"] and "gælder ikke her" in e["condition_da"]
    assert all(r.startswith("TK-08/calc/") for r in e["refs"])


def test_ukendt_naar_vilkaar_mangler_intet_gaet():
    for tk in ("TK-05", "TK-07"):
        e = _pt(tk)["earliest_payout"]
        assert e["status"] == "unknown" and e["low"] is None and e["display"] == "Ukendt"


def test_ingen_tidslinje_uden_pensionsalder():
    for tk in ("TK-01", "TK-02", "TK-03", "TK-04", "TK-06"):
        assert _pt(tk) is None


def test_kendt_alder_fra_beregning():
    info = [{"concept": "person.birth_year", "value": 1970, "info_id": "x/fy", "source": {"source_type": "bank_system"}},
            {"concept": "pension.planned_retirement_age", "value": 63, "info_id": "x/p",
             "source": {"source_type": "customer_statement"}}]
    calcs = [{"calc_id": "x/calc/pension-udbetalingsalder-B", "result": {"value": 64}, "formula_ref": "PBL § 42 A",
              "expression": "Den afgivende ordnings grænse 64 år opretholdes"}]
    t = pensionsalder.beregn(info, calcs, "2026-12-09")
    assert t["earliest_payout"]["status"] == "known" and t["earliest_payout"]["low"] == 64
    assert t["age_now"] == 56 and "tidligst udbetales som 64-årig" in t["attention_da"]
