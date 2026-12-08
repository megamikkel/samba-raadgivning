"""Kreditmæssigt rådighedsbeløb, gældsfaktor, soliditet og formue (LSB 2.2-referat, A-026, A-028).

Et andet begreb end budgettets faktiske rådighedsbeløb (BEGREBSMODEL §4). Bruges kun som illustration
til rådgiverens forberedelse; ingen kreditafgørelse (R-L04). Skat beregnes ikke her: nettoindkomst efter skat
er input (A-047). Mindstebeløb for vedligehold og brændstof [LSB leverer] -> skal angives som faktisk beløb.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from .core import Parameters, Result, kr, pct, unknown, sikker
from .realkredit import standard_payment

HUNDRED = Decimal(100)


@dataclass
class CreditHousehold:
    net_income_after_tax: Decimal | None          # pr. måned, husstand eller enedebitor (A-026)
    fixed_expenses: dict[str, Decimal | None]     # kategorier fra A-026 ekskl. realkreditydelse
    property_value: Decimal | None
    mortgage_principal: Decimal | None            # realkredit, der skal standardberegnes
    gross_income_after_own_pension: Decimal | None = None   # pr. år, til gældsfaktor
    debts: dict[str, Decimal | None] = field(default_factory=dict)   # til gældsfaktor
    no_other_debt_documented: bool = False   # F-005: tom gældsliste betyder kun 0 gæld, hvis det er dokumenteret
    card_limits: list[tuple[Decimal, bool]] = field(default_factory=list)  # (kreditmaksimum, 100 % revolvering)
    assets: Decimal | None = None
    liabilities: Decimal | None = None


@sikker("DKK/month")
def credit_disposable(h: CreditHousehold, params: Parameters | None = None) -> Result:
    p = params or Parameters()
    cats = set(p.get("A-026", "fixed_expense_categories"))
    miss = [k for k, v in h.fixed_expenses.items() if v is None]
    miss += [c for c in sorted(cats - set(h.fixed_expenses) - {"laaneydelser"}) ]
    if h.net_income_after_tax is None:
        miss.insert(0, "nettoindkomst efter skat")
    sp = standard_payment(h.mortgage_principal, h.property_value, params=p)
    if not sp.known:
        miss += sp.missing
    if miss:
        r = unknown("DKK/month", miss)
        r.parameters = ["A-026", "A-048"]
        return r
    fixed = sum(h.fixed_expenses.values(), Decimal(0))
    v = h.net_income_after_tax - fixed - sp.value
    return Result(v, "DKK/month", parameters=["A-026", "A-048"],
                  expression=f"{kr(h.net_income_after_tax)} − faste udgifter {kr(fixed)} − standardydelse realkredit {kr(sp.value)} = {kr(v)} kr. pr. måned (kreditmæssigt)",
                  details={"standard_mortgage_payment": sp.value, "fixed_expenses": fixed})


@sikker("factor")
def debt_factor(h: CreditHousehold, params: Parameters | None = None) -> Result:
    p = params or Parameters()
    if h.gross_income_after_own_pension is None or any(v is None for v in h.debts.values()):
        return unknown("factor", ["indtægt før skat efter eget pensionsbidrag"] if h.gross_income_after_own_pension is None
                       else [k for k, v in h.debts.items() if v is None])
    if not h.debts and not h.card_limits and not h.no_other_debt_documented:
        r = unknown("factor", ["gældsoplysninger (Samba-opgaven 'andre banker og lån' eller dokumenteret 'ingen gæld')"])
        r.parameters = ["A-026", "A-028"]
        return r
    if h.gross_income_after_own_pension <= 0:
        return unknown("factor", ["positiv indtægt før skat efter eget pensionsbidrag"])
    excl = p.get("A-028", "card_limit_excluded_if_full_revolving")
    cards = sum((lim for lim, rev in h.card_limits if not (rev and excl)), Decimal(0))
    debt = sum(h.debts.values(), Decimal(0)) + cards
    f = debt / h.gross_income_after_own_pension
    return Result(f.quantize(Decimal("0.01")), "factor", parameters=["A-026", "A-028"],
                  expression=f"Gæld {kr(debt)} (heraf kreditmaksimum kort {kr(cards)}) / indtægt {kr(h.gross_income_after_own_pension)} = {str(f.quantize(Decimal('0.01'))).replace('.', ',')}")


@sikker("DKK")
def wealth_check(h: CreditHousehold, params: Parameters | None = None) -> Result:
    """Formue og soliditet. Flag (ikke afgørelse), hvis korrigeret formue er under grænsen."""
    p = params or Parameters()
    if h.assets is None or h.liabilities is None:
        return unknown("DKK", [n for n, v in [("aktiver", h.assets), ("passiver", h.liabilities)] if v is None])
    w = h.assets - h.liabilities
    lim = p.dec("A-026", "negative_wealth_limit_dkk")
    sol = (w / h.assets * HUNDRED).quantize(Decimal("0.1")) if h.assets else None
    flag = w < lim
    return Result(w, "DKK", parameters=["A-026"],
                  expression=f"Formue {kr(w)} kr.; soliditet {pct(sol) if sol is not None else 'ukendt'}"
                             + (f"; under bankens grænse {kr(lim)} kr. i A-026: forelæg kreditfunktionen" if flag else ""),
                  details={"solidity_pct": sol, "below_limit": flag})


@sikker("percent")
def disposable_drop(before: Result, after: Result, params: Parameters | None = None) -> Result:
    """Nedgang i rådighedsbeløb over grænsen (10 %) skal dokumenteres (2.2)."""
    p = params or Parameters()
    if not (before.known and after.known) or before.value <= 0:
        return unknown("percent", ["rådighedsbeløb før og efter"])
    drop = (before.value - after.value) / before.value * HUNDRED
    t = p.dec("A-026", "drop_threshold_pct")
    return Result(drop.quantize(Decimal("0.1")), "percent", parameters=["A-026"],
                  expression=f"Nedgang {pct(drop.quantize(Decimal('0.1')))}" + (f" > {pct(t)}: dokumentér hvordan kunden kan modstå nedgangen" if drop > t else ""),
                  details={"requires_documentation": drop > t})
