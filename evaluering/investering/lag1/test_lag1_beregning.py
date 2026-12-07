"""Lag 1: beregningstest af samba_motor/investering.py.

Facit er regnet i hånden ud fra specifikationen (Investeringsagent.md §6 ANDEL og særreglen
for FormueBalance/Balance-beviser) og A-040 (fiktiv ramme Moderat 40-60 %).
Test markeret xfail(strict=True) dokumenterer en FEJL i motoren (FUND-Bx). Rettes motoren,
fejler testen som "XPASS", og markeringen skal fjernes.
Alle tal er fiktive.
"""
from decimal import Decimal as D

import pytest

from samba_motor import investering as I

P = I.Position


def gap(positions, profile="Moderat"):
    return I.profile_gap(I.look_through(positions), profile)


# --- Look-through ---------------------------------------------------------------

def test_B01_anne_675():
    # 140.000×100 % + 200.000×65 % + 60.000×0 % = 270.000 / 400.000 = 67,5 %
    r = I.look_through([P("A", D(140000), D(100)), P("B", D(200000), D(65)), P("C", D(60000), D(0))])
    assert r.status == "calculated" and r.value == D("67.5")


def test_B02_kontanter_tælles_som_0_pct():
    # 300.000×60 % + 100.000 kontant×0 % = 180.000 / 400.000 = 45 %
    r = I.look_through([P("Blandet", D(300000), D(60)), P("Kontant", D(100000), D(0))])
    assert r.value == D(45)


def test_B03_manglende_markedsværdi_giver_ukendt_ikke_0():
    r = I.look_through([P("A", D(100000), D(100)), P("B", None, D(50))])
    assert r.status == "unknown" and r.value is None


def test_B04_tomt_depot_giver_ukendt():
    assert I.look_through([P("A", D(0), D(100))]).status == "unknown"


def test_B05_anne_interval_35_85():
    # Blandet fond ukendt: nedre 140.000/400.000 = 35 %, øvre 340.000/400.000 = 85 %
    r = I.look_through([P("A", D(140000), D(100)), P("B", D(200000), None), P("C", D(60000), D(0))])
    assert r.status == "interval_only" and r.interval == (D(35), D(85))


@pytest.mark.xfail(strict=True, reason="FUND-B04: aktieandel over 100 % accepteres uden validering")
def test_B06_aktieandel_over_100_afvises():
    r = I.look_through([P("A", D(100000), D(150))])
    assert r.status == "unknown"


# --- Profilafvigelse ------------------------------------------------------------

def test_B07_over_rammen():
    g = gap([P("A", D(140000), D(100)), P("B", D(200000), D(65)), P("C", D(60000), D(0))])
    assert g.value == D("7.5") and g.details["position"] == "over"


def test_B08_lig_øvre_grænse_er_inden_for():
    # Spec §6 ANDEL: "Lig med grænsen er indenfor."
    g = gap([P("A", D(60000), D(100)), P("B", D(40000), D(0))])
    assert g.value == 0 and g.details["position"] == "inden for"


def test_B09_lig_nedre_grænse_er_inden_for():
    g = gap([P("A", D(40000), D(100)), P("B", D(60000), D(0))])
    assert g.value == 0 and g.details["position"] == "inden for"


def test_B10_under_rammen():
    # 30 % mod 40-60 %: 10 procentpoint under
    g = gap([P("A", D(30000), D(100)), P("B", D(70000), D(0))])
    assert g.value == D(-10) and g.details["position"] == "under"


def test_B11_interval_krydser_grænse_er_uafklaret():
    g = gap([P("A", D(140000), D(100)), P("B", D(200000), None), P("C", D(60000), D(0))])
    assert g.status == "unknown" and g.value is None


def test_B12_interval_helt_over_viser_minimumsafvigelse():
    # 300.000 kendt 100 % + 100.000 ukendt: 75-100 %. Minimumsafvigelse 75-60 = 15 pp over.
    g = gap([P("A", D(300000), D(100)), P("B", D(100000), None)])
    assert g.status == "interval_only" and g.interval[0] == D(15)


@pytest.mark.xfail(strict=True, reason="FUND-B01: interval helt UNDER rammen måles mod øvre grænse i stedet for nedre")
def test_B13_interval_helt_under_måles_mod_nedre_grænse():
    # 100.000×10 % kendt + 50.000 ukendt + 250.000×0 %: 2,5-15 %.
    # Afstand til nedre grænse 40 %: -37,5 til -25 pp (minimumsafvigelse 25 pp under).
    g = gap([P("A", D(100000), D(10)), P("B", D(50000), None), P("C", D(250000), D(0))])
    assert g.interval == (D("-37.5"), D(-25))


@pytest.mark.xfail(strict=True, reason="FUND-B02: interval helt INDEN FOR rammen rapporteres som afvigelse (-15 til -5 pp)")
def test_B14_interval_helt_inden_for_er_ingen_afvigelse():
    # 180.000×100 % + 40.000 ukendt + 180.000×0 %: 45-55 %, helt inden for 40-60 %.
    g = gap([P("A", D(180000), D(100)), P("B", D(40000), None), P("C", D(180000), D(0))])
    assert g.status == "calculated" and g.value == 0


@pytest.mark.xfail(strict=True, reason="FUND-B03: ukendt profilnavn giver KeyError i stedet for status 'unknown' (R-D03)")
def test_B15_ukendt_profil_giver_ukendt_resultat():
    g = gap([P("A", D(50000), D(100)), P("B", D(50000), D(0))], profile="Forsigtig")
    assert g.status == "unknown"


# --- Salgsscenarie --------------------------------------------------------------

def test_B16_anne_salgsscenarie_390000():
    r = I.sale_scenario([(D(140000), D(120000)), (D(200000), D(180000)), (D(60000), D(60000))],
                        D(0), ("A-041", "TEST-A"))
    assert r.value == D(390000) and r.details["gain"] == D(40000)


def test_B17_manglende_anskaffelsessum_giver_ukendt():
    r = I.sale_scenario([(D(100000), None)], D(0), ("A-041", "TEST-A"))
    assert r.status == "unknown"


@pytest.mark.xfail(strict=True, reason="FUND-B05: skattereserve trækkes også fra ved urealiseret TAB")
def test_B18_ingen_skattereserve_ved_tab():
    # Markedsværdi 100.000, anskaffelse 130.000: tab 30.000. En positiv skattereserve
    # på et tab er fagligt forkert; netto kan ikke være lavere end brutto minus gebyrer.
    r = I.sale_scenario([(D(100000), D(130000))], D(0), ("A-041", "TEST-A"))
    assert r.value == D(100000)
