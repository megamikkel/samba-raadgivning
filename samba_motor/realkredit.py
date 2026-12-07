"""Realkredit: standardydelse, tillægslån og omlægning (BOL §5 pkt. 4–5).

Kurser, kupon og bidrag er antagelser (A-048) hentet fra Totalkredits offentlige sider på en bestemt dato.
Lånegrænse fra A-051. Ingen kreditafgørelse (R-L04). Ingen skat (skatteagenten, A-047).
Ydelser beregnes som annuitet med kvartalsvise terminer og bidrag af hovedstolen i første år.
"""
from __future__ import annotations

from decimal import Decimal, getcontext

from .core import Parameters, Result, kr, pct, unknown, sikker

getcontext().prec = 28
HUNDRED = Decimal(100)


def _q(x: Decimal) -> Decimal:
    return x.quantize(Decimal(1))


def annuity_payment(principal: Decimal, coupon_pct: Decimal, years: int, terms_per_year: int = 4) -> Decimal:
    """Ydelse pr. termin (rente + afdrag) på et annuitetslån."""
    r = coupon_pct / HUNDRED / terms_per_year
    n = years * terms_per_year
    if r == 0:
        return principal / n
    return principal * r / (1 - (1 + r) ** -n)


def contribution_rate(ltv_from_pct: Decimal, ltv_to_pct: Decimal, params: Parameters) -> Decimal:
    """Gennemsnitlig bidragssats for lånet mellem to belåningsgrader (trinvis efter A-048)."""
    tiers = params.get("A-048", "contribution_tiers")
    lo, total, width = Decimal(0), Decimal(0), ltv_to_pct - ltv_from_pct
    if width <= 0:
        return Decimal(0)
    for t in tiers:
        hi = Decimal(t["to_ltv_pct"])
        a, b = max(lo, ltv_from_pct), min(hi, ltv_to_pct)
        if b > a:
            total += (b - a) * Decimal(t["rate_pct"])
        lo = hi
    return total / width


@sikker("DKK/month")
def standard_payment(principal: Decimal | None, property_value: Decimal | None, prior_debt: Decimal = Decimal(0),
                     params: Parameters | None = None) -> Result:
    """Månedlig standardydelse (A-048): annuitet + bidrag i første år, efter skat ikke medregnet."""
    p = params or Parameters()
    if principal is None or property_value is None:
        return unknown("DKK/month", [n for n, v in [("hovedstol", principal), ("ejendomsværdi", property_value)] if v is None])
    c = p.dec("A-048", "coupon_pct"); yrs = int(p.get("A-048", "term_years")); tpy = int(p.get("A-048", "terms_per_year"))
    term = annuity_payment(principal, c, yrs, tpy)
    ltv_a = prior_debt / property_value * HUNDRED
    ltv_b = (prior_debt + principal) / property_value * HUNDRED
    top = max(Decimal(t["to_ltv_pct"]) for t in p.get("A-048", "contribution_tiers"))
    limit = min(top, p.dec("A-051", "owner_home_pct"))
    if ltv_b > limit:  # F-001: bidragstrappen dækker kun op til lånegrænsen; ydelsen må ikke falde med stigende belåning
        r = unknown("DKK/month", [f"realkredit over lånegrænsen {pct(limit)} (belåning {pct(ltv_b.quantize(Decimal('0.1')))})"],
                    f"Belåning {pct(ltv_b.quantize(Decimal('0.1')))} er over lånegrænsen {pct(limit)}: standardydelsen beregnes ikke. "
                    "Delen over grænsen skal finansieres på anden vis (banklån) og vurderes særskilt.")
        r.parameters = ["A-048", "A-051"]
        r.details = {"over_loan_limit": True, "ltv_after_pct": ltv_b}
        return r
    bid = contribution_rate(ltv_a, ltv_b, p)
    monthly = term * tpy / 12 + principal * bid / HUNDRED / 12
    return Result(_q(monthly), "DKK/month", parameters=["A-048", "A-051"],
                  expression=f"Hovedstol {kr(principal)} kr., {pct(c)} over {yrs} år: ydelse {kr(_q(term))} kr. pr. termin; bidrag {pct(bid.quantize(Decimal('0.0001')))} = {kr(_q(monthly))} kr. pr. måned (første år)",
                  details={"term_payment": term, "contribution_pct": bid, "ltv_after_pct": ltv_b})


@sikker("DKK")
def top_up_room(property_value: Decimal | None, existing_mortgage: Decimal | None, params: Parameters | None = None) -> Result:
    """Illustrativt bruttorum for tillægslån = lånegrænse × værdi − eksisterende belåning. Negativt -> 0."""
    p = params or Parameters()
    if property_value is None or existing_mortgage is None:
        return unknown("DKK", [n for n, v in [("dokumenteret værdi", property_value), ("eksisterende belåning", existing_mortgage)] if v is None])
    lim = p.dec("A-051", "owner_home_pct")
    room = property_value * lim / HUNDRED - existing_mortgage
    v = max(Decimal(0), room)
    return Result(_q(v), "DKK", parameters=["A-051"],
                  expression=f"{pct(lim)} × {kr(property_value)} − {kr(existing_mortgage)} = {kr(_q(room))} kr." + (" Intet positivt rum." if room <= 0 else " (illustrativt bruttorum)"),
                  details={"raw_room": room})


@sikker("DKK")
def top_up_principal(net_need: Decimal | None, costs: Decimal | None, params: Parameters | None = None) -> Result:
    """Hovedstol, der giver et ønsket nettoprovenu ved tilbudskursen (A-048). Omkostninger skal være kendt."""
    p = params or Parameters()
    if net_need is None or costs is None:
        return unknown("DKK", [n for n, v in [("nettobehov", net_need), ("låneomkostninger", costs)] if v is None])
    k = p.dec("A-048", "offer_price")
    h = (net_need + costs) / (k / HUNDRED)
    return Result(_q(h), "DKK", parameters=["A-048"],
                  expression=f"({kr(net_need)} + omkostninger {kr(costs)}) / {str(k).replace('.', ',')} % = hovedstol {kr(_q(h))} kr.")


@sikker("DKK")
def refinance(old_debt: Decimal | None, old_coupon_pct: Decimal | None, old_years_left: int | None,
              redemption_price: Decimal | None, costs: Decimal | None, property_value: Decimal | None,
              params: Parameters | None = None) -> Result:
    """Omlægning til standardlånet (A-048) på samme dato og samme restløbetid som sammenligning.
    redemption_price: indfrielseskurs for det gamle lån (højst 100 ved opsigelse). Positiv værdi = restgælden falder."""
    p = params or Parameters()
    miss = [n for n, v in [("restgæld", old_debt), ("gammel kupon", old_coupon_pct), ("restløbetid", old_years_left),
                           ("indfrielseskurs", redemption_price), ("omkostninger", costs), ("ejendomsværdi", property_value)] if v is None]
    if miss:
        return unknown("DKK", miss)
    k = p.dec("A-048", "offer_price"); c = p.dec("A-048", "coupon_pct"); tpy = int(p.get("A-048", "terms_per_year"))
    cash_to_redeem = old_debt * min(redemption_price, HUNDRED) / HUNDRED
    new_principal = (cash_to_redeem + costs) / (k / HUNDRED)
    old_term = annuity_payment(old_debt, old_coupon_pct, old_years_left, tpy)
    new_term = annuity_payment(new_principal, c, old_years_left, tpy)
    bid = contribution_rate(Decimal(0), new_principal / property_value * HUNDRED, p)
    old_bid = contribution_rate(Decimal(0), old_debt / property_value * HUNDRED, p)
    old_m = old_term * tpy / 12 + old_debt * old_bid / HUNDRED / 12
    new_m = new_term * tpy / 12 + new_principal * bid / HUNDRED / 12
    saving = old_m - new_m
    debt_change = old_debt - new_principal
    payback = (costs / saving) if saving > 0 else None
    return Result(_q(debt_change), "DKK", parameters=["A-048"],
                  expression=(f"Restgæld {kr(old_debt)} kr. indfries til kurs {str(redemption_price).replace('.', ',')} = {kr(_q(cash_to_redeem))} kr. + omkostninger {kr(costs)}; "
                              f"ny hovedstol ved kurs {str(k).replace('.', ',')}: {kr(_q(new_principal))} kr. Restgæld ændres med {kr(_q(-debt_change))} kr.; "
                              f"månedlig ydelse før/efter {kr(_q(old_m))}/{kr(_q(new_m))} kr. (samme restløbetid, bidrag første år)"),
                  details={"new_principal": _q(new_principal), "monthly_before": _q(old_m), "monthly_after": _q(new_m),
                           "monthly_saving": _q(saving), "simple_payback_months": (payback.quantize(Decimal('0.1')) if payback else None)})
