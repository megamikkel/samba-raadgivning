"""Investeringsagent v0.2 (lag 1, AB-032), deterministisk. Afløser LLM-prompten fra PR 4 som kortdanner:
tal og fund kommer fra samba_motor.investering og samba_motor.skat (F-023). Viden: INV-specifikationen, D-11.

Regler:
- INV-ANDEL   Aktieandel (look-through) i det frie depot mod profilens ramme (A-040/A-052). Med ASK, hvis den findes.
              Horisont: år til planlagt pension mod profilens tidshorisont (F-024).
- INV-KONC    Enkeltaktie over A-054 af depotet (koncentration). Agenten anbefaler ikke salg (D-11).
- INV-SALG    Gevinst/tab pr. position ved et fiktivt salg; skat fra skattemotoren (AB-003, F-010), én værdi.
- INV-EGNET   Egnethedsvurderingens dato og ændret mål; bæredygtighedspræferencer mangler.
- INV-SAMLET  Samlet billede: frit depot, aktiesparekonto og pension holdt op mod kundens risikoprofil (BEK 760 § 9:
              finansiel situation inkl. evne til at bære tab og risikovillighed). Ukendt fordeling giver et interval.
Ingen rådgivning om køb eller salg; kortene er forberedelse til rådgiverens egnethedsvurdering.
"""
from __future__ import annotations

from decimal import Decimal

from samba_motor import investering, skat
from samba_motor.core import Parameters

from .kort import Builder, andel, dk
from .opslag import Kundedata


def _eq(v: dict) -> Decimal | None:
    ac = (v or {}).get("asset_class")
    return Decimal(100) if ac == "Aktier" else Decimal(0) if ac == "Obligationer" else None


def _navn(v: dict) -> str:
    return (v or {}).get("name") or (v or {}).get("isin") or (v or {}).get("isin_fiktiv") or "ukendt"


def _pp(v: Decimal) -> str:
    return str(abs(v).quantize(Decimal("0.1"))).replace(".", ",")


class InvesteringsAgent(Builder):
    domain, prefix = "investment", "inv"

    def run(self, aar: int):
        self.aar = aar
        self.p = Parameters()
        pos = [r for r in self.k.alle("investment.position.market_value") if "ASK" not in r["subject"]]
        if not pos:
            return
        self.pos = pos
        self.r_andel()
        self.r_samlet()
        self.r_konc()
        self.r_salg()
        self.r_egnet()

    def r_andel(self):
        k = self.k
        prof = k.val("investment.profile.name")
        ps = [investering.Position(_navn(r["value"]), Decimal(str(r["value"]["market_value"])), _eq(r["value"]))
              for r in self.pos]
        lt = investering.look_through(ps)
        ids = [r["info_id"] for r in self.pos]
        c1 = self.calc("aktieandel", lt, "investment.look_through", ids, "INV §6 ANDEL")
        gap = investering.profile_gap(lt, prof) if prof else None
        c2 = self.calc("profilafvigelse", gap, "investment.profile_gap", ids + [k.iid("investment.profile.name")],
                       "INV §6 ANDEL") if gap is not None else None
        ekstern = [r for r in self.pos if r.get("status") == "customer_stated"]
        ask = k.alle("investment.ask.market_value")
        within = gap is not None and gap.known and gap.value == 0
        if within and self.relation("investment") != "direct":
            return
        aid = (gap.parameters or ["A-040"])[0] if gap is not None else "A-040"
        try:
            lo, hi = self.p.get(aid, prof, "equity_min_pct"), self.p.get(aid, prof, "equity_max_pct")
            ramme = f"{lo}–{hi} %"
            hor = self.p.get(aid, prof, "horizon_years") if aid == "A-040" else None
        except (KeyError, TypeError):
            ramme, hor = "ukendt", None
        txt = [f"Aktieandel {str(lt.value.quantize(Decimal('0.1'))).replace('.', ',')} % i det frie depot "
               f"({dk(lt.details['equity_exposure'])} af {dk(lt.details['total'])} kr.)" if lt.known else lt.expression]
        if gap is not None and gap.known:
            pos_ = gap.details.get("position")
            txt.append(f"mod profil {prof} ({ramme}{', demoramme A-052' if aid == 'A-052' else ''}): "
                       + ("inden for rammen." if gap.value == 0 else f"{_pp(gap.value)} procentpoint {pos_} rammen."))
        amounts = [c1] + ([c2] if c2 else [])
        if ask and lt.known:
            ask_v = sum((Decimal(str(r["value"])) for r in ask), Decimal(0))
            lt2 = investering.look_through(ps + [investering.Position("Aktiesparekonto", ask_v,
                                                                       Decimal(100) if "GLOBAL" in ask[0]["subject"] else None)])
            c3 = self.calc("aktieandel-med-ask", lt2, "investment.look_through", ids + [r["info_id"] for r in ask], "INV §6 ANDEL")
            amounts.append(c3)
            if lt2.known:
                txt.append(f"Med aktiesparekontoen {str(lt2.value.quantize(Decimal('0.1'))).replace('.', ',')} %; "
                           "hvilken opgørelse profilen gælder for, afhænger af egnethedsvurderingen.")
        if ekstern:
            txt.append("Depot i anden bank på " + dk(sum(Decimal(str(r["value"]["market_value"])) for r in ekstern)) +
                       " kr. er kundeoplyst.")
        miss = []
        plan, fy = k.num("pension.planned_retirement_age"), k.num("person.birth_year")
        if plan is not None and fy is not None:
            aar_til = int(plan) - (self.aar - int(fy))
            if hor is not None:
                kort = aar_til < int(hor)
                txt.append(f"Kunden vil stoppe om ca. {aar_til} år; profilens tidshorisont er {hor} år"
                           + (": horisonten kan være for kort til profilen." if kort else "."))
            else:
                txt.append(f"Kunden vil stoppe om ca. {aar_til} år; profilens tidshorisont kendes ikke, så horisonten kan være kort.")
                miss.append(self.mangel("investment.profile.horizon", "Profilens tidshorisont [LSB leverer].", "bank",
                                        ["Horisontcheck"], False))
        if aid == "A-052":
            miss.append(self.mangel("investment.profile.frame", "Profilrammen er en demoramme fra datasættet (A-052, "
                                    "Q-53) [LSB leverer: faktiske profiler].", "bank", ["Profilafvigelse"], False))
        if ekstern:
            miss.append(self.mangel("investment.external_custody", "Depotoversigt fra den anden bank.", "customer",
                                    ["Aktieandel"], False))
        if gap is not None and gap.known:   # rammen er en antagelse (A-040/A-052), så konklusionen er højst betinget
            miss.append(self.mangel("investment.profile.frame_approved", f"Profilrammen {ramme} er en fiktiv antagelse "
                                    f"({aid}) [LSB leverer].", "bank", ["Profilafvigelse"], False))
        over = gap is not None and gap.known and gap.value > 0
        self.card("INV-ANDEL", kind="finding", facets=["INVESTERING"], relation=self.relation("investment"),
                  headline=(f"Aktieandel over profil {prof}: {_pp(gap.value)} procentpoint over rammen" if over else
                            f"Aktieandel {str(lt.value.quantize(Decimal('0.1'))).replace('.', ',')} % mod profil {prof}"
                            if lt.known else "Aktieandel kan kun opgøres som interval"),
                  need="Kundens investeringer skal passe til kundens profil og tidshorisont.",
                  finding=" ".join(txt),
                  significance="En afvigelse er et emne for egnethedsvurderingen. Agenten anbefaler ikke salg (D-11).",
                  question="Passer den nuværende risiko til, hvad du ønsker, og hvornår skal du bruge pengene?",
                  why="Aktieandelen er beregnet pr. position og holdt op mod profilens ramme.",
                  evidence=[("information", i) for i in ids] + [("calculation", a) for a in amounts], amounts=amounts,
                  missing=miss, assumptions=[aid] if gap is not None else [], escalation="Investering",
                  confidence="conditional" if lt.known else None)

    def r_samlet(self):
        """BEK 760 § 9 (RS-BEK760-9): investeringerne ses i sammenhæng med kundens samlede formue og risikoprofil."""
        k = self.k
        ask = k.alle("investment.ask.market_value")
        pen = k.rec("pension.total_value")
        pen_v = k.num("pension.total_value")
        if not ask and (pen_v is None or pen_v == 0):
            return
        prof = k.val("investment.profile.name")
        ps = [investering.Position(_navn(r["value"]), Decimal(str(r["value"]["market_value"])), _eq(r["value"]))
              for r in self.pos]
        dep = sum((p.market_value for p in ps), Decimal(0))
        ids = [r["info_id"] for r in self.pos]
        dele = [f"frit depot {dk(dep)} kr."]
        alle = list(ps)
        if ask:
            ask_v = sum((Decimal(str(r["value"])) for r in ask), Decimal(0))
            alle.append(investering.Position("Aktiesparekonto", ask_v, Decimal(100) if "GLOBAL" in ask[0]["subject"] else None))
            ids += [r["info_id"] for r in ask]
            dele.append(f"aktiesparekonto {dk(ask_v)} kr.")
        pen_eq = k.num("pension.equity_share_pct")
        if pen_v:
            alle.append(investering.Position("Pension", pen_v, pen_eq))
            ids.append(pen["info_id"])
            dele.append(f"pension {dk(pen_v)} kr. ({'kundeoplyst' if pen.get('status') == 'customer_stated' else 'registreret'})")
        lt = investering.look_through(alle)
        cid = self.calc("aktieandel-samlet", lt, "investment.look_through", ids, "INV §6 ANDEL / BEK 760 § 9")
        total = sum((p.market_value for p in alle), Decimal(0))
        andel_dep = andel(dep, total)

        def p1(v):
            return str(Decimal(str(v)).quantize(Decimal("0.1"))).replace(".", ",")
        if lt.known:
            aktie = f"Samlet aktieandel {p1(lt.value)} %."
        elif lt.interval is not None:
            aktie = (f"Samlet aktieandel mellem {p1(lt.interval[0])} % og {p1(lt.interval[1])} %, fordi fordelingen i "
                     + ("pensionen" if pen_v and pen_eq is None else "en del af formuen") + " ikke kendes.")
        else:
            aktie = "Den samlede aktieandel kan ikke opgøres."
        miss = []
        if pen_v and pen_eq is None:
            miss.append(self.mangel("pension.investment_profile", "Investeringsprofil eller aktieandel i pensionsordningerne "
                                    "(PensionsInfo eller udbyder).", "customer", ["Samlet risiko"], False))
        miss.append(self.mangel("investment.loss_capacity", "Kundens evne til at bære tab set i forhold til hele formuen "
                                "(BEK 760 § 9, stk. 1, nr. 2).", "customer", ["Egnethed"], False))
        self.card("INV-SAMLET", kind="finding", facets=["INVESTERING", "PENSION"], relation=self.relation("investment"),
                  headline=f"Samlet billede: det frie depot er {p1(andel_dep)} % af formuen på {dk(total)} kr.",
                  need="Investeringerne skal passe til kundens samlede økonomi, tabsevne og risikovillighed.",
                  finding="Formuen består af " + ", ".join(dele) + ". " + aktie
                          + (f" Profilen {prof} er registreret for depotet; om den dækker pension og aktiesparekonto, "
                             "fremgår ikke (Q-32)." if prof else ""),
                  significance="Risikoen i depotet skal ses sammen med risikoen i pensionen. Agenten anbefaler ikke "
                               "køb eller salg (D-11).",
                  question="Hvordan er din pension investeret, og hvor stort et fald i hele formuen kan du leve med?",
                  why="BEK 760 § 9 kræver oplysninger om kundens finansielle situation, herunder evne til at bære tab, "
                      "og risikovillighed, før der rådgives.",
                  evidence=[("information", i) for i in ids] + [("calculation", cid)], amounts=[cid], missing=miss,
                  escalation="Investering", confidence="conditional",
                  notes="Lovgrundlag: BEK nr. 760 af 14/06/2024 § 9 (læst 7/12 2026). [verificeres af Compliance]")

    def r_konc(self):
        total = sum(Decimal(str(r["value"]["market_value"])) for r in self.pos)
        if not total:
            return
        graense = self.p.dec("A-054", "single_stock_flag_pct")
        for r in self.pos:
            v = r["value"]
            if v.get("instrument_type") != "Enkeltaktie":
                continue
            a = andel(Decimal(str(v["market_value"])), total)
            if a <= graense:
                continue
            self.card(
                f"INV-KONC-{(v.get('isin') or v.get('isin_fiktiv'))}", kind="risk_flag", facets=["INVESTERING"],
                relation=self.relation("investment"),
                headline=f"Koncentration: {_navn(v)} er {str(a).replace('.', ',')} % af depotet",
                need="Kunden skal kende risikoen ved en stor enkeltaktie.",
                finding=f"{_navn(v)} ({dk(v['market_value'])} kr.) udgør {str(a).replace('.', ',')} % af depotet på "
                        f"{dk(total)} kr. Grænsen for flag er {graense} % (A-054, fiktiv). Agenten anbefaler ikke salg (D-11).",
                significance="Én aktie kan give store udsving, uanset den samlede aktieandel.",
                question=f"Hvor stor en del af formuen ønsker du at have i {_navn(v)}?",
                why="En enkelt aktie udgør en stor del af depotet.",
                evidence=[("information", r["info_id"])], amounts=[r["info_id"]],
                missing=[], assumptions=["A-054"], escalation="Investering")

    def r_salg(self):
        k = self.k
        if not ("sælge" in self.request or "salg" in self.request):
            return
        rows = [r for r in self.pos if (r["value"] or {}).get("acquisition_cost") is not None]
        if not rows:
            return
        s = skat.Satser(str(self.aar))
        aktie = []
        dele = []
        for r in rows:
            v = r["value"]
            g = Decimal(str(v["market_value"])) - Decimal(str(v["acquisition_cost"]))
            lager = "lager" in str(v.get("tax_treatment_fiktiv", ""))
            note = " (lagerbeskattet, årets ændring mangler)" if lager else (" (kapitalindkomst)" if v.get("asset_class") == "Obligationer" else "")
            dele.append(f"{_navn(v).replace('Fiktiv ', '').split(' (')[0]} {'+' if g >= 0 else '−'}{dk(abs(g))}{note}")
            if v.get("asset_class") == "Aktier":
                aktie.append((Decimal(str(v["market_value"])), Decimal(str(v["acquisition_cost"])),
                              "lager" if lager else "realisation"))
        ytd = k.num("tax.share_income_ytd")
        sale = investering.sale_scenario(aktie, Decimal(0), s, ytd)
        cid = self.calc("salg", sale, "investment.sale_scenario", [r["info_id"] for r in rows] + [k.iid("tax.share_income_ytd")],
                        "INV §6 SKAT / VM-F §3", scenario=f"salg-alt-{self.aar}")
        tax_txt = (f" Skat af aktiegevinsten {dk(sale.details['gain_realisation'])} kr. ved salg i {self.aar}: "
                   f"{dk(sale.details['tax'])} kr. (skattemotoren; se skattekortet om fordeling over årsskiftet)."
                   if sale.known else " Skatten kan ikke beregnes uden årets øvrige aktieindkomst.")
        self.card("INV-SALG", kind="finding", facets=["INVESTERING", "SKAT"], relation=self.relation("investment"),
                  headline="Gevinst og tab ved et salg: skatten følger af skattemotoren",
                  need="Kunden overvejer at sælge og vil kende konsekvensen.",
                  finding="Gevinst/tab brutto (kurs − anskaffelse): " + "; ".join(dele) + "." + tax_txt,
                  significance="Skat ved salg er én værdi i hele mødet. Agenten anbefaler ikke salg eller timing (D-11).",
                  question="Har du realiseret andre gevinster eller tab i år, også i andre banker?",
                  why="Et salg udløser skat af gevinsten, som afhænger af årets øvrige aktieindkomst.",
                  evidence=[("information", r["info_id"]) for r in rows] + [("calculation", cid)], amounts=[cid],
                  missing=[self.mangel("investment.position.value_start_of_year", "Værdi primo året for lagerbeskattede "
                                       "positioner.", "bank", ["Årets lagerskat"], False),
                           self.mangel("tax.share_income_ytd.other_banks", "Aktieindkomst i år i andre banker.", "customer",
                                       ["Skat ved salg"], False)],
                  escalation="Investering")

    def r_egnet(self):
        k = self.k
        sd = k.val("investment.suitability.last_updated")
        goal = k.rec("investment.goal")
        if sd is None:
            return
        esg = k.status("investment.sustainability_preferences")
        miss = [self.mangel("investment.suitability.update", "Opdateret egnethedsvurdering (mål, horisont, risiko, "
                            "tabsevne).", "bank", ["Investeringsrådgivning"], True)]
        if esg == "missing":
            miss.append(self.mangel("investment.sustainability_preferences", "Kundens bæredygtighedspræferencer.",
                                    "customer", ["Egnethed"], True))
        goal_txt = f" Kundens mål er nu: \"{goal['value']}\" (kundeoplyst)." if goal else ""
        self.card("INV-EGNET", kind="data_gap", facets=["INVESTERING", "EGNETHED"], relation=self.relation("investment"),
                  headline=f"Egnethedsvurderingen er fra {sd[:4]}, og kundens mål er ændret",
                  need="Investeringsrådgivning skal bygge på kundens aktuelle mål og risikovillighed.",
                  finding=f"Egnethedsvurderingen er senest opdateret {sd}.{goal_txt} Agenten markerer den ikke som forældet "
                          "(A-042 har ingen aldersgrænse), men viser datoen og spørger til nye mål."
                          + (" Bæredygtighedspræferencer mangler." if esg == "missing" else ""),
                  significance="Uden opdateret vurdering kan rådgiveren ikke give personlig investeringsrådgivning.",
                  question="Hvad er dit mål med pengene nu, og hvor store udsving kan du leve med?",
                  why="Målet i sagen afviger fra det, egnethedsvurderingen bygger på.",
                  evidence=[("information", k.iid("investment.suitability.last_updated"))] +
                           ([("information", goal["info_id"])] if goal else []),
                  amounts=[], missing=miss, assumptions=["A-042"], escalation="Investering")


def analyser(k: Kundedata, meeting: dict, created_at: str, moede: dict, aar: int = 2026) -> InvesteringsAgent:
    a = InvesteringsAgent(k, meeting, created_at, moede)
    a.run(aar)
    return a
