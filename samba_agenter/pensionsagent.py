"""Pensionsagent v0.1 (lag 1, AB-033). Viden: VM-E, PEN-specifikationen, D-14 (prognoser dokumenterer ikke ret).

Regler (deterministiske):
- PEN-STOP    Kunden vil stoppe før folkepensionsalderen: årene uden folkepension; om det kan lade sig gøre,
              kræver ordningernes type, udbetalingsregler og prognose (dokumenteret udbetalingsalder pr. aftale).
- PEN-FLERE   Flere ordninger: type og udbyder mangler, så samling kan ikke vurderes.
- PEN-SELVST  Selvstændig uden arbejdsgiverordning: indbetalingen i procent af personlig indkomst; dækning mangler.
- PEN-VILKAAR Et pensionsvilkår er forældet (A-056) eller gælder en ordning, der er overført: indhent aktuelle vilkår,
              før udbetalingsalder og overførsel vurderes (forordning 2017/565 art. 54, stk. 7; D-14).
- PEN-UDBET   Tidligste udbetalingsalder for overførte midler efter PBL § 1 a, note 1 og § 42 A, stk. 2 (motoren).
- PEN-OVERF   Kunden spørger til overførsel: skattefri overførsel efter PBL §§ 41/41 A og aldersgrænsen efter § 42 A.
              Ingen anbefaling af flytning.
Kort, der kræver de aktuelle vilkår, har PEN-VILKAAR i `dependencies` (prioriteringsmotoren placerer indhentning først).
Agenten anbefaler ikke flytning eller samling (IDD/MiFID) og bruger ikke prognoser som dokumentation.
"""
from __future__ import annotations

import re
from decimal import Decimal

from samba_motor import pension

from .kort import Builder, andel, dk
from .opslag import Kundedata


def _d(iso: str | None) -> str:
    """ISO-dato som dansk dato (12/5 2016)."""
    if not iso:
        return "ukendt dato"
    y, m, d = str(iso)[:10].split("-")
    return f"{int(d)}/{int(m)} {y}"


class PensionsAgent(Builder):
    domain, prefix = "pension", "pension"

    def run(self, aar: int):
        self.aar = aar
        self.vilkaar_id = None
        self.r_vilkaar()
        self.r_udbet()
        self.r_overf()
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
        self._afhaenger(self.cards[-1])

    # --- dispositionens pensionsregler (PBL §§ 1 a, 41, 41 A, 42 A; LBK 1243/2024) ----------------------------
    def _afhaenger(self, c: dict):
        if self.vilkaar_id:
            c["dependencies"] = [self.vilkaar_id]
            c["conditions"] = ["De aktuelle vilkår for kundens pensionsordning er indhentet (se kortet om vilkår)."]

    def _ordninger(self):
        return [r for r in self.k.alle("pension.agreement") if isinstance(r.get("value"), dict)]

    def r_vilkaar(self):
        k = self.k
        terms = [r for r in k.alle("pension.terms") if isinstance(r.get("value"), dict)]
        aktuelle = self._ordninger()
        overfoert = {t["from_agreement_id"]: (a, t) for a in aktuelle for t in a["value"].get("transfers_in") or []}
        for r in terms:
            v = r["value"]
            aid = v.get("agreement_id")
            gammel = r["info_id"] in k.foraeldet
            erstattet = aid in overfoert
            if not (gammel or erstattet):
                continue
            dd = (r.get("source") or {}).get("document_date", "")[:10]
            dele = [f"Kundens dokument for ordning {aid} ({v.get('provider', 'ukendt udbyder')}) er fra {_d(dd)} og angiver "
                    f"udbetaling fra {v.get('earliest_payout_age')} år."]
            if gammel:
                f = k.foraeldet[r["info_id"]]
                dele.append(f"Det er {f['age_days']} dage gammelt ved mødet; grænsen er {f['max_days']} dage (A-056), så det er forældet.")
            ev = [("information", r["info_id"])]
            if erstattet:
                a, t = overfoert[aid]
                av = a["value"]
                adoc = (a.get("source") or {}).get("document_date", "")[:10]
                dele.append(f"PensionsInfo fra {_d(adoc)} viser, at ordning {aid} blev overført {_d(t['transfer_date'])} til ordning "
                            f"{av['agreement_id']} ({av.get('provider')}), oprettet {_d(av.get('created'))}. Dokumentet gælder "
                            "derfor en ordning, der ikke findes mere.")
                ev.append(("information", a["info_id"]))
                ny = f"ordning {av['agreement_id']} hos {av.get('provider')}"
            else:
                ny = f"ordning {aid}"
            miss = [self.mangel("pension.agreement_terms", f"Aktuelle vilkår for {ny}: aldersgrænse for udbetaling og "
                                "udbetalingsform (aftalevilkår eller bekræftelse fra udbyderen, ikke prognose).", "third_party",
                                ["Tidligste udbetaling", "Om kunden kan stoppe", "Overførsel"], True)]
            if erstattet and overfoert[aid][1].get("from_employer_administered") is None:
                miss.append(self.mangel("pension.transfer.employer_administered",
                                        f"Var ordning {aid} arbejdsgiveradministreret, eller fik den arbejdsgiverindbetaling "
                                        "inden for 36 måneder før overførslen? Afgør fristen i PBL § 42 A, stk. 2.",
                                        "third_party", ["Aldersgrænse efter overførsel"], True))
            c = self.card("PEN-VILKAAR", kind="data_gap", facets=["PENSION"], relation=self.relation("pension"),
                          headline=f"Pensionsbrevet fra {dd[:4]} kan ikke bruges: indhent de aktuelle vilkår først",
                          need="Kunden vil vide, hvornår pensionen kan udbetales; svaret skal bygge på de gældende vilkår.",
                          finding=" ".join(dele),
                          significance="Vurderingen af udbetalingsalder, stop som planlagt og overførsel afhænger af "
                                       "vilkårene. Indtil de foreligger, er disse vurderinger betingede.",
                          question=f"Må vi indhente de aktuelle vilkår for {ny}?",
                          why="Et forældet dokument eller et dokument for en ordning, der er overført, dokumenterer ikke "
                              "retten til udbetaling (D-14; forordning 2017/565 art. 54, stk. 7).",
                          evidence=ev, amounts=[], missing=miss, escalation="Pension",
                          notes="Lovgrundlag: PBL § 1 a, note 1 til § 1 a og § 42 A (LBK 1243/2024). [verificeres af Compliance]")
            self.vilkaar_id = c["card_id"]
            return

    def r_udbet(self):
        k = self.k
        fpa = k.num("pension.state_pension_age")
        for a in self._ordninger():
            av = a["value"]
            for t in av.get("transfers_in") or []:
                fpa_id = k.iid("pension.state_pension_age")
                from_res = pension.statutory_payout_age(t.get("from_created"), fpa)
                rec_res = pension.statutory_payout_age(av.get("created"), fpa)
                c_from = self.calc(f"graense-{t['from_agreement_id']}", from_res, "pension.statutory_payout_age",
                                   [a["info_id"]], "PBL note 1 til § 1 a")
                c_rec = self.calc(f"graense-{av['agreement_id']}", rec_res, "pension.statutory_payout_age",
                                  [a["info_id"], fpa_id], "PBL § 1 a")
                res = pension.payout_age_after_transfer(from_res.value, rec_res.value, av.get("created"),
                                                        t.get("transfer_date"), t.get("from_employer_administered"),
                                                        av.get("earlier_transfers_in_before"),
                                                        kind=t.get("kind", "par41"), whole_agreement=t.get("whole_agreement"),
                                                        amount=Decimal(str(t["amount"])) if t.get("amount") is not None else None,
                                                        from_created=t.get("from_created"),
                                                        from_has_transferred_funds=t.get("from_has_transferred_funds"),
                                                        may_create_17b=t.get("may_create_17b"))
                c_res = self.calc(f"udbetalingsalder-{av['agreement_id']}", res, "pension.payout_age_after_transfer",
                                  [a["info_id"], fpa_id], "PBL § 42 A, stk. 2")
                d = res.details
                if res.known:
                    headline = f"Tidligste udbetaling af ordning {av['agreement_id']}: {res.value} år (PBL § 42 A)"
                    kern = res.expression + "."
                else:
                    headline = (f"Tidligste udbetaling kan være {d.get('receiving_age')} år, ikke {d.get('from_age')}: "
                                "det afhænger af overførslen")
                    kern = (f"Ordning {t['from_agreement_id']} (oprettet {_d(t['from_created'])}) havde efter loven grænsen "
                            f"{d.get('from_age')} år. Ordning {av['agreement_id']} er oprettet {_d(av['created'])}; dens grænse er "
                            f"{d.get('receiving_age')} år (folkepensionsalder − 3, PBL § 1 a). Overførslen skete "
                            f"{_d(t['transfer_date'])}, {d.get('months_after_creation')} måneder efter oprettelsen. "
                            f"Gælder 12-månedersfristen: {d.get('if_12_months_da')}. Gælder 36-månedersfristen "
                            f"(arbejdsgiveradministreret): {d.get('if_36_months_da')} (PBL § 42 A, stk. 2).")
                miss = [self.mangel("pension.transfer.employer_administered",
                                    f"Var ordning {t['from_agreement_id']} arbejdsgiveradministreret (frist 36 måneder)?",
                                    "third_party", ["Aldersgrænse efter overførsel"], True)] if not res.known else []
                if not res.known and any("tidligere er overført" in m for m in res.missing):
                    miss.append(self.mangel("pension.transfer.earlier_transfers_in",
                                            f"Er der tidligere overført midler til ordning {av['agreement_id']}?",
                                            "third_party", ["Aldersgrænse efter overførsel"], True))
                c = self.card(f"PEN-UDBET", kind="finding", facets=["PENSION"], relation=self.relation("pension"),
                              headline=headline,
                              need="Kunden vil vide, fra hvilken alder pensionen kan udbetales.",
                              finding=kern,
                              significance="Grænsen afgør, om og hvordan kunden kan stoppe før folkepensionsalderen. "
                                           + _stk34(t, from_res.value, rec_res.value),
                              question="Var din gamle ordning en arbejdsgiverordning, og har du overført andre ordninger "
                                       "til den nye?",
                              why="Ved overførsel følger en lavere aldersgrænse kun med inden for fristen i PBL § 42 A, stk. 2.",
                              evidence=[("information", a["info_id"]), ("information", fpa_id), ("calculation", c_from),
                                        ("calculation", c_rec), ("calculation", c_res)],
                              amounts=[c_from, c_rec, c_res], missing=miss,
                              confidence=None if res.known else "unresolved", escalation="Pension",
                              notes="Lovgrundlag: PBL § 1 a og § 42 A, stk. 1-4 (LBK 1243/2024), læst 7/12 og 8/12 2026. "
                                    "Ændringslove til og med LOV 615/2026 gennemgået 8/12: ingen ændrer §§ 1 a, 41, 41 A, 42 A.")
                self._afhaenger(c)
                return

    def r_overf(self):
        k = self.k
        if self.relation("pension") != "direct" or not re.search(r"overf[øo]r|flytte|samle", self.request):
            return
        ordn = self._ordninger()
        if not ordn:
            return
        av = ordn[0]["value"]
        typ = av.get("type") or "ukendt type"
        regel = {"ratepension": "PBL § 41, stk. 1, nr. 3 (ratepension til ratepension)",
                 "livrente": "PBL § 41, stk. 1, nr. 1 (løbende udbetaling)",
                 "aldersopsparing": "PBL § 41 A"}.get(typ, "PBL §§ 41/41 A afhængigt af ordningstypen")
        c = self.card("PEN-OVERF", kind="finding", facets=["PENSION"], relation="direct",
                      headline=f"Overførsel af {typ} til banken: skattefri efter reglerne, men aldersgrænsen skal tjekkes",
                      need="Kunden spørger, om pensionen kan overføres til banken.",
                      finding=f"Ordning {av['agreement_id']} er en {typ} hos {av.get('provider')}. En overførsel til en "
                              f"tilsvarende ordning behandles ikke som ud- og indbetaling efter {regel}, når betingelserne er "
                              "opfyldt. Den afgivende ordnings aldersgrænse følger med (§ 42 A, stk. 1); er bankordningens "
                              "grænse højere, gælder fristen i § 42 A, stk. 2 igen.",
                      significance="Agenten anbefaler ikke flytning. Omkostninger, dækninger, garantier og evt. "
                                   "udbetalingsform skal sammenlignes, før kunden rådgives (IDD/MiFID).",
                      question="Hvad er vigtigst for dig ved en flytning: omkostninger, samling eller udbetalingen?",
                      why="Kunden spørger direkte til overførsel; reglerne i PBL §§ 41 og 42 A afgør skat og aldersgrænse.",
                      evidence=[("information", ordn[0]["info_id"])], amounts=[],
                      missing=[self.mangel("pension.transfer.comparison", "Sammenligning af omkostninger, dækninger og "
                                           "garantier i nuværende og ny ordning.", "bank", ["Rådgivning om flytning"], False)],
                      confidence="conditional", escalation="Pension",
                      notes="[verificeres af Compliance] Rådgivning om pensionsflytning kan være omfattet af IDD-regler.")
        self._afhaenger(c)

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


def _stk34(t: dict, fra, til) -> str:
    """Kort forklaring af, om § 42 A, stk. 3 og 4 er relevante for overførslen (læst i LBK 1243/2024 8/12 2026)."""
    kind = t.get("kind", "par41")
    if kind != "par41":
        return f"Overførslen er omfattet af {pension.OVERFOERSEL[kind]}; aldersgrænsen opretholdes på samme betingelser som stk. 1-2."
    if fra is not None and til is not None and fra > til:
        return ("Den afgivende ordning har den højeste grænse; ved overførsel af en hel ordning på et lille beløb "
                "fastholdes den modtagende ordnings grænse (§ 42 A, stk. 4).")
    return ("Stk. 3 (overførsel til pengeinstitut uden for §§ 41/41 A) og stk. 4 (små beløb fra ordning med højere grænse) "
            "gælder ikke her.")
