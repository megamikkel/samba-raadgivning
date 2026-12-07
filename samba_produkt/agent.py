"""Bankproduktagenten (lag 2, D-27): fra dokumenteret behov til produktforslag efter kortkontrakt v2.

Agenten
- foreslår kun produkter til et behov, som en fagagent har registreret (P-22 §1; need.schema),
- vælger kandidater fra produktregistrets behovstyper og frasorterer dem, kunden ikke kan få,
- skriver vilkår og priser fra produktregistret med kilde, aldrig fra hukommelsen,
- rangerer ikke (D-03): alle forslag til samme behov er indbyrdes alternativer, og prioriteringsmotoren sætter rækkefølgen,
- træffer ingen kreditafgørelse (R-L04) og stiller aldrig en forsikring som betingelse for kredit (VM-C 2.6, T-C09).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

from .register import ProductRegister

CONTRACT_VERSION = "2.0"
CREDIT_KINDS = {"credit_facility", "credit_card", "loan"}


@dataclass
class Screening:
    product_id: str
    outcome: str                       # proposed | excluded
    reasons: list[str] = field(default_factory=list)


class Info:
    """Opslag i oplysningsposter (information.schema) efter begreb."""

    def __init__(self, records: list[dict]):
        self.records = [r for r in records if r.get("record_type", "information") == "information"]

    def get(self, concept: str):
        for r in self.records:
            if r.get("concept") == concept and r.get("status") not in ("missing", "conflicting") and r.get("value") is not None:
                return r
        return None

    def by_id(self, info_id: str):
        return next((r for r in self.records if r.get("info_id") == info_id), None)


# --- Egnethed ---------------------------------------------------------------------------

def _age_check(info: Info, on: date, lo: int, hi: int):
    r = info.get("person.birth_year")
    if r is None:
        return None, "Kundens alder (fødselsår) mangler."
    by = int(r["value"])
    ages = {on.year - by - 1, on.year - by}  # fødselsdato ukendt: alderen er en af to
    inside = {lo <= a <= hi for a in ages}
    if inside == {True}:
        return True, ""
    if inside == {False}:
        return False, f"Alder {min(ages)}–{max(ages)} år ligger uden for {lo}–{hi} år."
    return None, f"Alder {min(ages)} eller {max(ages)} år; fødselsdato afgør, om kunden er inden for {lo}–{hi} år."


def _eligibility(rule: dict, info: Info, on: date):
    kind = rule["rule"]
    if kind == "age_range":
        return _age_check(info, on, rule["min"], rule["max"])
    if kind == "union_member":
        r = info.get("person.union_member")
        if r is None:
            return None, "Medlemskab af en fagforening, der ejer Lån & Spar, er ikke oplyst."
        return (True, "") if r["value"] is True else (False, "Kunden er ikke medlem af en ejer-fagforening.")
    if kind in ("student", "not_student"):
        r = info.get("income.employment_type")
        if r is None:
            return None, "Beskæftigelse (studerende eller ej) er ikke oplyst."
        is_student = str(r["value"]).strip().lower() == "studerende"
        want = kind == "student"
        if is_student == want:
            return True, ""
        return False, "Kunden er ikke studerende." if want else "Kunden er studerende (uddannelsen er ikke afsluttet)."
    if kind == "closed_for_new":
        return False, "Produktet nyetableres ikke."
    return None, f"Ukendt egnethedsregel {kind}."


_MISSING_FIELD = {
    "age_range": ("person.birth_date", "customer"),
    "union_member": ("person.union_member", "customer"),
    "student": ("income.employment_type", "customer"),
    "not_student": ("income.employment_type", "customer"),
}


# --- Forslag ----------------------------------------------------------------------------

def propose(need: dict, need_type: str, information: list[dict], register: ProductRegister, *,
            meeting_id: str, meeting_date: date, created_at: datetime | None = None) -> tuple[list[dict], list[Screening]]:
    """Returnerer (produktforslagskort, screeningslog). Kortene validerer mod card.schema.json."""
    if need.get("record_type") != "need":
        raise ValueError("Bankproduktagenten tager kun imod behov (record_type 'need'); den opfinder ikke behov.")
    if need_type not in register.need_types:
        raise ValueError(f"Ukendt behovstype {need_type}")
    spec = register.need_types[need_type]
    allowed = set(need.get("candidate_categories") or spec["categories"])
    info = Info(information)
    created = (created_at or datetime.combine(meeting_date, datetime.min.time())).astimezone().isoformat(timespec="seconds")
    case = need["customer_case_id"]

    screening: list[Screening] = []
    chosen = []
    for pid in spec["candidates"]:
        p = register.product(pid)
        if p["category"] not in allowed and p.get("also_category") not in allowed:
            screening.append(Screening(pid, "excluded", ["Kategorien er ikke blandt behovets kategorier."]))
            continue
        if p["sale_status"] == "closed_for_new":
            screening.append(Screening(pid, "excluded", ["Produktet nyetableres ikke."]))
            continue
        results = [(rule, *_eligibility(rule, info, meeting_date)) for rule in p["eligibility"]]
        fails = [msg for _, ok, msg in results if ok is False]
        if fails:
            screening.append(Screening(pid, "excluded", fails))
            continue
        unknowns = [(rule, msg) for rule, ok, msg in results if ok is None]
        chosen.append((p, unknowns))
        screening.append(Screening(pid, "proposed", [m for _, m in unknowns]))

    ids = {p["product_id"]: f"{need['need_id']}/pf/{p['product_id']}" for p, _ in chosen}
    volume = None
    if need.get("amount_ref"):
        rec = info.by_id(need["amount_ref"])
        if rec is not None and isinstance(rec.get("value"), (int, float)) and rec.get("status") != "missing":
            volume = rec["value"]

    cards = []
    for p, unknowns in chosen:
        cards.append(_card(p, unknowns, need, need_type, spec, register, ids, volume, case, meeting_id,
                           meeting_date, created))
    return cards, screening


def _card(p, unknowns, need, need_type, spec, register, ids, volume, case, meeting_id, on, created) -> dict:
    pid = p["product_id"]
    facts = register.facts(pid, on)
    outdated = [f for f in facts if f.status == "outdated"]
    key_rate_unknown = [r for r in p["rates"] if r["type"] == "lending" and r["status"] == "unknown"]

    missing = []
    for rule, msg in unknowns:
        field_, who = _MISSING_FIELD.get(rule["rule"], (rule["rule"], "unknown"))
        missing.append({"field": field_, "description": msg, "who_can_supply": who,
                        "affects": ["recommendation_status", "product_id"], "decisive": True})
    if need["confidence"] != "sufficient":
        missing.append({"field": "need.confidence",
                        "description": f"Behovet er '{need['confidence']}' hos {need['source_agent']}-agenten; se kort "
                                       + ", ".join(need["documented_by_cards"]) + ".",
                        "who_can_supply": "bank", "supplier_detail": f"fagagent: {need['source_agent']}",
                        "affects": ["recommendation_status", "volume"], "decisive": True})
    if outdated:
        missing.append({"field": "product.price_list", "description": "Prisen i produktregistret er ikke aktuel: "
                        + outdated[0].note, "who_can_supply": "bank", "supplier_detail": "Aktuel prisliste på lsb.dk",
                        "affects": ["customer_benefit", "why"], "decisive": True})
    for r in key_rate_unknown:
        missing.append({"field": f"product.rate.{r['rate_id']}", "description": f"Renten for {p['name']} står ikke i "
                        "bankens offentlige renteliste.", "who_can_supply": "bank",
                        "affects": ["why", "customer_benefit"], "decisive": False})

    if need["confidence"] == "unresolved":
        status = "insufficient_data"
    elif unknowns or need["confidence"] == "conditional" or outdated or key_rate_unknown:
        status = "conditional"
    else:
        status = "ready"
    confidence = {"ready": "sufficient", "conditional": "conditional", "insufficient_data": "unresolved"}[status]

    conditions = list(p["conditions_da"])
    conditions += [f"Kunden har eller får {register.product(r)['name']}." for r in p.get("requires_products", [])
                   if not any(register.product(r)["name"] in c for c in conditions)]
    if p["kind"] in CREDIT_KINDS and not any("VM-C 1.1.8" in c for c in conditions):
        conditions.append("Kreditværdighedsvurdering efter bankens regler, uanset beløb (VM-C 1.1.8). Ingen kreditafgørelse her (R-L04).")
    if outdated:
        conditions.append("Priser og renter kontrolleres mod bankens aktuelle prisliste før mødet.")
    if status == "conditional" and not conditions:
        conditions.append("Afklar: " + "; ".join(m["description"] for m in missing))

    seen, evidence = set(), [{"ref_type": "need", "ref_id": need["need_id"]}]
    evidence += [{"ref_type": "card", "ref_id": c} for c in need["documented_by_cards"]]
    for f in facts:
        ref = f.evidence_ref()
        if ref["ref_id"] not in seen:
            seen.add(ref["ref_id"])
            evidence.append(ref)

    notes = []
    if p["conflicts"]:
        notes.append("Uoverensstemmelser: " + " ".join(p["conflicts"]))
    if p["unknowns"]:
        notes.append("Ukendt: " + " ".join(p["unknowns"]))
    if p.get("pension_link"):
        notes.append("Kan være knyttet til en pensionsordning; afstem med pensionsagenten.")

    headline = f"Forslag: {p['name']} ({spec['label_da'].lower()})"
    card = {
        "contract_version": CONTRACT_VERSION,
        "card_id": ids[pid], "card_version": 1, "supersedes": None,
        "customer_case_id": case, "meeting_id": meeting_id, "fictional": True,
        "card_type": "product_proposal",
        "source_agent": f"product.{p['category']}",
        "created_at": created,
        "scope": ["household"],
        "meeting_request_link": {"relation": "direct" if need["basis"] == "meeting_request" else "indirect",
                                 "text": need["description"]},
        "headline": headline[:140],
        "why": p["summary_da"],
        "evidence_refs": evidence,
        "confidence": confidence,
        "missing_fields": missing,
        "assumptions": [],
        "rule_versions": [{"rule_set": "product_register", "version": register.version}],
        "legal": [],
        "proposal_id": ids[pid],
        "product_category": p["category"],
        "product_id": pid,
        "product_name": p["name"],
        "product_register_version": register.version,
        "recommendation_status": status,
        "need_id": need["need_id"],
        "need_description": need["description"],
        "need_source_cards": list(need["documented_by_cards"]),
        "customer_benefit": p["customer_benefit_da"],
        "consequence_of_delay": need.get("consequence_of_inaction"),
        "deadline_date": need.get("deadline_date"),
        "deadline_source": f"Behov {need['need_id']}" if need.get("deadline_date") else None,
        "volume": volume,
        "volume_unit": "DKK",
        "volume_kind": "new" if volume is not None else "unknown",
        "expected_duration": {"value": None, "unit": "years",
                              "basis": "Ukendt: løbetid og brug er ikke afklaret med kunden."},
        "dependencies": [],
        "alternatives_or_conflicts": [{"proposal_id": other, "relation": "alternative"}
                                      for o, other in ids.items() if o != pid],
        "conditions": conditions,
    }
    if notes:
        card["notes_for_adviser"] = " ".join(notes)
    return card
