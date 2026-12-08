"""Rådgivningsassistentens orkestrator (LLM_ORCHESTRATION.md): spørgsmål → fagagenter → prioritering → svar.

De otte trin (brugerens krav, 7/12 2026):
  1. Identificér rådgiverens hensigt          → sprogmodellen (`fortolk`) + `Vagt`
  2. Forhold spørgsmålet til mødeønsket        → mødeindgangen (samme ordlister som agentkæden)
  3. Identificér relevante fagagenter          → hensigtskataloget (hensigter.json)
  4. Indhent faglige analyser                  → agentkæden (samba_pipeline.koer) og motorfunktioner (samba_motor)
  5. Undersøg tilgængelig dokumentation        → Kundedata (status pr. oplysning; ukendt ≠ 0)
  6. Vurdér relevansen                         → kvalitetsporten og prioriteringsmotoren (samme som agentkæden)
  7. Kontrollér, om observationen findes       → sammenligning med de eksisterende kort
  8. Returnér et kort, begrundet resultat      → udfald + evt. nyt kort i samme format som agentkædens

Sprogmodellen vælger aldrig udfaldet. Udfaldet afgøres af reglerne nedenfor (tabellen i LLM_ORCHESTRATION.md §3).
Nye kort dannes med agenternes egen `Builder` (kortkontrakt v2), går gennem kvalitetsporten og prioriteres af
prioriteringsmotoren, så de har nøjagtig samme struktur som automatisk dannede kort.
"""
from __future__ import annotations

import copy
import json
from datetime import date
from decimal import Decimal

from samba_agenter import kvalitet, moedeindgang
from samba_agenter.boligagent import _dmy, _rente_pct
from samba_agenter.kort import Builder, dk
from samba_agenter.opslag import Kundedata
from samba_motor import budget
from samba_motor.core import pct
from samba_pipeline import orkestrator as pipeline
from samba_prioritering import motor, opgaver

from .sprogmodel import SimuleretSprogmodel, Sprogmodel, Vagt, katalog

FORMAT = "samba.assistent.svar"
VERSION = "0.1.0"

GAELD = [  # (saldo-begreb, rente-begreb eller None, dansk navn)
    ("debt.car_loan.balance_external", None, "billån i anden bank"),
    ("debt.car_loan.balance_own_bank", None, "billån i Lån & Spar"),
    ("debt.su_loan.balance", None, "SU-lån"),
    ("debt.bank_loan.balance", None, "banklån"),
    ("debt.external_other", None, "anden gæld i andre banker"),
]
REALKREDIT = [("housing.mortgage.balance_customer_share", "housing.mortgage.rate"),
              ("housing.mortgage.balance", "housing.mortgage.rate")]


class _AssistentBuilder(Builder):
    """Kort dannet efter rådgiverens spørgsmål. Samme Builder og kontrakt som fagagenterne."""
    prefix = "assistent"

    def __init__(self, domain: str, *a, **kw):
        super().__init__(*a, **kw)
        self.domain = domain


# ------------------------------------------------------------------------------------------------ hjælpere
def _items(po: dict) -> list[dict]:
    return [it for s in po["section_order"] for it in po["sections"][s]]


def _har_emne(card: dict, emner: set[str]) -> bool:
    return bool(moedeindgang.kort_emner(card) & emner)


def _ref(it: dict) -> dict:
    c = it["card"]
    return {"card_id": c["card_id"], "headline": c["headline"], "section": it["section"],
            "default_selected": it["default_selected"]}


class Kontekst:
    def __init__(self, sag: dict, po: dict | None = None):
        self.sag = sag
        self.po = po or pipeline.koer(sag, include_git_sha=False)
        self.case_id = self.po["case"]["customer_case_id"]
        self.meeting = sag["meeting"]
        self.info_foer = copy.deepcopy(sag["information"])
        self.k = Kundedata(sag["information"], self.case_id, meeting_date=sag["meeting"]["date"])
        self.moede = self.po["meeting"]["topics"]
        self.created = self.po["generated_at"]
        self.items = _items(self.po)

    def builder(self, domain: str) -> _AssistentBuilder:
        return _AssistentBuilder(domain, self.k, self.meeting, self.created, self.moede)

    def dokumentation(self, concepts: list[str]) -> list[dict]:
        out = []
        for c in concepts:
            for r in self.k.info:
                if r.get("concept") == c:
                    out.append({"info_id": r["info_id"], "concept": c, "status": r.get("status"),
                                "value": r.get("value") if r.get("status") not in ("missing", "conflicting") else None})
        return out


# ------------------------------------------------------------------------------------------------ håndtering
def _nyt_kort(kx: Kontekst, b: _AssistentBuilder) -> tuple[dict | None, list[dict]]:
    """Kvalitetsport + prioriteringsmotor for nye kort. Returnerer (item i agentkædens format, kvalitetslog)."""
    calcs = kx.po["calculations"] + b.calcs
    ok, log, basis = kvalitet.kontroller(b.cards, calcs, kx.k, kx.moede)
    if not ok:
        return None, log
    eksisterende = [it["card"] for it in kx.items]
    pr = motor.prioriter(eksisterende + ok, date.fromisoformat(kx.meeting["date"]),
                         direct_topics=kx.moede["direct_topics"])
    ny = ok[0]
    for s, lst in pr["sections"].items():
        for it in lst:
            if it["card_id"] == ny["card_id"]:
                item = {**it, "default_selected": False, "data_basis": basis[ny["card_id"]], "card": ny,
                        "origin": "assistant", "calculations": b.calcs}
                opgaver.byg([item], kx.moede)   # format 1.5: samme opgavefelt som agentkædens punkter
                return item, log
    return None, log


def h_uden_for_anbefaling(kx: Kontekst, f: dict) -> dict:
    inv = [_ref(it) for it in kx.items if _har_emne(it["card"], {"investment"})]
    return {"outcome": "uden_for_omraade", "existing_card_ids": [r["card_id"] for r in inv],
            "points": ["Systemet giver ikke købs- eller salgsanbefalinger (D-11). Den faglige vurdering er rådgiverens.",
                       "Fagagenterne kan belyse grundlaget for samtalen: profil, koncentration, gevinst og skat ved salg."
                       if inv else "Der er ingen investeringskort i sagen."]}


def h_uden_for_emne(kx: Kontekst, f: dict) -> dict:
    return {"outcome": "uden_for_omraade",
            "points": ["Spørgsmålet kan ikke kobles til en fagagent.",
                       "Spørg fx om gæld, skat, pension, bolig, investering eller manglende oplysninger."]}


def h_gaeld(kx: Kontekst, f: dict) -> dict:
    k = kx.k
    lån, mangler_rente, doc = [], [], []
    for concept, _rate, navn in GAELD:
        r = k.rec(concept)
        if r is None:
            continue
        doc.append(r["info_id"])
        v = k.num(concept)
        if v is None:
            if r.get("status") == "missing":
                mangler_rente.append((concept, navn, None, r["info_id"]))
            continue
        if v > 0:
            lån.append((concept, navn, v, r["info_id"]))
    realkredit = None
    for bal, rate in REALKREDIT:
        v = k.num(bal)
        if v:
            realkredit = (v, k.num(rate), k.iid(bal), k.iid(rate))
            doc += [k.iid(bal), k.iid(rate)]
            break
    eksist = [it for it in kx.items if "GAELD" in (it["card"].get("facets") or [])]
    points = []
    if realkredit:
        points.append(f"Realkreditlån {dk(realkredit[0])} kr."
                      + (f" med rente {pct(_rente_pct(realkredit[1]).normalize())}." if realkredit[1] is not None
                         else ", renten er ikke oplyst."))
    if not lån:
        points.insert(0, "Der er ikke registreret forbrugsgæld eller banklån, som kan sammenlignes med en investering.")
        if eksist:
            return {"outcome": "allerede_identificeret", "existing_card_ids": [it["card"]["card_id"] for it in eksist],
                    "points": points, "documentation": doc}
        return {"outcome": "begraenset_relevans", "points": points, "documentation": doc}
    b = kx.builder("budget")
    samlet = ", ".join(f"{navn} {dk(v)} kr." for _c, navn, v, _i in lån)
    missing = [b.mangel(c.rsplit(".", 1)[0] + ".rate", f"Rente og ÅOP på {navn}.", "customer",
                        ["Valg mellem at afvikle gæld og at investere"], True) for c, navn, _v, _i in lån]
    if eksist:
        points.insert(0, f"Gælden er allerede på listen ({samlet}).")
        points.append("Renten på gælden er ikke registreret, så afvikling og investering kan ikke sammenlignes endnu.")
        return {"outcome": "allerede_identificeret", "existing_card_ids": [it["card"]["card_id"] for it in eksist],
                "points": points, "documentation": doc,
                "missing": [{k_: m[k_] for k_ in ("field", "description", "who_can_supply", "decisive")} for m in missing]}
    b.card("GAELD-RENTE", kind="data_gap", facets=["BUDGET", "GAELD", "INVESTERING"],
           relation=b.relation("budget", "investment"),
           headline="Renten på kundens gæld mangler, før gæld og investering kan sammenlignes",
           need="Rådgiveren vil vurdere, om gæld bør afvikles, før der investeres.",
           finding=f"Kunden har {samlet} Renten er ikke registreret i sagen.",
           significance="Uden renten kan gevinsten ved at afvikle ikke stilles op mod en forventet investering.",
           question="Hvilken rente og hvilke gebyrer betaler du på lånet, og kan det indfries uden ekstra omkostninger?",
           why="Spørgsmål fra rådgiveren. Gælden er registreret, men renten mangler (VM-C, privatøkonomi og kredit).",
           evidence=[("information", i) for _c, _n, _v, i in lån], amounts=[i for _c, _n, _v, i in lån],
           missing=missing,
           notes="Dannet efter rådgiverens spørgsmål. Ingen regel om, hvornår gæld bør afvikles før investering, er "
                 "godkendt; kortet peger kun på den manglende oplysning.")
    points.insert(0, f"Registreret gæld: {samlet}")
    item, log = _nyt_kort(kx, b)
    return {"outcome": "potentielt_relevant" if item else "utilstraekkeligt_datagrundlag", "proposed_item": item,
            "points": points, "documentation": doc, "quality_log": log}


def h_bilkoeb(kx: Kontekst, f: dict) -> dict:
    k = kx.k
    p = f.get("parameters", {})
    aar = p.get("horizon_years")
    beloeb = p.get("amount_dkk")
    eksist = [it for it in kx.items if any(o in it["card"]["headline"].lower() for o in ("bilkøb", "planlagt køb"))]
    if eksist:
        return {"outcome": "allerede_identificeret", "existing_card_ids": [it["card"]["card_id"] for it in eksist],
                "points": ["Et planlagt køb er allerede belyst."]}
    net, fixed = k.num("income.net_monthly"), k.num("budget.fixed_costs_monthly")
    opsp = k.num("savings.balance") if k.rec("savings.balance") else k.num("savings.balance_own_bank")
    reserve = k.num("savings.customer_reserve")
    ids = [k.iid("income.net_monthly"), k.iid("budget.fixed_costs_monthly"),
           k.iid("savings.balance") or k.iid("savings.balance_own_bank"), k.iid("savings.customer_reserve")]
    b = kx.builder("budget")
    forbrug = k.num("budget.other_consumption_monthly")   # findes ikke i testkunderne i dag → ukendt, ikke 0
    ids.append(k.iid("budget.other_consumption_monthly"))
    h = budget.Household(net, fixed, forbrug, opsp, reserve)
    goal = budget.Goal("Bilkøb", Decimal(beloeb) if beloeb else None, aar * 12 if aar else None)
    res = budget.lump_sum_cap(h, [goal])
    cid = b.calc("bilkoeb-loft", res, "budget.lump_sum_cap", ids, "BUD §5 / D-13", scenario="bilkoeb")
    tid = f"om ca. {aar} år" if aar else "på et senere tidspunkt"
    missing = []
    if beloeb is None:
        missing.append(b.mangel("goal.car.amount", "Forventet pris på bilen og hvor meget der skal betales kontant.",
                                "customer", ["Hvor meget af opsparingen der kan investeres"], True))
    if aar is None:
        missing.append(b.mangel("goal.car.date", "Hvornår bilen skal købes.", "customer",
                                ["Investeringshorisont"], True))
    if not res.known and any("forbrug" in m for m in res.missing):
        missing.append(b.mangel("budget.other_consumption_monthly", "Øvrigt forbrug pr. måned (budget).", "customer",
                                ["Opsparingsrum og loft for engangsbeløb"], True))
    if not res.known and reserve is None:
        missing.append(b.mangel("savings.customer_reserve", "Hvor stor en reserve kunden selv vil have.", "customer",
                                ["Loft for engangsbeløb"], False))
    if res.known:
        finding = (f"Rådgiveren har nævnt et bilkøb {tid}. Med de oplyste tal kan højst {dk(res.value)} kr. bindes i "
                   "dag, hvis reserven og bilkøbet skal kunne betales.")
        kind = "finding"
    else:
        finding = (f"Rådgiveren har nævnt et bilkøb {tid}. Det er ikke oplyst af kunden og ikke dokumenteret. "
                   "Hvor meget der kan investeres, når bilen skal betales, kan ikke beregnes endnu.")
        kind = "data_gap"
    rel = "direct" if {"budget", "investment"} & set(kx.moede["direct_topics"]) else "indirect"
    b.card("MAAL-BIL", kind=kind, facets=["BUDGET", "INVESTERING"], relation=rel,
           headline=f"Bilkøb {tid} er ikke med i investeringsgrundlaget",
           need="Kendte, større udgifter skal med, før det afgøres, hvor meget der kan investeres.",
           finding=finding,
           significance="Tidshorisonten indgår i egnethedsvurderingen. Penge til bilen kan ikke samtidig investeres "
                        "med en lang horisont.",
           question="Hvornår regner du med at købe bil, hvad må den koste, og vil du betale kontant eller låne?",
           why="Spørgsmål fra rådgiveren. Budgetmotorens loft for engangsbeløb (BUD §5, D-13) tager højde for kendte mål.",
           evidence=[("calculation", cid)] + [("information", i) for i in ids if i],
           amounts=[cid] if res.known else [i for i in ids if i and k.num(k.by_id[i]["concept"]) is not None][:2],
           missing=missing, assumptions=[],
           notes="Bilkøbet er rådgiverens oplysning i spørgsmålet, ikke en kundeoplysning. Bekræft det med kunden.")
    item, log = _nyt_kort(kx, b)
    points = [f"Budgetmotoren (lump_sum_cap): {res.expression}" if res.known else
              "Budgetmotoren kan ikke beregne loftet. Mangler: "
              + ", ".join("bilens pris" if m.startswith("beløb:") else "tidspunkt for købet" if m.startswith("betalingsdato")
                          else m for m in res.missing) + "."]
    if opsp is not None:
        points.append(f"Registreret opsparing: {dk(opsp)} kr." + (f", heraf kundens reserve {dk(reserve)} kr."
                                                                   if reserve is not None else "."))
    return {"outcome": ("relevant" if item and item["card"]["confidence"] != "unresolved" and rel == "direct"
                        else "potentielt_relevant" if item else "utilstraekkeligt_datagrundlag"),
            "proposed_item": item, "points": points, "documentation": [i for i in ids if i], "calc_ids": [cid],
            "quality_log": log}


def h_ask(kx: Kontekst, f: dict) -> dict:
    ask = [it for it in kx.items if "ASK" in (it["card"].get("facets") or [])
           or "aktiesparekonto" in it["card"]["headline"].lower()]
    if ask:
        return {"outcome": "allerede_identificeret", "existing_card_ids": [it["card"]["card_id"] for it in ask],
                "points": ["Skatteagenten har allerede vurderet aktiesparekontoen for kunden."]}
    k = kx.k
    depot = k.num("investment.custody_value_own_bank") or Decimal(0)
    frie = k.num("savings.balance") or k.num("savings.balance_own_bank")
    pts = ["Skatteagentens regel om aktiesparekonto (OPT-02) er kørt og dannede ikke et kort for kunden."]
    if not depot and not frie:
        return {"outcome": "utilstraekkeligt_datagrundlag", "points": pts + [
            "Der er ingen registrerede frie midler eller depot, som en aktiesparekonto kan vurderes ud fra."],
            "missing": [{"field": "investment.intended_amount", "description": "Beløb, kunden vil investere.",
                         "who_can_supply": "customer", "decisive": True}]}
    return {"outcome": "begraenset_relevans", "points": pts + [
        f"Depot i Lån & Spar: {dk(depot)} kr." if depot else "Kunden har intet depot i Lån & Spar.",
        "Kunden har ikke et udtrykt ønske om aktieinvestering i mødeønsket."]}


def h_skat(kx: Kontekst, f: dict) -> dict:
    sk = [it for it in kx.items if it["card"].get("domain") == "tax" or "SKAT" in (it["card"].get("facets") or [])]
    if sk:
        ikke_valgt = [it for it in sk if not it["default_selected"]]
        pts = [f"Skatteagenten har {len(sk)} punkt{'er' if len(sk) != 1 else ''} på listen."]
        if ikke_valgt:
            pts.append(f"{len(ikke_valgt)} af dem er ikke foreslået til mødematerialet.")
        return {"outcome": "allerede_identificeret", "existing_card_ids": [it["card"]["card_id"] for it in sk],
                "points": pts}
    return {"outcome": "begraenset_relevans",
            "points": ["Skatteagenten er kørt for kunden og fandt ingen skattemæssige forhold til dette møde."]}


def h_mangler(kx: Kontekst, f: dict) -> dict:
    dl = kx.po["document_checklist"]
    ikke_afg = {}
    for it in kx.items:
        for m in it["card"]["missing_fields"]:
            if not m["decisive"] and m["field"] not in {d["field"] for d in dl} and m["field"] != "adviser.review":
                ikke_afg.setdefault(m["field"], {"field": m["field"], "description": m["description"],
                                                 "who_can_supply": m["who_can_supply"], "decisive": False})
    if not dl and not ikke_afg:
        return {"outcome": "begraenset_relevans", "points": ["Ingen kort har manglende oplysninger."]}
    ids = sorted({c for d in dl for c in d["card_ids"]})
    return {"outcome": "allerede_identificeret", "existing_card_ids": ids,
            "points": [f"{len(dl)} afgørende {'mangel' if len(dl) == 1 else 'mangler'} og {len(ikke_afg)} øvrige."],
            "missing": [{"field": d["field"], "description": d["description"], "who_can_supply": d["who_can_supply"],
                         "decisive": True} for d in dl] + list(ikke_afg.values())}


def h_historik(kx: Kontekst, f: dict) -> dict:
    """Mødehistorik (A-055, opfundet til demo): seneste møde, uløste opgaver og nedtonede punkter."""
    mh = kx.po.get("meeting_history") or {}
    sidst = mh.get("last_meeting")
    if not sidst:
        return {"outcome": "begraenset_relevans", "history_summary": "Der er ingen tidligere møder registreret.",
                "points": ["Der er ingen tidligere møder registreret på kunden."]}
    pts = [f"Seneste møde {_dmy(sidst['date'])} ({sidst['days_before']} dage siden, {sidst['kind'].lower()}). "
           f"{sidst['summary']}"]
    aabne = mh.get("unresolved_tasks") or []
    for t in aabne:
        pts.append(f"Uløst opgave fra mødet {_dmy(t['meeting_date'])}: {t['text']} "
                   f"(ansvarlig: {'kunden' if t['owner'] == 'customer' else 'banken'}).")
    if not aabne:
        pts.append("Der er ingen uløste opgaver fra tidligere møder.")
    ned = [e["card_id"] for e in mh.get("effects", []) if e["effect"] == "demoted"]
    loft = [e["card_id"] for e in mh.get("effects", []) if e["effect"] == "lifted"]
    if ned:
        pts.append(f"{len(ned)} punkt{'er' if len(ned) != 1 else ''} er nedtonet på listen, fordi "
                   f"{'de' if len(ned) != 1 else 'det'} blev drøftet for nylig.")
    for m in (mh.get("meetings") or [])[1:3]:
        pts.append(f"Tidligere møde {_dmy(m['date'])}: {m['summary']}")
    emner = " og ".join(e.lower() for e in sidst.get("topics_da") or []) or "ikke angivet"
    kort = (f"Seneste møde var {_dmy(sidst['date'])} ({sidst['days_before']} dage siden) om {emner}. "
            + (f"{len(aabne)} opgave{'r' if len(aabne) != 1 else ''} fra tidligere møder er ikke løst."
               if aabne else "Der er ingen uløste opgaver."))
    return {"outcome": "allerede_identificeret", "existing_card_ids": loft + ned, "points": pts,
            "history_summary": kort}


def h_overset(kx: Kontekst, f: dict) -> dict:
    vigtige = [it for it in kx.items if not it["default_selected"] and
               (it["section"] == "handle_first" or it["customer_value_class"] in ("K1", "K2")
                or it["card"].get("observation_kind") in ("legal_requirement", "deadline", "conflict"))]
    tilbage = [x for x in kx.po["quality_log"] if x["action"] == "tilbageholdt"]
    daekket = set().union(*(moedeindgang.kort_emner(it["card"]) for it in kx.items)) if kx.items else set()
    uden = [moedeindgang.LABEL[e] for e in ("housing", "budget", "investment", "pension", "tax") if e not in daekket]
    pts = []
    if vigtige:
        pts.append(f"{len(vigtige)} punkt{'er' if len(vigtige) != 1 else ''} med risiko, lovkrav eller direkte relation "
                   "er ikke foreslået til mødematerialet.")
    if tilbage:
        pts.append(f"Kvalitetsporten har tilbageholdt {len(tilbage)} kort (fx tal uden kilde eller forbudt formulering).")
    if uden:
        pts.append("Ingen fund inden for: " + ", ".join(uden) + ".")
    pts.append("Alle fagagenter er kørt på sagen. Assistenten finder ingen nye punkter ud over listen.")
    return {"outcome": "allerede_identificeret", "existing_card_ids": [it["card"]["card_id"] for it in vigtige],
            "points": pts}


def h_emne(kx: Kontekst, f: dict) -> dict:
    emner = set(f.get("topics") or [])
    if not emner:
        return h_uden_for_emne(kx, f)
    rel = [it for it in kx.items if _har_emne(it["card"], emner)]
    navne = ", ".join(moedeindgang.LABEL[e] for e in sorted(emner))
    if rel:
        return {"outcome": "allerede_identificeret", "existing_card_ids": [it["card"]["card_id"] for it in rel],
                "points": [f"{len(rel)} punkt{'er' if len(rel) != 1 else ''} inden for {navne} er på listen."]}
    return {"outcome": "begraenset_relevans", "points": [f"Fagagenterne har ingen fund inden for {navne} i sagen."]}


HANDLERS = {"uden_for_anbefaling": h_uden_for_anbefaling, "gaeld_foer_investering": h_gaeld, "bilkoeb": h_bilkoeb,
            "produkt_ask": h_ask, "skat": h_skat, "manglende_oplysninger": h_mangler, "overset": h_overset,
            "uden_for_emne": h_uden_for_emne, "emne": h_emne,
            "historik": h_historik}
EMNE_AGENT = {"housing": "housing", "budget": "budget", "investment": "investment", "pension": "pension", "tax": "tax"}


# ------------------------------------------------------------------------------------------------ indgang
def spoerg(sag: dict, spoergsmaal: str, po: dict | None = None, model: Sprogmodel | None = None,
           kx: Kontekst | None = None) -> dict:
    kat = katalog()
    model = model or SimuleretSprogmodel(kat)
    vagt = Vagt(kat)
    kx = kx or Kontekst(sag, po)
    trace = []
    if hasattr(model, "spor"):
        model.spor = []

    # 1. hensigt
    f = model.fortolk(spoergsmaal, {"meeting": kx.po["meeting"], "case": kx.po["case"]})
    fejl = vagt.tjek_fortolkning(f)
    if fejl:   # afvist fortolkning → simuleret model som sikker reserve
        trace.append({"step": "vagt.fortolkning", "status": "afvist", "reasons": fejl})
        if getattr(model, "spor", None):
            model.spor[0] = model.spor[0] | {"source": "simuleret", "reason": "vagt: " + "; ".join(fejl)}
        f = SimuleretSprogmodel(kat).fortolk(spoergsmaal, {})
    intent = next((i for i in kat["intents"] if i["id"] == f["intent"]), kat["fallback"])
    trace.append({"step": "1 hensigt", "intent": f["intent"], "matched_terms": f.get("matched_terms", [])})

    # 2. mødeønsket
    q = moedeindgang.fortolk(spoergsmaal)
    q_emner = set(intent.get("topics") or f.get("topics") or q["direct_topics"])
    m_direct, m_derived = set(kx.moede["direct_topics"]), set(kx.moede["derived_topics"])
    relation = ("direkte" if q_emner & m_direct else "afledt" if q_emner & m_derived else
                "hele sagen" if f["intent"] in ("manglende_oplysninger", "overset") else "ingen")
    trace.append({"step": "2 mødeønske", "question_topics": sorted(q_emner), "relation": relation})

    # 3. fagagenter
    agenter = list(intent.get("agents") or [EMNE_AGENT[e] for e in sorted(q_emner) if e in EMNE_AGENT])
    trace.append({"step": "3 fagagenter", "agents": agenter})

    # 4–7. analyser, dokumentation, prioritering og dublettjek (i handleren)
    r = HANDLERS.get(f["intent"], h_emne)(kx, f)
    trace.append({"step": "4 analyser", "source": "agentkæden (samba_pipeline) og samba_motor",
                  "pipeline_hash": kx.po["content_hash"]})
    trace.append({"step": "5 dokumentation", "info_ids": r.get("documentation", [])})
    if r.get("proposed_item"):
        it = r["proposed_item"]
        trace.append({"step": "6 prioritering", "section": it["section"], "rank": it["rank"],
                      "customer_value_class": it["customer_value_class"]})
    else:
        trace.append({"step": "6 prioritering", "status": "intet nyt kort"})
    trace.append({"step": "7 dublettjek", "existing": len(r.get("existing_card_ids", []))})

    # Ingen ændring af kundeoplysninger (kontrol)
    uaendret = kx.k.kilde == [x for x in kx.info_foer if x.get("record_type", "information") == "information"]

    out = {
        "format": FORMAT, "version": VERSION, "fictional": True, "simulated": bool(getattr(model, "simuleret", True)),
        "language_model": model.navn, "case_id": kx.case_id, "question": spoergsmaal,
        "intent": {"id": f["intent"], "label": intent["label"], "matched_terms": f.get("matched_terms", []),
                   "parameters": f.get("parameters", {})},
        "meeting_relation": {"relation": relation, "meeting_request": kx.po["meeting"]["request_text"],
                             "question_topics_da": [moedeindgang.LABEL[e] for e in sorted(q_emner) if e in moedeindgang.LABEL]},
        "agents_consulted": [{"agent": a, "label": kat["agent_labels"].get(a, a)} for a in agenter],
        "outcome": r["outcome"], "outcome_da": kat["outcomes"][r["outcome"]],
        "points": r.get("points", []),
        "existing_card_ids": r.get("existing_card_ids", []),
        "proposed_item": r.get("proposed_item"),
        "missing": r.get("missing", []),
        **({"history_summary": r["history_summary"]} if r.get("history_summary") else {}),
        "calc_ids": r.get("calc_ids", []),
        "quality_log": r.get("quality_log", []),
    }
    # 8. formulering (sprogmodel) + vagt
    tekst = model.formuler(out)
    tfejl = vagt.tjek_tekst(tekst, {k_: v for k_, v in out.items() if k_ != "question"}
                           | {"n_existing": len(out["existing_card_ids"])})
    if tfejl:
        trace.append({"step": "vagt.tekst", "status": "afvist", "reasons": tfejl})
        tekst = SimuleretSprogmodel(kat).formuler(out)
    out["summary"] = tekst
    kald = list(getattr(model, "spor", []))
    if tfejl and kald:
        kald[-1] = kald[-1] | {"source": "simuleret", "reason": "vagt: " + "; ".join(tfejl)}
    if kald:   # hvilken model skrev hvad (rigtig model, cache-mangel eller vagtens reserve)
        out["language_model_calls"] = kald
        out["summary_source"] = kald[-1]["source"]
        if kald[-1]["source"] != "claude":   # sammenfatningen kom fra skabelonen: sig det ærligt
            out["simulated"] = True
            out["language_model"] = SimuleretSprogmodel.navn
    trace.append({"step": "8 svar", "outcome": r["outcome"]})
    out["guardrails"] = [
        {"check": "Kundeoplysninger uændrede", "ok": uaendret},
        {"check": "Udfald valgt af regler, ikke af sprogmodellen", "ok": True},
        {"check": "Tal fra motor eller dokumenterede oplysninger", "ok": not tfejl},
        {"check": "Nye kort gennem kvalitetsport og prioriteringsmotor", "ok": r.get("proposed_item") is None
         or r["proposed_item"]["card"]["card_id"] not in {x["card_id"] for x in r.get("quality_log", [])
                                                         if x["action"] == "tilbageholdt"}},
    ]
    out["trace"] = trace
    return out


def json_dump(o) -> str:
    return json.dumps(o, ensure_ascii=False, indent=1, default=str)
