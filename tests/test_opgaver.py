"""UX-iteration 2 (A-062, format 1.5): korte arbejdsopgaver, fagligt overblik og sammenlægning af overlappende kort."""
import json
from pathlib import Path

import pytest

from samba_prioritering import opgaver

FIX = Path(__file__).resolve().parent.parent / "frontend" / "app" / "fixtures" / "cases"
SAGER = [f"TK-0{i}" for i in range(1, 9)]


def _items(tk):
    p = json.loads((FIX / f"{tk}.json").read_text(encoding="utf-8"))["pipeline"]
    return p, [it for k in p["section_order"] for it in p["sections"][k]]


@pytest.mark.parametrize("tk", SAGER)
def test_hver_opgave_har_kort_titel_og_bevarer_kortet(tk):
    p, items = _items(tk)
    assert p["format_version"] == "1.5"
    for it in items:
        t = it["task"]
        assert t["task_id"] == it["card_id"]
        assert len(t["title_da"]) <= 52 or it["card"]["card_type"] == "product_proposal", t["title_da"]
        assert it["card"]["headline"]                       # kortets egen overskrift er uændret
        assert t["area"] in opgaver.AREA_DA


@pytest.mark.parametrize("tk", SAGER)
def test_undertekst_opfinder_ingen_tal(tk):
    """Alle tal i titel og undertekst står allerede i kortets tekster."""
    import re
    _, items = _items(tk)
    for it in items:
        c = it["card"]
        kilde = " ".join(str(x) for x in [c.get("headline"), c.get("finding"), c.get("why"), c.get("need_description")]
                         + [m["card"].get("finding") for m in items if m["card_id"] in it["task"]["merged_card_ids"]])
        for tal in re.findall(r"\d[\d.,]*", f'{it["task"]["title_da"]} {it["task"]["subtitle_da"] or ""}'):
            assert tal.rstrip(".,") in kilde, (it["card_id"], tal)


def test_tk07_egnethed_samles_under_lovkravet_med_sporbarhed():
    p, items = _items("TK-07")
    by = {it["card_id"]: it for it in items}
    l4, eg = by["TK-07/lov/L-004"], by["TK-07/inv/INV-EGNET"]
    assert l4["task"]["merged_card_ids"] == ["TK-07/inv/INV-EGNET"]
    assert eg["task"]["merged_into"] == "TK-07/lov/L-004"
    assert l4["task"]["title_da"] == "Afklar kundens investeringsmål"
    assert l4["task"]["prerequisite_da"]["title"] == "Afklar før investeringsrådgivning"
    assert "2023" in l4["task"]["subtitle_da"]
    assert l4["task"]["critical"] is True
    # selvstændige handlinger bevares som egne opgaver
    for k in ["inv/INV-KONC-XF-MEDICO", "inv/INV-ANDEL", "inv/INV-SALG", "pension/PEN-STOP"]:
        assert by[f"TK-07/{k}"]["task"]["merged_into"] is None
    # planen er uændret: begge kort står i output med deres udfald og rang
    assert l4["outcome"] == eg["outcome"] == "prioritize"
    assert p["task_overview"]["merged"] == [{"card_id": "TK-07/inv/INV-EGNET", "merged_into": "TK-07/lov/L-004"}]


def test_tk07_fagligt_overblik_som_specifikationen():
    p, _ = _items("TK-07")
    roller = {a["area"]: a["role"] for a in p["task_overview"]["areas"]}
    assert roller["investment"] == "primary" and roller["pension"] == "related"
    assert roller["tax"] == "derived" and roller["wealth"] == "possible"


@pytest.mark.parametrize("tk", SAGER)
def test_total_er_dedupliceret(tk):
    p, items = _items(tk)
    aktive = [it for it in items if it["outcome"] != "omit" and not it["task"]["merged_into"]]
    ov = p["task_overview"]
    assert ov["total"] == len(aktive)
    assert sum(a["count"] for a in ov["areas"]) >= ov["total"]   # tværgående opgaver tæller under flere områder


def test_boligcase_har_bolig_som_primaert_omraade():
    p, _ = _items("TK-06")
    assert p["task_overview"]["areas"][0]["area"] == "housing"
    assert "investment" not in {a["area"] for a in p["task_overview"]["areas"]}


def test_tomme_data_og_ukendt_kort():
    assert opgaver.byg([], {"direct_topics": [], "derived_topics": []})["areas"] == []
    it = {"card_id": "X/ny/UKENDT", "outcome": "prioritize", "section": "prioritized",
          "card": {"headline": "En meget lang overskrift, som ingen skabelon kender, og som ikke må afkortes", "card_type": "observation",
                   "domain": "tax", "missing_fields": [], "evidence_refs": []}}
    ov = opgaver.byg([it], {"direct_topics": ["tax"], "derived_topics": []})
    assert it["task"]["title_da"] == it["card"]["headline"]      # ingen hård afkortning
    assert ov["areas"][0] == {"area": "tax", "area_da": "Skat", "role": "primary", "role_da": "primært", "count": 1}
