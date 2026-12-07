"""Skattemotor for privatkunder (fase 4, skatteagent). Deterministisk; sprogmodellen skriver aldrig tal (R-B01).

Vidensgrundlag: viden/VM-F_skat.md v0.2 i projektmappen. Satser: parametre/skattesatser.json (lovbestemte tal
med kilde S-xx fra SOURCES.md §6). Kolonnen '2027_aftale' er en politisk aftale, der ikke er vedtaget.

Grænser for motoren (skal stå i 'Se grundlag'):
- Beregningerne er illustrative skatteeffekter til mødeforberedelse, ikke en skatteopgørelse og ikke et facit
  til kunden (ARCHITECTURE §1, R-L04). Kundens årsopgørelse/forskudsopgørelse er altid den gældende kilde.
- Ukendt input giver status 'unknown' og værdien None, aldrig 0 (R-D03).
- Kommuneskat: kundens egen procent. Mangler den, bruges landsgennemsnittet (S-14), og resultatet får
  kvaliteten 'conditional' med mangel 'tax.municipality_rate'.
- Ikke modelleret: ægtefællers fælles mellemskat af positiv kapitalindkomst (PSL § 7, stk. 8-12),
  skatteloftet for kapitalindkomst (42 %), seniorfradrag, ekstra beskæftigelsesfradrag for enlige forsørgere,
  virksomhedsordningen, udenlandsk indkomst. Hvor de kan have betydning, siger motoren det.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, replace
from decimal import Decimal, ROUND_HALF_UP

from .core import Result, pct, unknown
from .core import kr as _kr

SKAT_VERSION = "0.1.0"
_SATS_FILE = os.path.join(os.path.dirname(__file__), "..", "parametre", "skattesatser.json")
D0 = Decimal(0)
H = Decimal(100)


def rund(v: Decimal) -> Decimal:
    return Decimal(v).quantize(Decimal(1), rounding=ROUND_HALF_UP)


def kr(v) -> str:
    """Dansk kronebeløb, afrundet halvt op (samme afrunding som resultaterne)."""
    return _kr(None if v is None else rund(v))


class Satser:
    """Lovbestemte satser for ét indkomstår/kolonne. Hvert opslag registrerer sin kilde (S-xx)."""

    def __init__(self, kolonne: str = "2026", path: str = _SATS_FILE):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if kolonne not in data:
            raise KeyError(f"Ukendt skattekolonne {kolonne}")
        col = dict(data[kolonne])
        base = col.pop("_base", None)
        self._d = {**data[base], **col} if base else col
        self.kolonne = kolonne
        self.status = data["_status"][kolonne]
        self.brugte_kilder: set[str] = set()

    def __call__(self, key: str) -> Decimal | None:
        node = self._d[key]
        self.brugte_kilder.add(node["src"])
        return None if node["v"] is None else Decimal(node["v"])

    @property
    def er_vedtaget(self) -> bool:
        return self.status == "lov"


def _res(value, expression, s: Satser, *, unit="DKK", missing=None, details=None, quality=None) -> Result:
    det = dict(details or {})
    det["kilder"] = sorted(s.brugte_kilder)
    det["skattekolonne"] = s.kolonne
    det["vedtaget"] = s.er_vedtaget
    if quality:
        det["quality"] = quality
    return Result(value=value, unit=unit, expression=expression, missing=list(missing or []), details=det)


# ---------------------------------------------------------------------------------------------
# 1. Personskat for én person (PSL §§ 5-8, 11, 19; LL §§ 9 J, 9 K; AMBL)
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Person:
    """Indkomstårets tal for én person. None = ukendt. Beløb i kr. pr. år."""
    loen_am: Decimal | None                     # AM-bidragspligtig lønindkomst efter arbejdsgiverpension
    arbejdsgiver_pension: Decimal = D0          # arbejdsgiveradministrerede bidrag før AM (pensionsinstituttet
                                                #   indeholder 8 % AM af bidraget; JV C.A.10.2.2.3.3)
    anden_pi: Decimal = D0                      # personlig indkomst uden AM, fx pensionsudbetalinger
    privat_pension_pi: Decimal = D0             # fradrag i PI for privat rate/livrente (inden for loft)
    nki: Decimal | None = D0                    # nettokapitalindkomst (negativ = fx renteudgifter)
    oevrige_lf: Decimal = D0                    # øvrige ligningsmæssige fradrag (fagforening, befordring m.m.)
    aktieindkomst: Decimal = D0
    kommune_pct: Decimal | None = None
    kirke_pct: Decimal | None = None            # 0 hvis ikke medlem; None = ukendt


def personskat(p: Person, s: Satser) -> Result:
    """Samlet skat for én enlig person. Returnerer posterne i details['poster']."""
    missing = []
    if p.loen_am is None:
        missing.append("income.gross_yearly")
    if p.nki is None:
        missing.append("tax.net_capital_income")
    if missing:
        return unknown("DKK", missing)
    quality = None
    kommune, kirke = p.kommune_pct, p.kirke_pct
    if kommune is None:
        kommune = s("kommuneskat_landsgennemsnit_pct")
        quality, missing = "conditional", missing + ["tax.municipality_rate"]
        if kommune is None:
            return unknown("DKK", ["tax.municipality_rate"], "Kommuneskat for året er ikke kendt.")
    if kirke is None:
        kirke = D0
        quality, missing = "conditional", missing + ["tax.church_member"]

    am_loen = p.loen_am * s("am_bidrag_pct") / H
    am_pension = p.arbejdsgiver_pension * s("am_bidrag_pct") / H    # trækkes i pensionen, ikke i lønnen
    am = am_loen + am_pension
    pi = p.loen_am - am_loen + p.anden_pi - p.privat_pension_pi
    ai = p.loen_am + p.arbejdsgiver_pension                       # arbejdsindkomst, VM-F §1.3 [verificeres]
    besk = min(ai * s("beskaeftigelse_pct") / H, s("beskaeftigelse_max"))
    job = min(max(D0, ai - s("job_bundgraense")) * s("job_pct") / H, s("job_max"))
    lf = besk + job + p.oevrige_lf
    si = pi + p.nki - lf
    pf = s("personfradrag")
    kommuneskat = max(D0, si - pf) * kommune / H
    kirkeskat = max(D0, si - pf) * kirke / H
    pos_nki = max(D0, p.nki)
    bund = max(D0, pi + pos_nki - pf) * s("bundskat_pct") / H
    mellem_grundlag = max(D0, pi + max(D0, p.nki - s("kap_bundfradrag_enlig")) - s("mellemskat_graense"))
    mellem_pct = s("mellemskat_pct")
    loft_overskud = max(D0, kommune + s("bundskat_pct") + mellem_pct - s("skatteloft_pi_pct"))
    mellem = mellem_grundlag * (mellem_pct - min(loft_overskud, mellem_pct)) / H
    top = max(D0, pi - s("topskat_graense")) * s("topskat_pct") / H
    toptop = max(D0, pi - s("toptopskat_graense")) * s("toptopskat_pct") / H
    nedslag = min(max(D0, -p.nki), s("neg_kap_graense_enlig")) * s("neg_kap_nedslag_pct") / H
    aktie = aktieskat(p.aktieindkomst, s).value
    poster = {
        "am_bidrag": am, "kommuneskat": kommuneskat, "kirkeskat": kirkeskat, "bundskat": bund,
        "mellemskat": mellem, "topskat": top, "toptopskat": toptop, "nedslag_negativ_kapital": -nedslag,
        "aktieskat": aktie,
    }
    total = sum(poster.values(), D0)
    details = {
        "poster": {k: rund(v) for k, v in poster.items()},
        "total_eksakt": total, "am_af_pension": am_pension, "personlig_indkomst": rund(pi), "skattepligtig_indkomst": rund(si),
        "beskaeftigelsesfradrag": rund(besk), "jobfradrag": rund(job),
        "kommune_pct": kommune, "kirke_pct": kirke, "skatteloft_nedslag_pct": loft_overskud,
    }
    expr = (f"AM {kr(am)} + kommune {kr(kommuneskat)} + kirke {kr(kirkeskat)} + bund {kr(bund)} + mellem {kr(mellem)}"
            f" + top {kr(top)} + toptop {kr(toptop)} − nedslag {kr(nedslag)} + aktie {kr(aktie)} = {kr(rund(total))}"
            f" (indkomstår {s.kolonne}{'' if s.er_vedtaget else ', IKKE vedtaget'})")
    return _res(rund(total), expr, s, missing=missing, details=details, quality=quality)


def marginalskat(p: Person, s: Satser, felt: str = "loen_am", delta: Decimal = Decimal(1000)) -> Result:
    """Skat af de næste kroner på et felt (løn, anden_pi, nki), målt som skatteændring pr. 100 kr."""
    base = personskat(p, s)
    if not base.known:
        return unknown("percent", base.missing)
    p2 = replace(p, **{felt: getattr(p, felt) + delta})
    s2 = Satser(s.kolonne)
    efter = personskat(p2, s2)
    m = (efter.details["total_eksakt"] - base.details["total_eksakt"]) / delta * H
    m = m.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return _res(m, f"Skat af {kr(delta)} kr. ekstra {felt}: {pct(m)}", s, unit="percent",
                missing=base.missing, details={"felt": felt}, quality=base.details.get("quality"))


# ---------------------------------------------------------------------------------------------
# 2. Aktieindkomst (PSL § 8 a) og ægtefæller (PSL § 8 a, stk. 4)
# ---------------------------------------------------------------------------------------------

def aktieskat(aktieindkomst: Decimal | None, s: Satser, graense: Decimal | None = None) -> Result:
    if aktieindkomst is None:
        return unknown("DKK", ["tax.share_income"])
    g = s("aktie_graense") if graense is None else graense
    lav, hoej = s("aktie_lav_pct") / H, s("aktie_hoej_pct") / H
    if aktieindkomst <= 0:
        skat = aktieindkomst * lav            # negativ skat (modregnes i anden skat, PSL § 8 a, stk. 3-4)
    else:
        skat = min(aktieindkomst, g) * lav + max(D0, aktieindkomst - g) * hoej
    return _res(rund(skat), f"{kr(min(max(aktieindkomst, D0), g))} × {pct(s('aktie_lav_pct'))} + "
                f"{kr(max(D0, aktieindkomst - g))} × {pct(s('aktie_hoej_pct'))} = {kr(rund(skat))}", s,
                details={"graense": g})


def aktieskat_par(a1: Decimal | None, a2: Decimal | None, s: Satser) -> Result:
    """Ægtepar samlevende ved årets udgang: negativ aktieindkomst modregnes i ægtefællens positive,
    og uudnyttet progressionsgrænse overføres (PSL § 8 a, stk. 4; JV C.A.8.2)."""
    if a1 is None or a2 is None:
        return unknown("DKK", ["tax.share_income (begge ægtefæller)"])
    g = s("aktie_graense")
    x1, x2 = a1, a2
    if x1 < 0 < x2:
        x2, x1 = max(D0, x2 + x1), min(D0, x1 + a2)
    elif x2 < 0 < x1:
        x1, x2 = max(D0, x1 + x2), min(D0, x2 + a1)
    g1 = g + max(D0, g - max(x2, D0))
    g2 = g + max(D0, g - max(x1, D0))
    s1, s2 = aktieskat(x1, s, g1).value, aktieskat(x2, s, g2).value
    # Kun den ene ægtefælle kan bruge den andens uudnyttede grænse; summen er derfor det samme som
    # samlet grænse 2 × g på samlet positiv aktieindkomst.
    samlet = rund(s1 + s2)
    enkelt = rund(aktieskat(a1, s).value + aktieskat(a2, s).value)
    return _res(samlet, f"Med overførsel {kr(samlet)} mod {kr(enkelt)} uden; forskel {kr(enkelt - samlet)}", s,
                details={"uden_overfoersel": enkelt, "besparelse": enkelt - samlet})


def realiseringsplan(gevinst: Decimal | None, anden_aktie_aar1: Decimal | None, anden_aktie_aar2: Decimal | None,
                     s1: Satser, s2: Satser) -> Result:
    """Sammenligner skat ved at realisere hele gevinsten i år 1 med at realisere op til progressionsgrænsen i
    år 1 og resten i år 2. Kun realisationsbeskattede aktier. Ingen anbefaling: kursrisiko indgår ikke."""
    if None in (gevinst, anden_aktie_aar1, anden_aktie_aar2):
        return unknown("DKK", [m for m, v in (("tax.planned_share_gain", gevinst),
                                              ("tax.share_income_ytd", anden_aktie_aar1),
                                              ("tax.share_income_next_year", anden_aktie_aar2)) if v is None])
    alt_i_aar1 = aktieskat(anden_aktie_aar1 + gevinst, s1).value - aktieskat(anden_aktie_aar1, s1).value
    rum = max(D0, s1("aktie_graense") - max(anden_aktie_aar1, D0))
    del1 = min(gevinst, rum)
    del2 = gevinst - del1
    delt = (aktieskat(anden_aktie_aar1 + del1, s1).value - aktieskat(anden_aktie_aar1, s1).value
            + aktieskat(anden_aktie_aar2 + del2, s2).value - aktieskat(anden_aktie_aar2, s2).value)
    besp = alt_i_aar1 - delt
    return _res(rund(besp), f"Alt i {s1.kolonne}: {kr(alt_i_aar1)}; {kr(del1)} i {s1.kolonne} og {kr(del2)} i "
                f"{s2.kolonne}: {kr(delt)}; forskel {kr(besp)}", s2,
                details={"skat_alt_aar1": rund(alt_i_aar1), "skat_delt": rund(delt), "del_aar1": del1,
                         "del_aar2": del2, "aar2_vedtaget": s2.er_vedtaget})


# ---------------------------------------------------------------------------------------------
# 3. Pension (PBL §§ 16, 18; LL § 9 L)
# ---------------------------------------------------------------------------------------------

def ratepension_rum(arbejdsgiver_rate: Decimal | None, privat_rate: Decimal | None, s: Satser) -> Result:
    """Resterende fradragsrum på rate/ophørende alderspension. Arbejdsgiverbidrag har forrang (PBL § 18, stk. 2).
    arbejdsgiver_rate er bidraget EFTER AM-bidrag: ved loftet ses bort fra AM (JV C.A.10.2.2.3.3, S-24).
    Brug ag_efter_am() til at omregne et bruttobidrag."""
    if arbejdsgiver_rate is None or privat_rate is None:
        return unknown("DKK", ["pension.rate_contribution_yearly (fordelt på arbejdsgiver/privat)"])
    loft = s("ratepension_loft")
    brugt = arbejdsgiver_rate + privat_rate
    rum = max(D0, loft - brugt)
    over = max(D0, brugt - loft)
    return _res(rum, f"{kr(loft)} − ({kr(arbejdsgiver_rate)} + {kr(privat_rate)}) = {kr(loft - brugt)}", s,
                details={"loft": loft, "overskridelse": over})


def ag_efter_am(brutto: Decimal | None, s: Satser) -> Decimal | None:
    """Arbejdsgiverbidrag efter det AM-bidrag, pensionsinstituttet indeholder."""
    return None if brutto is None else brutto * (H - s("am_bidrag_pct")) / H


def privat_pension_effekt(p: Person, indbetaling: Decimal, s: Satser, *, ekstra_pct_sen: bool | None = False) -> Result:
    """Skattebesparelse i indkomståret ved en privat indbetaling til ratepension/livrente, fradraget i PI.
    Inkl. ekstra pensionsfradrag (LL § 9 L). ekstra_pct_sen=None betyder ukendt alder -> 12 % og mangel."""
    missing = []
    if ekstra_pct_sen is None:
        missing.append("pension.years_to_state_pension_age")
    ekstra_pct = s("ekstra_pension_pct_sen") if ekstra_pct_sen else s("ekstra_pension_pct")
    ekstra = min(indbetaling, s("ekstra_pension_grundlag_max")) * ekstra_pct / H
    foer = personskat(p, s)
    if not foer.known:
        return unknown("DKK", foer.missing)
    efter = personskat(replace(p, privat_pension_pi=p.privat_pension_pi + indbetaling,
                               oevrige_lf=p.oevrige_lf + ekstra), s)
    besp = rund(foer.details["total_eksakt"] - efter.details["total_eksakt"])
    q = "conditional" if (missing or foer.details.get("quality")) else None
    return _res(besp, f"Skat før {kr(foer.value)} − skat efter {kr(efter.value)} = {kr(besp)} "
                f"(indbetaling {kr(indbetaling)}, ekstra pensionsfradrag {kr(rund(ekstra))})", s,
                missing=foer.missing + missing, quality=q,
                details={"effektiv_pct": (besp / indbetaling * H).quantize(Decimal("0.1"), ROUND_HALF_UP),
                         "ekstra_pensionsfradrag": rund(ekstra)})


def bruttoloen_vs_privat(p: Person, beloeb: Decimal, s: Satser) -> Result:
    """Forskel i disponibel indkomst, når samme pensionsindskud (efter AM) betales via arbejdsgiveren
    (lønomlægning) i stedet for privat med fradrag. Positiv = arbejdsgiver-vejen giver mest netto.
    AM-bidrag betales begge veje (arbejdsgiverbidrag er AM-pligtige, JV C.A.10.2.2.3.3), så forskellen er
    normalt 0; den kan opstå ved ekstra pensionsfradrag og beskæftigelsesfradrag."""
    g = beloeb * H / (H - s("am_bidrag_pct"))          # bruttobidrag, der giver indskuddet efter AM
    priv = personskat(replace(p, privat_pension_pi=p.privat_pension_pi + beloeb), s)
    via_ag = personskat(replace(p, loen_am=p.loen_am - g, arbejdsgiver_pension=p.arbejdsgiver_pension + g), s)
    if not (priv.known and via_ag.known):
        return unknown("DKK", priv.missing or via_ag.missing)
    disp_priv = p.loen_am - (priv.details["total_eksakt"] - priv.details["am_af_pension"]) - beloeb
    disp_ag = p.loen_am - g - (via_ag.details["total_eksakt"] - via_ag.details["am_af_pension"])
    diff = rund(disp_ag - disp_priv)
    return _res(diff, f"Disponibel via arbejdsgiver {kr(disp_ag)} − privat {kr(disp_priv)} = {kr(diff)} "
                f"(samme indskud {kr(beloeb)} efter AM)", s, missing=priv.missing, quality=priv.details.get("quality"))


def aldersopsparing_check(indbetalt: Decimal | None, inden_for_7_aar: bool | None, s: Satser) -> Result:
    if indbetalt is None or inden_for_7_aar is None:
        return unknown("DKK", [m for m, v in (("pension.aldersopsparing_contribution_ytd", indbetalt),
                                              ("pension.years_to_state_pension_age", inden_for_7_aar)) if v is None])
    loft = s("aldersopsparing_loft_sen") if inden_for_7_aar else s("aldersopsparing_loft")
    over = max(D0, indbetalt - loft)
    afgift = rund(over * s("aldersopsparing_overskud_afgift_pct") / H)
    return _res(over, f"Indbetalt {kr(indbetalt)} − loft {kr(loft)} = overskridelse {kr(over)}; afgift {kr(afgift)}",
                s, details={"loft": loft, "rum": max(D0, loft - indbetalt), "afgift": afgift})


# ---------------------------------------------------------------------------------------------
# 4. Renter (PSL § 11) og aktiesparekonto (ASKL §§ 9, 14)
# ---------------------------------------------------------------------------------------------

def rentefradrag_vaerdi(renteudgift: Decimal | None, kommune_pct: Decimal | None, kirke_pct: Decimal | None,
                        s: Satser, *, gift: bool = False, anden_nki: Decimal = D0) -> Result:
    """Skatteværdi af renteudgifterne: kommune- og kirkeskat af hele beløbet + den del af nedslaget på 8 %,
    renterne udløser. Nedslaget beregnes af den NEGATIVE NETTOKAPITALINDKOMST op til 50.000 kr. (100.000 kr.
    for ægtepar samlet) (PSL § 11). anden_nki = øvrig kapitalindkomst (for ægtepar inkl. ægtefællens), positiv
    eller negativ. Er kapitalindkomsten positiv før renterne, sparer renterne også bundskat af den positive del
    (PSL § 6), F-007. Mellemskat af positiv kapitalindkomst over bundfradraget medregnes ikke her (se details)."""
    if renteudgift is None:
        return unknown("DKK", ["tax.interest_expenses_yearly"])
    missing, quality = [], None
    if kommune_pct is None:
        kommune_pct, quality = s("kommuneskat_landsgennemsnit_pct"), "conditional"
        missing.append("tax.municipality_rate")
    if kirke_pct is None:
        kirke_pct, quality = D0, "conditional"
        missing.append("tax.church_member")
    graense = s("neg_kap_graense_par") if gift else s("neg_kap_graense_enlig")
    neg_med = max(D0, renteudgift - anden_nki)
    neg_uden = max(D0, -anden_nki)
    ned_grundlag = min(neg_med, graense) - min(neg_uden, graense)
    v_kom = renteudgift * (kommune_pct + kirke_pct) / H
    v_ned = ned_grundlag * s("neg_kap_nedslag_pct") / H
    bund_grundlag = max(D0, anden_nki) - max(D0, anden_nki - renteudgift)   # F-007: positiv NKI før renter
    v_bund = bund_grundlag * s("bundskat_pct") / H
    v = rund(v_kom + v_ned + v_bund)
    bund_txt = f" + {kr(bund_grundlag)} × {pct(s('bundskat_pct'))} (bundskat af positiv kapitalindkomst)" if bund_grundlag else ""
    return _res(v, f"{kr(renteudgift)} × {pct(kommune_pct + kirke_pct)} + {kr(ned_grundlag)} × "
                f"{pct(s('neg_kap_nedslag_pct'))}{bund_txt} = {kr(v)}", s, missing=missing, quality=quality,
                details={"nedslagsgrundlag": ned_grundlag, "bundskat_grundlag": bund_grundlag,
                         "mellemskat_af_kapitalindkomst_medregnet": False,
                         "effektiv_pct": (v / renteudgift * H).quantize(Decimal("0.1"), ROUND_HALF_UP) if renteudgift else None})


def ask_rum(vaerdi_ultimo_forrige: Decimal | None, nettoindskud_i_aar: Decimal | None, s: Satser) -> Result:
    """Indskudsrum på aktiesparekonto: loft − (værdi 31/12 året før + årets nettoindskud) (ASKL § 9; JV C.B.5.2)."""
    if vaerdi_ultimo_forrige is None or nettoindskud_i_aar is None:
        return unknown("DKK", [m for m, v in (("investment.ask.value_prev_year_end", vaerdi_ultimo_forrige),
                                              ("investment.ask.net_deposits_ytd", nettoindskud_i_aar)) if v is None])
    loft = s("ask_loft")
    rum = max(D0, loft - vaerdi_ultimo_forrige - nettoindskud_i_aar)
    return _res(rum, f"{kr(loft)} − {kr(vaerdi_ultimo_forrige)} − {kr(nettoindskud_i_aar)} = {kr(rum)}"
                f"{'' if s.er_vedtaget else ' (loft fra aftale, IKKE vedtaget)'}", s, details={"loft": loft})


def ask_vs_frit_depot(afkast: Decimal | None, anden_aktieindkomst: Decimal | None, s: Satser) -> Result:
    """Skatteforskel på et års afkast af aktiebaserede investeringer på ASK (17 %, lager) og i frit depot som
    aktieindkomst (27/42 %). Positiv værdi = lavere skat på ASK. Forudsætter fuld skattepligt (ASKL § 1)."""
    if afkast is None or anden_aktieindkomst is None:
        return unknown("DKK", [m for m, v in (("investment.expected_return", afkast),
                                              ("tax.share_income_ytd", anden_aktieindkomst)) if v is None])
    frit = aktieskat(anden_aktieindkomst + afkast, s).value - aktieskat(anden_aktieindkomst, s).value
    ask = afkast * s("ask_pct") / H
    diff = rund(frit - ask)
    return _res(diff, f"Frit depot {kr(frit)} − ASK {kr(rund(ask))} = {kr(diff)} af afkast {kr(afkast)}", s)


# ---------------------------------------------------------------------------------------------
# 5. Gaver (BAL §§ 22-23) og børneopsparing (PBL § 51)
# ---------------------------------------------------------------------------------------------

RELATIONER = {"barn": ("gave_bundfradrag", "gave_pct"),
              "svigerbarn": ("gave_bundfradrag_svigerbarn", "gave_pct"),
              "bedste_eller_stedforaelder": ("gave_bundfradrag", "gave_pct_bedste_stedforaeldre"),
              "aegtefaelle": (None, None)}


def gaveafgift(beloeb_pr_giver: list[Decimal] | None, relation: str, s: Satser,
               tidligere_i_aar: list[Decimal] | None = None) -> Result:
    """Afgift pr. giver; hver giver har sit eget bundfradrag pr. modtager pr. år (JV C.A.6.2.1).
    Forudsætter, at hver giver selv ejer det givne (bodel); ellers kun ét bundfradrag (SKM2005.133.LSR)."""
    if beloeb_pr_giver is None:
        return unknown("DKK", ["gift.amount_per_giver"])
    if relation not in RELATIONER:
        return unknown("DKK", ["gift.relation"], f"Relation '{relation}' ligger uden for gavekredsen eller er "
                       "ikke modelleret: gaven kan være indkomstskattepligtig for modtageren.")
    tidl = tidligere_i_aar or [D0] * len(beloeb_pr_giver)
    bkey, pkey = RELATIONER[relation]
    if bkey is None:
        return _res(D0, "Gaver mellem ægtefæller er afgiftsfri (BAL § 22, stk. 2) [verificeres]", s)
    bund, sats = s(bkey), s(pkey) / H
    afg = [max(D0, b - max(D0, bund - t)) * sats for b, t in zip(beloeb_pr_giver, tidl)]
    total = rund(sum(afg, D0))
    return _res(total, " + ".join(f"max(0; {kr(b)} − {kr(max(D0, bund - t))}) × {pct(s(pkey))}"
                                  for b, t in zip(beloeb_pr_giver, tidl)) + f" = {kr(total)}", s,
                details={"bundfradrag": bund, "pr_giver": [rund(a) for a in afg]})


def boerneopsparing_rum(indskudt_i_aar: Decimal | None, indskudt_i_alt: Decimal | None, s: Satser) -> Result:
    if indskudt_i_aar is None or indskudt_i_alt is None:
        return unknown("DKK", ["savings.child_savings_deposits"])
    rum = max(D0, min(s("boerneopsparing_aar_max") - indskudt_i_aar, s("boerneopsparing_total_max") - indskudt_i_alt))
    return _res(rum, f"min({kr(s('boerneopsparing_aar_max'))} − {kr(indskudt_i_aar)}; "
                f"{kr(s('boerneopsparing_total_max'))} − {kr(indskudt_i_alt)}) = {kr(rum)}", s)


# ---------------------------------------------------------------------------------------------
# 6. Parcelhusreglen (EBL § 8, stk. 1) – regelkontrol, ikke beregning
# ---------------------------------------------------------------------------------------------

def parcelhusregel(beboet: bool | None, grund_m2: Decimal | None, ejerlejlighed: bool | None,
                   udstykning_udelukket: bool | None = None) -> Result:
    """Screening: 'opfyldt', 'kraever_vurdering' eller unknown. Ikke en afgørelse."""
    if beboet is None or ejerlejlighed is None or (not ejerlejlighed and grund_m2 is None):
        return unknown("text", [m for m, v in (("housing.owner_has_lived_in", beboet),
                                               ("housing.is_owner_apartment", ejerlejlighed),
                                               ("housing.plot_m2", grund_m2)) if v is None])
    if not beboet:
        return Result("kraever_vurdering", "text", expression="Ejeren/husstanden har ikke boet i ejendommen: "
                      "parcelhusreglen dækker ikke. Avance kan være skattepligtig.")
    if ejerlejlighed or grund_m2 < 1400:
        return Result("opfyldt", "text", expression="Beboet og (ejerlejlighed eller grund under 1.400 m²): "
                      "betingelserne i EBL § 8, stk. 1 ser ud til at være opfyldt.")
    if udstykning_udelukket:
        return Result("opfyldt", "text", expression="Grund ≥ 1.400 m², men udstykning er udelukket/værdiforringende: "
                      "kan være skattefri [dokumentation fra myndighed/Vurderingsstyrelsen].")
    return Result("kraever_vurdering", "text", expression="Grund ≥ 1.400 m²: skattefrihed kræver erklæring om, at "
                  "udstykning ikke kan ske eller er værdiforringende med over 20 %.")
