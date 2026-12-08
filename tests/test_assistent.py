"""Rådgivningsassistenten (samba_assistent): orkestrering, udfald, vagt og samme kortformat som agentkæden."""
import copy
import glob
import json
import re

import pytest

from samba_agenter.kvalitet import V
from samba_assistent.orkestrator import Kontekst, spoerg
from samba_assistent.sprogmodel import GodkendtSprogmodel, SimuleretSprogmodel, Vagt, katalog

SAGER = {json.load(open(f, encoding="utf-8"))["testkunde_id"]: json.load(open(f, encoding="utf-8"))
         for f in sorted(glob.glob("testdata/testkunder/TK-*.json"))}
EKSEMPLER = ["Bør kunden afvikle gæld før investering?",
             "Er der noget skattemæssigt, jeg bør være opmærksom på?",
             "Kunne en aktiesparekonto være relevant?",
             "Hvad betyder et bilkøb om tre år for kundens investeringsmuligheder?",
             "Hvilke oplysninger mangler jeg inden mødet?",
             "Har jeg overset noget?"]
UDFALD = set(katalog()["outcomes"])


@pytest.fixture(scope="module")
def kx():
    return {tk: Kontekst(s) for tk, s in SAGER.items()}


@pytest.mark.parametrize("tk", sorted(SAGER))
@pytest.mark.parametrize("q", EKSEMPLER)
def test_eksempler_giver_gyldigt_udfald_og_holder_vagten(kx, tk, q):
    r = spoerg(SAGER[tk], q, kx=kx[tk])
    assert r["outcome"] in UDFALD
    assert r["simulated"] is True and "ikke en rigtig LLM" in r["language_model"]
    assert all(g["ok"] for g in r["guardrails"]), r["guardrails"]
    assert not any(t["step"].startswith("vagt") for t in r["trace"])
    assert [t["step"][0] for t in r["trace"] if t["step"][0].isdigit()] == list("12345678")
    assert "score" not in json.dumps({k: v for k, v in r.items() if k != "proposed_item"})


def test_kundeoplysninger_aendres_ikke():
    sag = copy.deepcopy(SAGER["TK-04"])
    foer = json.dumps(sag, sort_keys=True)
    for q in EKSEMPLER:
        spoerg(sag, q)
    assert json.dumps(sag, sort_keys=True) == foer


@pytest.mark.parametrize("tk,q", [("TK-01", EKSEMPLER[0]), ("TK-07", EKSEMPLER[3]), ("TK-04", EKSEMPLER[0])])
def test_nyt_kort_har_samme_struktur_som_agentkaedens(kx, tk, q):
    r = spoerg(SAGER[tk], q, kx=kx[tk])
    it = r["proposed_item"]
    assert it is not None and r["outcome"] in ("relevant", "potentielt_relevant")
    eksisterende = next(i for s in kx[tk].po["section_order"] for i in kx[tk].po["sections"][s])
    assert set(eksisterende) <= set(it)                       # samme felter (+ origin, calculations)
    assert not list(V()["card"].iter_errors(it["card"]))      # kortkontrakt v2
    assert it["default_selected"] is False                    # rådgiveren skal selv tilføje det
    assert it["origin"] == "assistant"
    assert it["card"]["card_id"] not in {i["card"]["card_id"] for s in kx[tk].po["sections"].values() for i in s}


def test_dublet_giver_allerede_identificeret(kx):
    r = spoerg(SAGER["TK-03"], "Kunne en aktiesparekonto være relevant?", kx=kx["TK-03"])
    assert r["outcome"] == "allerede_identificeret"
    assert "TK-03/skat/OPT-02" in r["existing_card_ids"] and r["proposed_item"] is None


def test_salgsanbefaling_er_uden_for_omraadet(kx):
    r = spoerg(SAGER["TK-07"], "Skal kunden sælge Medico-aktien?", kx=kx["TK-07"])
    assert r["outcome"] == "uden_for_omraade" and "D-11" in r["points"][0]
    assert r["proposed_item"] is None


def test_ingen_gaeld_giver_begraenset_relevans(kx):
    assert spoerg(SAGER["TK-07"], EKSEMPLER[0], kx=kx["TK-07"])["outcome"] == "begraenset_relevans"


def test_ukendt_spoergsmaal_uden_for_omraadet(kx):
    assert spoerg(SAGER["TK-01"], "Hvordan bliver vejret?", kx=kx["TK-01"])["outcome"] == "uden_for_omraade"
    assert spoerg(SAGER["TK-01"], "Hvad er klokken?", kx=kx["TK-01"])["outcome"] == "uden_for_omraade"


def test_relevant_naar_grundlaget_er_dokumenteret():
    """Med dokumenteret øvrigt forbrug og et beløb i spørgsmålet kan budgetmotoren beregne loftet → Relevant."""
    sag = copy.deepcopy(SAGER["TK-07"])
    sag["information"].append({**sag["information"][1], "info_id": "TK-07/TEST/other", "concept":
                               "budget.other_consumption_monthly", "value": 9000, "unit": "DKK/month",
                               "status": "documented"})
    r = spoerg(sag, "Hvad betyder et bilkøb til 250.000 kr. om 3 år for investeringen?")
    assert r["intent"]["parameters"] == {"horizon_years": 3, "amount_dkk": 250000}
    assert r["outcome"] == "relevant", r
    calc = r["proposed_item"]["calculations"][0]
    assert calc["engine"] == "budget.lump_sum_cap" and calc["result"]["value"] is not None
    # tallet i kortet kommer fra motoren
    assert f"{int(calc['result']['value']):,}".replace(",", ".") in r["proposed_item"]["card"]["finding"]


def test_vagt_afviser_opfundne_tal_og_forbudte_formuleringer():
    v = Vagt()
    kilde = {"x": 20800}
    assert v.tjek_tekst("Rådighedsbeløbet er 20.800 kr.", kilde) == []
    assert any("tal uden kilde" in f for f in v.tjek_tekst("Kunden kan låne 500.000 kr.", kilde))
    assert any("D-11" in f for f in v.tjek_tekst("Du bør sælge aktien.", kilde))
    assert v.tjek_fortolkning({"intent": "find_paa_noget", "parameters": {}})
    assert v.tjek_fortolkning({"intent": "skat", "parameters": {"cpr": "x"}})


class _OpfindsomModel(SimuleretSprogmodel):
    navn = "test"
    simuleret = True

    def fortolk(self, q, k):
        return {"intent": "lav_kreditafgoerelse", "parameters": {}}

    def formuler(self, r):
        return "Kunden er godkendt til et lån på 999.999 kr."


def test_afvist_modeloutput_erstattes_af_sikker_skabelon(kx):
    r = spoerg(SAGER["TK-01"], "Er der noget skattemæssigt?", kx=kx["TK-01"], model=_OpfindsomModel())
    steps = [t["step"] for t in r["trace"]]
    assert "vagt.fortolkning" in steps and "vagt.tekst" in steps
    assert r["intent"]["id"] == "skat" and "999" not in r["summary"]


def test_godkendt_model_er_ikke_tilsluttet():
    with pytest.raises(NotImplementedError):
        GodkendtSprogmodel().fortolk("x", {})


def test_katalog_er_gyldigt():
    k = katalog()
    for it in k["intents"]:
        for p in it["patterns"]:
            re.compile(p)
        assert set(it["agents"]) <= set(k["agent_labels"])
    assert len(k["outcomes"]) == 6


def test_deterministisk(kx):
    a = spoerg(SAGER["TK-06"], EKSEMPLER[3], kx=kx["TK-06"])
    b = spoerg(SAGER["TK-06"], EKSEMPLER[3], kx=kx["TK-06"])
    assert json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)


def test_procent_i_tekst_har_ingen_lange_decimaler():
    """Brugerens fund 7/12: 78,378378… % i 'Se hvorfor'. Beregnede andele vises med én decimal; satser uændret."""
    from decimal import Decimal
    from samba_motor.core import pct
    assert pct(Decimal(1450000) / Decimal(1850000) * 100) == "78,4 %"
    assert pct(Decimal("25.55")) == "25,55 %" and pct(Decimal("40")) == "40 %"
    from samba_pipeline.orkestrator import koer
    for sag in SAGER.values():
        tekst = json.dumps(koer(sag, include_git_sha=False), ensure_ascii=False)
        assert not re.search(r"\d,\d{3,}\s*%", tekst), sag["testkunde_id"]
