"""Fælles byggesten for fagagenterne: beregningsposter, kort v2, mangler, frister og behov (lag 1 → lag 2).

Agenterne er deterministiske regelmoduler (AB-010-anbefalingen): samme input giver samme kort. Alle tal i en
korttekst står som beregningsposter (calc_id) eller oplysninger (info_id) i `amounts` (R-B01). Sprogmodellen bruges
ikke til tal eller fund; kortets tekst er skabeloner med motorens tal.
"""
from __future__ import annotations

from decimal import Decimal

from samba_motor.core import Result, kr, pct  # noqa: F401  (genbruges af agenterne)

from .opslag import Kundedata

AGENT_VERSION = "0.2.0"


class Builder:
    domain: str = ""          # housing | budget | investment | pension | tax
    prefix: str = ""          # id-præfiks i card_id

    def __init__(self, k: Kundedata, meeting: dict, created_at: str, moede: dict | None = None):
        self.k, self.m, self.created_at = k, meeting, created_at
        self.moede = moede or {}
        self.cards: list[dict] = []
        self.calcs: list[dict] = []
        self.needs: list[dict] = []
        self.request = (meeting.get("request_text") or "").lower()

    # --- relation til mødeønsket (fra mødeindgangen, F-016) -------------------------------------
    def relation(self, *emner: str) -> str:
        rel = self.moede.get("relations", {})
        if any(rel.get(e) == "direct" for e in emner):
            return "direct"
        return "indirect"

    # --- beregningsposter -------------------------------------------------------------------------
    def calc(self, key: str, res: Result, engine: str, inputs: list[str | None], formula: str,
             scenario: str = "basis") -> str:
        cid = f"{self.k.case_id}/calc/{self.prefix}-{key}"
        rec = res.to_calculation(calc_id=cid, customer_case_id=self.k.case_id, engine=engine,
                                 formula_ref=formula, scenario_id=scenario,
                                 inputs=[i for i in inputs if i] or [f"{self.k.case_id}/meeting"])
        if res.missing:
            rec["quality"] = "conditional" if res.known else "unresolved"
        self.calcs = [c for c in self.calcs if c["calc_id"] != cid] + [rec]
        return cid

    # --- mangler, frister -----------------------------------------------------------------------
    @staticmethod
    def mangel(field: str, desc: str, who: str, affects: list[str], decisive: bool) -> dict:
        return {"field": field, "description": desc, "who_can_supply": who, "affects": affects, "decisive": decisive}

    @staticmethod
    def frist(*, basis: str, obligated: str, start_event: str, start_time: str | None, calendar: str,
              duration: dict | None, last_time: str | None, recipient: str, form: str, proof: str | None = None,
              calc_ref: str | None = None) -> dict:
        documented = start_time is not None or calendar == "explicit_date"
        d = {"basis": basis, "obligated_party": obligated, "start_event": start_event,
             "start_documented": documented, "start_time": start_time, "calendar": calendar, "duration": duration,
             "last_time": last_time if documented else None, "recipient": recipient, "form": form,
             "status": "known" if (documented and last_time) else ("possibly_running" if calendar != "unknown" else "unknown")}
        if proof:
            d["proof_required"] = proof
        if calc_ref:
            d["calculation_ref"] = calc_ref
        return d

    # --- kort ---------------------------------------------------------------------------------------
    def card(self, key: str, *, kind: str, headline: str, need: str, finding: str, significance: str,
             question: str, why: str, evidence: list[tuple[str, str | None]], amounts: list[str | None],
             missing: list[dict], relation: str = "indirect", facets: list[str] | None = None,
             escalation: str | None = None, deadline: dict | None = None, consequence: str | None = None,
             scope: list[str] | None = None, notes: str | None = None, critical: str | None = None,
             assumptions: list[str] | None = None, source_agent: str | None = None, legal: list[str] | None = None,
             confidence: str | None = None) -> dict:
        ev, seen = [], set()
        for t, i in evidence:
            if i and i not in seen:
                seen.add(i)
                ev.append({"ref_type": t, "ref_id": i})
        if not ev:
            ev = [{"ref_type": "information", "ref_id": f"{self.k.case_id}/meeting"}]
        amounts = [a for a in dict.fromkeys(a for a in amounts if a)]
        decisive = any(m["decisive"] for m in missing)
        if confidence is None:
            confidence = ("unresolved" if kind in ("conflict", "data_gap") or (decisive and not amounts)
                          else "conditional" if missing else "sufficient")
        if confidence != "sufficient" and not missing:
            missing = [self.mangel("adviser.review", "Rådgiveren skal bekræfte grundlaget før mødet.", "bank",
                                   ["confidence"], False)]
        if confidence == "unresolved" and not any(m["decisive"] for m in missing):
            missing[0] = {**missing[0], "decisive": True}
        c = {
            "contract_version": "2.0", "card_id": f"{self.k.case_id}/{self.prefix}/{key}", "card_version": 1,
            "supersedes": None, "customer_case_id": self.k.case_id, "meeting_id": self.m["meeting_id"],
            "fictional": True, "card_type": "observation", "source_agent": source_agent or self.domain,
            "domain": self.domain, "created_at": self.created_at, "scope": scope or ["person:kunde"],
            "meeting_request_link": {"relation": relation,
                                     "text": self.m.get("request_text") or "Mødeønske ukendt"},
            "headline": headline[:140], "why": why[:360], "evidence_refs": ev, "confidence": confidence,
            "missing_fields": missing, "assumptions": sorted(set(assumptions or [])),
            "rule_versions": [{"rule_set": f"{self.domain}.{key}", "version": AGENT_VERSION}],
            "legal": legal or [], "observation_kind": kind, "facets": facets or [self.domain.upper()],
            "customer_need": need, "finding": finding, "significance": significance, "first_question": question,
            "need_ids": [], "amounts": amounts, "consequence_of_delay": consequence, "deadline": deadline,
            "critical_flag": {"is_critical": critical is not None, "basis": critical},
            "escalation": escalation,
        }
        if notes:
            c["notes_for_adviser"] = notes
        self.cards.append(c)
        return c

    # --- behov til produktforslagslaget ------------------------------------------------------------
    def behov(self, key: str, card: dict, *, description: str, need_type: str, categories: list[str],
              basis: str = "meeting_request", amount_ref: str | None = None, deadline: str | None = None,
              consequence: str | None = None) -> dict:
        nid = f"{self.k.case_id}/need/{key}"
        n = {"record_type": "need", "contract_version": "2.0", "need_id": nid, "customer_case_id": self.k.case_id,
             "fictional": True, "source_agent": self.domain, "description": description, "basis": basis,
             "evidence_refs": [{"ref_type": "card", "ref_id": card["card_id"]}],
             "documented_by_cards": [card["card_id"]], "consequence_of_inaction": consequence,
             "deadline_date": deadline, "candidate_categories": categories, "confidence": card["confidence"],
             "related_needs": []}
        if amount_ref:
            n["amount_ref"] = amount_ref
        n["_need_type"] = need_type   # fjernes før skemavalidering; bruges af bankproduktagenten
        card["need_ids"].append(nid)
        self.needs.append(n)
        return n


def andel(a: Decimal, b: Decimal, decimaler: str = "0.1") -> Decimal:
    return (a / b * 100).quantize(Decimal(decimaler))


def dk(v: Decimal | int | float | None) -> str:
    return kr(Decimal(str(v))) if v is not None else "ukendt"
