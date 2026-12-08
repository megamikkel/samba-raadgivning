"""A-060: KREN-skøn for forretningsmuligheder i bankens regnemåde (fiktive satser). Facit regnet i hånden."""
import glob
import json
import os

import pytest

from samba_agenter import kren
from samba_motor.core import Parameters
from samba_pipeline.orkestrator import koer

HER = os.path.dirname(__file__)
TK = os.path.join(HER, "..", "testdata", "testkunder")
_C: dict = {}


def kør(tk):
    if tk not in _C:
        _C[tk] = koer(json.load(open(glob.glob(os.path.join(TK, f"{tk}_*.json"))[0], encoding="utf-8")),
                      created_at="2026-12-08T09:00:00+01:00", include_git_sha=False)
    return _C[tk]


def skoen(out):
    return {it["card_id"].split("/", 1)[1]: it["business_opportunity"]["kren_estimate"]
            for lst in out["sections"].values() for it in lst
            if (it.get("business_opportunity") or {}).get("kren_estimate")}


def test_udlaan_er_rentemarginal_plus_gebyr():
    # TK-02: gæld uden for banken 141.700 kr.; billån (4 % − 1 %) og privatlån (9 % − 1 %)
    e = skoen(kør("TK-02"))["need/samle-gaeld/pf/LSB.LAAN.PRIVAT"]
    assert e["volume"] == 141700
    assert (e["annual_low"], e["annual_high"]) == (4300, 11300)   # 4.251 og 11.336 afrundet til 100 kr.
    assert {p["one_off"] for p in e["products"]} == {4000, 2000}
    assert e["display_da"] == "ca. 4.300–11.300 kr. pr. år"


def test_pension_spaend_fra_indlaan_til_livrente():
    e = skoen(kør("TK-08"))["pension/PEN-OVERF"]
    assert (e["annual_low"], e["annual_high"]) == (0, 18500)
    assert e["display_da"] == "op til ca. 18.500 kr. pr. år"


def test_opsparing_ud_over_reserven():
    e = skoen(kør("TK-07"))["budget/BUD-OPSP"]
    assert e["volume"] == 210000   # 310.000 − 100.000
    assert (e["annual_low"], e["annual_high"]) == (2100, 3200)


def test_ingen_volumen_intet_skoen():
    # TK-01 og TK-06 har muligheder, men ingen kendt volumen: intet beløb opfindes
    for tk in ("TK-01", "TK-06"):
        out = kør(tk)
        assert skoen(out) == {}
        assert out["kren_estimates"]["count"] == 0


def test_skoen_aendrer_ikke_mødeplanen():
    out = kør("TK-02")
    uden = {it["card_id"]: (s, it.get("outcome"), it.get("default_selected"))
            for s, lst in out["sections"].items() for it in lst}
    p = Parameters(overrides={"A-060": {"mapping": {}}})
    alle = [it for lst in out["sections"].values() for it in lst]
    kren.skoen(alle, {it["card_id"]: it["card"] for it in alle}, out["key_figures"], [], p)
    med = {it["card_id"]: (s, it.get("outcome"), it.get("default_selected"))
           for s, lst in out["sections"].items() for it in lst}
    assert uden == med


def test_satserne_er_maerket_fiktive():
    a = Parameters().get("A-060")
    assert "fiktiv" in Parameters()._data["A-060"]["status"]
    assert a["funding_rate"] == 0.01
    assert kør("TK-05")["kren_estimates"]["rates"] == "fiktive"


@pytest.mark.parametrize("tk", ["TK-02", "TK-03", "TK-04", "TK-05", "TK-07", "TK-08"])
def test_sum_svarer_til_punkterne(tk):
    out = kør(tk)
    e = skoen(out)
    s = out["kren_estimates"]
    assert s["count"] == len(e) >= 1
    assert s["annual_high"] == sum(x["annual_high"] for x in e.values())
