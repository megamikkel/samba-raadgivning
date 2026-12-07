"""Skatteagent v0.1 (lag 1, fagagent). Finder skattemæssige muligheder og opmærksomhedspunkter til et kundemøde.

Regler (VM-F v0.2, ARCHITECTURE):
- Agenten giver observationer (kortkontrakt v2), aldrig en rangering og aldrig en endelig skatterådgivning.
  Den peger på muligheder, hvad de er værd under oplyste forudsætninger, og hvad der skal dokumenteres.
- Alle tal kommer fra samba_motor.skat og står som beregningsposter med calc_id (R-B01).
- Ukendt input bliver en mangel med ansvarlig, ikke et gæt. Kommuneskat bruges som landsgennemsnit,
  hvis kundens egen mangler, og kortet bliver da 'conditional'.
- Kataloget OPT-xx er beskrevet i viden/VM-F_skat.md §9. Hver regel kører deterministisk.

Brug: kort, beregninger = analyser(oplysninger, meeting, case_id, created_at, aar="2026")
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from samba_motor import skat
from samba_motor.core import Result

from .opslag import Kundedata

AGENT_VERSION = "0.1.0"
D0 = Decimal(0)


def _dec(v):
    return None if v is None else Decimal(str(v))


# Fælles opslag (AB-020): adgangskontrol for partnerdata (F-014), konflikter (F-013) og ukendt ≠ 0 (F-011).
Kunde = Kundedata


class _Builder:
    def __init__(self, kunde: Kunde, meeting: dict, created_at: str, aar: str):
        self.k, self.m, self.created_at, self.aar = kunde, meeting, created_at, aar
        self.s = skat.Satser(aar)
        self.cards, self.calcs = [], []
        self.request = (meeting.get("request_text") or "").lower()

    # --- beregningsposter -------------------------------------------------------------------
    def calc(self, key: str, res: Result, engine: str, inputs: list[str], formula: str) -> str:
        cid = f"{self.k.case_id}/calc/skat-{key}"
        rec = res.to_calculation(calc_id=cid, customer_case_id=self.k.case_id, engine=f"tax.{engine}",
                                 formula_ref=formula, scenario_id=f"indkomstaar-{self.s.kolonne}",
                                 inputs=[i for i in inputs if i] or [f"{self.k.case_id}/meeting"])
        kilder = res.details.get("kilder")
        if kilder:
            rec["expression"] = (rec.get("expression", "") + f" · Kilder: {', '.join(kilder)}").strip(" ·")
        if res.details.get("quality") or res.missing:
            rec["quality"] = "conditional" if res.known else "unresolved"
        self.calcs.append(rec)
        return cid

    # --- kort ---------------------------------------------------------------------------------
    def card(self, opt: str, *, kind: str, headline: str, need: str, finding: str, significance: str,
             question: str, why: str, evidence: list[tuple[str, str]], amounts: list[str], missing: list[dict],
             relation: str = "indirect", relation_text: str | None = None, facets=None, escalation=None,
             deadline=None, consequence=None, scope=None, notes=None):
        ev = [{"ref_type": t, "ref_id": i} for t, i in evidence if i]
        if not ev:
            ev = [{"ref_type": "information", "ref_id": f"{self.k.case_id}/meeting"}]
        decisive = any(m["decisive"] for m in missing)
        conf = "unresolved" if kind in ("conflict", "data_gap") or (decisive and not amounts) else (
            "conditional" if missing else "sufficient")
        c = {
            "contract_version": "2.0", "card_id": f"{self.k.case_id}/skat/{opt}", "card_version": 1,
            "supersedes": None, "customer_case_id": self.k.case_id, "meeting_id": self.m["meeting_id"],
            "fictional": True, "card_type": "observation", "source_agent": "tax", "domain": "tax",
            "created_at": self.created_at, "scope": scope or ["person:kunde"],
            "meeting_request_link": {"relation": relation,
                                     "text": relation_text or self.m.get("request_text") or "Mødeønske ukendt"},
            "headline": headline[:140], "why": why[:360], "evidence_refs": ev, "confidence": conf,
            "missing_fields": missing, "assumptions": [],
            "rule_versions": [{"rule_set": f"tax.{opt}", "version": AGENT_VERSION},
                              {"rule_set": "tax.engine", "version": skat.SKAT_VERSION},
                              {"rule_set": f"skattesatser.{self.s.kolonne}", "version": "2026-12-07"}],
            "legal": [], "observation_kind": kind, "facets": facets or ["SKAT"], "customer_need": need,
            "finding": finding, "significance": significance, "first_question": question, "need_ids": [],
            "amounts": amounts, "consequence_of_delay": consequence, "deadline": deadline,
            "critical_flag": {"is_critical": False, "basis": None}, "escalation": escalation,
            "notes_for_adviser": (notes or "") + (" " if notes else "") +
            "Skatteagenten peger på muligheder; den endelige skattemæssige vurdering foretages ikke af agenten.",
        }
        self.cards.append(c)
        return c

    def mangel(self, field, desc, who, affects, decisive):
        return {"field": field, "description": desc, "who_can_supply": who, "affects": affects, "decisive": decisive}

    def aarsfrist(self, basis: str, form: str) -> dict:
        y = int(self.s.kolonne[:4])
        return {"basis": basis, "obligated_party": "Kunden", "start_event": f"Indkomståret {y}",
                "start_documented": True, "start_time": f"{y}-01-01", "calendar": "explicit_date",
                "duration": None, "last_time": f"{y}-12-31", "recipient": "Pengeinstitut/pensionsselskab",
                "form": form, "status": "known",
                "proof_required": "Bankens interne frist for at nå årets indbetaling kan være tidligere [LSB leverer]"}

    # --- kundeprofil ---------------------------------------------------------------------------
    def person(self) -> tuple[skat.Person | None, list[str], list[dict]]:
        k, missing, ids = self.k, [], []
        brutto_md = _dec(k.val("income.gross_monthly"))
        loen = brutto_md * 12 if brutto_md is not None else None
        ids.append(k.iid("income.gross_monthly"))
        if loen is None:
            pi_sidste = _dec(k.val("tax.personal_income_yearly"))
            if pi_sidste is not None:
                loen = (pi_sidste / Decimal("0.92")).quantize(Decimal(1))   # PI er efter AM-bidrag
                ids.append(k.iid("tax.personal_income_yearly"))
        rente = _dec(k.val("tax.interest_expenses_yearly"))
        nki = _dec(k.val("tax.net_capital_income"))
        ids.append(k.iid("tax.net_capital_income") or k.iid("tax.interest_expenses_yearly"))
        ag = _dec(k.val("pension.employer_contribution_yearly"))
        rate = k.val("pension.rate_contribution_yearly") or {}
        privat = _dec(rate.get("private"))
        ids += [k.iid("pension.employer_contribution_yearly"), k.iid("pension.rate_contribution_yearly")]
        kommune = _dec(k.val("tax.municipality_rate"))
        kirke = _dec(k.val("tax.church_rate"))
        mangler = []
        if loen is None:
            mangler.append(self.mangel("income.gross_monthly", "Lønindkomst (lønseddel) eller forskudsopgørelse.",
                                       "customer", ["Marginalskat og skatteværdi af fradrag"], True))
            return None, ids, mangler
        if nki is None:  # F-011: ukendt nettokapitalindkomst er en afgørende mangel, ikke 0
            mangler.append(self.mangel("tax.net_capital_income", "Nettokapitalindkomst (forskudsopgørelse eller "
                                       "årsopgørelse). Uden den kan skatten ikke beregnes; renteudgifter alene er ikke nok.",
                                       "customer", ["Marginalskat", "Skatteværdi af fradrag"], True))
            return None, ids, mangler
        if kommune is None:
            mangler.append(self.mangel("tax.municipality_rate", "Kundens kommune- og kirkeskatteprocent "
                                       "(forskudsopgørelsen). Landsgennemsnittet er brugt.", "customer",
                                       ["Skatteværdi af fradrag (± ca. 1 procentpoint)"], False))
        if kirke is None:
            mangler.append(self.mangel("tax.church_member", "Medlemskab af folkekirken (kirkeskat).", "customer",
                                       ["Skatteværdi af fradrag (op til ca. 1 procentpoint)"], False))
        if ag is None:
            mangler.append(self.mangel("pension.employer_contribution_yearly", "Arbejdsgiverens pensionsbidrag fra "
                                       "lønsedlen eller forskudsopgørelsen.", "customer",
                                       ["Beskæftigelsesfradrag og skattepligtig indkomst"], False))
        rum_privat = D0
        if privat:
            ag_netto = skat.ag_efter_am(_dec(rate.get("employer")) or D0, self.s)
            rum_privat = min(privat, max(D0, self.s("ratepension_loft") - ag_netto))
        p = skat.Person(loen_am=loen, arbejdsgiver_pension=ag or D0, privat_pension_pi=rum_privat, nki=nki,
                        kommune_pct=kommune, kirke_pct=kirke)
        return p, ids, mangler

    # --- regler ---------------------------------------------------------------------------------
    def r_hjemsted(self):
        alle = [x for x in self.k.info if x.get("concept") == "kyc.tax_residence" and x.get("subject") not in ("person:partner", "person:b")]
        r = next((x for x in alle if x.get("status") == "conflicting"), None) or self.k.rec("kyc.tax_residence")
        if r is None:
            return False
        if r.get("status") == "conflicting" or (r.get("value") and r["value"] != "Danmark"):
            self.card("DQ-01", kind="conflict", headline="Skattemæssigt hjemsted er uafklaret",
                      need="Rådgivningen forudsætter, at det er kendt, hvor kunden er skattepligtig.",
                      finding=f"Kunden har oplyst skattemæssigt hjemsted '{r.get('value')}', men lønsedler og "
                              "skattedata er danske. Begge oplysninger vises; agenten konkluderer ikke om skattepligt.",
                      significance="Aktiesparekonto kræver fuld skattepligt til Danmark (ASKL § 1). Fradrag og "
                                   "satser kan afhænge af skattepligt og dobbeltbeskatningsoverenskomst.",
                      question="Er du fuldt skattepligtig til Danmark, og har du dokumentation for det?",
                      why="Oplyst hjemsted og danske skattedata peger i hver sin retning.",
                      evidence=[("information", r["info_id"])], amounts=[],
                      missing=[self.mangel("kyc.tax_residence", "Dokumentation for skattepligt (fx skattekort, "
                                           "bopælsattest).", "customer", ["Alle skattekort", "Aktiesparekonto"], True)],
                      escalation="Skattefunktion", relation="indirect")
            return True
        return False

    def r_pension_mellemskat(self, p, ids, mangler):
        if p is None:
            if any(m["field"] == "tax.net_capital_income" for m in mangler):
                self.card("SKAT-GRUNDLAG", kind="data_gap", facets=["SKAT"],
                          headline="Skatten kan ikke beregnes: nettokapitalindkomst mangler",
                          need="Skattemæssige muligheder forudsætter et kendt skattegrundlag.",
                          finding="Nettokapitalindkomsten mangler. Agenten sætter den ikke til 0 og beregner derfor "
                                  "hverken marginalskat eller værdien af pensionsfradrag.",
                          significance="Skattekort, der bygger på marginalskatten, vises først, når grundlaget er kendt.",
                          question="Må vi se din forskudsopgørelse for i år?",
                          why="Uden nettokapitalindkomst kendes hverken skattepligtig indkomst eller nedslag.",
                          evidence=[("information", i) for i in ids], amounts=[], missing=mangler)
            return
        res = skat.personskat(p, self.s)
        pi = res.details["personlig_indkomst"]
        over = pi - self.s("mellemskat_graense")
        if over <= 0:
            return
        marg = skat.marginalskat(p, self.s)
        rate = self.k.val("pension.rate_contribution_yearly")
        rum = skat.ratepension_rum(skat.ag_efter_am(_dec((rate or {}).get("employer")), self.s),
                                   _dec((rate or {}).get("private")), self.s) \
            if rate else skat.ratepension_rum(None, None, self.s)
        aar_til = self.k.val("pension.years_to_state_pension_age")
        sen = None if aar_til is None else int(aar_til) <= 15
        if rum.known and rum.value >= over:
            indb, ordning = over, "ratepension"
        elif rum.known and rum.value > 0:
            indb = min(over, rum.value + self.s("livrente_opfyldningsfradrag"))
            ordning = f"ratepension ({skat.kr(rum.value)} kr.) og livsvarig livrente"
        elif rum.known:
            indb, ordning = min(over, self.s("livrente_opfyldningsfradrag")), "livsvarig livrente"
        else:
            indb, ordning = min(over, self.s("ratepension_loft")), "ratepension/livrente"
        eff = skat.privat_pension_effekt(p, indb, self.s, ekstra_pct_sen=sen)
        c1 = self.calc("marginal", marg, "marginal_rate", ids, "VM-F §1.2")
        c2 = self.calc("pension-effekt", eff, "private_pension_deduction", ids, "VM-F §4.2")
        amounts = [c1, c2]
        pens = self.k.rec("pension.rate_contribution_yearly") or self.k.rec("pension.contribution_yearly")
        m = list(mangler)
        rum_txt = ""
        if rum.known:
            amounts.append(self.calc("rate-rum", rum, "rate_pension_room", ids, "VM-F §4.2"))
            if rum.details["overskridelse"] > 0:
                rum_txt = (f" Indbetalingerne til ratepension er {skat.kr(rum.details['overskridelse'])} kr. over loftet; "
                           "det overskydende beløb giver intet fradrag og bør håndteres efter PBL § 21 A.")
            elif rum.value == 0:
                rum_txt = " Ratepensionsloftet er brugt; livsvarig livrente har intet tilsvarende loft."
            else:
                rum_txt = f" Resterende rum på ratepension: {skat.kr(rum.value)} kr."
        else:
            m.append(self.mangel("pension.rate_contribution_yearly", "Hvor meget af pensionsindbetalingen der i forvejen "
                                 "går til ratepension/ophørende alderspension (arbejdsgiver og privat).",
                                 "third_party", ["Resterende fradragsrum på ratepension"], True))
        if sen is None:
            m.append(self.mangel("pension.years_to_state_pension_age", "Folkepensionsalder: inden for 15 år giver 32 % "
                                 "i ekstra pensionsfradrag i stedet for 12 %.", "bank", ["Skatteværdi af indbetalingen"],
                                 False))
        top = " og topskat" if pi > self.s("topskat_graense") else ""
        self.card("OPT-01", kind="finding", facets=["SKAT", "PENSION"],
                  headline=f"Indkomsten ligger over mellemskattegrænsen: fradrag for pension er mere værd",
                  need="Kunden betaler mellemskat" + top + " af de sidste kroner og kan muligvis flytte indkomst "
                       "til pension med fradrag.",
                  finding=f"Personlig indkomst ca. {skat.kr(pi)} kr. ligger {skat.kr(over)} kr. over mellemskattegrænsen "
                          f"({self.s.kolonne}). Marginalskat på løn ca. {skat.pct(marg.value)}. En privat indbetaling på "
                          f"{skat.kr(indb)} kr. til {ordning} sparer ca. {skat.kr(eff.value)} kr. i skat "
                          f"({skat.pct(eff.details['effektiv_pct'])}). Loftet for ratepension gælder "
                          "arbejdsgiverbidraget efter AM-bidrag." + rum_txt,
                  significance="Skatteværdien nu skal holdes op mod skatten ved udbetaling og modregning i offentlige "
                               "ydelser. Den vurdering hører til pensionsagenten og skal ikke gives som facit.",
                  question="Hvor meget indbetaler du og din arbejdsgiver i dag til ratepension og livrente?",
                  why=f"Indkomsten over grænsen beskattes med ca. {skat.pct(marg.value)}; et pensionsfradrag "
                      "trækkes fra i samme indkomst.",
                  evidence=[("information", i) for i in ids] + [("information", pens and pens["info_id"]),
                                                                ("calculation", c1), ("calculation", c2)],
                  amounts=amounts, missing=m, escalation="Pension",
                  deadline=self.aarsfrist("PBL § 18 / LL § 9 L: fradrag i det indkomstår, hvor indbetalingen sker",
                                          "Indbetaling til ratepension/livrente"),
                  consequence="Årets fradragsrum på ratepension kan ikke flyttes til et senere år (JV C.A.10.2.2.3.3).")

    def r_ask(self, hjemsted_uafklaret: bool):
        pos = self.k.alle("investment.position.market_value")
        relevant = "aktiesparekonto" in self.request or any(
            (r["value"] or {}).get("asset_class") == "Aktier" for r in pos)
        if not relevant:
            return
        direct = "aktiesparekonto" in self.request
        if hjemsted_uafklaret:
            self.card("OPT-02", kind="data_gap", facets=["SKAT", "ASK"],
                      headline="Aktiesparekonto kræver fuld skattepligt til Danmark",
                      need="Kunden vil høre om aktiesparekonto." if direct else "Kunden har aktiebaserede investeringer.",
                      finding="Kun personer, der er fuldt skattepligtige til Danmark, kan have en aktiesparekonto "
                              "(ASKL § 1). Skattepligten er uafklaret (se DQ-01).",
                      significance="Før det er afklaret, kan muligheden ikke vurderes.",
                      question="Er du fuldt skattepligtig til Danmark?",
                      why="Hjemstedsoplysningen er i konflikt med danske skattedata.",
                      evidence=[("information", self.k.iid("kyc.tax_residence")), ("card", f"{self.k.case_id}/skat/DQ-01")],
                      amounts=[], relation="direct" if direct else "indirect",
                      missing=[self.mangel("kyc.tax_residence", "Dokumentation for fuld skattepligt.", "customer",
                                           ["Aktiesparekonto"], True)])
            return
        rum = skat.ask_rum(_dec(self.k.val("investment.ask.value_prev_year_end")),
                           _dec(self.k.val("investment.ask.net_deposits_ytd")), self.s)
        diff = skat.ask_vs_frit_depot(Decimal(10000), D0, self.s)
        ids = [r["info_id"] for r in pos]
        c1 = self.calc("ask-diff", diff, "ask_vs_free_custody", ids, "VM-F §3.3")
        amounts = [c1]
        if rum.known:
            amounts.append(self.calc("ask-rum", rum, "ask_room", [self.k.iid("investment.ask.value_prev_year_end")],
                                     "VM-F §3.2"))
            rum_txt = f"Resterende indskudsrum {skat.kr(rum.value)} kr."
        else:
            rum_txt = f"Loftet for {self.s.kolonne} er {skat.kr(self.s('ask_loft'))} kr.; kundens rum kendes ikke."
        etf = [r for r in pos if "ETF" in str((r["value"] or {}).get("instrument_type", ""))
               and (r["value"] or {}).get("asset_class") == "Aktier"]
        etf_txt = (" Aktie-ETF'er i frit depot beskattes typisk løbende (lager) som aktieindkomst, hvis de står på "
                   "SKATs positivliste [verificeres pr. ISIN].") if etf else ""
        m = [] if rum.known else [self.mangel("investment.ask.value_prev_year_end", "Om kunden har en aktiesparekonto, "
                                              "og værdien 31/12 sidste år samt årets nettoindskud.", "bank",
                                              ["Resterende indskudsrum"], True)]
        self.card("OPT-02", kind="finding", facets=["SKAT", "ASK"], relation="direct" if direct else "indirect",
                  headline="Aktiesparekonto: lavere skat på aktieafkast end i frit depot",
                  need="Kunden investerer i aktier og kan muligvis få lavere skat på afkastet.",
                  finding=f"Afkast på aktiesparekonto beskattes med {skat.pct(self.s('ask_pct'))} (lager); i frit depot "
                          f"med {skat.pct(self.s('aktie_lav_pct'))}/{skat.pct(self.s('aktie_hoej_pct'))}. Pr. 10.000 kr. "
                          f"afkast er forskellen mindst {skat.kr(diff.value)} kr. {rum_txt}{etf_txt}",
                  significance="Flytning af værdipapirer fra frit depot til ASK er et salg (ABL § 32) og kan udløse "
                               "skat nu. Tab på ASK kan kun bruges på kontoen. Investeringsrådgivning hører til "
                               "investeringsagenten.",
                  question="Har du allerede en aktiesparekonto, og hvor meget har du sat ind i år?",
                  why=f"ASK-satsen er {skat.pct(self.s('ask_pct'))} mod mindst {skat.pct(self.s('aktie_lav_pct'))} i frit depot.",
                  evidence=[("information", i) for i in ids] + [("calculation", c1)], amounts=amounts, missing=m,
                  escalation="Investering",
                  deadline=self.aarsfrist("ASKL § 9: loftet gælder pr. kalenderår", "Indskud på aktiesparekonto"),
                  consequence="Ubrugt indskudsrum i år kan ikke gemmes: loftet beregnes ud fra kontoens værdi.",
                  notes="2027: gældende lov giver loft på "
                        f"{skat.kr(skat.Satser('2027')('ask_loft'))} kr.; aftalen af 12/11 2026 (ikke vedtaget) "
                        f"{skat.kr(skat.Satser('2027_aftale')('ask_loft'))} kr. Må ikke loves.")

    def r_rente(self, p):
        rente = _dec(self.k.val("tax.interest_expenses_yearly"))
        if not rente or not re.search(r"rente|bolig|hus|afdrag|realkredit", self.request):
            return
        gift = self.k.val("person.civil_status") == "Gift"
        nki = _dec(self.k.val("tax.net_capital_income"))
        if nki is None:  # F-011: uden nettokapitalindkomst kan nedslaget ikke opgøres
            self.card("OPT-05", kind="data_gap", facets=["SKAT", "BOLIG"],
                      headline="Rentefradragets værdi kan ikke opgøres: nettokapitalindkomst mangler",
                      need="Kunden overvejer lån eller rentevilkår, hvor nettorenten afhænger af fradraget.",
                      finding=f"Renteudgifter {skat.kr(rente)} kr. er kendt, men nettokapitalindkomsten mangler. "
                              "Nedslaget på 8 % afhænger af den samlede kapitalindkomst.",
                      significance="Brug ikke en skønnet fradragsværdi i sammenligninger af lån.",
                      question="Må vi se din forskudsopgørelse for i år?",
                      why="Fradragets værdi afhænger af nettokapitalindkomsten, som ikke er oplyst.",
                      evidence=[("information", self.k.iid("tax.interest_expenses_yearly"))], amounts=[],
                      missing=[self.mangel("tax.net_capital_income", "Nettokapitalindkomst fra forskudsopgørelsen.",
                                           "customer", ["Rentefradragets værdi"], True)])
            return
        anden = nki + rente
        sp = self.k.partner("tax.spouse_net_capital_income") or self.k.partner("tax.net_capital_income")
        if gift and sp and sp.get("value") is not None:
            anden += _dec(sp["value"])
        res = skat.rentefradrag_vaerdi(rente, p.kommune_pct if p else None, p.kirke_pct if p else None, self.s,
                                       gift=gift, anden_nki=anden)
        cid = self.calc("rentefradrag", res, "interest_deduction_value", [self.k.iid("tax.interest_expenses_yearly")],
                        "VM-F §1.4")
        amounts, ev, scope, par_txt = [cid], [("information", self.k.iid("tax.interest_expenses_yearly")),
                                             ("calculation", cid)], ["person:kunde"], ""
        m = [self.mangel(x, "Kommune- og kirkeskat fra forskudsopgørelsen.", "customer", ["Rentefradragets værdi"], False)
             for x in res.missing]
        if gift and not sp:
            m.append(self.mangel("tax.spouse_net_capital_income", "Ægtefællens kapitalindkomst: grænsen på "
                                 f"{skat.kr(self.s('neg_kap_graense_par'))} kr. for nedslaget gælder for parret samlet.",
                                 "co_owner_or_partner", ["Rentefradragets værdi"], False))
        r2 = self.k.partner("tax.interest_expenses_yearly")
        if gift and r2 and r2.get("value"):
            rente2 = _dec(r2["value"])
            n2 = _dec(sp["value"]) if sp and sp.get("value") is not None else -rente2
            sub = r2["subject"]
            anden2 = (n2 + rente2) + (nki if nki is not None else -rente)
            res2 = skat.rentefradrag_vaerdi(rente2, _dec(self.k.val("tax.municipality_rate", sub)),
                                            _dec(self.k.val("tax.church_rate", sub)), self.s, gift=True, anden_nki=anden2)
            c2 = self.calc("rentefradrag-partner", res2, "interest_deduction_value", [r2["info_id"]], "VM-F §1.4")
            amounts.append(c2)
            ev += [("information", r2["info_id"]), ("calculation", c2)]
            scope = ["household"]
            par_txt = (f" Ægtefællens renter på {skat.kr(rente2)} kr. giver ca. {skat.kr(res2.value)} kr.; parret samlet ca. "
                       f"{skat.kr(res.value + res2.value)} kr.")
        self.card("OPT-05", kind="finding", facets=["SKAT", "BOLIG"],
                  headline="Rentefradraget er mindre værd end mange tror",
                  need="Kunden overvejer lån eller rentevilkår, hvor nettorenten afhænger af fradraget.",
                  finding=f"Renteudgifter på {skat.kr(rente)} kr. giver et fradrag værd ca. {skat.kr(res.value)} kr. "
                          f"({skat.pct(res.details['effektiv_pct'])}). Nedslaget på {skat.pct(self.s('neg_kap_nedslag_pct'))} "
                          f"gælder kun op til {skat.kr(self.s('neg_kap_graense_enlig'))} kr. negativ kapitalindkomst "
                          f"({skat.kr(self.s('neg_kap_graense_par'))} kr. for ægtepar)." + par_txt,
                  significance="Brug nettorenten efter fradrag i sammenligninger af lån, men ikke som en fast procent.",
                  question="Hvilken kommune bor du i, og er du medlem af folkekirken?",
                  why="Fradragsværdien består af kommune-/kirkeskat plus et nedslag, der er loftbelagt.",
                  evidence=ev, amounts=amounts, missing=m, scope=scope)

    def r_civil(self):
        cs = self.k.val("person.civil_status")
        if cs == "Gift":
            sp_nki = self.k.partner("tax.spouse_net_capital_income") or self.k.partner("tax.net_capital_income")
            sp_aktie = self.k.partner("tax.spouse_share_income_ytd") or self.k.partner("tax.share_income_ytd")
            if sp_nki or sp_aktie:
                self._aegtefaelle(sp_nki, sp_aktie)
                return
            self.card("OPT-04", kind="data_gap", facets=["SKAT", "AEGTEFAELLE"], scope=["household"],
                      headline="Ægtefællens skatteforhold mangler: flere fradrag kan deles",
                      need="Ægtepar kan udnytte hinandens uudnyttede grænser og fradrag.",
                      finding="Mellem ægtefæller overføres uudnyttet personfradrag, uudnyttet progressionsgrænse for "
                              f"aktieindkomst ({skat.kr(self.s('aktie_graense'))} kr. pr. person), negativ "
                              "kapitalindkomst og bundfradraget for positiv kapitalindkomst (PSL §§ 7, 8 a, 9-11).",
                      significance="Hvem der ejer depot, gæld og realiserer gevinster, kan ændre parrets samlede skat.",
                      question="Må vi se din ægtefælles forskudsopgørelse, så vi kan se jeres samlede skat?",
                      why="Kunden er gift, men der er ingen skatteoplysninger om ægtefællen.",
                      evidence=[("information", self.k.iid("person.civil_status"))], amounts=[],
                      missing=[self.mangel("tax.spouse_preliminary_assessment", "Ægtefællens forskudsopgørelse "
                                           "(kræver samtykke, R-D06).", "co_owner_or_partner",
                                           ["Aktieskat", "Rentefradrag", "Personfradrag"], True)])
        elif cs == "Samlevende":
            self.card("OPT-04", kind="risk_flag", facets=["SKAT", "SAMLEVER"], scope=["household"],
                      headline="Samlevende deler ikke skattefordele som ægtefæller",
                      need="Samlevende med fælles økonomi skal kende forskellen på samliv og ægteskab.",
                      finding="Samlevende kan ikke overføre fradrag og progressionsgrænser til hinanden. Gaver mellem "
                              f"samlevende er afgiftsfri op til {skat.kr(self.s('gave_bundfradrag'))} kr. og derover "
                              f"{skat.pct(self.s('gave_pct'))} afgift, hvis de har haft fælles bopæl i 2 år; ellers "
                              "indkomstskat. Ved død arver samlevende ikke uden testamente.",
                      significance="Ved fælles bolig, lån og opsparing kan ejerforhold og testamente få stor betydning.",
                      question="Har I fælles bopæl i mindst 2 år, og har I testamente?",
                      why="Kunden er samlevende; reglerne for ægtefæller gælder ikke.",
                      evidence=[("information", self.k.iid("person.civil_status"))], amounts=[],
                      missing=[self.mangel("household.cohabitation_years", "Antal år med fælles bopæl.", "customer",
                                           ["Gaveafgift mellem samlevende"], False)], escalation="Familiejura")

    def _aegtefaelle(self, sp_nki, sp_aktie):
        s, k = self.s, self.k
        ev = [("information", k.iid("person.civil_status"))]
        amounts, dele, m = [], [], []
        a1 = _dec(k.val("tax.share_income_ytd"))
        a2 = _dec(sp_aktie["value"]) if sp_aktie and sp_aktie.get("status") != "missing" else None
        if a1 is not None and a2 is not None and (a1 > 0 or a2 > 0):
            r = skat.aktieskat_par(a1, a2, s)
            cid = self.calc("aegtepar-aktie", r, "spouse_share_income", [k.iid("tax.share_income_ytd"),
                                                                           sp_aktie["info_id"]], "VM-F §7.1")
            amounts.append(cid)
            ev += [("information", sp_aktie["info_id"]), ("calculation", cid)]
            fri = 2 * s("aktie_graense") - max(a1, D0) - max(a2, D0)
            gevinst = (f"sparer {skat.kr(r.details['besparelse'])} kr." if r.details["besparelse"] > 0
                       else "giver ingen besparelse i år.")
            dele.append(f"Parrets aktieindkomst i år er {skat.kr(a1)} og {skat.kr(a2)} kr.; overførsel af progressionsgrænsen "
                        f"{gevinst} Der er {skat.kr(max(fri, D0))} kr. tilbage under "
                        f"parrets samlede grænse på {skat.kr(2 * s('aktie_graense'))} kr.")
        elif a1 is None or a2 is None:
            m.append(self.mangel("tax.share_income_ytd", "Begge ægtefællers aktieindkomst i år.", "customer",
                                 ["Aktieskat for parret"], False))
        n1 = _dec(k.val("tax.net_capital_income"))
        n2 = _dec(sp_nki["value"]) if sp_nki and sp_nki.get("status") != "missing" else None
        if n1 is not None and n2 is not None:
            ev.append(("information", sp_nki["info_id"]))
            if (n1 < 0 < n2) or (n2 < 0 < n1):
                dele.append(f"Kapitalindkomsten er {skat.kr(n1)} og {skat.kr(n2)} kr.: den negative modregnes i den positive "
                            "ved bund- og mellemskat, og nedslaget på 8 % gælder for parret samlet op til "
                            f"{skat.kr(s('neg_kap_graense_par'))} kr.")
        if not dele:
            return
        if not (sp_nki or {}).get("access_basis") and not (sp_aktie or {}).get("access_basis"):
            m.append(self.mangel("consent.partner_data", "Grundlag for at bruge ægtefællens oplysninger (R-D06).",
                                 "co_owner_or_partner", ["Alle tal om ægtefællen"], True))
        self.card("OPT-04", kind="finding", facets=["SKAT", "AEGTEFAELLE"], scope=["household"],
                  headline="Ægtepar: grænser og fradrag kan deles mellem jer",
                  need="Ægtepar kan udnytte hinandens uudnyttede grænser og fradrag.",
                  finding=" ".join(dele),
                  significance="Hvem der ejer depot og gæld, og hvem der realiserer gevinster, kan ændre parrets samlede "
                               "skat. Topskat og mellemskat af løn kan ikke deles.",
                  question="Står jeres depoter og lån i begges navne, eller hos den ene?",
                  why="Overførslerne forudsætter, at I er gift og bor sammen ved årets udgang (PSL §§ 8 a, 11; JV C.A.8.2).",
                  evidence=ev, amounts=amounts, missing=m)

    def r_boern(self):
        n = self.k.val("household.children_at_home")
        if not n:
            return
        ind_aar = _dec(self.k.val("savings.child_savings_deposits_ytd"))
        ind_alt = _dec(self.k.val("savings.child_savings_deposits_total"))
        res = skat.boerneopsparing_rum(ind_aar if ind_aar is not None else D0,
                                       ind_alt if ind_alt is not None else D0, self.s)
        known = ind_aar is not None and ind_alt is not None
        cid = self.calc("boerneopsparing", res, "child_savings_room",
                        [self.k.iid("household.children_at_home"), self.k.iid("savings.child_savings_deposits_ytd")],
                        "VM-F §7.4")
        m = [] if known else [self.mangel("savings.child_savings_deposits", "Om børnene har børneopsparing, og hvad "
                                          "der er indbetalt i år og i alt.", "customer", ["Årets indskudsrum"], True)]
        self.card("OPT-07", kind="finding", facets=["SKAT", "BOERN"], scope=["household"],
                  headline="Børneopsparing: skattefrit afkast og årligt indskudsrum",
                  need="Forældre med børn kan spare op med skattefrit afkast til barnet.",
                  finding=f"Der kan indsættes op til {skat.kr(self.s('boerneopsparing_aar_max'))} kr. om året pr. barn, "
                          f"i alt {skat.kr(self.s('boerneopsparing_total_max'))} kr. Afkastet er skattefrit i "
                          "bindingsperioden (PBL § 51). " + (f"Resterende rum i år: {skat.kr(res.value)} kr." if known
                                                             else "Det er ikke oplyst, om der findes en børneopsparing."),
                  significance="Indskuddet tæller med i forældrenes afgiftsfri gavebeløb til barnet. Der må kun "
                               "være én konto pr. barn.",
                  question="Har børnene en børneopsparing, og er der indbetalt i år?",
                  why=f"Husstanden har {n} børn hjemme.",
                  evidence=[("information", self.k.iid("household.children_at_home")), ("calculation", cid)],
                  amounts=[cid], missing=m, escalation=None,
                  deadline=self.aarsfrist("PBL § 51, stk. 3: højst 6.000 kr. pr. kalenderår", "Indskud på børneopsparing"),
                  consequence="Årets indskudsrum kan ikke flyttes til næste år.")

    def r_gave(self):
        r = self.k.rec("gift.planned")
        if not r or r.get("status") == "missing":
            return
        g = r["value"]
        givere = [Decimal(str(x)) for x in g["amount_per_giver"]]
        res = skat.gaveafgift(givere, g["relation"], self.s)
        en = skat.gaveafgift([sum(givere, D0)], g["relation"], self.s)
        c1 = self.calc("gaveafgift", res, "gift_tax", [r["info_id"]], "VM-F §6.2")
        c2 = self.calc("gaveafgift-en-giver", en, "gift_tax", [r["info_id"]], "VM-F §6.2")
        self.card("OPT-06", kind="finding", facets=["SKAT", "GAVE"], relation="direct",
                  headline="Gave: afgiften afhænger af, hvem der giver",
                  need="Kunden vil give eller modtage en gave, fx til boligkøb.",
                  finding=f"Med {len(givere)} giver(e) som oplyst er afgiften {skat.kr(res.value)} kr. Kommer hele beløbet "
                          f"fra én giver, er afgiften {skat.kr(en.value)} kr. Bundfradraget er "
                          f"{skat.kr(res.details['bundfradrag'])} kr. pr. giver pr. modtager pr. år.",
                  significance="Hver forælder har sit eget bundfradrag, men kun for midler, som giveren selv ejer "
                               "(SKM2005.133.LSR). Gave eller lån skal være dokumenteret (kobling til VM-C 1.4).",
                  question="Hvem giver beløbet, og fra hvilken konto overføres det?",
                  why="Bundfradraget gælder pr. giver, så fordelingen på givere ændrer afgiften.",
                  evidence=[("information", r["info_id"]), ("calculation", c1), ("calculation", c2)],
                  amounts=[c1, c2], missing=[self.mangel("gift.documentation", "Gaveanmeldelse/gavebrev og "
                                                         "overførsel fra hver givers egen konto.", "customer",
                                                         ["Gaveafgift"], True)],
                  deadline=None, consequence="Gaveanmeldelse skal indsendes senest 1. maj året efter gaven.")

    def r_realisering(self):
        r = self.k.rec("tax.planned_share_gain")
        if not r or r.get("status") == "missing":
            return
        s2 = skat.Satser(str(int(self.s.kolonne[:4]) + 1))
        res = skat.realiseringsplan(_dec(r["value"]), _dec(self.k.val("tax.share_income_ytd")),
                                    _dec(self.k.val("tax.share_income_next_year")), self.s, s2)
        cid = self.calc("realisering", res, "realisation_timing", [r["info_id"], self.k.iid("tax.share_income_ytd")],
                        "VM-F §3.5")
        if not res.known:
            return
        self.card("OPT-03", kind="finding", facets=["SKAT", "INVESTERING"], relation="direct",
                  headline="Gevinst over progressionsgrænsen: fordeling over årsskiftet ændrer skatten",
                  need="Kunden overvejer at realisere en aktiegevinst.",
                  finding=f"Realiseres hele gevinsten i {self.s.kolonne}, er skatten {skat.kr(res.details['skat_alt_aar1'])} kr. "
                          f"Fordelt med {skat.kr(res.details['del_aar1'])} kr. i {self.s.kolonne} og "
                          f"{skat.kr(res.details['del_aar2'])} kr. i {s2.kolonne} er den {skat.kr(res.details['skat_delt'])} kr. "
                          f"(forskel {skat.kr(res.value)} kr., gældende lov for {s2.kolonne}).",
                  significance="Kursrisikoen ved at vente indgår ikke. Agenten anbefaler ikke salg eller timing; det er "
                               "en investeringsbeslutning (MiFID).",
                  question="Har du andre aktiegevinster, udbytter eller tab i år?",
                  why=f"Aktieindkomst over {skat.kr(self.s('aktie_graense'))} kr. beskattes med "
                      f"{skat.pct(self.s('aktie_hoej_pct'))} i stedet for {skat.pct(self.s('aktie_lav_pct'))}.",
                  evidence=[("information", r["info_id"]), ("calculation", cid)], amounts=[cid],
                  missing=[self.mangel("tax.realized_share_income_ytd", "Årsopgørelse/depotoversigt med årets "
                                       "realiserede gevinster, tab og udbytter, også i andre banker.", "customer",
                                       ["Skat af gevinsten"], False)],
                  escalation="Investering")

    def r_aldersopsparing(self):
        r = self.k.rec("pension.aldersopsparing_contribution_ytd")
        if not r or r.get("status") == "missing":
            return
        n7 = self.k.val("pension.within_7_years_of_state_pension_age")
        res = skat.aldersopsparing_check(_dec(r["value"]), n7, self.s)
        if not res.known or res.value <= 0:
            return
        cid = self.calc("aldersopsparing", res, "old_age_savings_cap", [r["info_id"]], "VM-F §4.4")
        self.card("OPT-08", kind="risk_flag", facets=["SKAT", "PENSION"],
                  headline="Indbetaling på aldersopsparing overstiger årets loft",
                  need="Kunden sparer op på aldersopsparing.",
                  finding=f"Indbetalt over loftet: {skat.kr(res.value)} kr. Det overskydende beløb pålægges "
                          f"{skat.pct(self.s('aldersopsparing_overskud_afgift_pct'))} afgift, i alt ca. "
                          f"{skat.kr(res.details['afgift'])} kr.",
                  significance="Det kan rettes inden årets udgang ved at tilbageføre eller omdirigere beløbet.",
                  question="Ved du, hvor meget der er indbetalt på aldersopsparing i alt i år, også via arbejdsgiver?",
                  why=f"Loftet for {self.s.kolonne} er {skat.kr(res.details['loft'])} kr.",
                  evidence=[("information", r["info_id"]), ("calculation", cid)], amounts=[cid], missing=[],
                  escalation="Pension",
                  deadline=self.aarsfrist("PBL § 16, stk. 1: loft pr. indkomstår", "Tilbageførsel/omdirigering"))


def _r_naer_pension(b: "_Builder"):
    fy = b.k.val("person.birth_year")
    if fy is None:
        return
    alder = int(b.s.kolonne[:4]) - int(fy)
    if alder < 50 and not re.search(r"pension|stoppe|stop|efterløn|seniorjob", b.request):
        return
    n7 = b.k.val("pension.within_7_years_of_state_pension_age")
    fpa = b.k.val("pension.state_pension_age")
    aar_til = b.k.val("pension.years_to_state_pension_age")
    s = b.s
    if n7 is None:
        loft_txt = (f"Er kunden inden for 7 år af folkepensionsalderen, er loftet for aldersopsparing "
                    f"{skat.kr(s('aldersopsparing_loft_sen'))} kr. i {s.kolonne}, ellers {skat.kr(s('aldersopsparing_loft'))} kr.")
    else:
        loft_txt = (f"Loftet for aldersopsparing er {skat.kr(s('aldersopsparing_loft_sen') if n7 else s('aldersopsparing_loft'))}"
                    f" kr. i {s.kolonne}" + (f" (folkepensionsalder {fpa}, {aar_til} år til)." if fpa and aar_til is not None
                                             else "."))
    m = []
    if n7 is None or fpa is None:
        m.append(b.mangel("pension.state_pension_age", "Kundens folkepensionsalder (fødselsdato og lov om social "
                          "pension).", "bank", ["Loft for aldersopsparing", "Ekstra pensionsfradrag"], n7 is None))
    elif aar_til is not None and int(aar_til) == 7:
        m.append(b.mangel("pension.state_pension_age", "Kunden er præcis 7 år fra folkepensionsalderen: kontrollér "
                          "fødselsdatoen, før det højere loft bruges.", "bank", ["Loft for aldersopsparing"], False))
    ref = b.k.iid("pension.state_pension_age") or b.k.iid("pension.within_7_years_of_state_pension_age")
    b.card("OPT-09", kind="finding", facets=["SKAT", "PENSION"],
           relation="direct" if re.search(r"pension|stoppe|stop", b.request) else "indirect",
           headline="Tæt på folkepensionsalder: højere lofter og større ekstra pensionsfradrag",
           need="Kunden nærmer sig pension og kan have større skattebegunstiget indbetalingsrum.",
           finding=loft_txt + f" Inden for 15 år af folkepensionsalderen giver ekstra pensionsfradrag "
                   f"{skat.pct(s('ekstra_pension_pct_sen'))} i stedet for {skat.pct(s('ekstra_pension_pct'))} af "
                   f"indbetalinger til rate/livrente (grundlag højst {skat.kr(s('ekstra_pension_grundlag_max'))} kr.).",
           significance="Folkepensionsalderen afhænger af fødselsdato og skal fastslås, før lofterne kan bruges. "
                        "Udbetalingsskat og modregning hører til pensionsagenten.",
           question="Hvornår når du folkepensionsalderen, og hvor meget er der indbetalt på aldersopsparing i år?",
           why=f"Kunden er født i {fy}; lofterne skifter 7 og 15 år før folkepensionsalderen.",
           evidence=[("information", b.k.iid("person.birth_year")), ("information", ref)], amounts=[],
           missing=m,
           escalation="Pension")


def analyser(oplysninger: list[dict], meeting: dict, case_id: str, created_at: str, aar: str = "2026"):
    """Returnerer (kort, beregninger). Deterministisk: samme input giver samme output."""
    b = _Builder(Kunde(oplysninger, case_id), meeting, created_at, aar)
    hjemsted = b.r_hjemsted()
    p, ids, mangler = b.person()
    b.r_pension_mellemskat(p, ids, mangler)
    b.r_ask(hjemsted)
    b.r_rente(p)
    b.r_civil()
    b.r_boern()
    b.r_gave()
    b.r_realisering()
    b.r_aldersopsparing()
    _r_naer_pension(b)
    return b.cards, b.calcs
