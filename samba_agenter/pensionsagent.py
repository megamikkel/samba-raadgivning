"""Pensionsagent v0.1 (lag 1, AB-033). Viden: VM-E, PEN-specifikationen, D-14 (prognoser dokumenterer ikke ret).

Regler (deterministiske):
- PEN-STOP    Kunden vil stoppe før folkepensionsalderen: årene uden folkepension; om det kan lade sig gøre,
              kræver ordningernes type, udbetalingsregler og prognose (dokumenteret udbetalingsalder pr. aftale).
- PEN-FLERE   Flere ordninger: type og udbyder mangler, så samling kan ikke vurderes.
- PEN-SELVST  Selvstændig uden arbejdsgiverordning: indbetalingen i procent af personlig indkomst; dækning mangler.
Agenten anbefaler ikke flytning eller samling (IDD/MiFID) og bruger ikke prognoser som dokumentation.
"""
from __future__ import annotations

from decimal import Decimal

from samba_motor import pension

from .kort import Builder, andel, dk
from .opslag import Kundedata


class PensionsAgent(Builder):
    domain, prefix = "pension", "pension"

    def run(self, aar: int):
        self.aar = aar
        self.r_stop()
        self.r_flere()
        self.r_selvst()

    def r_stop(self):
        k = self.k
        plan = k.num("pension.planned_retirement_age")
        if plan is None:
            return
        fy = k.num("person.birth_year")
        fpa = k.num("pension.state_pension_age")
        total = k.num("pension.total_value")
        alder = (self.aar - int(fy)) if fy is not None else None
        ids = [k.iid("pension.planned_retirement_age"), k.iid("person.birth_year"), k.iid("pension.state_pension_age"),
               k.iid("pension.total_value")]
        payout = pension.earliest_payout_age("alle", [])     # ingen dokumenteret udbetalingsalder i sagen
        cid = self.calc("udbetalingsalder", payout, "pension.earliest_payout_age", ids[:1], "PEN §5 / D-14")
        dele = [f"Kunden ({alder} år) vil stoppe som {int(plan)}-årig." if alder is not None else
                f"Kunden vil stoppe som {int(plan)}-årig."]
        if fpa is not None:
            dele.append(f"Folkepensionsalder {int(fpa)} år ({k.status('pension.state_pension_age') == 'customer_stated' and 'kundeoplyst' or 'registreret'}): "
                        f"{int(fpa - plan)} år uden folkepension.")
        if total is not None:
            dele.append(f"Pensionsformue {dk(total)} kr. ({'kundeoplyst' if k.status('pension.total_value') == 'customer_stated' else 'registreret'}).")
        dele.append("Om ordningerne kan udbetales fra den alder, og hvor meget de giver, kendes ikke.")
        miss = [self.mangel("pension.agreement_terms", "Type, udbyder og tidligste udbetalingsalder for hver ordning "
                            "(aftalevilkår, ikke prognose).", "third_party", ["Om kunden kan stoppe", "Udbetalingsplan"], True),
                self.mangel("pension.pensionsinfo", "Udskrift fra PensionsInfo med prognoser.", "customer",
                            ["Indkomst efter pensionering"], True)]
        if fpa is None:
            miss.append(self.mangel("pension.state_pension_age", "Folkepensionsalder ud fra fødselsdato.", "bank",
                                    ["År uden folkepension"], True))
        self.card("PEN-STOP", kind="data_gap", facets=["PENSION"], relation=self.relation("pension"),
                  headline=f"Kan kunden stoppe som {int(plan)}-årig? Det kræver ordningernes vilkår",
                  need="Kunden vil vide, om økonomien kan bære at stoppe før folkepensionsalderen.",
                  finding=" ".join(dele),
                  significance="Svaret afhænger af udbetalingsregler, skat ved udbetaling og modregning i offentlige ydelser.",
                  question="Må vi hente dine pensionsoplysninger fra PensionsInfo?",
                  why="En prognose dokumenterer ikke retten til udbetaling (D-14); aftalevilkårene mangler.",
                  evidence=[("information", i) for i in ids] + [("calculation", cid)],
                  amounts=[i for i in ids if i and i != ids[0]], missing=miss, escalation="Pension")

    def r_flere(self):
        k = self.k
        n = k.num("pension.agreement_count")
        if n is None or n < 2:
            return
        total = k.num("pension.total_value")
        ids = [k.iid("pension.agreement_count"), k.iid("pension.total_value")]
        self.card("PEN-FLERE", kind="finding", facets=["PENSION"], relation=self.relation("pension"),
                  headline=f"{int(n)} pensionsordninger ({dk(total)} kr.): samling kan ikke vurderes endnu",
                  need="Kunden har flere ordninger, som kan have forskellige omkostninger og dækninger.",
                  finding=f"{int(n)} pensionsordninger på i alt {dk(total)} kr. (kundeoplyst). Type, udbyder, omkostninger "
                          "og forsikringsdækninger mangler, så det kan ikke vurderes, om de bør samles.",
                  significance="En samling kan koste dækninger eller garantier; det kræver ordningernes vilkår.",
                  question="Må vi se dine pensionsordninger i PensionsInfo?",
                  why=f"Kunden har {int(n)} ordninger uden kendt type.",
                  evidence=[("information", i) for i in ids], amounts=ids,
                  missing=[self.mangel("pension.agreement_types", "Type, udbyder, omkostninger og dækninger pr. ordning.",
                                       "customer", ["Samling af ordninger"], True)],
                  confidence="unresolved", escalation="Pension")

    def r_selvst(self):
        k = self.k
        if k.val("income.employment_type") != "Selvstændig":
            return
        contrib = k.num("pension.contribution_yearly")
        pi = k.num("tax.personal_income_yearly")
        ids = [k.iid("income.employment_type"), k.iid("pension.contribution_yearly"), k.iid("tax.personal_income_yearly")]
        pct_txt = f" Det svarer til {str(andel(contrib, pi)).replace('.', ',')} % af den personlige indkomst {dk(pi)} kr." \
            if contrib is not None and pi else ""
        self.card("PEN-SELVST", kind="finding", facets=["PENSION"], relation=self.relation("pension"),
                  headline="Selvstændig uden arbejdsgiverordning: pension og dækning skal afklares",
                  need="Selvstændige skal selv sørge for pensionsopsparing og forsikring ved sygdom og død.",
                  finding=f"Kunden er selvstændig og indbetaler {dk(contrib)} kr. om året (kundeoplyst).{pct_txt} Ordningernes "
                          "type og forsikringsdækninger mangler, så tilstrækkelighed kan ikke vurderes.",
                  significance="Uden arbejdsgiverordning er der ofte ingen dækning ved tab af erhvervsevne [verificeres].",
                  question="Hvilke pensions- og forsikringsordninger har du gennem virksomheden?",
                  why="Selvstændige har ingen arbejdsgiverbetalt pension og dækning.",
                  evidence=[("information", i) for i in ids], amounts=[i for i in ids[1:] if i],
                  missing=[self.mangel("pension.agreement_types", "Ordningernes type og dækninger.", "customer",
                                       ["Tilstrækkelighed", "Forsikringsbehov"], True)],
                  confidence="unresolved", escalation="Pension")


def analyser(k: Kundedata, meeting: dict, created_at: str, moede: dict, aar: int = 2026) -> PensionsAgent:
    a = PensionsAgent(k, meeting, created_at, moede)
    a.run(aar)
    return a
