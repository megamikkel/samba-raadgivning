"""Boligagent v0.1 (lag 1, AB-034). Viden: VM-B, BOL-specifikationen, ASSUMPTIONS A-020–A-025, A-045, A-048, A-051.

Regler (deterministiske, tal fra samba_motor.bolig/realkredit/kalender):
- BOL-AFDRAG  Afdragsfrihed udløber: dato, og at ydelsen efter udløb skal kunne bæres (ydelse mangler → uafklaret).
- BOL-RENTE   Variabel rente: budgettet skal kunne bære en rentestigning; lånedetaljer mangler → uafklaret.
- BOL-PROVENU Køb før salg: forventet provenu før indfrielseskurs; provenustatus efter D-15 (ikke disponibelt før frigivelse).
- BOL-STRESS  Stresstest af salget ved køb før salg (udbudspris − A-020-haircut).
- BOL-UDB     Udbetaling (deponering) mod fri opsparing, så længe provenuet ikke er disponibelt.
- BOL-DEPON   Deponeringsfrist fra købsaftalen (explicit_date).
- BOL-FORBEH  Købers finansieringsforbehold i salgsaftalen: uden dokumenteret start ingen slutdato (R-K05).
- BOL-DOK     Dokumentmangelliste for bolighandlen (poster med status missing).
Behov: brofinansiering/udlægskredit og nyt realkreditlån beskrives på kortet; produktregistret har endnu ingen
behovstype for boligfinansiering (bolig er uden for P-21), så der dannes intet produktforslag.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from samba_motor import bolig, kalender

from .kort import Builder, dk
from .opslag import Kundedata

NY, GL = "property:nyt", "property:nuvaerende"



def _dmy(iso: str) -> str:
    """Dato som 1/12 2026. Platformsuafhængig (Windows kender ikke %-d)."""
    d = date.fromisoformat(iso)
    return f"{d.day}/{d.month} {d.year}"

def _rente_pct(v) -> Decimal | None:
    """Testkundernes rente står som brøk (0,0325) med enheden 'percent' (F-009): normaliseres til procent."""
    if v is None:
        return None
    d = Decimal(str(v))
    return d * 100 if d < 1 else d


class BoligAgent(Builder):
    domain, prefix = "housing", "bolig"

    @staticmethod
    def haircut() -> Decimal:
        """Haircut-procenten fra A-020 for ejerbolig (vises i teksten; motoren regner selv)."""
        from samba_motor.core import Parameters
        return Parameters().dec("A-020", "haircut_pct_owner_home")

    def run(self):
        self.r_afdrag()
        self.r_rente()
        if self.k.rec("housing.agreed_price", NY) is not None or self.k.rec("housing.agreed_price", GL) is not None:
            self.r_handel()

    def r_afdrag(self):
        k = self.k
        if k.val("housing.mortgage.interest_only") is not True:
            return
        slut = k.val("housing.mortgage.interest_only_end_date")
        bal = k.num("housing.mortgage.balance_customer_share") or k.num("housing.mortgage.balance")
        ids = [k.iid("housing.mortgage.interest_only"), k.iid("housing.mortgage.interest_only_end_date"),
               k.iid("housing.mortgage.balance_customer_share") or k.iid("housing.mortgage.balance")]
        st = k.status("housing.mortgage.interest_only_end_date")
        dato = _dmy(slut) if slut else "ukendt"
        self.card("BOL-AFDRAG", kind="finding", facets=["BOLIG", "BUDGET"], relation=self.relation("housing"),
                  headline=f"Afdragsfriheden udløber {dato}: ydelsen stiger",
                  need="Kunden skal kunne betale afdrag, når afdragsfriheden udløber.",
                  finding=f"Afdragsfriheden på realkreditlånet ({dk(bal)} kr., kundens andel) udløber {dato}"
                          f"{' (kundeoplyst)' if st == 'customer_stated' else ''}. Ydelsen efter udløb er ikke oplyst, så "
                          "budgettet efter udløb kan ikke beregnes.",
                  significance="Ny afdragsfrihed eller omlægning kræver en ny kreditvurdering; ellers skal budgettet bære afdraget.",
                  question="Har I fået en opgørelse fra realkreditinstituttet over ydelsen, når afdragsfriheden udløber?",
                  why="Ydelsen stiger, når afdraget starter, og det rammer budgettet direkte.",
                  evidence=[("information", i) for i in ids], amounts=[i for i in ids[1:] if i],
                  missing=[self.mangel("housing.mortgage.payment_after_interest_only", "Ydelse efter afdragsfrihedens "
                                       "udløb (lånedokument eller opgørelse).", "third_party", ["Budget efter udløb"], True),
                           self.mangel("housing.property_value", "Aktuel ejendomsværdi (vurdering).", "bank",
                                       ["Mulighed for ny afdragsfrihed eller omlægning"], False)],
                  consequence=f"Fra {dato} skal ydelsen med afdrag betales.", confidence="unresolved",
                  critical=None)

    def r_rente(self):
        k = self.k
        if k.val("housing.mortgage.rate_type") != "Variabel":
            return
        rate = _rente_pct(k.val("housing.mortgage.rate"))
        bal = k.num("housing.mortgage.balance_customer_share") or k.num("housing.mortgage.balance")
        ids = [k.iid("housing.mortgage.rate_type"), k.iid("housing.mortgage.rate"),
               k.iid("housing.mortgage.balance_customer_share") or k.iid("housing.mortgage.balance")]
        self.card("BOL-RENTE", kind="finding", facets=["BOLIG", "BUDGET"], relation=self.relation("housing"),
                  headline=f"Variabel rente ({str(rate.normalize()).replace('.', ',')} %) på {dk(bal)} kr.: budgettet skal kunne bære en stigning",
                  need="Kunden overvejer at binde renten på boliglånet.",
                  finding=f"Realkreditlånet ({dk(bal)} kr., kundens andel) har variabel rente "
                          f"{str(rate.normalize()).replace('.', ',')} % (kundeoplyst). Sammenligning med fast rente kræver "
                          "lånetype, restløbetid og kurs; agenten bruger den højeste ydelse i budgettet.",
                  significance="Valget mellem fast og variabel rente er en afvejning af sikkerhed og pris; agenten anbefaler ikke.",
                  question="Hvilken lånetype og restløbetid har I, og hvor stor en rentestigning kan budgettet bære?",
                  why="Ved variabel rente kan ydelsen stige ved næste rentetilpasning.",
                  evidence=[("information", i) for i in ids], amounts=[i for i in ids[1:] if i],
                  missing=[self.mangel("housing.mortgage.loan_details", "Lånetype, restløbetid, næste rentetilpasning og "
                                       "kursværdi (låneoversigt).", "third_party", ["Sammenligning fast/variabel"], True),
                           self.mangel("housing.property_value", "Aktuel ejendomsværdi.", "bank", ["Omlægning"], False)],
                  confidence="unresolved")

    # --- bolighandel (køb før salg) ---------------------------------------------------------------
    def r_handel(self):
        k = self.k
        rel = self.relation("housing")
        price = k.num("housing.agreed_price", GL)
        asking = k.num("housing.asking_price", GL)
        mort = k.num("housing.mortgage.balance")
        bank = k.num("debt.bank_loan.balance")
        costs = k.num("housing.sale_costs", GL)
        redemption = (mort + bank) if mort is not None and bank is not None else None
        red_ids = [k.iid("housing.mortgage.balance"), k.iid("debt.bank_loan.balance")]
        cond = k.val("housing.sale_agreement.condition", GL)

        # Provenu
        net = bolig.seller_net(price, redemption, costs, "aftalt pris")
        c_net = self.calc("provenu", net, "housing.seller_net", [k.iid("housing.agreed_price", GL), *red_ids,
                                                                k.iid("housing.sale_costs", GL)], "BOL §5 pkt. 2")
        status = bolig.proceeds_status(bolig.ProceedsEvidence(asking_price_documented=asking is not None,
                                                              signed_agreement=price is not None,
                                                              agreement_conditional=bool(cond)))
        ps = status.details["proceeds_status"]
        ps_da = {"expected": "forventet", "agreed_conditional": "aftalt-betinget", "final": "endeligt",
                 "available": "disponibelt"}[ps]
        prov_card = self.card("BOL-PROVENU", kind="finding", scope=["household"], facets=["BOLIG"], relation=rel,
                              headline=f"Forventet provenu {dk(net.value)} kr. er {ps_da} og ikke disponibelt",
                              need="Provenuet fra salget skal finansiere en del af købet.",
                              finding=f"Forventet provenu {dk(net.value)} kr. ({dk(price)} − indfrielse {dk(redemption)} − "
                                      f"salgsomkostninger {dk(costs)}) før indfrielseskurs. Status: {ps_da}. Beløbet er ikke "
                                      "disponibelt og må ikke bruges som egenfinansiering, før det er frigivet (D-15).",
                              significance="Bliver salget ikke gennemført, mangler provenuet i finansieringen af købet.",
                              question="Hvornår forventer køber at løfte sit finansieringsforbehold?",
                              why="Salgsaftalen har et forbehold, så provenuet er betinget.",
                              evidence=[("calculation", c_net), ("information", k.iid("housing.sale_agreement.condition", GL))],
                              amounts=[c_net],
                              missing=[self.mangel("housing.redemption_estimate", "Indfrielsestilbud på realkreditlånet "
                                                   "(kurs og beløb).", "bank", ["Provenu"], True)],
                              assumptions=["A-024", "A-025"], confidence="conditional")

        # Stresstest
        ptype = {"Ejerlejlighed": "owner_home", "Parcelhus": "owner_home", "Rækkehus": "owner_home",
                 "Andelsbolig": "cooperative"}.get(k.val("housing.property_type", GL))
        st = bolig.stressed_net(asking, ptype, redemption, costs)
        c_st = self.calc("stresstest", st, "housing.stressed_net", [k.iid("housing.asking_price", GL), *red_ids,
                                                                    k.iid("housing.sale_costs", GL)], "BOL §5 / A-020")
        self.card("BOL-STRESS", kind="finding", scope=["household"], facets=["BOLIG"], relation=rel,
                  headline=f"Stresstest af salget: provenu {dk(st.value)} kr. ved lavere salgspris",
                  need="Køb før salg skal kunne bæres, hvis lejligheden sælges billigere.",
                  finding=(f"Udbudspris {dk(asking)} kr. − {self.haircut().normalize()} % = {dk(asking * (100 - self.haircut()) / 100)} kr. "
                           f"Stresset provenu {dk(st.value)} kr. ({st.expression}) mod forventet {dk(net.value)} kr."
                           if st.known else st.expression),
                  significance="Brofinansieringen skal dimensioneres efter det stressede provenu, ikke det forventede.",
                  question="Hvad sker der med jeres økonomi, hvis salget falder bort, og lejligheden skal sælges igen?",
                  why="Ved køb før salg vurderes risikoen ved et lavere salg (A-020).",
                  evidence=[("calculation", c_st), ("card", prov_card["card_id"])], amounts=[c_st],
                  missing=[self.mangel("housing.redemption_estimate", "Indfrielsestilbud.", "bank", ["Stresset provenu"], False)],
                  assumptions=["A-020"], confidence="conditional")

        # Deponering og udbetaling
        dep = k.val("housing.purchase_agreement.deposit", NY)
        if dep:
            amount, due = Decimal(str(dep["amount"])), dep.get("due_date")
            sav = k.num("savings.balance")
            pay = bolig.payment_scenarios(amount, sav, None)
            c_pay = self.calc("udbetaling", pay, "housing.payment_scenarios",
                              [k.iid("housing.purchase_agreement.deposit", NY), k.iid("savings.balance")], "BOL §5 pkt. 1")
            dl = self.frist(basis="Købsaftalens bestemmelse om deponering", obligated="Køber",
                            start_event="Købsaftalen", start_time=None, calendar="explicit_date", duration=None,
                            last_time=due, recipient="Sælgers advokat/ejendomsmægler", form="Deponering/bankgaranti",
                            proof="Kvittering for deponering")
            self.card("BOL-DEPON", kind="deadline", scope=["household"], facets=["BOLIG"], relation=rel,
                      headline=f"Deponering af {dk(amount)} kr. senest {_dmy(due)}",
                      need="Købesummens udbetaling skal deponeres rettidigt.",
                      finding=f"Købsaftalen kræver deponering af {dk(amount)} kr. senest {due}.",
                      significance="Overskrides fristen, kan sælger hæve handlen.",
                      question="Hvilke midler skal bruges til deponeringen, eller skal der stilles bankgaranti?",
                      why="Datoen står i købsaftalen.",
                      evidence=[("information", k.iid("housing.purchase_agreement.deposit", NY))],
                      amounts=[k.iid("housing.purchase_agreement.deposit", NY)], missing=[], deadline=dl,
                      consequence="Sælger kan hæve handlen ved manglende deponering.",
                      critical="Dokumenteret frist i købsaftalen")
            if pay.known:
                self.card("BOL-UDB", kind="finding", scope=["household"], facets=["BOLIG", "BUDGET"], relation=rel,
                          headline=f"Udbetalingen mangler {dk(pay.value)} kr. ud over den frie opsparing",
                          need="Udbetalingen skal finansieres, før provenuet fra salget er frigivet.",
                          finding=f"Udbetaling {dk(amount)} kr. mod fri opsparing {dk(sav)} kr.: der mangler {dk(pay.value)} kr. "
                                  "plus købsomkostninger, indtil provenuet er disponibelt.",
                          significance="Forskellen kræver udlægskredit, gave eller lån, og provenuet kan ikke bruges endnu.",
                          question="Kommer der andre midler, fx den planlagte gave, inden deponeringsfristen?",
                          why="Provenuet er ikke disponibelt, så udbetalingen hviler på opsparingen.",
                          evidence=[("calculation", c_pay), ("card", prov_card["card_id"])], amounts=[c_pay],
                          missing=[self.mangel("housing.financing.approval", "Bevilling af brofinansiering/udlægskredit.",
                                               "bank", ["Finansiering af udbetaling"], True)],
                          confidence="conditional", escalation="Kredit")

        # Fortrydelsesfrist (lovkrav, købers fortrydelsesret) dannes af lovkontrollen.
        # Finansieringsforbehold i salgsaftalen
        if cond:
            sig = k.val("housing.sale_agreement.buyer_signature_date", GL)
            start = date.fromisoformat(sig) if sig else None
            r = kalender.add_weekdays(start, 10)
            cid = self.calc("forbehold", r, "calendar.add_weekdays",
                            [k.iid("housing.sale_agreement.condition", GL)], "BOL §6 / A-045")
            dl = self.frist(basis=f"Salgsaftalens forbehold: {cond}", obligated="Køber af lejligheden",
                            start_event="Købers underskrift", start_time=sig, calendar="weekdays",
                            duration={"value": 10, "unit": "weekdays"} if True else None,
                            last_time=r.value if r.known else None, recipient="Sælger (kunden)",
                            form="Skriftlig meddelelse", calc_ref=cid)
            self.card("BOL-FORBEH", kind="deadline", scope=["household"], facets=["BOLIG"], relation=rel,
                      headline="Købers finansieringsforbehold: frist muligvis i gang – afklar straks" if not r.known
                      else f"Købers finansieringsforbehold udløber {r.value}",
                      need="Det skal vides, hvornår salget bliver ubetinget.",
                      finding=f"{cond}. " + ("Købers underskriftsdato mangler, så der vises ingen slutdato (R-K05)."
                                             if not r.known else r.expression),
                      significance="Indtil forbeholdet er bortfaldet, er salget og dermed provenuet betinget.",
                      question="Hvornår underskrev køber salgsaftalen?",
                      why="Fristen løber fra købers underskrift, som ikke er dokumenteret.",
                      evidence=[("information", k.iid("housing.sale_agreement.condition", GL)), ("calculation", cid)],
                      amounts=[], deadline=dl,
                      missing=[self.mangel("housing.sale_agreement.buyer_signature_date", "Købers underskriftsdato "
                                           "(underskrevet salgsaftale).", "third_party", ["Fristens slutdato"], True)],
                      critical="Frist, der muligvis løber" if not r.known else None)

        # Dokumentmangelliste
        dok = [r for r in k.mangler() if r["concept"].startswith(("housing.", "budget.housing"))]
        if dok:
            navne = {"housing.document.electrical_report": "elinstallationsrapport",
                     "housing.document.ownership_insurance_offer": "tilbud på ejerskifteforsikring",
                     "housing.document.land_register_extract": "tingbogsattest",
                     "housing.financing.approval": "bevilling af finansiering",
                     "housing.redemption_estimate": "indfrielsestilbud",
                     "housing.sale_agreement.buyer_signature_date": "købers underskriftsdato",
                     "budget.housing_costs_new_monthly": "budget for den nye bolig"}
            liste = [navne.get(r["concept"], r["concept"]) for r in dok]
            self.card("BOL-DOK", kind="data_gap", scope=["household"], facets=["BOLIG"], relation=rel,
                      headline=f"Bolighandlen mangler {len(dok)} dokumenter",
                      need="Finansieringen kan først bevilges, når bolighandlens dokumenter foreligger.",
                      finding="Mangler: " + ", ".join(liste) + ".",
                      significance="Rådgiveren bør bede om dem før mødet.",
                      question="Kan I sende de manglende dokumenter inden mødet?",
                      why="Dokumenterne er markeret som ikke modtaget i sagen.",
                      evidence=[("information", r["info_id"]) for r in dok], amounts=[],
                      missing=[self.mangel(r["concept"], navne.get(r["concept"], r["concept"]).capitalize() + ".",
                                           "bank" if "financing" in r["concept"] or "redemption" in r["concept"] else "customer",
                                           ["Bolighandlen"], True) for r in dok])


def analyser(k: Kundedata, meeting: dict, created_at: str, moede: dict) -> BoligAgent:
    a = BoligAgent(k, meeting, created_at, moede)
    a.run()
    return a
