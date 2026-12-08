"""Bolig: sælgers provenu, provenustatus, køb-før-salg-stresstest, byggebuffer og byggesagkyndig (R-B05–R-B09).

Bankparametre fra A-020, A-022, A-023 (LSB-referater, afventer bankgodkendelse).
Disponibelt provenu kun efter D-15/A-024. Grænsetilfælde uden entydig regel giver intet automatisk udfald (R-B09).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .core import Parameters, Result, kr, pct, unknown, sikker

HUNDRED = Decimal(100)


@sikker("DKK")
def seller_net(price: Decimal | None, redemption: Decimal | None, costs: Decimal | None, label: str = "pris") -> Result:
    miss = [n for n, v in [(label, price), ("indfrielse", redemption), ("salgsomkostninger", costs)] if v is None]
    if miss:
        return unknown("DKK", miss)
    v = price - redemption - costs
    return Result(v, "DKK", expression=f"{kr(price)} − {kr(redemption)} − {kr(costs)} = {kr(v)} kr. (før refusion, skat, tilbagehold og udeladte poster)")


@sikker("DKK")
def stressed_net(asking_price: Decimal | None, property_type: str, redemption: Decimal | None, costs: Decimal | None,
                 control_valuation: Decimal | None = None, params: Parameters | None = None) -> Result:
    p = params or Parameters()
    key = {"owner_home": "haircut_pct_owner_home", "cooperative": "haircut_pct_cooperative"}.get(property_type)
    if key is None:
        return unknown("DKK", ["boligtype"])
    if asking_price is None:
        return unknown("DKK", ["dokumenteret udbudspris"])
    h = p.dec("A-020", key)
    stressed = asking_price * (HUNDRED - h) / HUNDRED
    basis = f"{kr(asking_price)} × {pct(HUNDRED - h)}"
    if control_valuation is not None and control_valuation < stressed:
        stressed, basis = control_valuation, f"kontrolvurdering {kr(control_valuation)}"
    r = seller_net(stressed, redemption, costs, "stresstestet pris")
    if r.known:
        r.expression = f"{basis} − {kr(redemption)} − {kr(costs)} = {kr(r.value)} kr."
    r.parameters = ["A-020"]
    return r


@dataclass
class ProceedsEvidence:
    asking_price_documented: bool = False
    signed_agreement: bool = False
    agreement_conditional: bool = False
    booked_settlement: dict | None = None    # {"amount","booking_date","receiving_account"}
    release_voucher: dict | None = None      # Bolig Support: samme felter


@sikker("DKK")
def proceeds_status(ev: ProceedsEvidence) -> Result:
    """Provenustatus og disponibelt beløb efter D-15 (A-024)."""
    need = ("amount", "booking_date", "receiving_account")
    for doc, label in [(ev.booked_settlement, "bogført afregning"), (ev.release_voucher, "frigivelsesbilag")]:
        if doc and all(doc.get(k) is not None for k in need):
            return Result(Decimal(doc["amount"]), "DKK", parameters=["A-024"],
                          expression=f"Disponibelt: {kr(Decimal(doc['amount']))} kr. dokumenteret ved {label}.",
                          details={"proceeds_status": "available"})
    status = ("agreed_conditional" if ev.signed_agreement and ev.agreement_conditional
              else "final" if ev.signed_agreement else "expected")
    r = unknown("DKK", ["dokumentation for frigivelse (bogført afregning eller frigivelsesbilag)"],
                "Intet beløb dokumenteret som disponibelt.")
    r.parameters = ["A-024", "A-025"] if status == "agreed_conditional" else ["A-024"]
    r.details = {"proceeds_status": status}
    return r


@sikker("DKK")
def build_buffer(category: str | None, basis_amount: Decimal | None, params: Parameters | None = None) -> Result:
    """Intern byggebuffer: vis altid procent og grundlag; uden kategori eller grundlag beregnes intet."""
    p = params or Parameters()
    if category is None or basis_amount is None:
        r = unknown("DKK", [n for n, v in [("projektkategori", category), ("beregningsgrundlag", basis_amount)] if v is None])
        r.parameters = ["A-022"]
        return r
    try:
        rule = p.get("A-022", category)
    except KeyError:  # F-006 / RT-11
        r = unknown("DKK", [f"projektkategori '{category}' findes ikke i A-022 [LSB leverer]"])
        r.parameters = ["A-022"]
        return r
    pc = Decimal(rule["pct"])
    v = basis_amount * pc / HUNDRED
    word = "mindst " if rule["minimum"] else ""
    return Result(v, "DKK", parameters=["A-022"],
                  expression=f"{word}{pct(pc)} af {rule['basis']} {kr(basis_amount)} = {word}{kr(v)} kr.; projektramme {kr(basis_amount + v)} kr.",
                  details={"pct": pc, "basis": rule["basis"], "frame": basis_amount + v, "minimum": rule["minimum"]})


@sikker("boolean")
def expert_required(contract_sum: Decimal | None, params: Parameters | None = None) -> Result:
    """Byggesagkyndig ved om-/tilbygning over grænsen. Præcis på grænsen: intet automatisk udfald (R-B09)."""
    p = params or Parameters()
    if contract_sum is None:
        return unknown("boolean", ["entreprisesum"])
    t = p.dec("A-023", "expert_threshold_dkk")
    if contract_sum == t:
        r = unknown("boolean", ["entydig regel ved præcis grænsen"], f"Præcis {kr(t)} kr.: intet automatisk udfald – afklar med boligansvarlig.")
        r.parameters = ["A-023"]
        return r
    return Result(contract_sum > t, "boolean", parameters=["A-023"],
                  expression=f"{kr(contract_sum)} kr. {'>' if contract_sum > t else '<'} {kr(t)} kr.")


@sikker("DKK")
def payment_scenarios(price: Decimal | None, balance: Decimal | None, own_payment: Decimal | None) -> Result:
    """Egenbetaling / fuld lånefinansiering / kombination (ingen kreditafgørelse, R-L04)."""
    if price is None or balance is None:
        return unknown("DKK", [n for n, v in [("pris", price), ("saldo", balance)] if v is None])
    d = {"own_payment_shortfall": max(Decimal(0), price - balance), "full_loan_net": price}
    if own_payment is not None:
        d["combination_rest"] = price - own_payment
        d["combination_balance_left"] = balance - own_payment
    return Result(d["own_payment_shortfall"], "DKK", details=d,
                  expression=f"Egenbetaling: {kr(price)} − {kr(balance)} = {kr(d['own_payment_shortfall'])} kr. mangler; "
                             f"fuld lånefinansiering: {kr(price)} kr. netto"
                             + (f"; kombination med {kr(own_payment)} kr.: rest {kr(d['combination_rest'])} kr., saldo tilbage {kr(d['combination_balance_left'])} kr." if own_payment is not None else ""))


@sikker("days")
def overlap_days(takeover_new: date | None, takeover_sold: date | None) -> Result:
    if takeover_new is None or takeover_sold is None:
        return unknown("days", ["overtagelsesdatoer"])
    v = (takeover_sold - takeover_new).days
    return Result(v, "days", expression=f"{takeover_new.isoformat()} → {takeover_sold.isoformat()} = {v} dage")


@sikker("DKK")
def buyer_cash_need(costs: dict[str, Decimal | None], loan_net: Decimal | None,
                    assumed_debt: Decimal | None = Decimal(0), already_paid: Decimal | None = Decimal(0)) -> Result:
    """Købers kontantbehov (BOL §5 pkt. 1): købesum + afgifter/omkostninger/arbejder − lånets nettoudbetaling
    − overtaget gæld i købesummen − allerede betalt. Foreløbigt uden fast kurs og endelige omkostninger."""
    miss = [k for k, v in costs.items() if v is None]
    miss += [n for n, v in [("lånets nettoudbetaling", loan_net), ("overtaget gæld", assumed_debt), ("allerede betalt", already_paid)] if v is None]
    if miss:
        return unknown("DKK", miss)
    gross = sum(costs.values(), Decimal(0))
    v = gross - loan_net - assumed_debt - already_paid
    return Result(v, "DKK", expression=f"{' + '.join(kr(x) for x in costs.values())} − lån {kr(loan_net)} − overtaget gæld {kr(assumed_debt)} − betalt {kr(already_paid)} = {kr(v)} kr. (foreløbig)")


@sikker("DKK")
def proceeds_split(final_proceeds: Decimal | None, documented_released: Decimal | None) -> Result:
    """Delvis frigivelse: kun dokumenteret frigivet er disponibelt; resten er 'tilbageholdt – ikke disponibelt'."""
    if final_proceeds is None:
        return unknown("DKK", ["beregnet slutprovenu"])
    released = documented_released or Decimal(0)
    retained = final_proceeds - released
    return Result(released, "DKK", parameters=["A-024"],
                  expression=f"Disponibelt {kr(released)} kr.; {kr(retained)} kr. tilbageholdt – ikke disponibelt",
                  details={"available": released, "retained_not_available": retained})


@sikker("DKK")
def interim_financing(start_balance: Decimal | None, flows: list[tuple[date, Decimal | None, str]]) -> Result:
    """Mellemfinansiering (BOL §5 pkt. 3): saldo efter hver dateret kontantstrøm. Største negative saldo = muligt trækbehov."""
    if start_balance is None or any(a is None for _, a, _ in flows):
        return unknown("DKK", ["startsaldo"] if start_balance is None else [f"beløb: {t}" for _, a, t in flows if a is None])
    bal, low, low_d, rows = start_balance, start_balance, None, []
    for d, a, text in sorted(flows, key=lambda x: x[0]):
        bal += a
        rows.append({"date": d.isoformat(), "amount": a, "text": text, "balance": bal})
        if bal < low:
            low, low_d = bal, d
    need = max(Decimal(0), -low)
    return Result(need, "DKK", details={"rows": rows, "lowest_balance": low, "lowest_date": low_d.isoformat() if low_d else None},
                  expression=f"Laveste saldo {kr(low)} kr." + (f" den {low_d.isoformat()}: muligt trækbehov {kr(need)} kr." if need else ": intet trækbehov"))
