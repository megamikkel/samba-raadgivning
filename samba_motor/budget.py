"""Budget: rådighedsbeløb, opsparingsrum, betalingskalender og loft for engangsbeløb (R-B02, BUD §5, D-13).

Faktisk rådighedsbeløb (budgetmodel) – ikke det kreditmæssige efter LSB 2.2 (se BEGREBSMODEL §4).
Beregnes på betalingsdatoer: en betaling i måned m falder efter månedens opsparing, så m måneders
opsparing er til rådighed. Uden rente og afkast. Måned 1 = første måned efter skæringsdatoen.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .core import Result, kr, unknown


@dataclass
class Goal:
    name: str
    amount: Decimal | None
    month: int | None           # betalingsmåned, 1 = første måned efter skæringsdato
    earmarked: Decimal = Decimal(0)  # beløb af dagens opsparing, der allerede er øremærket til målet


@dataclass
class Household:
    net_income: Decimal | None
    fixed_costs: Decimal | None
    other_consumption: Decimal | None
    savings_balance: Decimal | None   # likvid opsparing efter afstemning af driftsmidler
    customer_reserve: Decimal | None


def disposable_actual(h: Household) -> Result:
    if h.net_income is None or h.fixed_costs is None:
        return unknown("DKK/month", [n for n, v in [("nettoindtægt", h.net_income), ("faste udgifter", h.fixed_costs)] if v is None])
    v = h.net_income - h.fixed_costs
    return Result(v, "DKK/month", expression=f"{kr(h.net_income)} − {kr(h.fixed_costs)} = {kr(v)} kr. pr. måned")


def savings_room(h: Household) -> Result:
    d = disposable_actual(h)
    if not d.known or h.other_consumption is None:
        return unknown("DKK/month", d.missing + (["øvrigt forbrug"] if h.other_consumption is None else []))
    v = d.value - h.other_consumption
    return Result(v, "DKK/month", expression=f"{kr(d.value)} − {kr(h.other_consumption)} = {kr(v)} kr. pr. måned")


def _plan(goals: list[Goal], saving: Decimal) -> tuple[Decimal, list[dict]]:
    pool, prev, need_today, rows = Decimal(0), 0, Decimal(0), []
    for g in sorted(goals, key=lambda x: x.month):
        new = (g.month - prev) * saving
        pool += new
        prev = g.month
        from_future = min(pool, g.amount)
        pool -= from_future
        deficit = g.amount - from_future
        need_today += deficit
        rows.append({"goal": g.name, "month": g.month, "new_savings": new, "from_future": from_future,
                     "from_today": deficit, "beyond_earmark": max(Decimal(0), deficit - g.earmarked)})
    return need_today, rows


def lump_sum_cap(h: Household, goals: list[Goal]) -> Result:
    """Budgetmæssigt loft for et engangsbeløb i dag, når reserve og mål fastholdes."""
    s = savings_room(h)
    miss = list(s.missing)
    if h.savings_balance is None: miss.append("likvid opsparing")
    if h.customer_reserve is None: miss.append("kundens reserve")
    for g in goals:
        if g.amount is None: miss.append(f"beløb: {g.name}")
        if g.month is None: miss.append(f"betalingsdato: {g.name}")
    if miss:
        return unknown("DKK", miss)
    need, rows = _plan(goals, s.value)
    hold = h.customer_reserve + need
    cap = h.savings_balance - hold
    return Result(cap, "DKK",
                  expression=f"{kr(h.savings_balance)} − (reserve {kr(h.customer_reserve)} + mål fra dagens midler {kr(need)}) = {kr(cap)} kr.",
                  details={"hold_today": hold, "need_from_today": need, "rows": rows, "saving": s.value})


def earliest_month(h: Household, goals: list[Goal], target: str, lump_sum: Decimal, max_month: int = 600) -> Result:
    """Tidligste betalingsmåned for målet `target`, hvis `lump_sum` bruges i dag."""
    others = [g for g in goals if g.name != target]
    tgt = next(g for g in goals if g.name == target)
    start = max([g.month for g in others] + [1])
    for m in range(start, max_month + 1):
        trial = others + [Goal(tgt.name, tgt.amount, m, tgt.earmarked)]
        r = lump_sum_cap(h, trial)
        if not r.known:
            return r
        if r.value >= lump_sum:
            return Result(m, "month_index", expression=f"Med {kr(lump_sum)} kr. investeret i dag kan '{target}' tidligst betales i måned {m}.")
    return unknown("month_index", [f"ingen måned ≤ {max_month}"])
