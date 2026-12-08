"""Nøgletal til mødet (A-059): katalog, kilder og forslag ud fra mødeønsket."""
import glob
import json
import os

from samba_assistent.sprogmodel import Vagt
from samba_pipeline.orkestrator import koer

TK = os.path.join(os.path.dirname(__file__), "..", "testdata", "testkunder")
_C: dict = {}


def kf(tk):
    if tk not in _C:
        _C[tk] = koer(json.load(open(glob.glob(os.path.join(TK, f"{tk}_*.json"))[0], encoding="utf-8")),
                      include_git_sha=False)["key_figures"]
    return _C[tk]


def by(tk):
    return {x["id"]: x for x in kf(tk)["items"]}


def test_alle_kendte_tal_har_kilde_og_dansk_format():
    for tk in ("TK-01", "TK-02", "TK-03", "TK-04", "TK-05", "TK-06", "TK-07", "TK-08"):
        for x in kf(tk)["items"]:
            if x["status"] == "known":
                assert x["refs"], (tk, x["id"])
                assert x["source_da"], (tk, x["id"])
                assert not Vagt.engelsk_decimal(x["display"]), (tk, x["display"])


def test_tk04_afdragsfrihed_og_kren_foreslaas():
    b, s = by("TK-04"), kf("TK-04")["suggested"]
    assert b["bol.afdragsfrihed"]["display"] == "1/10 2027"
    assert "bol.afdragsfrihed" in s and "eng.realkredit" in s
    assert b["eng.realkredit"]["label"] == "Realkreditlån, kundens andel"
    assert b["bank.kren"]["display"] == "14.500 kr. pr. år" and "bank.kren" in s
    assert b["bank.hrg"]["display"] == "6 af 10"
    assert len(s) <= 6


def test_kyc_lovkrav_giver_legitimation_ogsaa_naar_den_mangler():
    b, s = by("TK-02"), kf("TK-02")["suggested"]
    assert s[0] == "kyc.legitimation"
    assert b["kyc.legitimation"]["status"] == "missing"


def test_bankinterne_tal_opfindes_ikke():
    for tk in ("TK-01", "TK-07"):
        assert by(tk)["bank.score"]["status"] == "not_in_dataset"
        assert by(tk)["bank.score"]["display"] == "Ikke i testdata"


def test_forslag_foelger_moedeoensket():
    s7 = kf("TK-07")["suggested"]
    assert "eng.depot" in s7 and "inv.aktieandel" in s7
    s8 = kf("TK-08")["suggested"]
    assert s8[0] == "eng.pension"


def test_aktieandel_sammenlignes_med_profilens_ramme_fra_motorens_antagelse():
    """UX-overdragelse 8/12: ramme, faktisk andel og afvigelse på én skala; rammen er en mærket antagelse."""
    c = by("TK-07")["inv.aktieandel"]["compare"]
    assert (c["low"], c["high"], c["parameter"]) == (40.0, 60.0, "A-040")
    assert round(c["gap_pp"], 1) == 18.4 and c["position"] == "over"
    assert c["gap_da"] == "18,4 procentpoint over rammen"
    assert "afventer" in c["parameter_status"]
    c4 = by("TK-04")["inv.aktieandel"]["compare"]
    assert (c4["low"], c4["high"], c4["parameter"]) == (30.0, 70.0, "A-052")
    assert by("TK-03")["inv.aktieandel"]["compare"]["gap_da"] == "inden for rammen"


def test_ingen_sammenligning_uden_aktieandel():
    for tk in ("TK-01", "TK-02", "TK-06", "TK-08"):
        x = by(tk)["inv.aktieandel"]
        assert "compare" not in x or x["status"] == "known"


def test_ingen_konklusion_uden_beregnet_afvigelse():
    """Manglende profilramme: ingen opdigtet afvigelse (accepttest 'Manglende profilramme')."""
    from samba_agenter import noegletal as N
    k = N._Kilde([], [])
    assert N._sammenligning(k) is None
    k.calcs = {"inv-aktieandel": {"calc_id": "x/calc/inv-aktieandel", "result": {"value": 80}},
               "inv-profilafvigelse": {"calc_id": "x/calc/inv-profilafvigelse", "result": {"value": None},
                                       "result_status": "unknown", "parameters": ["A-040"]}}
    assert N._sammenligning(k) is None
