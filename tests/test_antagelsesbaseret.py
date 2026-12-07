"""Fiktive facit for beregninger, der hviler på antagelser fra offentlige kilder (A-026, A-048–A-051).
Tallene er udregnet af Claude ud fra parametrene pr. 7/12 2026 – ikke bankens facit. Ændres parametrene, skal facit genberegnes."""
from decimal import Decimal as D

from samba_motor import kredit as k, pension as pe, realkredit as rk
from samba_motor.core import Parameters


# --- Realkredit (A-048, A-051) ------------------------------------------------------

def test_annuitet_terminydelse():
    # 2.000.000 kr., 4 % p.a., 120 kvartalsterminer: 2.000.000 × 0,01 / (1 − 1,01^−120)
    assert round(rk.annuity_payment(D(2000000), D(4), 30)) == 28694


def test_bidrag_trinvist_0_til_6667_pct():
    # (40 × 0,45 + 20 × 0,85 + 6,667 × 1,20) / 66,667 = 0,645 %
    assert rk.contribution_rate(D(0), D(2000000) / D(3000000) * 100, Parameters()).quantize(D("0.001")) == D("0.645")


def test_standardydelse_10640():
    r = rk.standard_payment(D(2000000), D(3000000))
    assert r.value == D(10640) and r.parameters == ["A-048", "A-051"]  # A-051: lånegrænsen kontrolleres (F-001)


def test_tillaegslaan_rum_500000_og_intet_negativt_rum():
    assert rk.top_up_room(D(3000000), D(1900000)).value == D(500000)
    r = rk.top_up_room(D(3000000), D(2500000))
    assert r.value == D(0) and "Intet positivt rum" in r.expression


def test_tillaegslaan_hovedstol_ved_kurs_9556():
    assert rk.top_up_principal(D(300000), D(15000)).value == D(329636)
    assert rk.top_up_principal(D(300000), None).status == "unknown"   # omkostninger skal kendes


def test_nedkonvertering():
    r = rk.refinance(D(1500000), D(1), 25, D(80), D(20000), D(3000000))
    assert r.value == D(223315) and r.details["new_principal"] == D(1276685)
    assert (r.details["monthly_before"], r.details["monthly_after"]) == (D(6320), D(7256))
    assert r.details["simple_payback_months"] is None   # ingen løbende besparelse -> ingen tilbagebetalingstid


def test_indfrielseskurs_over_100_regnes_som_100():
    r = rk.refinance(D(1000000), D(5), 25, D("102.5"), D(15000), D(3000000))
    assert r.details["new_principal"] == round(D(1015000) / D("0.9556"))
    assert r.details["simple_payback_months"] is not None


def test_ny_kurs_slaar_kun_igennem_paa_kursafhaengige():
    p = Parameters(overrides={"A-048": {"offer_price": "97"}})
    assert rk.top_up_principal(D(300000), D(15000), params=p).value == D(324742)
    assert rk.top_up_room(D(3000000), D(1900000), params=p).value == D(500000)


# --- Kreditmæssigt rådighedsbeløb (A-026, A-028) --------------------------------------

FIXED = {"skat": D(0), "boligudgifter": D(4000), "forsikring_pension": D(1500), "kontingenter_akasse": D(800),
         "transport_bil": D(3500), "multimedier": D(700), "boernepasning": D(3200), "vedligehold_braendstof": D(1500)}


def hh(**kw):
    base = dict(net_income_after_tax=D(55000), fixed_expenses=dict(FIXED), property_value=D(3000000),
                mortgage_principal=D(2000000), gross_income_after_own_pension=D(900000),
                debts={"realkredit": D(2000000), "billaan": D(150000)},
                card_limits=[(D(30000), False), (D(20000), True)], assets=D(3400000), liabilities=D(2200000))
    base.update(kw)
    return k.CreditHousehold(**base)


def test_kreditmaessigt_raadighedsbeloeb_29160():
    r = k.credit_disposable(hh())
    assert r.value == D(29160) and r.details["standard_mortgage_payment"] == D(10640)


def test_manglende_udgiftskategori_giver_ukendt():
    fx = dict(FIXED); del fx["vedligehold_braendstof"]
    r = k.credit_disposable(hh(fixed_expenses=fx))
    assert r.status == "unknown" and "vedligehold_braendstof" in r.missing


def test_gaeldsfaktor_242_kort_med_fuld_revolvering_udelades():
    assert k.debt_factor(hh()).value == D("2.42")


def test_formue_soliditet_og_negativ_formuegraense():
    r = k.wealth_check(hh())
    assert r.value == D(1200000) and r.details["solidity_pct"] == D("35.3") and not r.details["below_limit"]
    assert k.wealth_check(hh(assets=D(100000), liabilities=D(300000))).details["below_limit"] is True


def test_nedgang_over_10_procent_kraever_dokumentation():
    before = k.credit_disposable(hh())
    after = k.credit_disposable(hh(mortgage_principal=D(2400000)))
    r = k.disposable_drop(before, after)
    assert r.details["requires_documentation"] is (r.value > 10)


# --- Opsparing med afkast (A-049, A-050) ---------------------------------------------

def test_porteføljeafkast_efter_omkostninger_og_pal():
    # (0,5 × 6,6 + 0,5 × 3,4 − 0,8) × (1 − 0,153) = 3,5574 %
    r = pe.portfolio_return(D(50), D("0.8"), True)
    assert r.value == D("3.5574") and r.parameters == ["A-049", "A-050"]


def test_opsparingsbehov_med_afkast_2497():
    a = pe.portfolio_return(D(50), D("0.8"), True)
    assert pe.monthly_saving_need_with_return(D(500000), D(100000), (2027, 1), (2036, 12), a).value == D(2497)


def test_afkast_0_giver_samme_som_simpel_metode():
    zero = pe.portfolio_return(D(0), D("3.4"), False)          # 3,4 − 3,4 = 0 %
    assert zero.value == 0
    assert pe.monthly_saving_need_with_return(D(240000), D(0), (2027, 1), (2028, 12), zero).value == D(10000)


def test_ukendte_omkostninger_giver_ukendt():
    a = pe.portfolio_return(D(50), None, True)
    assert a.status == "unknown"
    assert pe.monthly_saving_need_with_return(D(500000), D(0), (2027, 1), (2036, 12), a).status == "unknown"
