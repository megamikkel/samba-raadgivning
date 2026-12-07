"""Kvalitetsport før visning (AB-021, R-T01, F-012, F-013, F-014, F-022).

For hvert kort:
1. Relation til mødeønsket sættes ens af mødeindgangen (F-016).
2. Confidence afledes af inputtenes status (DATAKVALITET §3): et kort med kundeoplyst, antaget, prognose- eller
   forældet input kan højst være 'conditional'; manglende eller modstridende input giver 'unresolved' (F-012).
3. Alle tal i `amounts` skal findes som beregning eller oplysning (R-B01).
4. Forbudte formuleringer (kreditafgørelse, garanti, købs-/salgsanbefaling) → kortet tilbageholdes og logges.
5. Skemavalidering mod card.schema.json; ugyldige kort tilbageholdes og logges.
Desuden dannes konfliktkort for modstridende oplysninger (R-D04) og et adgangskort, når partnerdata er udeladt (R-D06).
Hvert kort får et 'data_basis' (beregnet / dokumenteret / kundeoplyst / antaget / mangler) til rådgiverens valg.
"""
from __future__ import annotations

import glob
import json
import os
import re

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

from . import moedeindgang
from .opslag import PARTNER, SVAG, Kundedata

VERSION = "0.1.0"
SCHEMA_DIR = os.path.join(os.path.dirname(__file__), "..", "kontrakter", "schema")

FORBUDT = [
    (r"\bdu bør (sælge|købe)\b", "købs-/salgsanbefaling (D-11)"),
    (r"\b(anbefaler|anbefales) (at )?(sælge|købe)\b", "købs-/salgsanbefaling (D-11)"),
    (r"\bgaranter(et|er)\b", "garanti (R-L05)"),
    (r"\brisikofri\b", "risikofri"),
    (r"\b(er|bliver) (bevilget|godkendt til)\b", "kreditafgørelse (R-L04)"),
    (r"\bkan ikke få (lån|kredit)\b", "kreditafgørelse (R-L04)"),
    (r"\bkreditgivning .*ikke mulig\b", "kreditafgørelse (R-L04)"),
]
STATUS_DA = {"documented": "dokumenteret", "customer_stated": "kundeoplyst", "calculated": "beregnet",
             "assumed": "antaget", "forecast": "prognose", "outdated": "forældet", "missing": "mangler",
             "conflicting": "modstridende"}


def validators():
    reg, sch = Registry(), {}
    for f in glob.glob(os.path.join(SCHEMA_DIR, "*.schema.json")):
        s = json.load(open(f, encoding="utf-8"))
        sch[os.path.basename(f).split(".")[0]] = s
        res = Resource.from_contents(s)
        reg = reg.with_resource(s["$id"], res).with_resource(os.path.basename(f), res)
    return {k: Draft202012Validator(v, registry=reg, format_checker=FormatChecker()) for k, v in sch.items()}


_V = None


def V():
    global _V
    if _V is None:
        _V = validators()
    return _V


def _info_inputs(card: dict, calcs: dict, info: dict) -> list[dict]:
    ids = set()
    for e in card["evidence_refs"]:
        if e["ref_type"] == "information":
            ids.add(e["ref_id"])
        elif e["ref_type"] == "calculation" and e["ref_id"] in calcs:
            ids.update(calcs[e["ref_id"]]["inputs"])
    for a in card.get("amounts", []):
        if a in info:
            ids.add(a)
        elif a in calcs:
            ids.update(calcs[a]["inputs"])
    return [info[i] for i in sorted(ids) if i in info]


def data_basis(card: dict, calcs: dict, info: dict) -> dict:
    recs = _info_inputs(card, calcs, info)
    out = {"calculated": [a for a in card.get("amounts", []) if a in calcs],
           "documented": [], "customer_stated": [], "assumed": [], "other": [],
           "missing": [m["field"] for m in card.get("missing_fields", [])],
           "decisive_missing": [m["field"] for m in card.get("missing_fields", []) if m["decisive"]]}
    for r in recs:
        key = r["status"] if r["status"] in ("documented", "customer_stated", "assumed") else "other"
        out[key].append(r["info_id"])
    parts = []
    if out["calculated"]:
        parts.append(f"{len(out['calculated'])} beregnet")
    if out["documented"]:
        parts.append(f"{len(out['documented'])} dokumenteret")
    if out["customer_stated"]:
        parts.append(f"{len(out['customer_stated'])} kundeoplyst")
    if out["assumed"]:
        parts.append(f"{len(out['assumed'])} antaget")
    if out["decisive_missing"]:
        parts.append(f"{len(out['decisive_missing'])} afgørende mangler")
    out["summary_da"] = ", ".join(parts) or "ingen tal"
    return out


def kontroller(cards: list[dict], calcs: list[dict], k: Kundedata, moede: dict) -> tuple[list[dict], list[dict], dict]:
    """Returnerer (godkendte kort, log, data_basis pr. card_id)."""
    cmap = {c["calc_id"]: c for c in calcs}
    info = {r["info_id"]: r for r in k.info}
    log, ok, basis = [], [], {}
    for c in cards:
        cid = c["card_id"]
        # 1. relation
        rel = moedeindgang.relation_for(c, moede)
        if c["meeting_request_link"]["relation"] != rel:
            log.append({"card_id": cid, "check": "relation", "action": f"{c['meeting_request_link']['relation']} → {rel}"})
            c["meeting_request_link"]["relation"] = rel
        # 2. confidence-afledning
        recs = _info_inputs(c, cmap, info)
        weak = [r for r in recs if r["status"] in SVAG]
        bad = [r for r in recs if r["status"] in ("missing", "conflicting")]
        if bad and c["confidence"] != "unresolved" and c.get("observation_kind") not in ("deadline",):
            log.append({"card_id": cid, "check": "confidence", "action": f"{c['confidence']} → unresolved",
                        "reason": "afgørende input mangler eller er modstridende: " + ", ".join(r["concept"] for r in bad)})
            c["confidence"] = "unresolved"
            for r in bad:
                if not any(m["field"] == r["concept"] for m in c["missing_fields"]):
                    c["missing_fields"].append({"field": r["concept"], "description": f"Oplysningen er {STATUS_DA[r['status']]}.",
                                                "who_can_supply": "customer", "affects": ["Kortets konklusion"], "decisive": True})
            if not any(m["decisive"] for m in c["missing_fields"]):
                c["missing_fields"][0]["decisive"] = True
        elif weak and c["confidence"] == "sufficient":
            log.append({"card_id": cid, "check": "confidence", "action": "sufficient → conditional",
                        "reason": "input er " + ", ".join(sorted({STATUS_DA[r['status']] for r in weak})) + ": "
                                  + ", ".join(sorted({r["concept"] for r in weak}))})
            c["confidence"] = "conditional"
            for r in weak[:3]:
                if not any(m["field"] == r["concept"] for m in c["missing_fields"]):
                    c["missing_fields"].append({"field": r["concept"], "description": f"Oplysningen er {STATUS_DA[r['status']]}; "
                                                "dokumentation er ikke modtaget.", "who_can_supply": "customer",
                                                "affects": ["Kortets sikkerhed"], "decisive": False})
        # 3. tal med reference
        dangling = [a for a in c.get("amounts", []) if a not in cmap and a not in info]
        if dangling:
            log.append({"card_id": cid, "check": "amounts", "action": "tilbageholdt", "reason": f"ukendte referencer {dangling}"})
            continue
        # 4. forbudte formuleringer
        tekst = " ".join(str(c.get(f, "")) for f in ("headline", "finding", "why", "first_question", "significance")).lower()
        hit = next(((p, w) for p, w in FORBUDT if re.search(p, tekst)), None)
        if hit:
            log.append({"card_id": cid, "check": "forbidden_statement", "action": "tilbageholdt", "reason": hit[1]})
            continue
        # 5. skema
        errs = list(V()["card"].iter_errors(c))
        if errs:
            log.append({"card_id": cid, "check": "schema", "action": "tilbageholdt", "reason": errs[0].message[:300]})
            continue
        basis[cid] = data_basis(c, cmap, info)
        ok.append(c)
    return ok, log, basis


def konfliktkort(builder, k: Kundedata, eksisterende: list[dict]) -> None:
    """Et konfliktkort pr. modstridende oplysning, som ingen agent selv har dannet et konfliktkort for (R-D04)."""
    daekket = {e["ref_id"] for c in eksisterende if c.get("observation_kind") == "conflict" for e in c["evidence_refs"]}
    for (concept, subject), kf in sorted(k.konflikter.items(), key=lambda x: (x[0][0], str(x[0][1]))):
        ids = [r["info_id"] for r in kf.records]
        if set(ids) & daekket:
            continue
        vaerdier = "; ".join(f"{r.get('value')} ({STATUS_DA.get(r['status'], r['status'])}, {r['source'].get('source_type')})"
                             for r in kf.records)
        builder.card(f"KONFLIKT-{concept}", kind="conflict", facets=["DATAKVALITET"], scope=[subject or "person:kunde"],
                     headline=f"Modstridende oplysninger om {concept}",
                     need="Rådgivningen skal bygge på én afklaret oplysning.",
                     finding=f"Sagen har modstridende værdier for {concept}: {vaerdier}. Systemet vælger ikke selv.",
                     significance="Kort, der bruger oplysningen, er uafklarede, indtil konflikten er løst.",
                     question="Hvilken oplysning er den rigtige, og har du dokumentation for den?",
                     why="To kilder peger i hver sin retning (R-D04).",
                     evidence=[("information", i) for i in ids], amounts=[],
                     missing=[builder.mangel(concept, "Afklaring af modstridende oplysninger.", "customer",
                                             ["Alle kort, der bruger oplysningen"], True)])


def adgangskort(builder, k: Kundedata) -> None:
    """Partnerdata uden adgangsgrundlag er udeladt af alle beregninger (R-D06, F-014)."""
    uden = [r for r in k.info if r.get("subject") in PARTNER and not r.get("access_basis") and r.get("status") != "missing"]
    if not uden:
        return
    builder.card("ADGANG-PARTNER", kind="data_gap", facets=["DATAKVALITET"], scope=["household"],
                 headline="Partnerens oplysninger er ikke brugt: samtykke mangler",
                 need="Fælles rådgivning kræver grundlag for at bruge partnerens oplysninger.",
                 finding=f"{len(uden)} oplysninger om partneren har intet registreret adgangsgrundlag og er udeladt af alle "
                         "beregninger. Værdierne vises ikke.",
                 significance="Kort om husstanden kan være ufuldstændige, indtil samtykket er på plads.",
                 question="Vil din partner give samtykke til, at vi bruger oplysningerne i rådgivningen?",
                 why="Persondata om andre end kunden kræver et grundlag (R-D06, GDPR art. 6).",
                 evidence=[("information", f"{k.case_id}/meeting")], amounts=[],
                 missing=[builder.mangel("consent.partner_data", "Partnerens samtykke registreret i Samba.",
                                         "co_owner_or_partner", ["Husstandens beregninger"], True)])
