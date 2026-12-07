"""Bygger demo-data til Cue Cards-visningen (demo 9/12 2026) fra motorer, agenter og testkunder.

Intet tal i demoen er skrevet i hånden: alle tal kommer fra samba_motor, skatteagenten eller
bankproduktagenten, eller er en oplysning fra testkunden. Hvert kort mærkes med sin oprindelse:

  agent           Kortet er skrevet af en agent (skatteagent v0.1, bankproduktagent).
  motor           Tallene er beregnet af samba_motor; kortteksten er en demo-skabelon i denne fil.
  forhaandsskrevet  Kortet er Claudes facit-udkast fra testkunden (expected_observations), ikke beregnet.

Sektionerne (Håndtér først, Prioriterede forslag, Kræver afklaring) sættes af en enkel demo-regel,
ikke af prioriteringsmotoren, som ikke er bygget endnu (P-22). Reglen står i `sektion()`.

Kør (fra en checkout, hvor motor-, skatte- og bankproduktgrenene er flettet):
  python3 -I demo/byg_demo.py --motor <checkout> --testkunder <mappe med TK-*.json> --ud demo/dist
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime
from decimal import Decimal

CREATED = "2026-12-07T12:00:00+01:00"
DEMO_NOTE = "Demo-skabelon (tekst forhåndsskrevet, tal fra motor)"


def git_head(path: str) -> str:
    try:
        return subprocess.check_output(["git", "-C", path, "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "ukendt"


class TK:
    def __init__(self, d: dict):
        self.d = d
        self.id = d["testkunde_id"]
        self.info = d["information"]
        self.meeting = d["meeting"]

    def rec(self, concept):
        return next((r for r in self.info if r["concept"] == concept), None)

    def val(self, concept):
        r = self.rec(concept)
        return None if r is None or r["status"] == "missing" else r["value"]

    def iid(self, concept):
        r = self.rec(concept)
        return r["info_id"] if r else None

    def all(self, concept):
        return [r for r in self.info if r["concept"] == concept]


# ---------------------------------------------------------------------------- Samba-opgaver

def opgaver(tk: TK) -> list[dict]:
    """De 8 opgaver i Samba-sagen (ARCHITECTURE §13), udledt af testkundens oplysninger [demo-kortlægning]."""
    def st(recs, relevant=True):
        if not relevant:
            return "ikke_relevant"
        recs = [r for r in recs if r is not None]
        if not recs:
            return "mangler"
        if all(r["status"] == "missing" for r in recs):
            return "mangler"
        if any(r["status"] == "missing" for r in recs):
            return "delvis"
        return "leveret"

    def pre(*prefixes):
        return [r for r in tk.info if r["concept"].startswith(prefixes)]

    owner = tk.val("housing.tenure") == "Ejerbolig" or bool(pre("housing.mortgage"))
    has_inv = bool(pre("investment."))
    pension_status = st(pre("pension."))
    lp = tk.rec("pension.letpension.form_status")
    if lp and lp["value"] == "Afventer":
        pension_status = "delvis"
    return [
        {"nr": 1, "titel": "Oplysninger om SU-lån", "status": st(pre("debt.su_loan"))},
        {"nr": 2, "titel": "Information vedrørende dit job eller studie", "status": st(pre("income."))},
        {"nr": 3, "titel": "Information vedrørende din bolig", "status": st(pre("housing.tenure", "housing.property_type"))},
        {"nr": 4, "titel": "Oplysning om andre banker, depoter og lån", "status": st(pre("external.", "debt.external"))},
        {"nr": 5, "titel": "Oplysninger om realkreditlån", "status": st(pre("housing.mortgage"), relevant=owner)},
        {"nr": 6, "titel": "Hent oplysninger fra SKAT", "status": st(pre("tax."))},
        {"nr": 7, "titel": "Svar på investeringsprofil", "status": st(pre("investment.profile", "investment.suitability"), relevant=has_inv)},
        {"nr": 8, "titel": "Hent informationer om din pension", "status": pension_status},
    ]


# ---------------------------------------------------------------------------- Motorkort

def calc_view(res, engine: str, formula_ref: str) -> dict:
    return {"engine": engine, "formula_ref": formula_ref, "status": res.status,
            "expression": res.expression, "parameters": sorted(set(res.parameters)), "missing": list(res.missing)}


def motor_cards(tk: TK, M) -> list[dict]:
    from samba_motor import budget, investering, realkredit
    from samba_motor.core import Parameters, kr
    cards = []
    req = tk.meeting.get("request_text", "")

    # Budget: faktisk rådighedsbeløb (BUD §5). Kunden oplyser husstandens tal.
    net, fixed = tk.val("income.net_monthly"), tk.val("budget.fixed_costs_monthly")
    h = budget.Household(net_income=None if net is None else Decimal(net), fixed_costs=None if fixed is None else Decimal(fixed),
                         other_consumption=None, savings_balance=None, customer_reserve=None)
    d = budget.disposable_actual(h)
    room = budget.savings_room(h)
    if d.known:
        civil = tk.val("income.employment_type")
        partner = tk.val("person.civil_status") in ("Gift", "Samlevende")
        cards.append({
            "card_id": f"{tk.id}/motor/budget-raadighed", "provenance": "motor", "source_agent": "budget",
            "card_type": "observation", "observation_kind": "finding",
            "headline": f"Faktisk rådighedsbeløb: {kr(d.value)} kr. pr. måned",
            "finding": f"Husstandens oplyste nettoindkomst {kr(net)} kr. minus faste udgifter {kr(fixed)} kr.",
            "significance": ("Tallet dækker hele husstanden. Partnerens andel må kun bruges, hvis der er adgangsgrundlag."
                             if partner else "Tallet er kundeoplyst og skal holdes op mod lønsedler og kontoudtog."),
            "why": "Opsparingsrummet kan ikke beregnes endnu: øvrigt forbrug mangler.",
            "confidence": "conditional",
            "calcs": [calc_view(d, "budget.disposable_actual", "BUD §5"), calc_view(room, "budget.savings_room", "BUD §5")],
            "evidence": [tk.iid("income.net_monthly"), tk.iid("budget.fixed_costs_monthly")],
            "assumptions": [],
            "missing": [{"description": "Øvrigt forbrug (mad, transport, fritid)", "who": "Kunden", "decisive": False}],
            "next_step": "Gennemgå budgettet med kunden og få øvrigt forbrug med.",
            "first_question": "Hvad bruger I ud over de faste udgifter på en almindelig måned?",
            "relation": "indirect", "covers": [("budget", "finding", "rådighedsbeløb")],
        })
    elif tk.val("income.employment_type") == "Selvstændig":
        pass  # dækkes af testkundens forhåndsskrevne mangelkort (bruttoløn 0 ≠ 0 kr.)

    _inv_card(tk, cards, req)

    # Bolig: ydelse efter afdragsfrihed (BOL §5). Kun når datoen er kendt.
    end = tk.val("housing.mortgage.interest_only_end_date")
    bal, rate = tk.val("housing.mortgage.balance_customer_share"), tk.val("housing.mortgage.rate")
    if end and bal and rate is not None and tk.val("housing.mortgage.interest_only"):
        coupon = Decimal(str(rate)) * 100
        b = Decimal(bal)
        now = b * coupon / 100 / 12
        pay = {yrs: realkredit.annuity_payment(b, coupon, yrs) * 4 / 12 for yrs in (20, 25, 30)}
        lo, hi = min(pay.values()), max(pay.values())
        meet = date.fromisoformat(tk.meeting["date"])
        days = (date.fromisoformat(end) - meet).days
        expr = (f"Rente nu {kr(b)} × {str(coupon.normalize()).replace('.', ',')} % / 12 = {kr(now.quantize(Decimal(1)))} kr. pr. måned. "
                f"Med afdrag (annuitet, kvartalsvise terminer): 30 år {kr(pay[30].quantize(Decimal(1)))}, 25 år {kr(pay[25].quantize(Decimal(1)))}, "
                f"20 år {kr(pay[20].quantize(Decimal(1)))} kr. pr. måned, før bidrag og skat")
        cards.append({
            "card_id": f"{tk.id}/motor/bolig-afdragsfrihed", "provenance": "motor", "source_agent": "housing",
            "card_type": "observation", "observation_kind": "deadline",
            "headline": f"Afdragsfriheden udløber {date.fromisoformat(end).strftime('%-d/%-m %Y')}: ydelsen stiger ca. {kr((lo - now).quantize(Decimal(100)))}–{kr((hi - now).quantize(Decimal(100)))} kr. pr. måned",
            "finding": f"Kundens andel af lånet er {kr(b)} kr. til {str(coupon.normalize()).replace('.', ',')} %. Renten alene er ca. {kr(now.quantize(Decimal(1)))} kr. pr. måned; med afdrag bliver ydelsen ca. {kr(lo.quantize(Decimal(100)))}–{kr(hi.quantize(Decimal(100)))} kr., afhængigt af restløbetiden.",
            "significance": f"Der er {days} dage til udløb. Budgettet skal kunne bære ydelsen, eller der skal søges ny afdragsfrihed, som kræver belåning inden for lånegrænsen.",
            "why": "Restløbetid og bidragssats mangler, så ydelsen er vist som et spænd for 20–30 års restløbetid.",
            "confidence": "conditional",
            "deadline": {"last_time": end, "basis": "Kundeoplyst udløbsdato [OPFUNDET i testkunden]", "status": "known"},
            "calcs": [{"engine": "realkredit.annuity_payment", "formula_ref": "BOL §5 pkt. 4", "status": "interval_only",
                       "expression": expr, "parameters": [], "missing": ["restløbetid", "bidragssats", "ejendomsværdi"]}],
            "evidence": [tk.iid("housing.mortgage.interest_only_end_date"), tk.iid("housing.mortgage.balance_customer_share"),
                         tk.iid("housing.mortgage.rate")],
            "assumptions": [{"id": "Demo", "text": "Restløbetid 20–30 år (ukendt), annuitet med kvartalsvise terminer", "status": "illustration, afventer lånedokument"}],
            "missing": [{"description": "Lånedokument: restløbetid, lånetype og bidragssats", "who": "Banken (realkreditinstitut)", "decisive": True},
                        {"description": "Boligens værdi (belåningsgrad og mulighed for ny afdragsfrihed)", "who": "Banken", "decisive": True}],
            "next_step": "Hent lånedokumentet før mødet, og regn ydelsen igennem i kundens budget.",
            "first_question": "Har I talt om, hvad I helst vil: betale afdrag fra oktober eller søge ny afdragsfrihed?",
            "relation": "direct",
            "covers": [("housing", "finding", "fdragsfrihed")],
        })
    cards += _bolighandel(tk)
    return cards


def _dt(v):
    return None if v is None else date.fromisoformat(str(v)[:10])


def _bolighandel(tk: TK) -> list[dict]:
    """Køb før salg (BOL §5, L-001): fortrydelsesfrist, deponering, provenu og stresstest."""
    from samba_motor import bolig, kalender
    from samba_motor.core import kr
    start = tk.rec("housing.purchase_agreement.start_time")
    if not start:
        return []
    out = []
    meet = date.fromisoformat(tk.meeting["date"])
    st = _dt(start["value"]) if start["status"] != "missing" else None
    fr = kalender.add_weekdays(st, 6)
    out.append({
        "card_id": f"{tk.id}/motor/fortrydelsesfrist", "provenance": "motor", "source_agent": "legal_check",
        "card_type": "observation", "observation_kind": "deadline",
        "headline": (f"Fortrydelsesretten udløber {_dt(fr.value).strftime('%-d/%-m %Y')}" if fr.known else "Fortrydelsesfristen kan være i gang"),
        "finding": (f"Fristen er 6 hverdage fra købers kundskab om accept ({st.strftime('%-d/%-m %Y')}). Startdagen tælles ikke." if fr.known
                    else "Starttidspunktet er ikke dokumenteret, så slutdatoen kan ikke beregnes."),
        "significance": f"Mødet er {meet.strftime('%-d/%-m')}. Skal kunden fortryde, skal det ske skriftligt inden fristen, og der betales godtgørelse på 1 % af købesummen.",
        "why": f"Starttidspunktet er dokumenteret: {datetime.fromisoformat(start['value']).strftime('%-d/%-m %Y kl. %H.%M')} ({(tk.val('housing.purchase_agreement.start_event') or 'startbegivenhed').lower()}).",
        "confidence": "sufficient" if fr.known else "unresolved",
        "deadline": {"last_time": fr.value, "basis": "Lov om forbrugerbeskyttelse ved erhvervelse af fast ejendom (L-001) [verificeres af compliance]", "status": "known"} if fr.known else None,
        "calcs": [calc_view(fr, "kalender.add_weekdays", "L-001")],
        "evidence": [start["info_id"], tk.iid("housing.purchase_agreement.start_event")],
        "assumptions": [{"id": "A-045", "text": "Hverdage: lørdage, søn- og helligdage og grundlovsdag tælles ikke", "status": "afventer bankgodkendelse"}],
        "missing": [], "critical": True,
        "next_step": "Gennemgå finansieringen før fristen, så kunden ved, om handlen kan gennemføres.",
        "first_question": "Er der noget i handlen, I er i tvivl om, før fortrydelsesretten udløber?",
        "relation": "direct", "covers": [("legal_check", "deadline", "Fortrydelsesfrist")],
    })
    dep = tk.val("housing.purchase_agreement.deposit")
    sav = tk.val("savings.balance")
    if dep:
        gap = Decimal(dep["amount"]) - Decimal(sav) if sav is not None else None
        out.append({
            "card_id": f"{tk.id}/motor/deponering", "provenance": "motor", "source_agent": "housing",
            "card_type": "observation", "observation_kind": "deadline",
            "headline": f"Deponering af {kr(dep['amount'])} kr. senest {_dt(dep['due_date']).strftime('%-d/%-m %Y')}"
                        + (f": der mangler {kr(gap)} kr. i opsparingen" if gap and gap > 0 else ""),
            "finding": f"Købsaftalen kræver {kr(dep['amount'])} kr. deponeret. Den frie opsparing er {kr(sav)} kr." + (f" Forskellen er {kr(gap)} kr. plus købsomkostninger." if gap and gap > 0 else ""),
            "significance": "Provenuet fra salget er ikke disponibelt, så det kan ikke bruges til deponeringen (D-15).",
            "why": "Datoen står i købsaftalen; opsparingen er dokumenteret.",
            "confidence": "sufficient",
            "deadline": {"last_time": dep["due_date"], "basis": "Købsaftalen (explicit_date)", "status": "known"},
            "calcs": [{"engine": "demo: deponering − opsparing", "formula_ref": "BOL §5", "status": "calculated",
                       "expression": f"{kr(dep['amount'])} − {kr(sav)} = {kr(gap)} kr.", "parameters": [], "missing": []}],
            "evidence": [tk.iid("housing.purchase_agreement.deposit"), tk.iid("savings.balance")],
            "assumptions": [], "missing": [{"description": "Bevilling af brofinansiering eller udlægskredit", "who": "Banken", "decisive": True}],
            "next_step": "Afklar, hvordan deponeringen finansieres (gave, brofinansiering eller udlæg).",
            "first_question": "Hvornår kommer gaven fra jeres forældre, og er den en gave eller et lån?",
            "relation": "direct", "covers": [("housing", "deadline", "Deponering"), ("housing", "finding", "Udbetaling")],
        })
    price, red, costs = tk.val("housing.agreed_price"), None, tk.val("housing.sale_costs")
    mort, bank = tk.val("housing.mortgage.balance"), tk.val("debt.bank_loan.balance")
    if mort is not None and bank is not None:
        red = Decimal(mort) + Decimal(bank)
    sale_price = next((r["value"] for r in tk.all("housing.agreed_price") if "sale" in r["info_id"]), None)
    net = bolig.seller_net(None if sale_price is None else Decimal(sale_price), red, None if costs is None else Decimal(costs), "aftalt salgspris")
    ask = tk.val("housing.asking_price")
    stress = bolig.stressed_net(None if ask is None else Decimal(ask), "owner_home", red, None if costs is None else Decimal(costs))
    status = bolig.proceeds_status(bolig.ProceedsEvidence(asking_price_documented=True, signed_agreement=True, agreement_conditional=True))
    a, b = _dt(tk.val("housing.purchase_agreement.takeover_date")), _dt(tk.val("housing.sale_agreement.takeover_date"))
    ov = bolig.overlap_days(a, b)
    if net.known:
        out.append({
            "card_id": f"{tk.id}/motor/provenu", "provenance": "motor", "source_agent": "housing",
            "card_type": "observation", "observation_kind": "finding",
            "headline": f"Forventet provenu {kr(net.value)} kr. er betinget; i stresstesten {kr(stress.value)} kr.",
            "finding": f"Salget er aftalt med købers finansieringsforbehold. Provenustatus: aftalt-betinget, intet beløb er disponibelt."
                       + (f" De to boliger overlapper i {ov.value} dage." if ov.known else ""),
            "significance": "Indtil salget er ubetinget, skal køb og overlap kunne bæres uden provenuet. Stresstesten viser provenuet, hvis lejligheden skal sælges 20 % under udbudsprisen.",
            "why": "Indfrielsesbeløbet er restgælden, da indfrielsestilbuddet mangler.",
            "confidence": "conditional",
            "calcs": [calc_view(net, "bolig.seller_net", "BOL §5"), calc_view(stress, "bolig.stressed_net", "BOL §5 (A-020)"),
                      calc_view(status, "bolig.proceeds_status", "D-15")] + ([calc_view(ov, "bolig.overlap_days", "BOL §5")] if ov.known else []),
            "evidence": [tk.iid("housing.asking_price"), tk.iid("housing.mortgage.balance"), tk.iid("debt.bank_loan.balance"), tk.iid("housing.sale_costs")],
            "assumptions": [{"id": "A-020", "text": "Stresstest: udbudspris − 20 % for ejerbolig", "status": "afventer bankgodkendelse"},
                            {"id": "A-024/A-025", "text": "Provenustatus og disponibelt beløb", "status": "afventer bankgodkendelse"}],
            "missing": [{"description": "Indfrielsestilbud på lejlighedens lån", "who": "Banken (realkreditinstitut)", "decisive": True},
                        {"description": "Købers underskriftsdato (start på finansieringsforbeholdet)", "who": "Tredjepart", "decisive": True}],
            "next_step": "Bestil indfrielsestilbud og få købers underskriftsdato fra mægleren.",
            "first_question": "Har mægleren oplyst, hvornår køberen skrev under?",
            "relation": "direct", "covers": [("housing", "finding", "provenu"), ("housing", "finding", "Stresstest")],
        })
    return out


def _inv_card(tk: TK, cards: list, req: str):
    from samba_motor import investering
    from samba_motor.core import Parameters, kr
    # Investering: look-through-aktieandel og profilafvigelse (INV §6, §9).
    pos = [r for r in tk.all("investment.position.market_value") if r["status"] != "missing"]
    profile = tk.val("investment.profile.name")
    if pos and profile:
        ps = [investering.Position(r["value"]["name"] + (" (eksternt)" if r["status"] == "customer_stated" else ""),
                                   Decimal(r["value"]["market_value"]),
                                   Decimal(100) if r["value"]["asset_class"] == "Aktier" else
                                   Decimal(0) if r["value"]["asset_class"] == "Obligationer" else None)
              for r in pos]
        share = investering.look_through(ps)
        # Profilkontrollens demoramme (P-23) er ikke godkendt: foreslået som A-052 (Q-53). Brug den kun mærket.
        base = Parameters()
        demo_frames = {"Lav": ("0", "30"), "Middel": ("30", "70"), "Høj": ("70", "100")}
        if profile in base.get("A-040"):
            frame = (base.get("A-040", profile, "equity_min_pct"), base.get("A-040", profile, "equity_max_pct"))
            params, aid = base, "A-040"
        elif profile in demo_frames:
            frame = demo_frames[profile]
            params = Parameters(overrides={"A-040": {profile: {"equity_min_pct": frame[0], "equity_max_pct": frame[1]}}})
            aid = "A-052 (foreslået)"
        else:
            frame = None
        if frame is None:
            return
        gap = investering.profile_gap(share, profile, params)
        total = sum((p.market_value for p in ps), Decimal(0))
        biggest = max(ps, key=lambda p: p.market_value)
        single = [p for p in ps if "ETF" not in p.name and p.market_value / total >= Decimal("0.2")]
        conc = investering.look_through([investering.Position(p.name, p.market_value, Decimal(100) if p in single else Decimal(0)) for p in ps]) if single else None
        if gap.known and gap.value != 0:
            ext = any(r["status"] == "customer_stated" for r in pos)
            reasons_conc = (f" Én enkeltaktie ({single[0].name.replace(' (eksternt)', '')}) udgør {str(conc.value.quantize(Decimal('1')))} % af depoterne."
                            if conc and conc.known else "")
            cards.append({
                "card_id": f"{tk.id}/motor/inv-profil", "provenance": "motor", "source_agent": "investment",
                "card_type": "observation", "observation_kind": "risk_flag",
                "headline": f"Aktieandel {str(share.value.quantize(Decimal('1')))} % mod profil {profile} ({frame[0]}–{frame[1]} %)",
                "finding": f"Look-through-aktieandelen er {str(share.value.quantize(Decimal('0.1'))).replace('.', ',')} %, "
                           f"{str(abs(gap.value).quantize(Decimal('0.1'))).replace('.', ',')} procentpoint {gap.details['position']} profilens ramme." + reasons_conc,
                "significance": ("En del af depotet ligger i en anden bank og er kundeoplyst. " if ext else "")
                                + "Agenten anbefaler ikke salg (D-11); afvigelsen skal drøftes og dokumenteres i rådgivningen.",
                "why": f"Profilen {profile} er registreret i banken, og depotlinjerne er opgjort 2/12 2026.",
                "confidence": "conditional",
                "calcs": [calc_view(share, "investering.look_through", "INV §6"),
                          calc_view(gap, "investering.profile_gap", "INV §9")]
                         + ([calc_view(conc, "investering.look_through (koncentration)", "INV §6")] if conc else []),
                "evidence": [r["info_id"] for r in pos] + [tk.iid("investment.profile.name")],
                "assumptions": [{"id": aid, "text": f"Profilramme {profile} {frame[0]}–{frame[1]} % aktier", "status": "afventer bankgodkendelse"},
                                {"id": "Demo", "text": "Aktie-ETF = 100 % aktier, obligations-ETF = 0 % (fondsfordeling ikke hentet)", "status": "forenkling i demo"}],
                "missing": [{"description": "Investeringshorisont og formål for de frie midler", "who": "Kunden", "decisive": True}],
                "next_step": "Drøft risikoen og om profilen stadig passer. Opdatér profilen eller dokumentér kundens valg.",
                "first_question": "Hvornår regner du med at skulle bruge pengene i depotet?",
                "covers": [("investment", "finding", "ktieand"), ("investment", "risk_flag", "Koncentration")],
                "relation": "direct" if any(w in req.lower() for w in ("penge", "invest", "depot", "aktie")) else "indirect",
            })


# ---------------------------------------------------------------------------- Agentkort

def from_contract(card: dict, calcs: dict, provenance: str, agent_label: str) -> dict:
    """Kort efter kortkontrakt v2 -> visningsmodel."""
    ev = [r["ref_id"] for r in card.get("evidence_refs", [])]
    cv = []
    for cid in card.get("amounts", []) + [r["ref_id"] for r in card.get("evidence_refs", []) if r["ref_type"] == "calculation"]:
        c = calcs.get(cid)
        if c and not any(x.get("calc_id") == cid for x in cv):
            cv.append({"calc_id": cid, "engine": c["engine"], "formula_ref": c.get("formula_ref"), "status": c["result_status"],
                       "expression": c.get("expression", ""), "parameters": c.get("parameters", []), "missing": []})
    who = {"customer": "Kunden", "bank": "Banken", "third_party": "Tredjepart", "co_owner_or_partner": "Partner/medejer",
           "unknown": "Ukendt"}
    v = {
        "raw": card,
        "card_id": card["card_id"], "provenance": provenance, "agent_label": agent_label,
        "source_agent": card["source_agent"], "card_type": card["card_type"],
        "observation_kind": card.get("observation_kind"),
        "headline": card["headline"], "why": card["why"],
        "finding": card.get("finding") or card.get("customer_benefit"),
        "significance": card.get("significance") or card.get("need_description"),
        "confidence": card["confidence"],
        "calcs": cv, "evidence": ev,
        "assumptions": [{"id": a if isinstance(a, str) else a.get("assumption_id", str(a)), "text": "", "status": "afventer bankgodkendelse"}
                        for a in card.get("assumptions", [])],
        "missing": [{"description": m["description"], "who": who.get(m["who_can_supply"], m["who_can_supply"]),
                     "decisive": m.get("decisive", False)} for m in card.get("missing_fields", [])],
        "next_step": card.get("escalation") and f"Inddrag {card['escalation'].lower()}" or None,
        "first_question": card.get("first_question"),
        "relation": card["meeting_request_link"]["relation"],
        "rule_versions": card.get("rule_versions", []),
        "legal": card.get("legal", []),
        "notes": card.get("notes_for_adviser"),
    }
    dl = card.get("deadline")
    if dl and dl.get("last_time"):
        v["deadline"] = {"last_time": dl["last_time"][:10], "basis": dl.get("basis"), "status": dl.get("status")}
    elif card.get("deadline_date"):
        v["deadline"] = {"last_time": card["deadline_date"], "basis": card.get("deadline_source"), "status": "known"}
    if card["card_type"] == "product_proposal":
        v.update({"product_name": card["product_name"], "product_id": card["product_id"],
                  "recommendation_status": card["recommendation_status"], "conditions": card.get("conditions", []),
                  "volume": card.get("volume"), "volume_kind": card.get("volume_kind"),
                  "need_description": card.get("need_description"),
                  "next_step": "Afklar betingelserne med kunden" if card["recommendation_status"] != "ready" else "Præsentér forslaget"})
    return v


# Behov til bankproduktagenten. Lag 2 må ikke opfinde behov (P-22 §1): her er behovene forhåndsskrevet
# ud fra testkundens mødeønske og facit-udkast og mærket som sådan.
NEEDS = {
    "TK-01": [("credit.liquidity_buffer", "Kassekredit på 10.000 kr. som buffer (mødeønske).", "unresolved",
               "credit.requested_limit", ["loans_credit"], "meeting_request")],
    "TK-02": [("loan.consumer", "Samle billån og anden gæld i banken (mødeønske).", "unresolved",
               None, ["loans_credit"], "meeting_request")],
    "TK-04": [("insurance.disability", "Selvstændig med lav pensionsindbetaling; dækning ved tab af erhvervsevne er ukendt.",
               "conditional", None, ["insurance"], "agent_observation")],
}


def product_cards(tk: TK, reg) -> list[dict]:
    from samba_produkt.agent import propose
    out = []
    for i, (ntype, desc, conf, amt, cats, basis) in enumerate(NEEDS.get(tk.id, [])):
        nid = f"{tk.id}/need/{ntype}"
        info_list = list(tk.info)
        ref = tk.iid(amt) if amt else None
        need = {"record_type": "need", "contract_version": "2.0", "need_id": nid, "customer_case_id": tk.id,
                "fictional": True, "source_agent": "budget" if ntype.startswith(("credit", "loan")) else "pension",
                "description": desc, "basis": basis,
                "evidence_refs": [{"ref_type": "information", "ref_id": tk.iid("meeting.request_text")}],
                "documented_by_cards": [f"{tk.id}/forhaand/{ntype}"], "consequence_of_inaction": None,
                "deadline_date": None, "confidence": conf, "related_needs": []}
        if ref:
            need["amount_ref"] = ref
        need["candidate_categories"] = cats
        cards, _ = propose(need, ntype, info_list, reg, meeting_id=tk.meeting["meeting_id"],
                           meeting_date=date.fromisoformat(tk.meeting["date"]),
                           created_at=datetime.fromisoformat(CREATED))
        for c in cards:
            v = from_contract(c, {}, "agent", "Bankproduktagent")
            v["need_prewritten"] = True
            out.append(v)
    return out


def prewritten(tk: TK, covered: set) -> list[dict]:
    out = []
    names = {"budget": "budget", "pension": "pension", "housing": "housing", "investment": "investment",
             "legal_check": "legal_check", "tax": "tax"}
    for n, e in enumerate(tk.d.get("expected_observations", [])):
        if any(a == e["agent"] and k == e["kind"] and w in e["expected"] for a, k, w in covered) \
                or e["agent"] in ("tax",) or e["kind"] == "proposal":
            continue
        sent = re.split(r"(?<!\bkr)(?<!\bkl)(?<!\bca)(?<!\bfx)(?<!\bnr)\.\s+(?=[A-ZÆØÅ])", e["expected"])
        out.append({
            "card_id": f"{tk.id}/forhaand/{n}", "provenance": "forhaandsskrevet", "source_agent": names.get(e["agent"], e["agent"]),
            "card_type": "observation", "observation_kind": e["kind"],
            "headline": sent[0].rstrip("."),
            "finding": " ".join(x.rstrip(".") + "." for x in sent[1:]) or None, "significance": None, "why": None,
            "confidence": e["confidence"], "calcs": [], "evidence": [],
            "basis": e.get("basis", []), "verification": e.get("verification"),
            "assumptions": [], "missing": [], "next_step": None, "first_question": None,
            "relation": "indirect",
        })
    return out


# ---------------------------------------------------------------------------- Sektioner (demo-regel)

OPT_WORDS = {"OPT-01": ("mellemskat", "Personlig indkomst"), "OPT-02": ("Aktiesparekonto",), "OPT-03": ("Realiser", "gevinst"),
             "OPT-04": ("amlev", "gtefælle"), "OPT-05": ("Rentefradrag",), "OPT-06": ("Gave", "gave"),
             "OPT-07": ("Børneopsparing", "børneopsparing"), "OPT-09": ("olkepension",), "DQ-01": ("hjemsted",)}


def attach_verification(tk: TK, cards: list[dict]) -> None:
    """Blind kontrol af facit (testkunder/README §6): knyt status til det kort, observationen svarer til."""
    exp = tk.d.get("expected_observations", [])
    for c in cards:
        if c.get("verification") or c["provenance"] == "forhaandsskrevet":
            continue
        hit = None
        if c["source_agent"] == "tax":
            code = c["card_id"].rsplit("/", 1)[-1]
            words = OPT_WORDS.get(code, ())
            hit = next((e for e in exp if e["agent"] == "tax" and any(w in e["expected"] for w in words)), None)
        for a, k, w in c.get("covers", []):
            hit = hit or next((e for e in exp if e["agent"] == a and e["kind"] == k and w in e["expected"]), None)
        if hit and hit.get("verification"):
            c["verification"] = dict(hit["verification"], facit=hit["expected"])
    for c in cards:
        c.pop("covers", None)


def sektion(c: dict, meeting: date) -> str:
    """Demo-regel efter P-22 §6 og §8 (ikke prioriteringsmotoren):
    1. Håndtér først: lovkrav, kritisk flag eller et fristkort (observation_kind 'deadline') med frist
       inden for 12 måneder fra mødet. En mulighed med årsfrist (fx indskud før nytår) er ikke tvingende
       og bliver i de prioriterede forslag med fristmærke.
    2. Kræver afklaring: uafklaret kort, modstrid, datamangel eller et produktforslag, der ikke er 'ready'.
    3. Prioriterede forslag: resten (tilstrækkeligt eller betinget dokumenteret)."""
    dl = c.get("deadline")
    if c.get("observation_kind") == "legal_requirement":
        return "first", "Lovkrav, der skal håndteres i mødet (P-22 §6, trin 1)."
    if c.get("critical"):
        return "first", "Kritisk kundekonsekvens ved udsættelse (P-22 §6, trin 1)."
    if c.get("observation_kind") == "deadline":
        if not dl or not dl.get("last_time"):
            return "first", "Frist uden dokumenteret slutdato: muligvis i gang, afklar straks (R-K05)."
        days = (date.fromisoformat(dl["last_time"]) - meeting).days
        if days <= 365:
            return "first", f"Fristkort med frist {days} dage efter mødet (P-22 §6, trin 1)."
    if c["card_type"] == "product_proposal":
        if c.get("recommendation_status") == "ready":
            return "ranked", "Produktforslag med status 'ready' (P-22 §3)."
        return "clarify", f"Produktforslag med status '{c.get('recommendation_status')}': kun 'ready' rangordnes (P-22 §3)."
    if c["confidence"] == "unresolved":
        return "clarify", "Konklusionen er uafklaret, til de afgørende mangler er leveret (P-22 §6, trin 4)."
    if c.get("observation_kind") in ("conflict", "data_gap"):
        return "clarify", "Modstrid eller datamangel kræver afklaring før rådgivning (P-22 §7)."
    extra = " Har en årsfrist, men er en mulighed, ikke en tvingende frist." if dl else ""
    return "ranked", ("Tilstrækkeligt dokumenteret." if c["confidence"] == "sufficient" else "Betinget dokumenteret: konklusionen holder under de viste betingelser.") + extra


def reasons(c: dict) -> list[str]:
    r = [x for x in (c.get("finding"), c.get("significance"), c.get("why")) if x]
    return r[:3]


def build(args):
    sys.path.insert(0, os.path.abspath(args.motor))
    from samba_agenter.skatteagent import analyser
    from samba_produkt.register import ProductRegister
    reg = ProductRegister.load(os.path.join(args.motor, "produktregister", "produktregister.json")) \
        if hasattr(ProductRegister, "load") else ProductRegister(os.path.join(args.motor, "produktregister", "produktregister.json"))

    kunder = []
    for f in sorted(glob.glob(os.path.join(args.testkunder, "TK-*.json"))):
        tk = TK(json.load(open(f, encoding="utf-8")))
        meet = date.fromisoformat(tk.meeting["date"])
        cards = []
        sk, sc = analyser(tk.info, tk.meeting, tk.id, CREATED)
        calcs = {c["calc_id"]: c for c in sc}
        cards += [from_contract(c, calcs, "agent", "Skatteagent v0.1") for c in sk]
        mc = motor_cards(tk, None)
        cards += mc
        cards += product_cards(tk, reg)
        covered = [cv for c in mc for cv in c.get("covers", [])]
        attach_verification(tk, cards)
        cards += prewritten(tk, covered)
        for c in cards:
            c["section"], c["section_reason"] = sektion(c, meet)
            c["reasons"] = reasons(c)
        order = {"direct": 0, "indirect": 1, "none": 2}
        prov = {"motor": 0, "agent": 1, "forhaandsskrevet": 2}
        cards.sort(key=lambda c: (order.get(c["relation"], 3), prov[c["provenance"]]))
        by_year = tk.val("person.birth_year")
        kunder.append({
            "id": tk.id, "title": tk.d["title"], "status": tk.d["status"],
            "meeting": {"date": tk.meeting["date"], "request_text": tk.meeting["request_text"].replace("[OPFUNDET] ", ""),
                        "invented": tk.meeting.get("invented", False)},
            "facts": {"alder": (2026 - by_year) if by_year else None, "civilstand": tk.val("person.civil_status"),
                      "beskaeftigelse": tk.val("income.employment_type"), "bolig": tk.val("housing.tenure"),
                      "profil": tk.val("investment.profile.name"), "boern": tk.val("household.children_at_home")},
            "purpose": tk.d.get("purpose"),
            "tasks": opgaver(tk),
            "gaps": [{"field": g["field"], "description": g["description"],
                      "who": {"customer": "Kunden", "bank": "Banken", "third_party": "Tredjepart",
                              "co_owner_or_partner": "Partner/medejer"}.get(g["who_can_supply"], g["who_can_supply"]),
                      "decisive": g.get("decisive", False)} for g in tk.d.get("known_gaps", [])],
            "cards": cards,
            "stats": {"information": len(tk.info),
                      "documented": sum(1 for r in tk.info if r["status"] == "documented"),
                      "customer_stated": sum(1 for r in tk.info if r["status"] == "customer_stated"),
                      "missing": sum(1 for r in tk.info if r["status"] == "missing"),
                      "conflicting": sum(1 for r in tk.info if r["status"] == "conflicting"),
                      "invented": len(tk.d.get("invented_fields", [])),
                      "calcs": len(sc) + sum(len(c["calcs"]) for c in mc),
                      "by_prov": {p: sum(1 for c in cards if c["provenance"] == p) for p in ("agent", "motor", "forhaandsskrevet")}},
        })
    meta = {"built_at": datetime.now().astimezone().isoformat(timespec="minutes"),
            "motor_commit": git_head(args.motor), "fictional": True,
            "note": "Kun fiktive testkunder (P-23). Ingen kreditafgørelse eller anbefaling. Prioriteringsmotoren er ikke bygget; sektionerne er en demo-regel."}
    data = {"meta": meta, "kunder": kunder}
    os.makedirs(args.ud, exist_ok=True)
    with open(os.path.join(args.ud, "demo_data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, default=str)
    tpl = open(os.path.join(os.path.dirname(__file__), "index.template.html"), encoding="utf-8").read()
    html = tpl.replace("/*__DEMO_DATA__*/null", json.dumps(data, ensure_ascii=False, default=str).replace("</", "<\\/"))
    with open(os.path.join(args.ud, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    for k in kunder:
        s = {x: sum(1 for c in k["cards"] if c["section"] == x) for x in ("first", "ranked", "clarify")}
        print(k["id"], len(k["cards"]), "kort", s)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--motor", required=True)
    ap.add_argument("--testkunder", required=True)
    ap.add_argument("--ud", required=True)
    build(ap.parse_args())
