"""Mødehistorik (A-055): fiktiv historik i testkunderne, nedtoning af nyligt drøftede emner og løft af uløste opgaver."""
import copy
import glob
import json
import os
from datetime import date

import pytest

from samba_agenter import moedehistorik
from samba_pipeline.orkestrator import koer

TK = os.path.join(os.path.dirname(__file__), "..", "testdata", "testkunder")


def sag(tk: str) -> dict:
    return json.load(open(glob.glob(os.path.join(TK, f"{tk}_*.json"))[0], encoding="utf-8"))


_CACHE: dict = {}


def kør(tk: str) -> dict:
    if tk not in _CACHE:
        _CACHE[tk] = koer(sag(tk), include_git_sha=False)
    return _CACHE[tk]


def items(out: dict) -> dict:
    return {it["card_id"].split("/", 1)[1]: it for s in out["sections"].values() for it in s}


def effekt(out: dict, key: str) -> str | None:
    return (items(out)[key].get("history") or {}).get("effect")


# --- data ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("f", sorted(glob.glob(os.path.join(TK, "TK-*.json"))))
def test_historik_er_gyldig_fiktiv_og_foer_moedet(f):
    s = json.load(open(f, encoding="utf-8"))
    h = s["meeting_history"]
    assert h["invented"] is True and "[OPFUNDET]" in h["note"]
    assert moedehistorik.valider(h) == []
    for m in h["meetings"]:
        assert m["date"] < s["meeting"]["date"]
        assert m["meeting_id"].startswith(s["testkunde_id"] + "/H")


def test_alle_tre_opgavestatusser_findes():
    st = {t["status"] for f in glob.glob(os.path.join(TK, "TK-*.json"))
          for m in json.load(open(f, encoding="utf-8"))["meeting_history"]["meetings"] for t in m["tasks"]}
    assert st == {"done", "incomplete", "open"}


def test_valider_fanger_fejl():
    h = {"invented": True, "meetings": [{"meeting_id": "X/H1", "date": "2026-01-01", "topics": ["vejr"],
                                         "tasks": [{"task_id": "X/H1/T1", "owner": "kunde", "topic": "budget",
                                                    "status": "incomplete"}]}]}
    fejl = moedehistorik.valider(h)
    assert any("ukendt emne vejr" in x for x in fejl)
    assert any("ukendt ejer" in x for x in fejl)
    assert any("mangelfuld opgave" in x for x in fejl)


@pytest.mark.parametrize("d,n,forventet", [("2026-12-14", 3, "2026-09-14"), ("2026-05-31", 3, "2026-02-28"),
                                           ("2028-05-31", 3, "2028-02-29"), ("2026-02-15", 3, "2025-11-15")])
def test_maaneder_tilbage(d, n, forventet):
    assert moedehistorik.maaneder_tilbage(date.fromisoformat(d), n).isoformat() == forventet


def test_vindue_er_parameter_A055():
    assert moedehistorik.parametre()["values"]["recent_window_months"] == "3"


# --- nedtoning ----------------------------------------------------------------------------------------------

def test_tk04_investering_droeftet_for_nylig_nedtones_sidst_og_ikke_forvalgt():
    out = kør("TK-04")
    pri = [it["card_id"].split("/", 1)[1] for it in out["sections"]["prioritized"]]
    # INV-SAMLET (samlet risikoprofil, BEK 760 § 9) er også investering og nedtones
    nedtonet = ["inv/INV-KONC-DK0062498333", "inv/INV-ANDEL", "skat/OPT-02", "inv/INV-SAMLET"]
    assert pri[-4:] == nedtonet
    for k in nedtonet:
        it = items(out)[k]
        assert it["history"]["effect"] == "demoted"
        assert it["default_selected"] is False
        assert "8/10 2026" in it["priority_reasons"][-1] and "A-055" in it["priority_reasons"][-1]
    assert "4 punkter er nedtonet" in out["meeting_history"]["reminder_da"]


def test_kunden_beder_selv_om_emnet_igen_ingen_nedtoning():
    out = kør("TK-03")   # ASK drøftet 5/11, men mødeønsket nævner aktiesparekonto
    assert effekt(out, "skat/OPT-02") == "requested_again"
    assert effekt(out, "skat/OPT-07") == "demoted"


def test_haandter_foerst_nedtones_aldrig():
    s = sag("TK-06")
    s["meeting_history"]["meetings"].append({"meeting_id": "TK-06/H9", "date": "2026-11-30", "kind": "Telefonmøde",
                                             "adviser": "Fiktiv rådgiver", "topics": ["housing", "tax"],
                                             "summary": "[OPFUNDET] test", "discussed_points": ["lov/L-001"],
                                             "tasks": []})
    uden, med = kør("TK-06"), koer(s, include_git_sha=False)
    ids = lambda o, k: [it["card_id"] for it in o["sections"][k]]  # noqa: E731
    assert ids(uden, "handle_first") == ids(med, "handle_first")
    assert all((it.get("history") or {}).get("effect") != "demoted" for it in med["sections"]["handle_first"])
    assert effekt(med, "skat/OPT-07") == "demoted"


def test_vinduets_graense():
    s = sag("TK-04")   # mødet er 14/12 2026; vinduet starter 14/9 2026
    h2 = next(m for m in s["meeting_history"]["meetings"] if m["meeting_id"] == "TK-04/H2")
    h2["date"] = "2026-09-14"
    assert effekt(koer(copy.deepcopy(s), include_git_sha=False), "inv/INV-ANDEL") == "demoted"
    h2["date"] = "2026-09-13"
    assert effekt(koer(s, include_git_sha=False), "inv/INV-ANDEL") is None


# --- løft af uløste opgaver -------------------------------------------------------------------------------

def test_tk02_uloeste_opgaver_knyttes_til_eksisterende_kort():
    out = kør("TK-02")
    hf = out["sections"]["handle_first"][0]
    assert hf["card_id"].endswith("lov/L-003") and hf["history"]["effect"] == "lifted"
    nc = out["sections"]["needs_clarification"]
    assert nc[0]["card_id"].endswith("budget/BUD-MEDL") and nc[0]["history"]["effect"] == "lifted"
    assert "mangelfuld" in nc[0]["priority_reasons"][-1]
    assert effekt(out, "pension/PEN-FLERE") == "lifted"   # møde fra 2025: uden for vinduet, men stadig uløst
    assert len(out["meeting_history"]["unresolved_tasks"]) == 3
    assert not any("historik/" in it["card_id"] for s in out["sections"].values() for it in s)   # ingen dubletter


def test_tk05_uloest_opgave_uden_kort_bliver_opfoelgningskort():
    out = kør("TK-05")
    it = items(out)["historik/OPF-H1-T2"]
    assert it["section"] == "prioritized" and it["rank"] == 1 and it["history"]["effect"] == "lifted"
    c = it["card"]
    assert c["headline"].startswith("Uløst opgave fra mødet 18/6 2026")
    assert c["evidence_refs"][0]["ref_type"] == "document" and c["evidence_refs"][0]["ref_id"] == "TK-05/H1"
    assert c["assumptions"] == ["A-055"] and c["fictional"] is True
    assert not any(q["card_id"] == c["card_id"] and q["action"] == "tilbageholdt" for q in out["quality_log"])
    assert effekt(out, "pension/PEN-STOP") == "lifted"
    linked = {t["task_id"]: t["linked_card_id"] for t in out["meeting_history"]["unresolved_tasks"]}
    assert linked == {"TK-05/H1/T2": c["card_id"], "TK-05/H1/T1": "TK-05/pension/PEN-STOP"}


def test_loeste_opgaver_giver_hverken_kort_eller_loeft():
    out = kør("TK-06")
    assert out["meeting_history"]["unresolved_tasks"] == []
    assert out["meeting_history"]["effects"] == []
    assert out["meeting_history"]["reminder_da"] == "Seneste møde 14/4 2026 (239 dage siden): bolig, privatøkonomi og kredit."


# --- neutralitet og determinisme ------------------------------------------------------------------------

def test_uden_historik_samme_raekkefoelge_som_foer():
    s = sag("TK-04")
    del s["meeting_history"]
    out = koer(s, include_git_sha=False)
    assert out["meeting_history"]["reminder_da"] == "Ingen tidligere møder registreret."
    assert out["meeting_history"]["meetings"] == [] and out["meeting_history"]["effects"] == []
    assert not any("history" in it for sec in out["sections"].values() for it in sec)
    pri = [it["card_id"].split("/", 1)[1] for it in out["sections"]["prioritized"]]
    assert pri.index("inv/INV-KONC-DK0062498333") < pri.index("skat/OPT-07")


@pytest.mark.parametrize("tk", ["TK-02", "TK-04", "TK-05"])
def test_historikken_aendrer_ikke_kortene(tk):
    s = sag(tk)
    uden = copy.deepcopy(s)
    del uden["meeting_history"]
    a = {it["card_id"]: it["card"] for sec in koer(uden, include_git_sha=False)["sections"].values() for it in sec}
    b = {it["card_id"]: it["card"] for sec in kør(tk)["sections"].values() for it in sec}
    for cid, c in a.items():
        assert b[cid] == c
    assert set(b) - set(a) <= {cid for cid in b if "/historik/" in cid}


def test_deterministisk():
    assert koer(sag("TK-05"), include_git_sha=False)["content_hash"] == kør("TK-05")["content_hash"]


# ---------------------------------------------------------------- assistenten kan svare på historik (8/12)
from samba_assistent.orkestrator import spoerg  # noqa: E402
from samba_assistent.sprogmodel import SimuleretSprogmodel, Vagt  # noqa: E402


def _sag(tk):
    import glob
    import json
    return json.load(open(glob.glob(f"testdata/testkunder/{tk}_*.json")[0], encoding="utf-8"))


def test_assistent_forstaar_historikspoergsmaal():
    sim = SimuleretSprogmodel()
    for q in ["Hvad talte vi om sidst?", "Er der uløste opgaver?", "Vis kundens historik",
              "Hvad aftalte vi på det seneste møde?"]:
        assert sim.fortolk(q, {})["intent"] == "historik", q


def test_historiksvar_tk04_bygger_paa_moedehistorikken():
    r = spoerg(_sag("TK-04"), "Hvad talte vi om sidst?", model=SimuleretSprogmodel())
    assert r["intent"]["id"] == "historik"
    assert r["outcome"] == "allerede_identificeret"
    assert r["points"][0].startswith("Seneste møde 8/10 2026 (67 dage siden")
    assert any("årsrapport 2025" in p and "kunden" in p for p in r["points"])
    assert "TK-04/budget/BUD-SELVST" in r["existing_card_ids"]
    assert "TK-04/inv/INV-ANDEL" in r["existing_card_ids"]
    assert r["summary"] == ("Seneste møde var 8/10 2026 (67 dage siden) om investering. "
                            "1 opgave fra tidligere møder er ikke løst.")
    assert not Vagt().tjek_tekst(r["summary"], r)


def test_historiksvar_uden_uloeste_opgaver():
    r = spoerg(_sag("TK-08"), "Er der uløste opgaver?", model=SimuleretSprogmodel())
    assert "Der er ingen uløste opgaver fra tidligere møder." in r["points"]
    assert r["summary"].endswith("Der er ingen uløste opgaver.")
