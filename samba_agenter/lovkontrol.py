"""Lovkontrol v0 (AB-036): evaluerer regelkatalog v0 mod sagen og danner legal_instance + lovkort.

Kataloget (regelkatalog/regelkatalog_v0.json) er et UDKAST: ingen regel er godkendt af Compliance (R-L01). Hver regel
er en deterministisk udløser. Kortene har source_agent 'legal_check' og henviser til legal_instance-posten.
"""
from __future__ import annotations

import json
import os
from datetime import date

from samba_motor import kalender, realkredit

from .kort import Builder, dk
from .opslag import Kundedata

KATALOG = os.path.join(os.path.dirname(__file__), "..", "regelkatalog", "regelkatalog_v0.json")


def katalog() -> dict:
    return json.load(open(KATALOG, encoding="utf-8"))


class LovKontrol(Builder):
    domain, prefix = "budget", "lov"

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.kat = katalog()
        self.rules = {r["rule_id"]: r for r in self.kat["rules"]}
        self.instances: list[dict] = []

    def inst(self, rid: str, status: str, evidence: list[tuple[str, str | None]], action: str, deadline=None,
             missing=None) -> str:
        r = self.rules[rid]
        iid = f"{self.k.case_id}/legal/{rid}"
        i = {"record_type": "legal_instance", "contract_version": "2.0", "legal_instance_id": iid, "rule_id": rid,
             "rule_version": r["rule_version"], "catalogue_version": self.kat["catalogue_version"],
             "customer_case_id": self.k.case_id, "fictional": True, "status": status,
             "trigger_evidence": [{"ref_type": t, "ref_id": x} for t, x in evidence if x],
             "deadline": deadline, "action": action, "display": "show"}
        if missing:
            i["missing_fields"] = missing
        self.instances.append(i)
        return iid

    def lovkort(self, rid: str, domain: str, **kw):
        self.domain = domain
        r = self.rules[rid]
        kw.setdefault("notes", f"Regel {rid} ({r['citation']}) er ikke godkendt af Compliance (regelkatalog "
                               f"{self.kat['catalogue_version']}).")
        c = self.card(rid, kind=kw.pop("kind", "legal_requirement"), source_agent="legal_check", **kw)
        c["rule_versions"].append({"rule_set": f"regelkatalog.{rid}", "version": r["rule_version"]})
        return c

    def run(self, needs: list[dict], cards: list[dict]):
        k = self.k
        credit_needs = [n for n in needs if "loans_credit" in (n.get("candidate_categories") or [])]
        # L-002 kreditværdighed
        if credit_needs:
            ev = [("need", n["need_id"]) for n in credit_needs]
            li = self.inst("L-002", "current", ev, self.rules["L-002"]["required_action"])
            self.lovkort("L-002", "budget", legal=[li], relation="direct", facets=["KREDIT"],
                         headline="Kreditværdighedsvurdering er påkrævet før en ny kredit",
                         need="Kunden ønsker kredit eller lån.",
                         finding="Kreditværdigheden skal vurderes efter bankens regler, uanset beløb. Systemet træffer "
                                 "ingen kreditafgørelse.",
                         significance="Uden vurdering kan der ikke indgås en kreditaftale.",
                         question="Har vi den dokumentation, kreditvurderingen kræver?",
                         why="Mødeønsket indeholder ønske om kredit eller lån.",
                         evidence=ev + [("legal_instance", li)], amounts=[], missing=[], scope=["person:kunde"],
                         confidence="sufficient")
        # L-003 legitimation (always_check; vises kun når den mangler og der kan komme en ny aftale)
        if k.status("kyc.id_document") == "missing" and needs:
            r = next(x for x in k.info if x["concept"] == "kyc.id_document")
            m = [self.mangel("kyc.id_document", "Gyldig legitimation (pas eller kørekort).", "customer",
                             ["Ny aftale"], True)]
            li = self.inst("L-003", "unresolved", [("information", r["info_id"])], self.rules["L-003"]["required_action"],
                           missing=m)
            self.lovkort("L-003", "budget", legal=[li], relation="indirect", facets=["KYC"],
                         headline="Legitimation mangler: ingen ny aftale før kundekendskabet er på plads",
                         need="En ny aftale forudsætter gyldig legitimation.",
                         finding="Der er ikke registreret gyldig legitimation for kunden [verificeres af compliance].",
                         significance="Banken kan ikke indgå en ny aftale, før kundekendskabet er opfyldt.",
                         question="Kan du tage pas eller kørekort med til mødet?",
                         why="Legitimationsopgaven er ikke afleveret i Samba.",
                         evidence=[("information", r["info_id"]), ("legal_instance", li)], amounts=[], missing=m,
                         critical="Lovkrav blokerer en ny aftale", confidence="unresolved")
        # L-001 fortrydelsesfrist
        st = k.val("housing.purchase_agreement.start_time", "property:nyt")
        if st:
            start = date.fromisoformat(st[:10])
            res = kalender.add_weekdays(start, 6)
            cid = self.calc("fortrydelse", res, "calendar.add_weekdays",
                            [k.iid("housing.purchase_agreement.start_time", "property:nyt")], "L-001 / A-045")
            dl = self.frist(basis=self.rules["L-001"]["citation"], obligated="Køber (kunden)",
                            start_event=k.val("housing.purchase_agreement.start_event", "property:nyt") or "Aftalens indgåelse",
                            start_time=st, calendar="weekdays", duration={"value": 6, "unit": "weekdays"},
                            last_time=res.value, recipient="Sælger", form="Skriftlig meddelelse inden fristens udløb",
                            calc_ref=cid)
            dl["basis_legal_rule_id"] = "L-001"
            li = self.inst("L-001", "current", [("information", k.iid("housing.purchase_agreement.start_time", "property:nyt"))],
                           self.rules["L-001"]["required_action"], deadline=dl)
            slut = date.fromisoformat(res.value)
            self.lovkort("L-001", "housing", legal=[li], relation="direct", facets=["BOLIG"], scope=["household"],
                         kind="deadline", deadline=dl,
                         headline=f"Fortrydelsesfristen udløber {['mandag','tirsdag','onsdag','torsdag','fredag','lørdag','søndag'][slut.weekday()]} "
                                  f"{slut.day}/{slut.month} {slut.year}",
                         need="Køber har fortrydelsesret, og der må ikke handles, før fristen er afklaret.",
                         finding=f"Start dokumenteret {st[:10]} ({dl['start_event']}). {res.expression}. Ingen kursaftale "
                                 "eller opsigelse før fristen er udløbet.",
                         significance="Fortryder kunden, skal det ske skriftligt inden fristen og koster typisk 1 % af "
                                      "købesummen [verificeres].",
                         question="Ønsker I at fastholde købet, når fortrydelsesfristen udløber?",
                         why="Fristen løber fra købers kundskab om sælgers accept.",
                         evidence=[("information", k.iid("housing.purchase_agreement.start_time", "property:nyt")),
                                   ("calculation", cid), ("legal_instance", li)],
                         amounts=[cid], missing=[], critical="Lovbestemt frist", confidence="sufficient",
                         consequence="Efter fristen er købet bindende.")
        # L-004 egnethed
        eg = next((c for c in cards if c["card_id"].endswith("/INV-EGNET")), None)
        if eg is not None:
            m = [x for x in eg["missing_fields"] if x["decisive"]]
            li = self.inst("L-004", "unresolved", [("card", eg["card_id"])], self.rules["L-004"]["required_action"], missing=m)
            self.lovkort("L-004", "investment", legal=[li], relation=eg["meeting_request_link"]["relation"],
                         facets=["INVESTERING", "EGNETHED"],
                         headline="Egnethedsvurderingen skal opdateres før investeringsrådgivning",
                         need="Kunden ønsker rådgivning om sine investeringer.",
                         finding="Kundens mål er ændret siden den registrerede egnethedsvurdering"
                                 + (", og bæredygtighedspræferencer mangler." if any(x["field"] == "investment.sustainability_preferences" for x in m) else "."),
                         significance="Personlig investeringsrådgivning kræver en aktuel egnethedsvurdering.",
                         question="Skal vi opdatere din investeringsprofil på mødet?",
                         why="Egnethedsvurderingen bygger på et andet mål end det, kunden har nu.",
                         evidence=[("card", eg["card_id"]), ("legal_instance", li)], amounts=[], missing=m,
                         critical="Lovkrav før rådgivning", confidence="unresolved")
        # L-006/L-007 oplysningspligter (MiFID II art. 24, stk. 4 og art. 25, stk. 6): placeres på de investeringskort,
        # hvor de bliver relevante, i stedet for som en generel liste (dispositionens pkt. 2)
        inv = [c for c in cards if c.get("domain") == "investment" and c.get("source_agent") == "investment"
               and c["meeting_request_link"]["relation"] == "direct"]
        if inv:
            li6 = self.inst("L-006", "current", [("card", c["card_id"]) for c in inv], self.rules["L-006"]["required_action"])
            handel = [c for c in inv if any(x in c["card_id"] for x in ("INV-SALG", "INV-KONC", "INV-ANDEL"))]
            li7 = self.inst("L-007", "current", [("card", c["card_id"]) for c in handel],
                            self.rules["L-007"]["required_action"]) if handel else None
            for c in inv:
                for li in [li6] + ([li7] if li7 and c in handel else []):
                    if li not in c["legal"]:
                        c["legal"].append(li)
                        c["evidence_refs"].append({"ref_type": "legal_instance", "ref_id": li})
        # L-005 variabel rente / afdragsfrihed (§ 19)
        io = k.val("housing.mortgage.interest_only") is True
        # § 19 gælder ved ny aftale: binder kunden renten (fast), udløses reglen ikke af den variable rente
        var = k.val("housing.mortgage.rate_type") == "Variabel" and "variabel" in self.request
        bal = k.num("housing.mortgage.balance_customer_share") or k.num("housing.mortgage.balance")
        if (io or var) and bal is not None and bal > 100000:
            sp = realkredit.standard_payment(bal, k.num("housing.property_value"))
            cid = self.calc("fast-30aar", sp, "mortgage.standard_payment",
                            [k.iid("housing.mortgage.balance_customer_share") or k.iid("housing.mortgage.balance")],
                            "BEK 1443/2025 § 19 / A-048")
            m = [self.mangel("housing.property_value", "Ejendomsværdi (til belåningsgrad og bidrag).", "bank",
                             ["Ydelse på fastforrentet lån med afdrag"], True)] if not sp.known else []
            li = self.inst("L-005", "conditional" if not sp.known else "current",
                           [("information", k.iid("housing.mortgage.interest_only" if io else "housing.mortgage.rate_type"))],
                           self.rules["L-005"]["required_action"], missing=m or None)
            hvad = "afdragsfrihed" if io else "variabel rente"
            self.lovkort("L-005", "housing", legal=[li], relation=self.relation("housing"), facets=["BOLIG", "KREDIT"],
                         headline=f"Ny {hvad} kræver, at kunden kan klare et fastforrentet lån med afdrag",
                         need="Kunden har lån med " + hvad + " og kan stå over for en ny aftale.",
                         finding=f"Efter god skik for boligkredit § 19 må {hvad} kun tilbydes, hvis låntager kan godkendes "
                                 "til et 30-årigt fastforrentet lån uden afdragsfrihed. "
                                 + (f"Standardydelsen (A-048) på {dk(bal)} kr. er {dk(sp.value)} kr./md."
                                    if sp.known else "Ydelsen kan ikke beregnes uden ejendomsværdi."),
                         significance="Kravet gælder ved ny aftale eller forlængelse, ikke det eksisterende lån.",
                         question="Ønsker I at forlænge afdragsfriheden eller beholde den nuværende lånetype?",
                         why="Lånet har " + hvad + ", og god skik stiller et betalingsevnekrav ved ny aftale.",
                         evidence=[("legal_instance", li), ("calculation", cid)], amounts=[cid] if sp.known else [],
                         missing=m, confidence="conditional", assumptions=["A-048"])


def analyser(k: Kundedata, meeting: dict, created_at: str, moede: dict, needs: list[dict], cards: list[dict]) -> LovKontrol:
    a = LovKontrol(k, meeting, created_at, moede)
    a.run(needs, cards)
    return a
