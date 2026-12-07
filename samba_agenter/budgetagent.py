"""Budget- og kreditagent v0.1 (lag 1, fagagent "Privatøkonomi og kredit", AB-031).

Viden: VM-C (kredit og privatøkonomi), BUD-specifikationen fra overdragelsen, DATAKVALITET §3.
Regler (deterministiske):
- BUD-RAAD   Faktisk rådighedsbeløb = nettoindkomst − faste udgifter (samba_motor.budget). Kundeoplyste tal → højst
             'conditional'. Husstandens netto bruges ikke som kundens egen (BUD-NETTO).
- BUD-NETTO  Husstandens nettoindkomst indeholder en partners indkomst: data_gap (højere end kundens brutto) eller
             risk_flag (må kun medregnes ved fælles hæftelse).
- BUD-SELVST Selvstændig uden lønindkomst: bruttoløn er en mangel, ikke 0; virksomhedens resultat skal indgå.
- BUD-DOK    Kreditønske på kundeoplyste udgifter: dokumentation af udgifterne (VM-C 1.3).
- BUD-GAELD  Gæld og indestående i andre banker ved ønske om at samle gæld (ingen anbefaling).
- BUD-MEDL   Lån med medlåntager (fx tidligere ægtefælle): hæftelse og adgang til medlåntagers data.
- BUD-OPSP   Opsparing og kundens egen reserve; resten øremærkes ikke af agenten (R-D07).
- BUD-DOBB   Køb før salg: dobbelt boligøkonomi i overlapsperioden (data fra boligagenten).
Behov (lag 1 → lag 2): kreditønske → credit.liquidity_buffer; samling af gæld → loan.consumer.
Agenten træffer ingen kreditafgørelse (R-L04).
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from samba_motor import bolig, budget

from .kort import Builder, dk
from .opslag import Kundedata

PARTNER_STATUS = ("Gift", "Samlevende")


class BudgetAgent(Builder):
    domain, prefix = "budget", "budget"

    def run(self):
        k = self.k
        net_rec = k.rec("income.net_monthly")
        partner_net = k.partner("income.net_monthly")
        net = k.num("income.net_monthly")
        net_ids = [k.iid("income.net_monthly")]
        scope = ["person:kunde"]
        if partner_net is not None and net is not None:   # TK-06: hver person har sin egen netto
            net = net + Decimal(str(partner_net["value"]))
            net_ids.append(partner_net["info_id"])
            scope = ["household"]
        elif net_rec is not None and net_rec.get("subject") == "household" and k.har_partner():
            scope = ["household"]
        fixed = k.num("budget.fixed_costs_monthly")
        civil = k.val("person.civil_status")
        gross = k.num("income.gross_monthly")
        self.r_selvstaendig(gross)
        self.r_netto(net_rec, net, gross, civil)
        self.r_raad(net, fixed, net_ids, scope)
        self.r_dok(fixed)
        self.r_gaeld()
        self.r_medlaantager()
        self.r_opsparing()
        self.r_dobbelt(net, fixed, net_ids)

    # ------------------------------------------------------------------------------------------
    def r_raad(self, net, fixed, net_ids, scope):
        k = self.k
        res = budget.disposable_actual(budget.Household(net, fixed, None, None, None))
        cid = self.calc("raadighed", res, "budget.disposable_actual", net_ids + [k.iid("budget.fixed_costs_monthly")],
                        "BUD §5 / VM-C 1.2")
        hus = scope == ["household"]
        miss = []
        if not res.known:
            miss = [self.mangel(f, f"{t} pr. måned.", "customer", ["Faktisk rådighedsbeløb"], True)
                    for f, t, v in [("income.net_monthly", "Nettoindkomst", net), ("budget.fixed_costs_monthly", "Faste udgifter", fixed)]
                    if v is None]
        pens_alder = k.num("pension.planned_retirement_age")
        tillaeg = ""
        if pens_alder is not None:
            tillaeg = (f" Kunden planlægger at stoppe som {int(pens_alder)}-årig: indkomstfaldet skal med som en kendt "
                       "fremtidig ændring i budgettet.")
            miss.append(self.mangel("pension.income_after_retirement", "Forventet indkomst efter pensionering "
                                    "(pensionsoversigt fra PensionsInfo).", "customer", ["Rådighedsbeløb efter pension"], False))
        if res.known and res.value < 0:
            crit = "Negativt rådighedsbeløb: husstanden bruger mere end den tjener."
        else:
            crit = None
        self.card("BUD-RAAD", kind="finding" if res.known else "data_gap", scope=scope, facets=["BUDGET"],
                  relation=self.relation("budget"),
                  headline=(f"{'Husstandens' if hus else 'Kundens'} faktiske rådighedsbeløb er {dk(res.value)} kr. pr. måned"
                            if res.known else "Rådighedsbeløbet kan ikke beregnes"),
                  need="Rådgivningen skal bygge på, hvad kunden har tilbage hver måned efter faste udgifter.",
                  finding=(f"Nettoindkomst {dk(net)} kr. minus faste udgifter {dk(fixed)} kr. giver {dk(res.value)} kr. "
                           "pr. måned (faktisk rådighedsbeløb, ikke det kreditmæssige)." if res.known else
                           "Nettoindkomst eller faste udgifter mangler.") + tillaeg,
                  significance="Beløbet er grundlaget for opsparing, ydelser og buffer. Det er ikke en kreditvurdering.",
                  question="Stemmer det, at dine faste udgifter er det beløb, vi har registreret?",
                  why="Rådighedsbeløbet afgør, hvad kunden kan bære af ydelser og opsparing.",
                  evidence=[("information", i) for i in net_ids + [k.iid("budget.fixed_costs_monthly")]] + [("calculation", cid)],
                  amounts=[cid] if res.known else [], missing=miss, critical=crit)

    def r_netto(self, net_rec, net, gross, civil):
        k = self.k
        if net_rec is None or net_rec.get("subject") != "household" or civil not in PARTNER_STATUS or net is None:
            return
        ids = [net_rec["info_id"], k.iid("income.gross_monthly"), k.iid("person.civil_status")]
        if gross is not None and net > gross:
            self.card("BUD-NETTO", kind="data_gap", scope=["household"], facets=["BUDGET"], relation=self.relation("budget"),
                      headline="Husstandens nettoindkomst kan ikke bruges som kundens egen",
                      need="Rådgivning om kundens egen økonomi kræver kundens egen indkomst.",
                      finding=f"Husstandens netto {dk(net)} kr./md. er højere end kundens egen bruttoløn {dk(gross)} kr./md. "
                              f"Den indeholder en {('ægtefælles' if civil == 'Gift' else 'samlevers')} indkomst, som kræver "
                              "adgang og dokumentation.",
                      significance="Bruges husstandens tal som kundens, overvurderes kundens egen betalingsevne.",
                      question="Hvad er din egen nettoløn, og må vi bruge din partners oplysninger?",
                      why="Nettoindkomsten er registreret for husstanden, ikke for kunden.",
                      evidence=[("information", i) for i in ids], amounts=[i for i in ids[:2]],
                      missing=[self.mangel("income.net_monthly.person", "Kundens egen nettoindkomst (lønseddel).", "customer",
                                           ["Rådighedsbeløb for kunden"], True),
                               self.mangel("consent.partner_data", "Grundlag for at bruge partnerens indkomst (R-D06).",
                                           "co_owner_or_partner", ["Husstandens rådighedsbeløb"], True)])
        else:
            self.card("BUD-NETTO", kind="risk_flag", scope=["household"], facets=["BUDGET"], relation=self.relation("budget"),
                      headline="Partnerens indkomst indgår i husstandens nettoindkomst",
                      need="Det skal være klart, hvem der hæfter for de lån, budgettet skal bære.",
                      finding=f"Husstandens netto {dk(net)} kr./md. indeholder en {('ægtefælles' if civil == 'Gift' else 'samlevers')} "
                              "indkomst. Den må kun regnes med i en kreditvurdering, hvis lånet er fælles.",
                      significance="Hæfter kunden alene, bærer kundens egen indkomst ydelsen.",
                      question="Hæfter I begge for boliglånet?",
                      why="Nettoindkomsten er registreret for husstanden.",
                      evidence=[("information", net_rec["info_id"]), ("information", k.iid("person.civil_status"))],
                      amounts=[ids[0]],
                      missing=[self.mangel("access.co_owner_data", "Partnerens indkomst og samtykke (R-D06).",
                                           "co_owner_or_partner", ["Husstandens betalingsevne"], False)])

    def r_selvstaendig(self, gross):
        k = self.k
        if gross is not None or k.val("income.employment_type") != "Selvstændig":
            return
        self.card("BUD-SELVST", kind="data_gap", facets=["BUDGET"], relation=self.relation("budget"),
                  headline="Selvstændig: indkomsten skal opgøres ud fra virksomhedens resultat",
                  need="Kundens indkomst skal kendes, før betalingsevne kan vurderes.",
                  finding="Bruttoløn er ikke registreret (mangler, ikke 0). For en selvstændig skal virksomhedens "
                          "resultat og udtræk indgå i stedet for en lønseddel.",
                  significance="Uden indkomst kan hverken rådighedsbeløb, pension eller skat vurderes sikkert.",
                  question="Må vi se de seneste to årsregnskaber og årsopgørelser?",
                  why="Kunden er registreret som selvstændig og har ingen lønindkomst i data.",
                  evidence=[("information", k.iid("income.employment_type")), ("information", k.iid("income.gross_monthly"))],
                  amounts=[], missing=[self.mangel("income.business_result", "Virksomhedens resultat (årsregnskab) og "
                                                   "årsopgørelse.", "customer", ["Indkomst", "Rådighedsbeløb", "Pension"], True)])

    def r_dok(self, fixed):
        k = self.k
        if self.moede.get("relations", {}).get("budget") != "direct" or fixed is None:
            return
        if k.status("budget.fixed_costs_monthly") == "documented":
            return
        husleje = k.num("budget.rent_monthly")
        rest_txt, amounts = "", [k.iid("budget.fixed_costs_monthly")]
        if husleje is not None:
            rest_txt = f" Heraf er husleje {dk(husleje)} kr.; der er {dk(fixed - husleje)} kr. til alle andre faste udgifter."
            amounts.append(k.iid("budget.rent_monthly"))
        self.card("BUD-DOK", kind="data_gap", facets=["BUDGET", "KREDIT"], relation="direct",
                  headline="Udgifterne er kundeoplyste og skal dokumenteres før en kreditvurdering",
                  need="Et kreditønske forudsætter et dokumenteret budget.",
                  finding=f"Faste udgifter {dk(fixed)} kr./md. er oplyst af kunden uden opdeling.{rest_txt}",
                  significance="Kundens erklæring er ikke nok til kreditværdighedsvurderingen (VM-C 1.3).",
                  question="Kan du sende et kontoudtog eller din Betalingsservice-oversigt for de seneste tre måneder?",
                  why="Kreditvurderingen skal bygge på dokumenterede udgifter.",
                  evidence=[("information", a) for a in amounts], amounts=amounts,
                  missing=[self.mangel("budget.fixed_costs_breakdown", "Opdeling af faste udgifter (kontoudtog eller "
                                       "Betalingsservice).", "customer", ["Rådighedsbeløb", "Kreditvurdering"], True)])

    def r_gaeld(self):
        k = self.k
        if not ("samle" in self.request and ("gæld" in self.request or "lån" in self.request)):
            return
        dep, debt = k.num("external.deposits"), k.num("debt.external_other")
        car = k.num("debt.car_loan.balance_external")
        sav_ext = k.num("savings.savings_accounts_external")
        ids = [k.iid(c) for c in ("external.deposits", "debt.external_other", "debt.car_loan.balance_external",
                                  "savings.savings_accounts_external")]
        parts = []
        if dep is not None:
            parts.append(f"{dk(dep)} kr. i indestående i andre banker" + (f", heraf {dk(sav_ext)} kr. på opsparingskonti" if sav_ext else ""))
        if debt is not None:
            parts.append(f"{dk(debt)} kr. i anden ekstern gæld")
        if car is not None:
            parts.append(f"billån {dk(car)} kr.")
        c = self.card("BUD-GAELD", kind="finding", facets=["BUDGET", "GAELD"], relation="direct",
                      headline="Kunden har både opsparing og gæld i andre banker",
                      need="Kunden vil samle sin gæld hos banken.",
                      finding="Kunden har " + "; ".join(parts) + " (kundeoplyst). Agenten viser forholdet uden at anbefale "
                              "indfrielse eller omlægning.",
                      significance="Om opsparingen skal bruges til at nedbringe gæld, afhænger af reserve, renter og mål.",
                      question="Hvilke lån har du, med hvilken rente og restgæld, og hvad er opsparingen øremærket til?",
                      why="Ønsket om at samle gæld skal ses sammen med kundens opsparing andre steder.",
                      evidence=[("information", i) for i in ids], amounts=ids,
                      missing=[self.mangel("debt.external_other.breakdown", "Gældsoversigt fra de andre banker (rente, "
                                           "restgæld, løbetid).", "customer", ["Samling af gæld"], True)])
        self.behov("samle-gaeld", c, description="Samle billån og anden gæld hos banken", need_type="loan.consumer",
                   categories=["loans_credit"])

    def r_medlaantager(self):
        k = self.k
        r = k.rec("debt.car_loan.co_borrower")
        if r is None or not r.get("value"):
            return
        self.card("BUD-MEDL", kind="risk_flag", facets=["BUDGET", "GAELD"], relation=self.relation("budget"),
                  headline=f"Billånet har en medlåntager ({r['value']}): hæftelsen skal afklares",
                  need="Kunden vil overtage eller flytte et lån, som en anden også hæfter for.",
                  finding=f"Billånet står også i {r['value']}s navn. Begge låntagere hæfter typisk for hele lånet "
                          "[verificeres af kredit]. Medlåntagerens data må kun bruges med godkendt adgang.",
                  significance="Uden en aftale om frigørelse kan kunden ikke alene flytte lånet.",
                  question=f"Er der en aftale om, hvem der overtager billånet, og vil {r['value']} medvirke?",
                  why="Lånet har to låntagere, og kun den ene er kunde i mødet.",
                  evidence=[("information", r["info_id"])], amounts=[],
                  missing=[self.mangel("debt.car_loan.release_agreement", "Aftale om frigørelse af medlåntager.",
                                       "co_owner_or_partner", ["Flytning af billånet"], True)],
                  escalation="Kredit")

    def r_opsparing(self):
        k = self.k
        res = k.num("savings.customer_reserve")
        bal = k.num("savings.balance")
        if res is None or bal is None:
            return
        rest = bal - res
        self.card("BUD-OPSP", kind="finding", facets=["BUDGET"], relation=self.relation("budget", "investment"),
                  headline=f"Opsparing {dk(bal)} kr., heraf kundens egen reserve {dk(res)} kr.",
                  need="Kunden skal have en buffer, før midler bindes i investering.",
                  finding=f"Opsparing {dk(bal)} kr., heraf kundens egen reserve {dk(res)} kr. (kundeoplyst). "
                          f"De resterende {dk(rest)} kr. har ingen registreret placering; agenten øremærker dem ikke selv.",
                  significance="Hvad resten skal bruges til, er kundens beslutning og påvirker investering og pension.",
                  question=f"Hvad skal de {dk(rest)} kr. ud over din reserve bruges til?",
                  why="Et beløb kan kun have én placering (R-D07).",
                  evidence=[("information", k.iid("savings.balance")), ("information", k.iid("savings.customer_reserve"))],
                  amounts=[k.iid("savings.balance"), k.iid("savings.customer_reserve")],
                  missing=[self.mangel("savings.earmarking", "Kundens plan for opsparingen ud over reserven.", "customer",
                                       ["Investerbart beløb"], False)])

    def r_dobbelt(self, net, fixed, net_ids):
        k = self.k
        tk_new = k.val("housing.purchase_agreement.takeover_date", "property:nyt")
        tk_old = k.val("housing.sale_agreement.takeover_date", "property:nuvaerende")
        if not (tk_new and tk_old):
            return
        ov = bolig.overlap_days(date.fromisoformat(tk_new), date.fromisoformat(tk_old))
        cid = self.calc("overlap", ov, "housing.overlap_days",
                        [k.iid("housing.purchase_agreement.takeover_date", "property:nyt"),
                         k.iid("housing.sale_agreement.takeover_date", "property:nuvaerende")], "BOL §5")
        ny = k.num("budget.housing_costs_new_monthly")
        gl = k.num("budget.housing_costs_monthly", "property:nuvaerende")
        self.card("BUD-DOBB", kind="finding", scope=["household"], facets=["BUDGET", "BOLIG"],
                  relation=self.relation("housing", "budget"),
                  headline=f"To boliger samtidig i {dk(ov.value)} dage: dobbelt boligøkonomi skal kunne bæres",
                  need="Husstanden skal kunne betale for to boliger, indtil salget er gennemført.",
                  finding=f"Overtagelse af den nye bolig {tk_new} og af den solgte {tk_old}: {dk(ov.value)} dages overlap. "
                          f"Nuværende boligudgift {dk(gl)} kr./md.; den nye boligudgift mangler. Ved køb før salg "
                          "bør dobbelt boligøkonomi belyses i mindst 6 måneder, hvis salget ikke gennemføres [BOL §5, verificeres].",
                  significance="Budgettet før, under og efter overlap afgør, om brofinansieringen kan bæres.",
                  question="Hvad bliver jeres månedlige udgift i det nye hus?",
                  why="Køb før salg giver en periode med to sæt boligudgifter.",
                  evidence=[("calculation", cid), ("information", k.iid("budget.housing_costs_monthly", "property:nuvaerende"))],
                  amounts=[cid, k.iid("budget.housing_costs_monthly", "property:nuvaerende")],
                  missing=[self.mangel("budget.housing_costs_new_monthly", "Ny boligudgift pr. måned (ydelse, ejendomsskat, "
                                       "forsikring, forbrug).", "bank", ["Budget under og efter overlap"], True)],
                  confidence="unresolved" if ny is None else None)

    def kredit_behov(self):
        """Kreditønske i mødeønsket (fx kassekredit) bliver et behov til bankproduktagenten."""
        k = self.k
        r = k.rec("credit.requested_limit")
        if r is None or r.get("value") is None:
            return
        raad = next((c for c in self.cards if c["card_id"].endswith("BUD-DOK")), None) or \
            next((c for c in self.cards if c["card_id"].endswith("BUD-RAAD")), None)
        c = self.card("BUD-KREDIT", kind="finding", facets=["BUDGET", "KREDIT"], relation="direct",
                      headline=f"Kunden ønsker en kredit på {dk(r['value'])} kr. som buffer",
                      need="Kunden vil have en likviditetsbuffer.",
                      finding=f"Ønsket kreditramme {dk(r['value'])} kr. (mødeønske). Kreditværdighedsvurdering er påkrævet "
                              "uanset beløb; agenten træffer ingen kreditafgørelse.",
                      significance="Om en kredit er den rette buffer, afhænger af rådighedsbeløb og dokumenterede udgifter.",
                      question="Hvad skal bufferen dække, og har du en opsparing, der kan bruges i stedet?",
                      why="Kreditønsket står direkte i mødeønsket.",
                      evidence=[("information", r["info_id"])] + ([("card", raad["card_id"])] if raad else []),
                      amounts=[r["info_id"]],
                      missing=[m for m in (raad or {}).get("missing_fields", []) if m["decisive"]] or
                              [self.mangel("credit.payment_remarks", "Betalingsanmærkninger, overtræk og restancer.",
                                           "bank", ["Kreditvurdering"], True)])
        if not any(m["field"] == "credit.payment_remarks" for m in c["missing_fields"]):
            c["missing_fields"].append(self.mangel("credit.payment_remarks", "Opslag om betalingsanmærkninger og restancer.",
                                                   "bank", ["Kreditvurdering"], True))
        c["confidence"] = "unresolved"
        self.behov("kredit-buffer", c, description=f"Likviditetsbuffer/kassekredit på {dk(r['value'])} kr.",
                   need_type="credit.liquidity_buffer", categories=["loans_credit"], amount_ref=r["info_id"])


def analyser(k: Kundedata, meeting: dict, created_at: str, moede: dict) -> BudgetAgent:
    a = BudgetAgent(k, meeting, created_at, moede)
    a.run()
    a.kredit_behov()
    return a
