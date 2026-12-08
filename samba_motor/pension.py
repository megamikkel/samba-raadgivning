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


# ---------------------------------------------------------------------------------------------------------------
# Tidligste udbetalingsalder efter lovgrundlaget (PBL § 1 a, note 1 til § 1 a og § 42 A). Kilde: LBK nr. 1243 af
# 26/11/2024, læst 7/12 2026 og § 42 A, stk. 1-4 igen 8/12 2026 (disposition/PRIMAERKILDER_2026-12-07.md). Ændringslovene
# LOV 1655/2024, 1691/2024, 369/2025, 730/2025, 1642/2025, 1757/2025 og 615/2026 er gennemgået 8/12 2026: ingen af dem
# ændrer §§ 1 a, 41, 41 A eller 42 A.
# ---------------------------------------------------------------------------------------------------------------
from datetime import date as _date  # noqa: E402

_OLD_RULES_BEFORE = _date(2007, 5, 1)    # note 1: oprettet før 1/5 2007 → LBK 1120/2006 (60 år)
_NEW_RULES_FROM = _date(2018, 1, 1)      # note 1: oprettet fra 1/1 2018 → § 1 a (folkepensionsalder − 3 år)


@sikker("years")
def statutory_payout_age(created: str | None, state_pension_age: Decimal | None) -> Result:
    """Lovens tidligste udbetalingsalder for en ordning ud fra oprettelsesdatoen (ikke ordningens egne vilkår)."""
    if not created:
        return unknown("years", ["ordningens oprettelsesdato"])
    c = _date.fromisoformat(created[:10])
    if c < _OLD_RULES_BEFORE:
        return Result(Decimal(60), "years", expression=f"Oprettet {created[:10]} (før 1/5 2007): 60 år efter LBK 1120/2006 "
                      "(PBL note 1 til § 1 a)")
    if c < _NEW_RULES_FROM:
        return unknown("years", ["regel for ordninger oprettet 1/5 2007–31/12 2017 (LBK 1088/2015) er ikke implementeret"])
    if state_pension_age is None:
        return unknown("years", ["folkepensionsalder"])
    v = state_pension_age - 3
    return Result(v, "years", expression=f"Oprettet {created[:10]} (fra 1/1 2018): folkepensionsalder {state_pension_age} − 3 = "
                  f"{v} år (PBL § 1 a)")


def _months(a: _date, b: _date) -> int:
    """Hele måneder fra a til b (b ≥ a)."""
    m = (b.year - a.year) * 12 + (b.month - a.month)
    return m - 1 if b.day < a.day else m


# § 42 A, stk. 4: grundbeløb 41.000 kr. (2010-niveau) reguleret efter PSL § 20; 56.300 kr. i 2026 (Skattestyrelsens
# Juridiske Vejledning C.A.10.2.8.2, læst 8/12 2026). Andre år: kun 2010-beløbet bruges som sikker nedre grænse.
SMAA_BELOEB = {2026: Decimal(56300)}
SMAA_BELOEB_2010 = Decimal(41000)

# Overførselstyper, § 42 A gælder for: § 41/41 A (stk. 1-2), fra ordning med løbende udbetalinger til pengeinstitut
# (stk. 3, 1. pkt.) og i samme pensionsinstitut via en § 17 B-ordning (stk. 3, 2. pkt.).
OVERFOERSEL = {"par41": "§ 41/41 A", "stk3_pengeinstitut": "§ 42 A, stk. 3, 1. pkt. (løbende udbetalinger til pengeinstitut)",
               "stk3_samme_institut": "§ 42 A, stk. 3, 2. pkt. (samme pensionsinstitut via § 17 B)"}


def _stk4(from_age, receiving_age, from_created, transfer_date, whole_agreement, amount, from_has_transferred_funds):
    """§ 42 A, stk. 4: hel ordning med højere grænse til ordning med lavere; små beløb beholder den lavere. None = stk. 1."""
    if whole_agreement is False:
        return None
    fc = _date.fromisoformat(from_created[:10]) if from_created else None
    if fc and fc >= _date(2024, 1, 1) and from_has_transferred_funds is True:
        return None   # stk. 4, 2. pkt.: ikke for en hel ordning oprettet fra 1/1 2024 med midler fra en § 41/41 A-overførsel
    graense = SMAA_BELOEB.get(int(transfer_date[:4]))
    m = []
    if whole_agreement is None:
        m.append("om hele ordningen overføres (§ 42 A, stk. 4)")
    if amount is None:
        m.append("det overførte beløb (§ 42 A, stk. 4)")
    if fc is None:
        m.append("den afgivende ordnings oprettelsesdato (§ 42 A, stk. 4, 2. pkt.)")
    elif fc >= _date(2024, 1, 1) and from_has_transferred_funds is None:
        m.append("om den afgivende ordning har midler fra en tidligere overførsel (§ 42 A, stk. 4, 2. pkt.)")
    if m:
        return Result(None, "years", status="unknown", missing=m,
                      expression=f"{receiving_age} år, hvis små-beløbsreglen i § 42 A, stk. 4 gælder; ellers {from_age} år (stk. 1)",
                      details={"rule": "stk4?", "if_small": receiving_age, "otherwise": from_age})
    lille = amount <= graense if graense is not None else (amount <= SMAA_BELOEB_2010 or None)
    if lille is None:
        return Result(None, "years", status="unknown", missing=[f"reguleret grundbeløb for {transfer_date[:4]} (§ 42 A, stk. 4)"],
                      expression=f"Beløbet {kr(amount)} kr. overstiger 2010-niveauet; reguleret beløb for {transfer_date[:4]} mangler",
                      details={"rule": "stk4?"})
    if lille:
        g = kr(graense) if graense is not None else kr(SMAA_BELOEB_2010) + " (2010-niveau)"
        return Result(receiving_age, "years", expression=f"Hel ordning på {kr(amount)} kr. ≤ {g} kr.: den modtagende ordnings "
                      f"grænse {receiving_age} år fastholdes (§ 42 A, stk. 4)", details={"rule": "stk4"})
    return None


@sikker("years")
def payout_age_after_transfer(from_age: Decimal | None, receiving_age: Decimal | None, receiving_created: str | None,
                              transfer_date: str | None, employer_administered: bool | None,
                              earlier_transfers_in: bool | None, *, kind: str = "par41",
                              whole_agreement: bool | None = None, amount: Decimal | None = None,
                              from_created: str | None = None, from_has_transferred_funds: bool | None = None,
                              may_create_17b: bool | None = None) -> Result:
    """Aldersgrænse for overførte midler (PBL § 42 A, stk. 1-4). Ukendt arbejdsgiverforhold giver begge udfald i `details`.
    kind: 'par41' (§§ 41/41 A), 'stk3_pengeinstitut' eller 'stk3_samme_institut' (stk. 3). Stk. 3 opretholder
    aldersgrænsen på samme betingelser som stk. 1-2; 2. pkt. kræver, at en § 17 B-ordning kunne oprettes (may_create_17b).
    Stk. 4 (små beløb) gælder kun §§ 41/41 A-overførsel af en hel ordning med højere grænse end den modtagende."""
    if kind not in OVERFOERSEL:
        return unknown("years", [f"overførselstype ({kind}) er ikke omfattet af § 42 A"])
    if kind == "stk3_samme_institut" and may_create_17b is not True:
        if may_create_17b is False:
            return Result(receiving_age, "years", expression="Ingen § 17 B-ordning med den lavere grænse kunne oprettes: "
                          f"den modtagende ordnings grænse {receiving_age} år gælder (§ 42 A, stk. 3, 2. pkt.)",
                          details={"rule": "stk3_2", "kind": kind})
        return unknown("years", ["om der i kraft af ordningen kan nyoprettes en ordning med samme aldersgrænse (§ 17 B)"])
    miss = [n for n, v in [("afgivende ordnings aldersgrænse", from_age), ("modtagende ordnings aldersgrænse", receiving_age),
                           ("modtagende ordnings oprettelsesdato", receiving_created), ("overførselsdato", transfer_date)]
            if v is None]
    if miss:
        return unknown("years", miss)
    hjemmel = "" if kind == "par41" else f"; {OVERFOERSEL[kind]}"
    if from_age > receiving_age and kind == "par41":
        r = _stk4(from_age, receiving_age, from_created, transfer_date, whole_agreement, amount,
                  from_has_transferred_funds)
        if r is not None:
            return r
    if from_age >= receiving_age:
        return Result(from_age, "years", expression=f"Den afgivende ordnings grænse {from_age} år opretholdes (§ 42 A, stk. 1{hjemmel})",
                      details={"rule": "stk1", "kind": kind})
    mdr = _months(_date.fromisoformat(receiving_created[:10]), _date.fromisoformat(transfer_date[:10]))

    def udfald(frist: int) -> tuple[Decimal | None, str]:
        if mdr > frist:
            return receiving_age, f"{receiving_age} år"
        if earlier_transfers_in is False:
            return from_age, f"{from_age} år"
        if earlier_transfers_in is True:
            return None, "afhænger af de tidligere overførsler (§ 42 A, stk. 2, 4.–5. pkt.)"
        return None, f"{from_age} år, hvis der ikke tidligere er overført midler til ordningen"

    u12, u36 = udfald(12), udfald(36)
    d = {"months_after_creation": mdr, "if_12_months": u12[0], "if_36_months": u36[0], "from_age": from_age,
         "receiving_age": receiving_age, "if_12_months_da": u12[1], "if_36_months_da": u36[1]}
    if employer_administered is None and u12[0] is not None and u12[0] == u36[0]:
        employer_administered = False   # samme udfald uanset fristen
    if employer_administered is None:
        m = ["om den afgivende ordning var arbejdsgiveradministreret (eller fik arbejdsgiverindbetaling inden for "
             "36 måneder før overførslen)"]
        if earlier_transfers_in is None and mdr <= 36:
            m.append("om der tidligere er overført midler til den modtagende ordning")
        expr = (f"Overført {mdr} måneder efter oprettelsen af den modtagende ordning. Gælder fristen på 12 måneder: "
                f"{u12[1]}. Gælder fristen på 36 måneder (arbejdsgiveradministreret): {u36[1]} (PBL § 42 A, stk. 2{hjemmel})")
        return Result(None, "years", status="unknown", missing=m, expression=expr, details=d | {"kind": kind})
    frist = 36 if employer_administered else 12
    v, tekst = (u36 if employer_administered else u12)
    if v is None:
        return Result(None, "years", status="unknown", missing=["om der tidligere er overført midler til den modtagende ordning"],
                      expression=f"Overført {mdr} måneder efter oprettelsen; frist {frist} måneder: {tekst}", details=d | {"kind": kind})
    return Result(v, "years", expression=f"Overført {mdr} måneder efter oprettelsen; frist {frist} måneder: "
                  + (f"lavere grænse {from_age} år følger med" if v == from_age else f"modtagende ordnings grænse {receiving_age} år gælder")
                  + f" (PBL § 42 A, stk. 2{hjemmel})", details=d | {"kind": kind})
