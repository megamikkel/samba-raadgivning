"""Orkestrator (AB-030 → AB-040): mødeønske → mødeindgang → fagagenter → behov → bankprodukt → lovkontrol →
kvalitetsport → prioriteringsmotor → Cue Cards i tre sektioner.

Alt er deterministisk: samme sag og samme tidspunkt giver byte-identisk output. Ingen sprogmodel indgår i tal, fund
eller rangering. Output-formatet 'samba.cue_cards' v1.0 er beskrevet i PIPELINE.md og læses af frontenden.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import date, datetime

from samba_agenter import (boligagent, budgetagent, investeringsagent, kren, kvalitet, lovkontrol, moedehistorik, noegletal, pensionsalder,
                           moedeindgang, pensionsagent, skatteagent)
from samba_agenter.kort import AGENT_VERSION, Builder
from samba_agenter.opslag import Kundedata
from samba_motor.core import ENGINE_VERSION
from samba_prioritering import motor, opgaver
from samba_produkt.agent import propose
from samba_produkt.register import ProductRegister

FORMAT_VERSION = "1.5"   # 1.5: items[].task + task_overview (UX-iteration 2, A-062); 1.1: meeting_history og items[].history (A-055); 1.2: udfald, afhængigheder, aktualitet (A-056, A-057); 1.3: key_figures (A-059), pension_timeline (A-061, valgfri); 1.4: kren_estimates + business_opportunity.kren_estimate (A-060)


def _git_sha() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              timeout=5).stdout.strip() or None
    except Exception:
        return None


class _Faelles(Builder):
    domain, prefix = "budget", "kvalitet"


def koer(sag: dict, created_at: str | None = None, include_git_sha: bool = True) -> dict:
    """sag: en testkunde (testdata/testkunder/TK-xx.json) eller tilsvarende {'meeting', 'information', ...}."""
    meeting = sag["meeting"]
    case_id = sag.get("testkunde_id") or sag["information"][0]["customer_case_id"]
    mdate = date.fromisoformat(meeting["date"])
    created = created_at or f"{meeting['date']}T07:00:00+01:00"
    aar = mdate.year if mdate.month > 1 else mdate.year - 1
    aar = 2026 if aar < 2026 else aar
    k = Kundedata(sag["information"], case_id, meeting_date=meeting["date"])
    moede = moedeindgang.fortolk(meeting.get("request_text", "").replace("[OPFUNDET] ", ""))
    trace = [{"step": "moedeindgang", "version": moedeindgang.VERSION, "direct_topics": moede["direct_topics"],
              "derived_topics": moede["derived_topics"]}]

    cards, calcs, needs = [], [], []
    # Lag 1: fagagenter
    for navn, fn in [("budget", lambda: budgetagent.analyser(k, meeting, created, moede)),
                     ("housing", lambda: boligagent.analyser(k, meeting, created, moede)),
                     ("pension", lambda: pensionsagent.analyser(k, meeting, created, moede, aar)),
                     ("investment", lambda: investeringsagent.analyser(k, meeting, created, moede, aar))]:
        a = fn()
        cards += a.cards
        calcs += a.calcs
        needs += a.needs
        trace.append({"step": f"agent.{navn}", "version": AGENT_VERSION, "cards": len(a.cards), "needs": len(a.needs)})
    t_cards, t_calcs = skatteagent.analyser(sag["information"], meeting, case_id, created, aar=str(aar))
    cards += t_cards
    calcs += t_calcs
    trace.append({"step": "agent.tax", "version": skatteagent.AGENT_VERSION, "cards": len(t_cards)})

    # Lag 2: bankprodukt (kun til registrerede behov)
    reg = ProductRegister()
    screening = []
    for n in needs:
        nt = n["_need_type"]
        try:
            pc, scr = propose({k_: v for k_, v in n.items() if k_ != "_need_type"}, nt, sag["information"], reg,
                              meeting_id=meeting["meeting_id"], meeting_date=mdate,
                              created_at=datetime.fromisoformat(created))
        except ValueError as e:
            trace.append({"step": "bankprodukt", "need_id": n["need_id"], "error": str(e)})
            continue
        for c in pc:
            c["meeting_request_link"]["relation"] = "direct" if n["basis"] == "meeting_request" else "indirect"
        cards += pc
        screening += [{"need_id": n["need_id"], "product_id": s.product_id, "outcome": s.outcome, "reasons": s.reasons}
                      for s in scr]
    trace.append({"step": "bankprodukt", "register_version": reg.version if hasattr(reg, "version") else None,
                  "proposals": sum(1 for c in cards if c["card_type"] == "product_proposal")})

    # Lovkontrol
    lk = lovkontrol.analyser(k, meeting, created, moede, needs, cards)
    cards += lk.cards
    calcs += lk.calcs
    trace.append({"step": "lovkontrol", "catalogue": lk.kat["catalogue_version"], "instances": len(lk.instances)})

    # Fælles kvalitetskort: konflikter og partneradgang
    f = _Faelles(k, meeting, created, moede)
    kvalitet.konfliktkort(f, k, cards)
    kvalitet.adgangskort(f, k)
    cards += f.cards

    # Mødehistorik (A-055): opfølgningskort for uløste opgaver, som intet kort dækker
    hist = moedehistorik.analyser(sag, k, meeting, created, moede, cards)
    cards += hist.cards
    trace.append({"step": "moedehistorik", "version": moedehistorik.VERSION, "meetings": len(hist.meetings),
                  "followup_cards": len(hist.cards)})

    # Kvalitetsport
    ok, qlog, basis = kvalitet.kontroller(cards, calcs, k, moede)
    trace.append({"step": "kvalitetsport", "version": kvalitet.VERSION, "in": len(cards), "out": len(ok),
                  "withheld": sum(1 for x in qlog if x["action"] == "tilbageholdt")})

    # Prioritering
    hctx = {c["card_id"]: x for c in ok if (x := hist.kontekst(c))}
    pr = motor.prioriter(ok, mdate, direct_topics=moede["direct_topics"], history=hctx)
    trace.append({"step": "prioritering", "version": motor.VERSION, "parameters": "A-053 (foreløbig)"})

    by_id = {c["card_id"]: c for c in ok}
    sections = {}
    for s, lst in pr["sections"].items():
        sections[s] = [{**it, "data_basis": basis[it["card_id"]], "card": by_id[it["card_id"]]} for it in lst]

    # Dokumentmangelliste: alle afgørende mangler på tværs af kort, én linje pr. felt
    docs = {}
    for c in ok:
        for m in c["missing_fields"]:
            if not m["decisive"]:
                continue
            d = docs.setdefault(m["field"], {"field": m["field"], "description": m["description"],
                                             "who_can_supply": m["who_can_supply"], "card_ids": []})
            d["card_ids"].append(c["card_id"])
    effekter = [{"card_id": it["card_id"], "section": s, "effect": it["history"]["effect"],
                 "reason": it["history"]["reason"]}
                for s, lst in pr["sections"].items() for it in lst if it.get("history")]
    for iid, f in sorted(k.foraeldet.items()):   # A-056: forældede dokumenter skal indhentes på ny før mødet
        brugere = [c["card_id"] for c in ok if any(e["ref_id"] == iid for e in c["evidence_refs"])]
        docs.setdefault(f"outdated:{iid}", {"field": f"outdated:{iid}",
                                            "description": f"Nyere udgave af {(f.get('document_type') or f['concept']).replace('[OPFUNDET] ', '')} "
                                                           f"(det foreliggende er fra {f['document_date']}; {f['age_days']} dage, "
                                                           f"grænse {f['max_days']} dage, A-056).",
                                            "who_can_supply": "customer", "card_ids": brugere})
    out_needs = [{k_: v for k_, v in n.items() if k_ != "_need_type"} for n in needs]
    alle = [it for lst in sections.values() for it in lst]
    kf = noegletal.beregn(sag["information"], calcs, moede, alle)
    # A-060: KREN-skøn pr. forretningsmulighed (fiktive satser i bankens regnemåde); ændrer ikke planen
    kren_sum = kren.skoen(alle, {it["card_id"]: it["card"] for it in alle}, kf, sag["information"])
    # UX-iteration 2: korte arbejdsopgaver, fagområder og sammenlægning af overlappende kort (A-062); planen er uændret
    task_overview = opgaver.byg(alle, moede)
    trace.append({"step": "opgaver", "version": opgaver.VERSION, "merged": len(task_overview["merged"])})
    out = {
        "format": "samba.cue_cards", "format_version": FORMAT_VERSION, "fictional": True,
        "status": "PROTOTYPE – fiktive data, regler og vægte ikke godkendt af banken",
        "generated_at": created,
        "versions": {"engine": ENGINE_VERSION, "agents": AGENT_VERSION, "tax_agent": skatteagent.AGENT_VERSION,
                     "quality_gate": kvalitet.VERSION, "prioritization": motor.VERSION,
                     "rule_catalogue": lk.kat["catalogue_version"], "git_sha": _git_sha() if include_git_sha else None},
        "case": {"customer_case_id": case_id, "title": sag.get("title"), "testkunde_id": sag.get("testkunde_id")},
        "meeting": {"meeting_id": meeting["meeting_id"], "date": meeting["date"],
                    "request_text": moede["request_text"], "topics": moede},
        "meeting_history": hist.blok(set(by_id), effekter),
        "prioritization": {k_: v for k_, v in pr.items() if k_ != "sections"},
        "sections": sections,
        "section_order": list(motor.SEKTIONER),
        "section_labels": motor.SEKTIONER,
        "outcome_order": list(motor.UDFALD),
        "outcome_labels": motor.UDFALD,
        "outdated_information": [{"info_id": i, **v} for i, v in sorted(k.foraeldet.items())],
        "document_checklist": sorted(docs.values(), key=lambda d: d["field"]),
        "needs": out_needs,
        "calculations": sorted(calcs, key=lambda c: c["calc_id"]),
        "key_figures": kf,
        "kren_estimates": kren_sum,
        "task_overview": task_overview,
        "pension_timeline": pensionsalder.beregn(sag["information"], calcs, meeting["date"]),
        "legal_instances": lk.instances,
        "product_screening": screening,
        "quality_log": qlog,
        "trace": trace,
    }
    body = json.dumps({k_: v for k_, v in out.items() if k_ != "versions"}, sort_keys=True, ensure_ascii=False, default=str)
    out["content_hash"] = hashlib.sha256(body.encode()).hexdigest()[:16]
    return out
