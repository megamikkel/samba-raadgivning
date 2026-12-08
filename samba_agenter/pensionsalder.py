"""Pensionens aldre som tidslinje (visuelt opmærksomhedspunkt, A-061, foreløbig).

Brugerens ønske 8/12 2026: et visuelt opmærksomhedspunkt for bl.a. tidligste udbetalingsalder på pensionsmidler.
Modulet samler de aldre, pensionsagenten allerede har brugt, på én akse:
  alder i dag · ønsket stop · tidligste udbetaling (kendt, interval eller ukendt) · folkepensionsalder.
Tidligste udbetaling kommer kun fra motorens beregninger (PBL § 1 a og § 42 A, stk. 1-2; pension.statutory_payout_age
og pension.payout_age_after_transfer, § 42 A stk. 1-4). Uden beregning står den som ukendt; intet gættes.
Modulet ændrer ingen kort og indgår ikke i prioriteringen.
"""
from __future__ import annotations

VERSION = "0.1.0"


def _info(info: list[dict], concept: str) -> dict | None:
    for r in info:
        if (r.get("record_type", "information") == "information" and r.get("concept") == concept
                and r.get("subject", "person:kunde") == "person:kunde" and isinstance(r.get("value"), (int, float))):
            return r
    return None


def _src(r: dict) -> str:
    st = (r.get("source") or {}).get("source_type")
    return {"customer_statement": "kundeoplyst", "bank_system": "banksystem", "document": "dokument",
            "calculation": "beregnet", "assumption": "antagelse"}.get(st, st or "ukendt")


def beregn(info: list[dict], calcs: list[dict], moededato: str) -> dict | None:
    """→ tidslinje eller None, når sagen ikke har pensionsalder at vise (ingen ønsket stop og ingen beregning)."""
    by = {c["calc_id"].rsplit("/", 1)[-1]: c for c in calcs}
    fy, plan, fpa = (_info(info, c) for c in ("person.birth_year", "pension.planned_retirement_age",
                                             "pension.state_pension_age"))
    overf = [n for n in by if n.startswith("pension-udbetalingsalder-")]
    if plan is None and not overf:
        return None
    alder = int(moededato[:4]) - int(fy["value"]) if fy else None
    refs = [r["info_id"] for r in (fy, plan, fpa) if r]

    earliest = {"status": "unknown", "low": None, "high": None, "display": "Ukendt",
                "condition_da": "Ordningernes aftalevilkår mangler; en prognose dokumenterer ikke retten til udbetaling.",
                "basis": "D-14", "refs": []}
    for n in overf:
        c = by[n]
        aid = n.rsplit("-", 1)[-1]
        v = (c.get("result") or {}).get("value")
        earliest["refs"] = [c["calc_id"]]
        earliest["basis"] = c.get("formula_ref") or "PBL § 42 A"
        if v is not None:
            earliest.update(status="known", low=int(v), high=int(v), display=f"{int(v)} år",
                            condition_da=f"Ordning {aid}: {c.get('expression', '')}")
        else:
            graenser = sorted(int(by[g]["result"]["value"]) for g in by
                              if g.startswith("pension-graense-") and (by[g].get("result") or {}).get("value") is not None)
            if graenser:
                lo, hi = graenser[0], graenser[-1]
                earliest.update(status="range", low=lo, high=hi,
                                display=f"{lo} år" if lo == hi else f"{lo} eller {hi} år",
                                condition_da=f"Ordning {aid}: afhænger af fristen for overførslen (PBL § 42 A, stk. 2). "
                                             "Stk. 3-4 (pengeinstitut uden for §§ 41/41 A, små beløb) gælder ikke her.")
                earliest["refs"] += [by[g]["calc_id"] for g in by if g.startswith("pension-graense-")]
        break

    markers = []
    if alder is not None:
        markers.append({"id": "now", "age": alder, "label": f"I dag {alder} år", "source_da": "beregnet ud fra fødselsår"})
    if plan:
        markers.append({"id": "stop", "age": int(plan["value"]), "label": f"Ønsker at stoppe {int(plan['value'])} år",
                        "source_da": _src(plan)})
    if fpa:
        markers.append({"id": "state", "age": int(fpa["value"]), "label": f"Folkepension {int(fpa['value'])} år",
                        "source_da": _src(fpa)})

    advarsel = None
    if plan and earliest["high"] is not None and int(plan["value"]) < earliest["high"]:
        p = int(plan["value"])
        if earliest["low"] is not None and p < earliest["low"]:
            advarsel = (f"Kunden vil stoppe som {p}-årig, men pensionen kan tidligst udbetales som {earliest['low']}-årig.")
        else:
            advarsel = (f"Kunden vil stoppe som {p}-årig. Kan pensionen først udbetales som {earliest['high']}-årig, "
                        f"skal {earliest['high'] - p} år dækkes på anden måde.")
    elif plan and earliest["status"] == "unknown":
        advarsel = (f"Kunden vil stoppe som {int(plan['value'])}-årig. Om pensionen kan udbetales fra den alder, "
                    "kendes ikke, før vilkårene er indhentet.")
    gab_fp = int(fpa["value"]) - int(plan["value"]) if plan and fpa else None
    return {"version": VERSION, "assumption": "A-061", "basis": "PBL § 1 a og § 42 A, stk. 1-4 (LBK 1243/2024)",
            "age_now": alder, "planned_stop": int(plan["value"]) if plan else None,
            "state_pension_age": int(fpa["value"]) if fpa else None, "years_without_state_pension": gab_fp,
            "earliest_payout": earliest, "markers": markers, "attention_da": advarsel, "refs": refs}
