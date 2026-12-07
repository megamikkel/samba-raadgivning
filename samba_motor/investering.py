"""Investering: look-through-aktieandel, interval ved manglende data og profilafvigelse (R-B04, INV §6, §9).

Ét niveau pr. position. Mangler en fonds aktieandel, beregnes et interval med 0–100 % for den fond.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .core import Parameters, Result, kr, pct, unknown

HUNDRED = Decimal(100)


@dataclass
class Position:
    name: str
    market_value: Decimal | None
    equity_pct: Decimal | None  # None = fondsfordeling mangler


def look_through(positions: list[Position]) -> Result:
    if any(p.market_value is None for p in positions):
        return unknown("percent", [f"markedsværdi: {p.name}" for p in positions if p.market_value is None])
    invalid = [p.name for p in positions
               if p.market_value < 0 or (p.equity_pct is not None and not (0 <= p.equity_pct <= HUNDRED))]
    if invalid:  # FUND-B04: ugyldige input afvises, de beregnes ikke
        return unknown("percent", [f"ugyldig markedsværdi eller aktieandel uden for 0–100 %: {n}" for n in invalid])
    total = sum((p.market_value for p in positions), Decimal(0))
    if total == 0:
        return unknown("percent", ["depotværdi er 0"])
    known_eq = sum((p.market_value * p.equity_pct / HUNDRED for p in positions if p.equity_pct is not None), Decimal(0))
    unknown_mv = sum((p.market_value for p in positions if p.equity_pct is None), Decimal(0))
    terms = " + ".join(f"{kr(p.market_value)} × {pct(p.equity_pct) if p.equity_pct is not None else '?'}" for p in positions)
    if unknown_mv == 0:
        share = known_eq / total * HUNDRED
        return Result(value=share, unit="percent",
                      expression=f"{terms} = {kr(known_eq)} DKK. Ud af {kr(total)} DKK er det {pct(share)}.",
                      details={"equity_exposure": known_eq, "total": total})
    low = known_eq / total * HUNDRED
    high = (known_eq + unknown_mv) / total * HUNDRED
    return Result(value=None, unit="percent", status="interval_only", interval=(low, high),
                  missing=[f"aktieandel: {p.name}" for p in positions if p.equity_pct is None],
                  expression=f"{terms}: aktieandel mellem {pct(low)} og {pct(high)}.",
                  details={"total": total})


def profile_gap(share: Result, profile: str, params: Parameters | None = None) -> Result:
    """Afstand i procentpoint til profilens interval. Lig med en grænse er inden for (INV §6 ANDEL).
    Interval helt under/over måles mod den overskredne grænse; helt inden for = ingen afvigelse;
    krydser intervallet en grænse, er afvigelsen uafklaret. Ukendt profil -> ukendt (R-D03)."""
    p = params or Parameters()
    try:
        lo = p.dec("A-040", profile, "equity_min_pct")
        hi = p.dec("A-040", profile, "equity_max_pct")
    except KeyError:  # FUND-B03
        r = unknown("percentage_points", [f"profilramme for '{profile}' [LSB leverer]"])
        r.parameters = ["A-040"]
        return r
    if share.status == "calculated":
        v = share.value
        gap = v - hi if v > hi else (v - lo if v < lo else Decimal(0))
        where = "over" if gap > 0 else "under" if gap < 0 else "inden for"
        return Result(value=gap, unit="percentage_points", parameters=["A-040"],
                      expression=f"{pct(v)} mod {profile} {lo}–{hi} %: {pct(abs(gap)).replace(' %', '')} procentpoint {where} rammen.",
                      details={"position": where})
    if share.status == "interval_only":
        a, b = share.interval
        if a >= lo and b <= hi:  # FUND-B02: helt inden for
            return Result(value=Decimal(0), unit="percentage_points", parameters=["A-040"], missing=share.missing,
                          expression=f"Intervallet {pct(a)}–{pct(b)} ligger helt inden for {profile} {lo}–{hi} %: ingen afvigelse.",
                          details={"position": "inden for", "crosses_limit": False})
        if b <= lo:  # FUND-B01: helt under -> mod nedre grænse
            iv, where, limit = (a - lo, b - lo), "under", lo
        elif a >= hi:
            iv, where, limit = (a - hi, b - hi), "over", hi
        else:
            r = Result(value=None, unit="percentage_points", status="unknown", parameters=["A-040"], missing=share.missing,
                       expression=f"Intervallet {pct(a)}–{pct(b)} krydser profilgrænsen {lo}–{hi} %: profilafvigelse uafklaret.")
            r.details = {"crosses_limit": True}
            return r
        return Result(value=None, unit="percentage_points", status="interval_only", interval=iv, parameters=["A-040"],
                      missing=share.missing, details={"position": where, "crosses_limit": False},
                      expression=f"Intervallet {pct(a)}–{pct(b)} ligger helt {where} rammen: {iv[0]} til {iv[1]} procentpoint fra grænsen {limit} %.")
    return unknown("percentage_points", share.missing)


def sale_scenario(holdings: list[tuple[Decimal | None, Decimal | None]], fees: Decimal | None,
                  tax_reserve_param: tuple[str, str] | None, params: Parameters | None = None) -> Result:
    """Fiktivt salg af alt til opgjorte kurser: (markedsværdi, anskaffelse). Skattereserven er illustrativ (A-041)."""
    p = params or Parameters()
    if any(mv is None or cost is None for mv, cost in holdings) or fees is None or tax_reserve_param is None:
        return unknown("DKK", ["markedsværdi/anskaffelse/gebyr/skattereserve"])
    mv = sum((m for m, _ in holdings), Decimal(0))
    cost = sum((c for _, c in holdings), Decimal(0))
    gain = mv - cost
    # FUND-B05: ingen skattereserve ved samlet tab eller nul-gevinst (illustrativ reserve, A-041)
    reserve = p.dec(*tax_reserve_param, "tax_reserve_dkk") if gain > 0 else Decimal(0)
    net = mv - reserve - fees
    return Result(value=net, unit="DKK", parameters=[tax_reserve_param[0]],
                  expression=f"Salg {kr(mv)} − anskaffelse {kr(cost)} = gevinst {kr(mv - cost)}; "
                             f"{kr(mv)} − illustrativ skattereserve {kr(reserve)} − gebyrer {kr(fees)} = {kr(net)} DKK",
                  details={"gain": mv - cost, "tax_reserve": reserve})
