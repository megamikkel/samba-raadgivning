"""Pension: månedlig husstandstidslinje med reserve som nedre grænse (R-B03, PEN §5).

Fælles beløbsgrundlag: alle beløb i samme enhed (fx netto, 2026-kroner); motoren blander ikke brutto og netto.
0 % afkast på frie midler, medmindre andet angives. Tidslinjen ejes af budget (A-003); pension leverer hændelserne.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .core import Result, kr, unknown, sikker

Month = tuple[int, int]  # (år, måned)


def _next(m: Month) -> Month:
    return (m[0] + 1, 1) if m[1] == 12 else (m[0], m[1] + 1)


def _fmt(m: Month) -> str:
    return f"{m[0]}-{m[1]:02d}"


@dataclass
class Stream:
    name: str
    amount: Decimal | None       # pr. måned, + indtægt
    start: Month | None
    end: Month | None            # inklusiv; None = uden ophør inden for horisonten


@sikker("DKK")
def timeline(start_balance: Decimal | None, first: Month, last: Month, incomes: list[Stream],
             consumption: Decimal | None, reserve: Decimal | None) -> Result:
    miss = [n for n, v in [("frie midler", start_balance), ("forbrug", consumption), ("reserve", reserve)] if v is None]
    miss += [f"beløb: {s.name}" for s in incomes if s.amount is None]
    miss += [f"starttidspunkt: {s.name}" for s in incomes if s.start is None]
    if miss:
        return unknown("DKK", miss)
    if tuple(last) < tuple(first) or not (1 <= first[1] <= 12 and 1 <= last[1] <= 12):  # F-002: ellers uendelig løkke
        return unknown("DKK", [f"gyldig periode (start {_fmt(first)} skal ligge før eller lig slut {_fmt(last)})"])
    bal, m, path = start_balance, first, {}
    lowest, lowest_m, first_below = None, None, None
    while True:
        inc = sum((s.amount for s in incomes if s.start <= m and (s.end is None or m <= s.end)), Decimal(0))
        bal += inc - consumption
        path[_fmt(m)] = bal
        if lowest is None or bal < lowest:
            lowest, lowest_m = bal, m
        if first_below is None and bal < reserve:
            first_below = m
        if m == last:
            break
        m = _next(m)
    last_at_reserve = None
    if first_below is not None:
        prev = [k for k in path if k < _fmt(first_below)]
        last_at_reserve = prev[-1] if prev else None
    return Result(lowest, "DKK",
                  expression=f"Laveste saldo {kr(lowest)} kr. i {_fmt(lowest_m)}"
                             + (f"; første måned under reserven {kr(reserve)} kr.: {_fmt(first_below)}" if first_below else "; reserven holdes hele perioden"),
                  details={"path": path, "lowest_month": _fmt(lowest_m),
                           "first_month_below_reserve": _fmt(first_below) if first_below else None,
                           "last_month_at_reserve": last_at_reserve,
                           "required_at_start": start_balance - lowest + reserve,
                           "margin_over_reserve": lowest - reserve})


@sikker("DKK/month")
def monthly_saving_need(goal: Decimal | None, existing: Decimal | None, start: Month, target: Month,
                        real_return_pct: Decimal | None) -> Result:
    """Månedligt opsparingsbehov til et mål. Kun 0 % realafkast er understøttet i v0.1; andet afkast kræver godkendt metode."""
    if goal is None or existing is None or real_return_pct is None:
        return unknown("DKK/month", [n for n, v in [("mål", goal), ("eksisterende", existing), ("afkastforudsætning", real_return_pct)] if v is None])
    if real_return_pct != 0:
        return unknown("DKK/month", ["godkendt afkastmetode [LSB leverer]"])
    months = (target[0] - start[0]) * 12 + (target[1] - start[1]) + 1
    if months <= 0:
        return unknown("DKK/month", ["start efter mål"])
    v = max(Decimal(0), goal - existing) / months
    return Result(v, "DKK/month", expression=f"({kr(goal)} − {kr(existing)}) / {months} måneder = {kr(v)} kr. pr. måned (0 % realafkast)")


@sikker("years")
def earliest_payout_age(agreement_id: str, documents: list[dict]) -> Result:
    """Tidligste udbetalingsalder for én aftale. Kun et dokument om netop denne aftale tæller; prognoser dokumenterer ikke retten (D-14, R-L05)."""
    docs = [d for d in documents if d.get("agreement_id") == agreement_id and d.get("kind") in ("agreement_terms", "provider_confirmation")]
    if not docs:
        return unknown("years", [f"dokumenteret udbetalingsalder for {agreement_id}"])
    latest = max(docs, key=lambda d: d["date"])
    return Result(Decimal(latest["earliest_age"]), "years", inputs=[latest["document_id"]],
                  expression=f"{agreement_id}: {latest['earliest_age']} år ifølge {latest['document_id']} ({latest['date']})")


@sikker("percent")
def portfolio_return(equity_share_pct: Decimal | None, annual_costs_pct: Decimal | None, pal: bool,
                     params: "Parameters | None" = None) -> Result:
    """Forventet årligt afkast efter omkostninger (og PAL for pension), A-049/A-050. Kun to aktivklasser i v0.2."""
    from .core import Parameters
    p = params or Parameters()
    if equity_share_pct is None or annual_costs_pct is None:
        return unknown("percent", [n for n, v in [("aktieandel", equity_share_pct), ("årlige omkostninger", annual_costs_pct)] if v is None])
    eq, bd = p.dec("A-049", "global_equities_pct"), p.dec("A-049", "bonds_dk_gov_mortgage_pct")
    gross = equity_share_pct / 100 * eq + (100 - equity_share_pct) / 100 * bd
    net = gross - annual_costs_pct
    used = ["A-049"]
    if pal:
        net = net * (1 - p.dec("A-050", "pal_pct") / 100)
        used.append("A-050")
    return Result(net.quantize(Decimal("0.0001")), "percent", parameters=used,
                  expression=f"{equity_share_pct}% × {eq}% + {100 - equity_share_pct}% × {bd}% − omkostninger {annual_costs_pct}%"
                             + (" efter PAL" if pal else "") + f" = {net.quantize(Decimal('0.01'))}% p.a. (1-5 års forventning)")


@sikker("DKK/month")
def monthly_saving_need_with_return(goal: Decimal | None, existing: Decimal | None, start: Month, target: Month,
                                    annual_return: Result) -> Result:
    """Månedligt indskud ved månedlig rentetilskrivning; indskud ved månedens udgang."""
    if goal is None or existing is None or not annual_return.known:
        return unknown("DKK/month", (["mål"] if goal is None else []) + (["eksisterende"] if existing is None else []) + annual_return.missing)
    n = (target[0] - start[0]) * 12 + (target[1] - start[1]) + 1
    if n <= 0:
        return unknown("DKK/month", ["start efter mål"])
    r = annual_return.value / 100
    i = (1 + r) ** (Decimal(1) / 12) - 1 if r != 0 else Decimal(0)
    fv_existing = existing * (1 + i) ** n
    rest = goal - fv_existing
    if rest <= 0:
        v = Decimal(0)
    else:
        v = rest / n if i == 0 else rest * i / ((1 + i) ** n - 1)
    v = v.quantize(Decimal(1))
    return Result(v, "DKK/month", parameters=annual_return.parameters,
                  expression=f"Mål {kr(goal)} kr. om {n} måneder, eksisterende {kr(existing)} kr., afkast {annual_return.value.quantize(Decimal('0.01'))} % p.a.: {kr(v)} kr. pr. måned")
