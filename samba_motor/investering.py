"""Investering: look-through-aktieandel, interval ved manglende data og profilafvigelse (R-B04, INV §6, §9).

Ét niveau pr. position. Mangler en fonds aktieandel, beregnes et interval med 0–100 % for den fond.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .core import Parameters, Result, kr, pct, unknown, sikker

HUNDRED = Decimal(100)


@dataclass
class Position:
    name: str
    market_value: Decimal | None
    equity_pct: Decimal | None  # None = fondsfordeling mangler


@sikker("percent")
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


@sikker("percentage_points")
def profile_gap(share: Result, profile: str, params: Parameters | None = None) -> Result:
    """Afstand i procentpoint til profilens interval. Lig med en grænse er inden for (INV §6 ANDEL).
    Interval helt under/over måles mod den overskredne grænse; helt inden for = ingen afvigelse;
    krydser intervallet en grænse, er afvigelsen uafklaret. Ukendt profil -> ukendt (R-D03)."""
    p = params or Parameters()
    aid = None
    for cand in ("A-040", "A-052"):   # A-052: datasættets demorammer (fiktiv testværdi, Q-53)
        try:
            lo = p.dec(cand, profile, "equity_min_pct")
            hi = p.dec(cand, profile, "equity_max_pct")
            aid = cand
            break
        except KeyError:
            continue
    if aid is None:  # FUND-B03
        r = unknown("percentage_points", [f"profilramme for '{profile}' [LSB leverer]"])
        r.parameters = ["A-040"]
        return r
    if share.status == "calculated":
        v = share.value
        gap = v - hi if v > hi else (v - lo if v < lo else Decimal(0))
        where = "over" if gap > 0 else "under" if gap < 0 else "inden for"
        return Result(value=gap, unit="percentage_points", parameters=[aid],
                      expression=f"{pct(v)} mod {profile} {lo}–{hi} %: {pct(abs(gap)).replace(' %', '')} procentpoint {where} rammen.",
                      details={"position": where})
    if share.status == "interval_only":
        a, b = share.interval
        if a >= lo and b <= hi:  # FUND-B02: helt inden for
            return Result(value=Decimal(0), unit="percentage_points", parameters=[aid], missing=share.missing,
                          expression=f"Intervallet {pct(a)}–{pct(b)} ligger helt inden for {profile} {lo}–{hi} %: ingen afvigelse.",
                          details={"position": "inden for", "crosses_limit": False})
        if b <= lo:  # FUND-B01: helt under -> mod nedre grænse
            iv, where, limit = (a - lo, b - lo), "under", lo
        elif a >= hi:
            iv, where, limit = (a - hi, b - hi), "over", hi
        else:
            r = Result(value=None, unit="percentage_points", status="unknown", parameters=[aid], missing=share.missing,
                       expression=f"Intervallet {pct(a)}–{pct(b)} krydser profilgrænsen {lo}–{hi} %: profilafvigelse uafklaret.")
            r.details = {"crosses_limit": True}
            return r
        return Result(value=None, unit="percentage_points", status="interval_only", interval=iv, parameters=[aid],
                      missing=share.missing, details={"position": where, "crosses_limit": False},
                      expression=f"Intervallet {pct(a)}–{pct(b)} ligger helt {where} rammen: {iv[0]} til {iv[1]} procentpoint fra grænsen {limit} %.")
    return unknown("percentage_points", share.missing)


@sikker("DKK")
def sale_scenario(holdings: list[tuple], fees: Decimal | None, satser=None,
                  other_share_income: Decimal | None = None) -> Result:
    """Fiktivt salg af alt til opgjorte kurser. holdings: (markedsværdi, anskaffelse[, 'realisation'|'lager']).

    AB-003/F-010: skatten kommer fra skattemotoren (samba_motor.skat), ikke fra en fast reserve. A-041 er udfaset.
    Skat = aktieskat(anden aktieindkomst + gevinst) − aktieskat(anden aktieindkomst) for realisationsbeskattede
    positioner. Lagerbeskattede positioner er beskattet løbende; årets skat af dem kræver værdien primo året.
    Et samlet tab giver ingen skat ved salget; tabets skatteværdi vises separat (modregnes efter PSL § 8 a).
    Uden skattesatser eller anden aktieindkomst bliver skatten ukendt (R-D03), og nettoprovenu vises ikke."""
    from . import skat as _skat
    rows = [(h[0], h[1], h[2] if len(h) > 2 else "realisation") for h in holdings]
    if any(mv is None or cost is None for mv, cost, _ in rows) or fees is None:
        return unknown("DKK", ["markedsværdi/anskaffelsessum/gebyr"])
    mv = sum((m for m, _, _ in rows), Decimal(0))
    gain_real = sum((m - c for m, c, t in rows if t != "lager"), Decimal(0))
    gain_total = sum((m - c for m, c, _ in rows), Decimal(0))
    lager = [1 for _, _, t in rows if t == "lager"]
    details = {"gain": gain_total, "gain_realisation": gain_real, "lager_positions": len(lager)}
    if satser is None or other_share_income is None:
        r = unknown("DKK", (["skattesatser"] if satser is None else []) +
                    (["årets øvrige aktieindkomst (tax.share_income_ytd)"] if other_share_income is None else []),
                    f"Salg {kr(mv)} kr., gevinst brutto {kr(gain_total)} kr. Skatten kan ikke beregnes uden "
                    "årets øvrige aktieindkomst; nettoprovenu vises ikke.")
        r.details = details
        return r
    base = _skat.aktieskat(other_share_income, satser)
    med = _skat.aktieskat(other_share_income + gain_real, satser)
    tax = med.value - base.value
    tax_paid = max(Decimal(0), tax)
    net = mv - tax_paid - fees
    details.update({"tax": tax_paid, "tax_value_of_loss": min(Decimal(0), tax), "tax_source": "samba_motor.skat.aktieskat",
                    "skattekolonne": satser.kolonne})
    missing = ["værdi primo året for lagerbeskattede positioner"] if lager else []
    expr = (f"Salg {kr(mv)} − anskaffelse = gevinst {kr(gain_real)} kr. (realisation)"
            + (f"; {len(lager)} lagerbeskattet position(er) er beskattet løbende" if lager else "")
            + f"; aktieskat af gevinsten {kr(tax_paid)} kr. (skattemotoren, {satser.kolonne}, med anden aktieindkomst {kr(other_share_income)} kr.)"
            + f"; {kr(mv)} − skat {kr(tax_paid)} − gebyrer {kr(fees)} = {kr(net)} kr."
            + (f" Tabets skatteværdi {kr(-tax)} kr. modregnes i anden skat." if tax < 0 else ""))
    return Result(value=net, unit="DKK", expression=expr, missing=missing, details=details)
