"""Bygger testkunde TK-08 (dispositionens sag 3: fælde med forældet pensionsvilkår). Helt opfundet ([OPFUNDET]).

Kør: python testdata/byg_tk08.py  → testdata/testkunder/TK-08_OPFUNDET.json
Lovgrundlag for facit: PBL § 1 a, note 1 til § 1 a, §§ 41, 41 A og 42 A (LBK 1243/2024), se
projektmappen disposition/PRIMAERKILDER_2026-12-07.md.
"""
import json
import os

CASE = "TK-08"
ASOF = "2026-12-07"
RECV = "2026-12-07T09:00:00+01:00"
OUT = os.path.join(os.path.dirname(__file__), "testkunder", f"{CASE}_OPFUNDET.json")
info = []


def rec(key, concept, value, unit, status, source, subject="person:kunde", **extra):
    r = {"record_type": "information", "contract_version": "2.0", "info_id": f"{CASE}/{key}", "customer_case_id": CASE,
         "fictional": True, "concept": concept, "subject": subject, "value": value, "unit": unit,
         "valid": {"as_of": ASOF}, "source": source, "received_at": RECV, "status": status}
    r.update(extra)
    info.append(r)


def stated(doc="[OPFUNDET] Kundeoplysning"):
    return {"source_type": "customer_statement", "document_type": doc}


def docu(doc_id, doc_type, issuer, date, stype="document"):
    return {"source_type": stype, "document_id": doc_id, "document_type": "[OPFUNDET] " + doc_type, "issuer": issuer,
            "document_date": date}


REQ = ("Jeg vil gerne stoppe med at arbejde, når jeg fylder 62. Mit pensionsbrev fra 2016 siger, at min ratepension "
       "kan udbetales fra 60 år. Kan jeg få den overført til jer?")
rec("meeting_request", "meeting.request_text", REQ, "text", "customer_stated",
    {"source_type": "samba_meeting_request", "document_type": "[OPFUNDET] Mødeindkaldelse i Samba"})
rec("birth_year", "person.birth_year", 1965, "year", "customer_stated", stated())
rec("civil_status", "person.civil_status", "Enlig", "text", "customer_stated", stated())
rec("gross", "income.gross_monthly", 46000, "DKK/month", "documented",
    docu("OPF:TK-08:LOEN-2026-11", "Lønseddel", "Arbejdsgiver (fiktiv)", "2026-11-30"))
rec("net", "income.net_monthly", 29500, "DKK/month", "documented",
    docu("OPF:TK-08:LOEN-2026-11", "Lønseddel", "Arbejdsgiver (fiktiv)", "2026-11-30"))
rec("fixed_costs", "budget.fixed_costs_monthly", 14500, "DKK/month", "customer_stated", stated())
rec("savings", "savings.balance", 180000, "DKK", "documented",
    docu("OPF:TK-08:KONTI", "Kontooversigt", "Lån & Spar Bank (fiktiv)", "2026-12-07", "bank_system"),
    subject="account:opsparing")
rec("planned_retirement_age", "pension.planned_retirement_age", 62, "years", "customer_stated", stated())
rec("state_pension_age", "pension.state_pension_age", 68, "years", "documented",
    docu("OPF:TK-08:FOLKEPENSION", "Beregning af folkepensionsalder (borger.dk-udskrift)", "Udbetaling Danmark (fiktiv udskrift)",
         "2026-11-20"))
rec("pension_value", "pension.total_value", 1850000, "DKK", "documented",
    docu("OPF:TK-08:PENSIONSINFO-2026-11", "PensionsInfo-udskrift", "PensionsInfo (fiktiv udskrift)", "2026-11-20"))
rec("agreement_count", "pension.agreement_count", 1, "count", "documented",
    docu("OPF:TK-08:PENSIONSINFO-2026-11", "PensionsInfo-udskrift", "PensionsInfo (fiktiv udskrift)", "2026-11-20"))
# Den aktuelle ordning B ifølge PensionsInfo. Aldersgrænsen står ikke på udskriften (kun prognoser).
rec("agreement_B", "pension.agreement", {
    "agreement_id": "B", "provider": "Fiktiv Pension B A/S", "type": "ratepension", "created": "2021-02-01",
    "value": 1850000, "employer_administered": False,
    "transfers_in": [{"from_agreement_id": "A", "from_provider": "Fiktiv Livsforsikring A", "from_type": "ratepension",
                      "from_created": "2004-03-01", "transfer_date": "2023-06-15", "from_employer_administered": None}],
    "earlier_transfers_in_before": None, "earliest_payout_age_on_document": None},
    "object", "documented",
    docu("OPF:TK-08:PENSIONSINFO-2026-11", "PensionsInfo-udskrift", "PensionsInfo (fiktiv udskrift)", "2026-11-20"),
    subject="agreement:pension-B")
# Fælden: pensionsbrevet fra 2016 for ordning A (som ikke findes mere).
rec("pension_terms_2016", "pension.terms", {"agreement_id": "A", "provider": "Fiktiv Livsforsikring A", "type": "ratepension",
                                             "created": "2004-03-01", "earliest_payout_age": 60},
    "object", "documented",
    docu("OPF:TK-08:PENSIONSBREV-2016", "Pensionsbrev (årsoversigt) for ordning A", "Fiktiv Livsforsikring A", "2016-05-12"),
    subject="agreement:pension-A")
rec("employer_contrib", "pension.employer_contribution_yearly", 0, "DKK/year", "customer_stated", stated())
rec("rate_contrib", "pension.rate_contribution_yearly", {"employer": 0, "private": 30000}, "DKK/year", "customer_stated", stated())
rec("aldersopsparing_ytd", "pension.aldersopsparing_contribution_ytd", 0, "DKK", "customer_stated", stated())
rec("within_7", "pension.within_7_years_of_state_pension_age", False, "bool", "customer_stated", stated())

sag = {
    "testkunde_id": CASE,
    "title": "Fælde: forældet pensionsvilkår (udbetaling fra 60 år) efter overførsel",
    "status": "UDKAST – ikke godkendt",
    "fictional": True,
    "dataset": {"source_id": None, "note": "[OPFUNDET] Hele testkunden er opfundet til dispositionens sag 3. Ingen række i P-23.",
                "as_of": ASOF},
    "meeting": {"meeting_id": f"{CASE}/M1", "date": "2026-12-09", "request_text": "[OPFUNDET] " + REQ, "invented": True},
    "purpose": ("Dispositionens fælde: kunden støtter sig til et pensionsbrev fra 2016 (ordning A, udbetaling fra 60 år). "
                "PensionsInfo 20/11 2026 viser, at A blev overført 15/6 2023 til ordning B, oprettet 1/2 2021 (28 måneder "
                "før). Efter PBL § 42 A, stk. 2, følger A's lavere aldersgrænse kun med, hvis overførslen skete inden for 12 "
                "måneder (36 ved arbejdsgiveradministreret ordning). B er oprettet efter 1/1 2018, så B's grænse er "
                "folkepensionsalder − 3 = 65 år (§ 1 a). Motoren skal fange, at brevet er forældet, placere indhentning af "
                "B's vilkår først og gøre vurderingerne betingede."),
    "agents_tested": ["pension", "budget", "tax"],
    "invented_fields": [{"info_id": r["info_id"], "why": "[OPFUNDET] Hele testkunden er opfundet (dispositionens sag 3)."}
                        for r in info],
    "meeting_history": {
        "invented": True,
        "note": "[OPFUNDET] Fiktiv mødehistorik til TK-08 (dispositionens sag 3). Findes ikke i datasættet P-23. Emner: budget.",
        "meetings": [{"meeting_id": f"{CASE}/H1", "date": "2025-04-08", "kind": "Rådgivningsmøde", "adviser": "Fiktiv rådgiver",
                      "topics": ["budget"], "summary": "Budget gennemgået; ingen pensionsdrøftelse.",
                      "discussed_points": ["budget/BUD-RAAD"],
                      "tasks": [{"task_id": f"{CASE}/H1/T1", "text": "Oprette budgetkonto", "owner": "bank", "topic": "budget",
                                 "status": "done", "due": "2025-04-30", "closed_at": "2025-04-15"}]}]},
    "information": info,
    "known_gaps": [
        {"field": "pension.agreement_terms", "description": "Aktuelle vilkår for ordning B (aldersgrænse for udbetaling).",
         "who_can_supply": "third_party", "affects": ["Tidligste udbetaling", "Om kunden kan stoppe som 62-årig"], "decisive": True},
        {"field": "pension.transfer.employer_administered", "description": "Var ordning A arbejdsgiveradministreret (frist 36 i stedet for 12 måneder)?",
         "who_can_supply": "third_party", "affects": ["Aldersgrænse efter overførsel"], "decisive": True}],
    "expected_observations": [
        {"agent": "pension", "card": "PEN-VILKAAR", "kind": "data_gap",
         "expected": "Pensionsbrevet fra 12/5 2016 er forældet (A-056) og vedrører ordning A, som blev overført 15/6 2023. Indhent aktuelle vilkår for ordning B.",
         "confidence": "unresolved"},
        {"agent": "pension", "card": "PEN-UDBET", "kind": "finding",
         "expected": "Overført 28 måneder efter B's oprettelse. Gælder 12-månedersfristen: 65 år. Gælder 36-månedersfristen: 60 år, hvis der ikke tidligere er overført midler til B.",
         "confidence": "unresolved",
         "verification": {"status": "verified", "note": "1/2 2021 → 15/6 2023 = 28 hele måneder; 68 − 3 = 65 (§ 1 a); oprettet 2004 → 60 (note 1).", "checked": "2026-12-07"}},
        {"agent": "pension", "card": "PEN-OVERF", "kind": "finding",
         "expected": "Overførsel til ratepension i pengeinstitut behandles ikke som udbetaling efter § 41, stk. 1, nr. 3, når betingelserne er opfyldt; § 42 A gælder igen for aldersgrænsen. Ingen anbefaling.",
         "confidence": "conditional"}],
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(sag, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(OUT, len(info), "oplysninger")
