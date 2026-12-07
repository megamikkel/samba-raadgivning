"""Prioriteringsmotor v0.1 (AB-037): regler først, vægte bagefter.

Bygger på P-22 (Prioriteringsviden v0.1, D-25) med revisionens korrektion F-036: bankens kriterier må ikke flytte
et kort forbi et andet med højere kundeværdi. Rækkefølgen er derfor (A-053, FORELØBIG, ikke besluttet af projektejer):

  Port 1  Håndtér først: dokumenteret kritisk forhold (critical_flag) – lovkrav der blokerer, frister der løber,
          negativ økonomi. Ordnet efter frist (tidligst først), derefter lovkrav.
  Port 2  Kræver afklaring: uafklarede kort (unresolved, konflikter, datamangler) og produktforslag, der ikke er
          'ready'. De vises separat, ikke nederst som mindre vigtige (P-22 §6.4).
  Resten  Prioriterede: ordnet efter kundeværdiklasse → tidspres → (P-22-score, foreløbig) → forretningsværdi kun
          som tie-breaker inden for samme klasse og samme tidspres.

Kundeværdiklasser (K-klasser):
  K1  Direkte svar på mødeønsket (relation 'direct') med fund, frist eller risiko
  K2  Risiko for kunden (risk_flag), afvigelse eller uløst opgave fra et tidligere møde, også uden direkte relation
  K3  Muligheder og øvrige fund
Mødehistorik (A-055, foreløbig): et kort, hvis emne er drøftet inden for vinduet (3 måneder), nedtones til sidst i
sin sektion og er ikke forvalgt, medmindre kunden selv har bedt om emnet (relation 'direct'), kortet er i Håndtér
først, er lovkrav eller frist, eller har en uløst opgave. Kort med en uløst eller mangelfuld opgave løftes først i
deres kundeværdiklasse. Historikken flytter aldrig et kort ind i eller ud af Håndtér først.
P-22-scoren beregnes kun af kendte delscorer; mangler et kriterium, er scoren 'provisional' og listes ikke som tal
(P-22 §4.1). Forretningsværdi er 'unknown', fordi LSB ikke har leveret økonomidata (P-22 §5); den vises separat.
Motoren ændrer aldrig et kort og træffer ingen egnetheds-, kredit- eller complianceafgørelse.
"""
from __future__ import annotations

import json
import os
from datetime import date
from decimal import Decimal

VERSION = "0.2.0"
_PARAM = os.path.join(os.path.dirname(__file__), "..", "parametre", "parametre.json")

SEKTIONER = {"handle_first": "Håndtér først", "prioritized": "Prioriterede forslag",
             "needs_clarification": "Kræver afklaring"}
KLASSE_DA = {"K1": "direkte svar på mødeønsket", "K2": "risiko for kunden eller uløst opgave",
             "K3": "mulighed eller øvrigt fund"}


def parametre() -> dict:
    return json.load(open(_PARAM, encoding="utf-8"))["A-053"]


def _frist(card: dict) -> str | None:
    d = card.get("deadline") or {}
    if d.get("last_time"):
        return str(d["last_time"])[:10]
    if card.get("deadline_date"):
        return card["deadline_date"]
    return None


def _klasse(card: dict) -> str:
    rel = card["meeting_request_link"]["relation"]
    kind = card.get("observation_kind")
    if card["card_type"] == "product_proposal":
        return "K1" if rel == "direct" else "K3"
    if rel == "direct":
        return "K1"
    if "OPFOELGNING" in (card.get("facets") or []):
        return "K2"
    if kind == "risk_flag" or "over rammen" in card.get("finding", "") or "afvig" in card.get("headline", "").lower():
        return "K2"
    return "K3"


def _sektion(card: dict) -> str:
    if (card.get("critical_flag") or {}).get("is_critical"):
        return "handle_first"
    if card["card_type"] == "product_proposal":
        return "prioritized" if card.get("recommendation_status") == "ready" else "needs_clarification"
    if card["confidence"] == "unresolved" or card.get("observation_kind") in ("conflict", "data_gap"):
        return "needs_clarification"
    return "prioritized"


def _p22_score(card: dict, klasse: str, frist: str | None, meeting_date: date, w: dict) -> dict:
    """Delscorer, der kan afledes af kortet. Ø, S, F og I kræver LSB-data og er ukendte (provisional)."""
    K = {"K1": 100, "K2": 70, "K3": 40}[klasse]
    if frist:
        dage = (date.fromisoformat(frist) - meeting_date).days
        T = 100 if dage <= 14 else 70 if dage <= 60 else 40
    else:
        T = None
    kendte = {"K": K, "T": T}
    mangler = [k for k in ("O", "S", "F", "I")] + (["T"] if T is None else [])
    dele = {k: v for k, v in kendte.items() if v is not None}
    delsum = sum(Decimal(w[k]) * v for k, v in dele.items())
    return {"score_status": "provisional", "known_subscores": dele, "missing_criteria": mangler,
            "partial_weighted_sum": float(delsum),
            "note": "Kun kendte delscorer; Ø, S, F og I kræver godkendte LSB-data (P-22 §4.1). Vægte A-053 er foreløbige."}


def _naerhed(card: dict, direct_topics: list[str]) -> int:
    """0: kortets eget fag er et direkte emne; 1: kun relateret via et delaspekt; 2: indirekte."""
    if card["meeting_request_link"]["relation"] != "direct":
        return 2
    return 0 if card.get("domain") in direct_topics or card.get("source_agent") == "legal_check" else 1


def _dato(d: str) -> str:
    x = date.fromisoformat(d)
    return f"{x.day}/{x.month} {x.year}"


def _historik(card: dict, sek: str, ctx: dict | None) -> dict | None:
    """A-055: afgør historikkens virkning på et kort ud fra kontekst fra samba_agenter.moedehistorik."""
    if not ctx:
        return None
    opg = ctx.get("open_tasks") or []
    rec = ctx.get("recent")
    if opg:
        t = opg[0]
        tekst = (f"Uløst opgave fra mødet {_dato(t['meeting_date'])}: {t['text'][0].lower() + t['text'][1:]} "
                 f"({t['status_da']}).")
        return {"effect": "lifted", "reason": tekst, "task_ids": [x["task_id"] for x in opg],
                "meeting_id": t["meeting_id"], "date": t["meeting_date"],
                "note_da": f"Opgave fra {_dato(t['meeting_date'])} {t['status_da']}"}
    if not rec:
        return None
    if card["meeting_request_link"]["relation"] == "direct":
        if rec.get("match") != "point":   # samme emne, men ikke samme punkt: ingen bemærkning (undgår støj)
            return None
        return {"effect": "requested_again", "meeting_id": rec["meeting_id"], "date": rec["date"],
                "reason": f"Drøftet på mødet {_dato(rec['date'])}; kunden har selv bedt om emnet igen.",
                "note_da": f"Drøftet {_dato(rec['date'])}, kunden spørger igen"}
    if sek == "handle_first" or card.get("observation_kind") in ("legal_requirement", "deadline") \
            or card.get("source_agent") == "legal_check":
        return {"effect": "kept", "meeting_id": rec["meeting_id"], "date": rec["date"],
                "reason": f"Drøftet på mødet {_dato(rec['date'])}, men lovkrav, frist eller kritisk forhold nedtones ikke.",
                "note_da": None}
    return {"effect": "demoted", "meeting_id": rec["meeting_id"], "date": rec["date"],
            "days_before": rec["days_before"],
            "reason": f"Drøftet på mødet {_dato(rec['date'])} ({rec['days_before']} dage før); tag det kun op, "
                      "hvis kunden selv spørger (A-055).",
            "note_da": f"Drøftet {_dato(rec['date'])}: tag kun op, hvis kunden spørger"}


KIND_ORDEN = {"deadline": 0, "legal_requirement": 1, "risk_flag": 2, "conflict": 3, "finding": 4, "data_gap": 5}


def prioriter(cards: list[dict], meeting_date: date, business_value: dict | None = None,
              direct_topics: list[str] | None = None, history: dict | None = None) -> dict:
    """Returnerer {'sections': {...: [item]}, 'items': [...], 'rules': ...}. business_value: card_id -> 0-100 (valgfri).
    history: card_id -> kontekst fra samba_agenter.moedehistorik (valgfri, A-055)."""
    a053 = parametre()
    w = a053["values"]["advisory_weights"]
    bv = business_value or {}
    items = []
    for c in cards:
        sek = _sektion(c)
        kl = _klasse(c)
        fr = _frist(c)
        reasons = []
        if sek == "handle_first":
            reasons.append(f"Kritisk forhold: {c['critical_flag']['basis']}.")
            if fr:
                reasons.append(f"Frist {fr}.")
            if c.get("observation_kind") == "legal_requirement":
                reasons.append("Lovkrav skal være opfyldt, før der kan handles.")
        elif sek == "needs_clarification":
            dm = [m["field"] for m in c.get("missing_fields", []) if m["decisive"]]
            if c.get("observation_kind") == "conflict":
                reasons.append("Modstridende oplysninger skal afklares.")
            if dm:
                reasons.append("Afgørende mangel: " + ", ".join(dm[:3]) + ".")
            if c["card_type"] == "product_proposal":
                reasons.append(f"Forslagets status er '{c.get('recommendation_status')}'.")
            reasons.append(f"Kundeværdiklasse {kl} ({KLASSE_DA[kl]}).")
        else:
            reasons.append(f"Kundeværdiklasse {kl} ({KLASSE_DA[kl]}).")
            if fr:
                reasons.append(f"Tidspres: frist {fr}.")
            reasons.append("Grundlag: " + {"sufficient": "tilstrækkeligt belyst", "conditional": "betinget"}[c["confidence"]] + ".")
        hist = _historik(c, sek, (history or {}).get(c["card_id"]))
        reasons = reasons[:3]
        if hist:
            reasons = reasons[:2] + [hist["reason"]]
        items.append({
            "card_id": c["card_id"], "section": sek, "section_da": SEKTIONER[sek], "customer_value_class": kl,
            "deadline": fr, "priority_reasons": reasons,
            "advisory_priority_score": _p22_score(c, kl, fr, meeting_date, w),
            "business_value": {"score": bv.get(c["card_id"]), "status": "known" if c["card_id"] in bv else "unknown",
                               "role": "tie-breaker inden for samme kundeværdiklasse og frist (A-053)"},
        })
        if hist:
            items[-1]["history"] = hist

    def key(it):
        c = next(x for x in cards if x["card_id"] == it["card_id"])
        fr = it["deadline"] or "9999-12-31"
        legal = 0 if c.get("observation_kind") == "legal_requirement" else 1
        bank = -(it["business_value"]["score"] or 0)
        if it["section"] == "handle_first":
            return (0, (fr, legal, it["customer_value_class"], c["card_id"]))
        eff = (it.get("history") or {}).get("effect")
        return (1, (eff == "demoted", it["customer_value_class"], 0 if eff == "lifted" else 1,
                    _naerhed(c, direct_topics or []), fr,
                    KIND_ORDEN.get(c.get("observation_kind"), 6), -len(c.get("amounts", [])), bank, c["card_id"]))

    sections = {s: [] for s in SEKTIONER}
    for it in sorted(items, key=key):
        sections[it["section"]].append(it)
    for s, lst in sections.items():
        for i, it in enumerate(lst, 1):
            it["rank"] = i
            it["default_selected"] = s == "handle_first" or (s == "prioritized" and i <= 3
                                                             and it["customer_value_class"] in ("K1", "K2")
                                                             and (it.get("history") or {}).get("effect") != "demoted")
    return {"engine": "samba_prioritering", "version": VERSION, "parameters": "A-053",
            "parameter_status": a053["status"],
            "rule_order": ["Kritisk forhold (lovkrav, løbende frist, negativ økonomi) → Håndtér først",
                           "Uafklaret eller ikke-klar → Kræver afklaring",
                           "Nyligt drøftet emne, som kunden ikke selv har bedt om → sidst i sektionen (A-055)",
                           "Kundeværdiklasse K1 → K2 → K3", "Uløst opgave fra tidligere møde først i klassen (A-055)",
                           "Nærhed til mødeønsket (eget fag før delaspekt)",
                           "Tidspres (frist)", "Korttype (frist, lovkrav, risiko, fund)", "Antal beregnede tal",
                           "Forretningsværdi kun som tie-breaker"],
            "sections": sections}
