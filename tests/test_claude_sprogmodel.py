"""Rigtig sprogmodel (forudberegnet): cache, vagt, kun fiktive data og ærlig kildeangivelse. Ingen netværk her."""
import glob
import json
import os

import pytest

from samba_assistent import claude_sprogmodel as cs
from samba_assistent.orkestrator import Kontekst, spoerg
from samba_pipeline.orkestrator import koer

TK = os.path.join(os.path.dirname(__file__), "..", "testdata", "testkunder")


def sag(tk):
    return json.load(open(glob.glob(os.path.join(TK, f"{tk}_*.json"))[0], encoding="utf-8"))


class FalskKlient:
    """Svarer med faste JSON-objekter pr. opgave i stedet for at kalde API'et."""

    def __init__(self, svar: dict):
        self.svar, self.kald, self.prompts = svar, 0, []

    def json(self, prompt, schema, max_tokens=2000):
        self.kald += 1
        self.prompts.append(prompt)
        for k, v in self.svar.items():
            if k in prompt:
                return dict(v)
        raise AssertionError("uventet prompt")


def model(tmp_path, svar):
    m = cs.ClaudeSprogmodel(online=False, cache=cs.Cache(tmp_path / "c.json"))
    m.klient = FalskKlient(svar)
    return m


SVAR_OK = {
    "Vælg den hensigt": {"intent": "skat", "horizon_years": None, "amount_dkk": None},
    "Sammenfat svaret": {"summary": "Skatten er allerede belyst på listen."},
    "Læs kundens mødeønske": {"topics": ["pension"], "reading_da": "Kunden vil stoppe tidligt og flytte sin pension."},
    "kort brief": {"brief_da": "Start med pensionsbrevet, som skal indhentes før mødet."},
}


def test_svar_fra_claude_bruges_og_kilden_angives(tmp_path):
    m = model(tmp_path, SVAR_OK)
    s = sag("TK-03")
    out = spoerg(s, "Er der noget skattemæssigt, jeg bør være opmærksom på?", model=m)
    assert out["summary"] == "Skatten er allerede belyst på listen."
    assert out["summary_source"] == "claude" and out["simulated"] is False
    assert "Claude Sonnet 5.5" in out["language_model"]
    assert [k["task"] for k in out["language_model_calls"]] == ["fortolk", "formuler"]
    # Udfaldet kommer stadig fra reglerne, ikke fra modellen
    assert out["outcome"] == spoerg(s, "Er der noget skattemæssigt, jeg bør være opmærksom på?")["outcome"]


def test_cache_genbruges_uden_nye_kald(tmp_path):
    m = model(tmp_path, SVAR_OK)
    s = sag("TK-03")
    spoerg(s, "Er der noget skattemæssigt, jeg bør være opmærksom på?", model=m)
    m.cache.skriv()
    n = m.klient.kald
    m2 = cs.ClaudeSprogmodel(online=False, cache=cs.Cache(tmp_path / "c.json"))
    out = spoerg(s, "Er der noget skattemæssigt, jeg bør være opmærksom på?", model=m2)
    assert out["summary_source"] == "claude" and n == 2


def test_tal_uden_kilde_afvises_af_vagten(tmp_path):
    m = model(tmp_path, SVAR_OK | {"Sammenfat svaret": {"summary": "Kunden sparer 987.654 kr. i skat."}})
    out = spoerg(sag("TK-03"), "Er der noget skattemæssigt, jeg bør være opmærksom på?", model=m)
    assert "987" not in out["summary"]
    assert out["summary_source"] == "simuleret" and out["simulated"] is True
    assert "vagt" in out["language_model_calls"][-1]["reason"]


def test_salgsanbefaling_afvises(tmp_path):
    m = model(tmp_path, SVAR_OK | {"Sammenfat svaret": {"summary": "Du bør sælge aktien nu."}})
    out = spoerg(sag("TK-07"), "Har jeg overset noget?", model=m)
    assert "sælge" not in out["summary"].lower()


def test_ukendt_hensigt_afvises(tmp_path):
    m = model(tmp_path, SVAR_OK | {"Vælg den hensigt": {"intent": "opfundet", "horizon_years": None, "amount_dkk": None}})
    out = spoerg(sag("TK-03"), "Er der noget skattemæssigt, jeg bør være opmærksom på?", model=m)
    assert out["intent"]["id"] == "skat"   # simuleret fortolkning
    assert out["language_model_calls"][0]["source"] == "simuleret"


def test_mangler_i_cache_giver_simuleret_svar_uden_net(tmp_path):
    m = cs.ClaudeSprogmodel(online=False, cache=cs.Cache(tmp_path / "tom.json"))
    out = spoerg(sag("TK-03"), "Har jeg overset noget?", model=m)
    assert out["simulated"] is True and out["summary_source"] == "simuleret"
    assert out["language_model_calls"][-1]["reason"] == "mangler i cache"


def test_moedeoenske_og_planbrief(tmp_path):
    m = model(tmp_path, SVAR_OK)
    po = koer(sag("TK-08"), include_git_sha=False)
    r = m.laes_moedeoenske(po["meeting"] | {"fictional": True})
    assert r["source"] == "Claude Sonnet 5.5" and r["topics"] == ["pension"]
    b = m.sammenfat_plan(po)
    assert b["brief_da"].startswith("Start med pensionsbrevet")


def test_planbrief_med_opfundet_tal_afvises(tmp_path):
    m = model(tmp_path, SVAR_OK | {"kort brief": {"brief_da": "Kunden kan få 123.456 kr. ekstra."}})
    b = m.sammenfat_plan(koer(sag("TK-08"), include_git_sha=False))
    assert b["brief_da"] is None and b["source"] == "simuleret"


def test_kun_fiktive_data_sendes(tmp_path):
    m = model(tmp_path, SVAR_OK)
    with pytest.raises(cs.IkkeFiktiv):
        m.laes_moedeoenske({"request_text": "Rigtig kunde"})
    with pytest.raises(cs.IkkeFiktiv):
        m.sammenfat_plan({"fictional": False})
    assert m.klient.kald == 0


def test_klient_bruger_altid_den_offentlige_api(monkeypatch):
    pytest.importorskip("anthropic")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://ikke-denne")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-ikke-rigtig")
    k = cs.Klient()
    assert str(k.c.base_url).startswith("https://api.anthropic.com")


def test_cachen_i_repoet_er_fiktiv():
    c = cs.Cache()
    assert c.d["fictional"] is True and c.d["model"] == cs.MODEL


def test_engelsk_decimaltal_afvises(tmp_path):
    from samba_assistent.sprogmodel import Vagt
    assert Vagt.engelsk_decimal("rente 0.0325 %") and Vagt.engelsk_decimal("3.25 %")
    assert not Vagt.engelsk_decimal("Realkreditlån 896.000 kr. med rente 3,25 %. Andel 78,4 %.")
    m = model(tmp_path, SVAR_OK | {"Sammenfat svaret": {"summary": "Realkreditlånet har en rente på 0.0325 %."}})
    out = spoerg(sag("TK-03"), "Bør kunden afvikle gæld før investering?", model=m)
    assert "0.0325" not in out["summary"] and out["summary_source"] == "simuleret"


def test_assistenten_viser_renten_i_procent():
    out = spoerg(sag("TK-03"), "Bør kunden afvikle gæld før investering?")
    assert any("rente 3,25 %" in p for p in out["points"])
