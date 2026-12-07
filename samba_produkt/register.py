"""Produktregistret: indlæsning, integritetskontrol og deterministiske opslag (bankproduktagenten).

Regler:
- Hvert tal kommer fra registret med kilde (source_id, URL, hentedato, gældende fra). Koden har ingen priser.
- Ukendt giver status 'unknown' og værdien None, aldrig 0 (R-D03). Gratis er 0 med status 'documented'.
- Et prisfakta, der er ældre end registrets max_age_days på opslagsdatoen, får status 'outdated' (ARCHITECTURE:
  ingen gammel eller generel prisliste i stedet for den aktuelle).
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from samba_motor.core import Result, kr, pct, unknown

_DIR = os.path.join(os.path.dirname(__file__), "..", "produktregister")
REGISTER_FILE = os.path.join(_DIR, "produktregister.json")
SCHEMA_FILE = os.path.join(_DIR, "product_register.schema.json")


class RegisterError(ValueError):
    pass


@dataclass
class Fact:
    """Et kildebelagt produktfakta, som andre agenter må bruge."""
    product_id: str
    key: str
    value: object
    status: str              # documented | unclear | conflicting | unknown | outdated
    source_id: str
    source_url: str | None
    fetched: str
    valid_from: str | None
    register_version: str
    note: str = ""

    def evidence_ref(self) -> dict:
        ref = {"ref_type": "document", "ref_id": f"produktregister/{self.register_version}/{self.source_id}",
               "source_label": f"{self.source_id}: {self.source_url or 'projektkilde'} (hentet {self.fetched})",
               "date": self.fetched}
        return ref


class ProductRegister:
    def __init__(self, path: str = REGISTER_FILE):
        with open(path, encoding="utf-8") as f:
            self.data = json.load(f)
        self.version: str = self.data["register_version"]
        self.as_of = date.fromisoformat(self.data["as_of"])
        self.max_age_days: int = self.data["max_age_days"]
        self.sources = {s["source_id"]: s for s in self.data["sources"]}
        self.products = {p["product_id"]: p for p in self.data["products"]}
        self.need_types = self.data["need_types"]
        self.rules = self.data["rules"]
        problems = self.integrity_problems()
        if problems:
            raise RegisterError("Produktregistret er inkonsistent: " + "; ".join(problems))

    # --- Kontrol -------------------------------------------------------------------
    def integrity_problems(self) -> list[str]:
        out = []
        ids = [p["product_id"] for p in self.data["products"]]
        if len(ids) != len(set(ids)):
            out.append("dublerede product_id")
        for p in self.data["products"]:
            pid = p["product_id"]
            refs = [r["source"] for r in p["rates"]] + [f["source"] for f in p["fees"]] + \
                   [t["source"] for t in p["terms"]] + [e["source"] for e in p["eligibility"]] + p["pages"]
            for r in p["rates"]:
                refs += r.get("also_in", [])
            for s in refs:
                if s not in self.sources:
                    out.append(f"{pid}: ukendt kilde {s}")
            for req in p.get("requires_products", []):
                if req not in self.products:
                    out.append(f"{pid}: kræver ukendt produkt {req}")
            for f in p["fees"]:
                if f["status"] == "unknown" and f.get("amount_dkk") is not None:
                    out.append(f"{pid}/{f['fee_id']}: ukendt gebyr med beløb")
        for nt, spec in self.need_types.items():
            for c in spec["candidates"]:
                if c not in self.products:
                    out.append(f"behovstype {nt}: ukendt kandidat {c}")
                elif self.products[c]["category"] not in spec["categories"] and \
                        self.products[c].get("also_category") not in spec["categories"]:
                    out.append(f"behovstype {nt}: {c} ligger uden for behovstypens kategorier")
        return out

    # --- Opslag --------------------------------------------------------------------
    def product(self, product_id: str) -> dict:
        if product_id not in self.products:
            raise KeyError(f"Produktet {product_id} findes ikke i produktregister {self.version}")
        return self.products[product_id]

    def _freshness(self, status: str, source_id: str, on: date | None) -> tuple[str, str]:
        if on is None or status == "unknown":
            return status, ""
        src = self.sources[source_id]
        fetched = date.fromisoformat(src["fetched"])
        if src.get("valid_from") and on < date.fromisoformat(src["valid_from"]):
            return "outdated", f"Opslagsdatoen {on} ligger før prislistens gyldighed ({src['valid_from']})."
        age = (on - fetched).days
        if age > self.max_age_days:
            return "outdated", (f"Prisen er hentet {src['fetched']} ({age} dage før {on}); grænsen er "
                                f"{self.max_age_days} dage. Hent den aktuelle prisliste.")
        return status, ""

    def _fact(self, pid, key, value, status, source_id, on, note="") -> Fact:
        st, why = self._freshness(status, source_id, on)
        src = self.sources[source_id]
        if st == "unknown":
            value = None
        return Fact(pid, key, value, st, source_id, src["url"], src["fetched"], src["valid_from"],
                    self.version, "; ".join(x for x in (note, why) if x))

    def fee(self, product_id: str, fee_id: str, on: date | None = None) -> Fact:
        p = self.product(product_id)
        for f in p["fees"]:
            if f["fee_id"] == fee_id:
                val = {k: f[k] for k in ("amount_dkk", "pct", "min_dkk", "per") if k in f}
                if f["status"] == "unknown":
                    val = None
                return self._fact(product_id, f"fee:{fee_id}", val, f["status"], f["source"], on, f.get("note", ""))
        return Fact(product_id, f"fee:{fee_id}", None, "unknown", "P-21", None, self.data["as_of"], None,
                    self.version, "Gebyret findes ikke i registret.")

    def rate(self, product_id: str, rate_id: str, on: date | None = None) -> Fact:
        p = self.product(product_id)
        for r in p["rates"]:
            if r["rate_id"] == rate_id:
                val = {k: r[k] for k in ("tiers", "range_pct", "debtor_range_pct", "aop_range_pct", "basis",
                                          "aop_assumption", "condition") if k in r}
                if r["status"] == "unknown":
                    val = None
                return self._fact(product_id, f"rate:{rate_id}", val, r["status"], r["source"], on, r.get("note", ""))
        return Fact(product_id, f"rate:{rate_id}", None, "unknown", "P-21", None, self.data["as_of"], None,
                    self.version, "Renten findes ikke i registret.")

    def facts(self, product_id: str, on: date | None = None) -> list[Fact]:
        p = self.product(product_id)
        return [self.rate(product_id, r["rate_id"], on) for r in p["rates"]] + \
               [self.fee(product_id, f["fee_id"], on) for f in p["fees"]]

    def p21_coverage(self) -> dict[str, list[str]]:
        """P-21-navn → product_id'er. Bruges til at vise, at hele arbejdslisten er dækket."""
        cov: dict[str, list[str]] = {}
        for p in self.data["products"]:
            for n in p["p21_names"]:
                cov.setdefault(n, []).append(p["product_id"])
        return cov


# --- Motorer (deterministiske; sprogmodellen skriver kun forklaringen, R-B01) ---------------

def annual_deposit_interest(reg: ProductRegister, product_id: str, balance_dkk, on: date | None = None,
                            rate_id: str = "indlaan") -> Result:
    """Årlig rente af en konstant saldo efter registrets rentetrin. Ukendt saldo eller uklar trinmetode giver 'unknown'."""
    if balance_dkk is None:
        return unknown("DKK/år", ["saldo"])
    fact = reg.rate(product_id, rate_id, on)
    if fact.status in ("unknown", "outdated"):
        return unknown("DKK/år", [f"{product_id}: rente ({fact.status})"], fact.note)
    bal = Decimal(str(balance_dkk))
    tiers = fact.value["tiers"]
    basis = fact.value["basis"]
    if basis == "unclear" and len(tiers) > 1 and bal > Decimal(str(tiers[0]["to_dkk"])):
        return unknown("DKK/år", [f"{product_id}: om renten over {kr(tiers[0]['to_dkk'])} kr. gælder hele saldoen eller kun delen over"])
    total = Decimal(0)
    parts = []
    for t in tiers:
        lo = Decimal(str(t["from_dkk"]))
        hi = Decimal(str(t["to_dkk"])) if t["to_dkk"] is not None else None
        if bal <= lo:
            break
        part = (min(bal, hi) if hi is not None else bal) - lo
        r = Decimal(str(t["rate_pct"]))
        total += part * r / 100
        parts.append(f"{kr(part)} × {pct(r)}")
    total = total.quantize(Decimal("0.01"))
    res = Result(value=total, unit="DKK/år", expression=" + ".join(parts) + f" = {kr(total)} kr.",
                 parameters=[f"{reg.version}:{fact.source_id}"], inputs=["saldo"])
    res.details = {"product_id": product_id, "source": fact.source_id, "basis": basis, "fact_status": fact.status}
    return res


def business_volume(loans_dkk=None, credit_drawn_dkk=None, custody_dkk=None, formuebalance_dkk=None,
                    banklink_dkk=None) -> Result:
    """Forretningsomfang efter LSB-KK: restgæld + træk på kreditter + depot + FormueBalance + Bank Link. Indlån tæller ikke."""
    parts = {"loans": loans_dkk, "credit_drawn": credit_drawn_dkk, "custody": custody_dkk,
             "formuebalance": formuebalance_dkk, "banklink": banklink_dkk}
    missing = [k for k, v in parts.items() if v is None]
    known = sum((Decimal(str(v)) for v in parts.values() if v is not None), Decimal(0))
    if missing:
        r = unknown("DKK", missing, f"Kendt del {kr(known)} kr.; mangler {', '.join(missing)}")
        r.details = {"known_part": known}
        return r
    return Result(value=known, unit="DKK", expression=" + ".join(kr(v) for v in parts.values()) + f" = {kr(known)}",
                  parameters=["LSB-KK"], inputs=list(parts))


def free_accounts_and_cards(reg: ProductRegister, *, age: int | None, union_member: bool | None,
                            has_member_or_student_account: bool | None, business_volume_result: Result | None,
                            lsb_business: bool | None) -> Result:
    """Er kunden fritaget for konto- og kortgebyrer (LSB-GEB/LSB-KK)? Værdi True/False; 'unknown' hvis afgørende data mangler."""
    rule = reg.rules["free_accounts_and_cards"]
    crit = {c["criterion"]: c for c in rule["criteria"]}
    checks: dict[str, bool | None] = {}
    a = crit["age_range"]
    checks["age_range"] = None if age is None else (a["min"] <= age <= a["max"])
    if union_member is False or has_member_or_student_account is False:
        checks["member_with_member_or_student_account"] = False
    elif union_member is None or has_member_or_student_account is None:
        checks["member_with_member_or_student_account"] = None
    else:
        checks["member_with_member_or_student_account"] = True
    thr = Decimal(crit["business_volume_min"]["threshold_dkk"])
    bv = business_volume_result
    if bv is None:
        checks["business_volume_min"] = None
    elif bv.known:
        checks["business_volume_min"] = bv.value >= thr
    else:
        known_part = bv.details.get("known_part", Decimal(0))
        checks["business_volume_min"] = True if known_part >= thr else None
    checks["lsb_business"] = lsb_business
    met = [k for k, v in checks.items() if v is True]
    open_ = [k for k, v in checks.items() if v is None]
    details = {"checks": checks, "sources": rule["sources"], "account_fee": rule["account_fee"],
               "household_extension": rule["household_extension"]}
    if met:
        r = Result(value=True, unit="bool", expression="Fritaget: " + ", ".join(met), parameters=rule["sources"])
    elif open_:
        r = unknown("bool", open_, "Kan ikke afgøres: mangler " + ", ".join(open_))
    else:
        r = Result(value=False, unit="bool", expression="Ingen fritagelsesgrund opfyldt (husstandsreglen er ikke vurderet)",
                   parameters=rule["sources"])
    r.details = details
    return r


def yearly_account_and_card_fees(reg: ProductRegister, free: Result, card_product_ids: list[str],
                                 on: date | None = None) -> Result:
    """Årlige gebyrer for konti (100 kr./kvartal samlet) og kort, når kunden ikke er fritaget."""
    if free.status == "unknown":
        return unknown("DKK/år", ["fritagelse for konto- og kortgebyr"] + free.missing)
    if free.value is True:
        return Result(value=Decimal(0), unit="DKK/år", expression="Fritaget for konto- og kortgebyrer",
                      parameters=free.parameters)
    acc = Decimal(reg.rules["free_accounts_and_cards"]["account_fee"]["amount_dkk"]) * 4
    total, parts, missing = acc, [f"konti {kr(acc)}"], []
    for pid in card_product_ids:
        f = reg.fee(pid, "aarsgebyr", on)
        if f.status in ("unknown", "outdated") or f.value is None or f.value.get("amount_dkk") is None:
            missing.append(f"{pid}: årsgebyr ({f.status})")
            continue
        total += Decimal(str(f.value["amount_dkk"]))
        parts.append(f"{reg.product(pid)['name']} {kr(f.value['amount_dkk'])}")
    if missing:
        return unknown("DKK/år", missing)
    return Result(value=total, unit="DKK/år", expression=" + ".join(parts) + f" = {kr(total)} kr.",
                  parameters=["LSB-KK", "LSB-GEB"])
