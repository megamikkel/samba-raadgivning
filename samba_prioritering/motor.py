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

VERSION = "0.3.0"
_PARAM = os.path.join(os.path.dirname(__file__), "..", "parametre", "parametre.json")

SEKTIONER = {"handle_first": "Håndtér først", "prioritized": "Prioriterede forslag",
             "needs_clarification": "Kræver afklaring"}
UDFALD = {"prioritize": "Prioritér til mødet", "include_if": "Medtag, hvis", "omit": "Udelad fra overblikket"}
KLASSE_DA = {"K1": "direkte svar på mødeønsket", "K2": "risiko for kunden eller uløst opgave",
             "K3": "mulighed eller øvrigt fund"}


def parametre(aid: str = "A-053") -> dict:
    return json.load(open(_PARAM, encoding="utf-8"))[aid]


KATEGORI_DA = {"pension": "pension", "investment": "investering", "accounts": "konti", "loans_credit": "lån og kredit",
               "insurance": "forsikring", "payments": "betaling"}


def _forretning(card: dict, a058: dict) -> dict | None:
    """A-058 (foreløbig): en konkret mulighed for ny forretning for banken. Mærke, ingen score."""
    if card["card_type"] == "product_proposal":
        kat = card.get("product_category")
        return {"category": kat, "category_da": KATEGORI_DA.get(kat, kat),
                "label_da": "produktforslag: " + (card.get("product_name") or kat), "basis": "A-058"}
    nøgle = card["card_id"].split("/", 1)[1]
    k = a058["values"]["catalog"].get(nøgle)
    if not k:
        return None
    return {"category": k["category"], "category_da": KATEGORI_DA.get(k["category"], k["category"]),
            "label_da": k["label_da"], "basis": "A-058"}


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
    a058 = parametre("A-058")
    w = a053["values"]["advisory_weights"]
    bv = business_value or {}
    items = []
    for c in cards:
        sek = _sektion(c)
        kl = _klasse(c)
        fr = _frist(c)
        hist = _historik(c, sek, (history or {}).get(c["card_id"]))
        if hist and hist["effect"] == "lifted" and kl == "K3":
            kl = "K2"   # uløst opgave fra et tidligere møde er K2 (modulets docstring, A-055)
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
        opp = _forretning(c, a058)
        if opp:
            items[-1]["business_opportunity"] = opp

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
            it["_top"] = s == "prioritized" and i <= 3 and it["customer_value_class"] in ("K1", "K2") \
                and (it.get("history") or {}).get("effect") != "demoted"
    _udfald(cards, sections)
    return {"engine": "samba_prioritering", "version": VERSION, "parameters": "A-053, A-057, A-058",
            "parameter_status": a053["status"],
            "rule_order": ["Kritisk forhold (lovkrav, løbende frist, negativ økonomi) → Håndtér først",
                           "Uafklaret eller ikke-klar → Kræver afklaring",
                           "Nyligt drøftet emne, som kunden ikke selv har bedt om → sidst i sektionen (A-055)",
                           "Kundeværdiklasse K1 → K2 → K3", "Uløst opgave fra tidligere møde først i klassen (A-055)",
                           "Nærhed til mødeønsket (eget fag før delaspekt)",
                           "Tidspres (frist)", "Korttype (frist, lovkrav, risiko, fund)", "Antal beregnede tal",
                           "Forretningsværdi kun som tie-breaker",
                           "Forretningsmulighed (A-058): mærkes og udelades aldrig, men flytter ikke punktet op"],
            "outcome_rules": OUTCOME_RULES,
            "sections": sections}


OUTCOME_RULES = [
    "Prioritér: Håndtér først; det, som en vurdering i klasse K1 afhænger af (indhent før vurdering); uafklarede kort "
    "i klasse K1 med direkte relation (det manglende indhentes før mødet); de højst 3 første prioriterede forslag i "
    "klasse K1/K2 (A-053, A-057)",
    "Medtag, hvis: kort, der afhænger af et andet kort; uafklarede kort og ikke-klare produktforslag (betingelsen er "
    "den afgørende mangel); øvrige K1/K2-forslag (hvis der er tid); nyligt drøftede emner (hvis kunden spørger); "
    "forretningsmuligheder for banken, der ellers ville være udeladt (hvis der er tid, A-058)",
    "Udelad fra overblikket: klasse K3 uden relation til mødeønsket, uden frist, lovkrav, konflikt, afhængighed "
    "eller forretningsmulighed",
]
SEKTION_ORDEN = {"handle_first": 0, "prioritized": 2, "needs_clarification": 3}


def _udfald(cards: list[dict], sections: dict) -> None:
    """Dispositionens tre udfald (A-057, foreløbig) og afhængigheder ('indhent før vurdering').

    Sætter på hvert item: outcome, outcome_da, condition_da/omit_reason_da, depends_on, prerequisite_for,
    default_selected (= outcome 'prioritize') og outcome_rank (samlet rækkefølge inden for udfaldet)."""
    by_id = {c["card_id"]: c for c in cards}
    alle = [it for s in SEKTIONER for it in sections[s]]
    item = {it["card_id"]: it for it in alle}
    deps = {cid: [d for d in (by_id[cid].get("dependencies") or []) if d in item and d != cid] for cid in item}
    forud = {}
    for cid, ds in deps.items():
        for d in ds:
            forud.setdefault(d, []).append(cid)

    def overskrift(cid):
        return by_id[cid]["headline"]

    for it in alle:
        cid, c = it["card_id"], by_id[it["card_id"]]
        it["depends_on"] = deps[cid]
        it["prerequisite_for"] = sorted(forud.get(cid, []))
        k1_afh = any(item[x]["customer_value_class"] == "K1" for x in it["prerequisite_for"])
        dm = [m["description"] for m in c.get("missing_fields", []) if m["decisive"]]
        kind = c.get("observation_kind")
        eff = (it.get("history") or {}).get("effect")
        betingelse = grund = None
        if it["section"] == "handle_first":
            udf = "prioritize"
        elif it["prerequisite_for"] and (k1_afh or it["customer_value_class"] == "K1"):
            udf = "prioritize"
            it["priority_reasons"] = (["Skal afklares før vurdering: " + str(len(it["prerequisite_for"]))
                                       + " kort afhænger af det."] + it["priority_reasons"])[:3]
        elif deps[cid]:
            udf = "include_if"
            betingelse = "når dette er afklaret: " + "; ".join(overskrift(d) for d in deps[cid])
            it["priority_reasons"] = (["Afhænger af: " + overskrift(deps[cid][0]) + "."] + it["priority_reasons"])[:3]
        elif it["customer_value_class"] == "K3" and c["meeting_request_link"]["relation"] != "direct" \
                and not it.get("deadline") and kind not in ("legal_requirement", "deadline", "conflict") \
                and c.get("source_agent") != "legal_check" and it.get("business_opportunity"):
            udf = "include_if"   # A-058: forretningsmulighed udelades ikke, men kundens behov står først
            betingelse = ("hvis der er tid efter kundens egne punkter: mulighed for banken ("
                          + it["business_opportunity"]["label_da"] + ")")
        elif it["customer_value_class"] == "K3" and c["meeting_request_link"]["relation"] != "direct" \
                and not it.get("deadline") and kind not in ("legal_requirement", "deadline", "conflict") \
                and c.get("source_agent") != "legal_check":
            udf = "omit"
            grund = ("Mulighed eller fund uden relation til mødeønsket og uden frist, risiko eller lovkrav. "
                     "Rådgiveren kan tage det med.")
        elif it["section"] == "needs_clarification" and it["customer_value_class"] == "K1" \
                and c["meeting_request_link"]["relation"] == "direct" and kind != "conflict" \
                and c["card_type"] == "observation":
            udf = "prioritize"   # kernen i mødeønsket: det manglende indhentes før mødet (forordning 2017/565 art. 54, stk. 7–8)
        elif it["section"] == "needs_clarification":
            udf = "include_if"
            if kind == "conflict":
                betingelse = "når de modstridende oplysninger er afklaret"
            elif c["card_type"] == "product_proposal":
                betingelse = "når forslagets betingelser er opfyldt: " + "; ".join((c.get("conditions") or [])[:2] or dm[:2] or
                                                                                  [f"status '{c.get('recommendation_status')}'"])
            else:
                betingelse = "når dette foreligger: " + "; ".join(dm[:2] or ["rådgiverens bekræftelse af grundlaget"])
        elif it.pop("_top", False):
            udf = "prioritize"
        elif eff == "demoted":
            udf = "include_if"
            betingelse = "hvis kunden selv spørger (drøftet for nylig, A-055)"
        else:
            udf = "include_if"
            betingelse = "hvis der er tid efter de prioriterede punkter (højst 3 forvalgt, A-057)"
        it.pop("_top", None)
        it["outcome"], it["outcome_da"] = udf, UDFALD[udf]
        if udf == "prioritize" and dm:
            it["prepare_da"] = "Indhent før mødet: " + "; ".join(x.rstrip(". ") for x in dm[:2]) + "."
        if betingelse:
            it["condition_da"] = betingelse[0].upper() + betingelse[1:]
        if grund:
            it["omit_reason_da"] = grund
        it["default_selected"] = udf == "prioritize"

    def orden(it):
        sek = SEKTION_ORDEN[it["section"]]
        if it["outcome"] == "prioritize" and it["prerequisite_for"] and it["section"] != "handle_first":
            sek = 1   # indhent før vurdering: lige efter Håndtér først
        return (sek, it["rank"])

    for udf in UDFALD:
        lst = sorted((it for it in alle if it["outcome"] == udf), key=orden)
        # et kort, der afhænger af et andet, står aldrig før det, det afhænger af
        for i, it in enumerate(lst, 1):
            it["outcome_rank"] = i
