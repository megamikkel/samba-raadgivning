"""Nøgletal til mødet (A-059, foreløbig): bankens kendte nøgletal samlet ét sted i mødeforberedelsen.

Brugerens ønske 8/12 2026: rådgiveren skal ikke hoppe mellem Salgsoverblikket og mødeforberedelsen. Modulet
  1. samler et katalog af nøgletal (som i Salgsoverblikket: Kend din kunde, Engagement, Nøgletal) ud fra
     kundeoplysningerne og motorernes beregninger, hver med kilde og dato,
  2. foreslår de mest væsentlige til mødet ud fra mødeønskets emner (direkte før afledte) og mødeplanen
     (fx legitimation, når et KYC-lovkrav er prioriteret).
KREN (bankens årlige indtjening på kunden) og HRG (bonitet 1-10, 10 er bedst) er opfundet i testkunderne (/OPF/,
projektejerens forklaring 8/12). Øvrige bankinterne tal (fx score) står som 'ikke i testdata' og opfindes ikke.
Modulet ændrer ingen kort og indgår ikke i prioriteringen.
"""
from __future__ import annotations

from decimal import Decimal

from samba_motor.core import Parameters, kr, pct

VERSION = "0.2.0"
MAKS_FORSLAG = 6

GRUPPER = {"kyc": "Kend din kunde", "engagement": "Engagement i banken", "external": "Uden for banken",
           "economy": "Økonomi", "housing": "Bolig", "investment": "Investering", "pension": "Pension",
           "tax": "Skat", "bank": "Bankens nøgletal (Samba)"}
KILDE_DA = {"bank_system": "banksystem", "customer_statement": "kundeoplyst", "document": "dokument",
            "calculation": "beregnet", "assumption": "antagelse", "samba_meeting_request": "mødeønske"}
TOPIC_DA = {"housing": "bolig", "budget": "privatøkonomi og kredit", "investment": "investering",
            "pension": "pension", "tax": "skat"}


def _dmy(iso: str) -> str:
    y, m, d = (int(x) for x in str(iso)[:10].split("-"))
    return f"{d}/{m} {y}"


def _kr(v) -> str:
    return kr(Decimal(str(v))) + " kr."


class _Kilde:
    def __init__(self, info: list[dict], calcs: list[dict]):
        self.info = [r for r in info if r.get("record_type", "information") == "information"
                     and r.get("subject", "person:kunde") not in ("person:partner", "person:b")]
        self.calcs = {c["calc_id"].rsplit("/", 1)[-1]: c for c in calcs}

    def recs(self, concept: str) -> list[dict]:
        return [r for r in self.info if r.get("concept") == concept and r.get("value") is not None]

    def rec(self, concept: str) -> dict | None:
        r = self.recs(concept)
        return r[0] if r else None

    def calc(self, navn: str) -> dict | None:
        c = self.calcs.get(navn)
        return c if c and (c.get("result") or {}).get("value") is not None else None


def _fra_rec(r: dict, visning: str, raw=None, share=None) -> dict:
    st = r["source"].get("source_type")
    return {"value": raw if raw is not None else r.get("value"), "display": visning, "share": share,
            "source_type": st, "source_da": KILDE_DA.get(st, st), "as_of": (r.get("valid") or {}).get("as_of"),
            "refs": [r["info_id"]]}


def _sum(k: _Kilde, concepts: list[str]) -> dict | None:
    recs = [r for c in concepts for r in k.recs(c) if isinstance(r.get("value"), (int, float))]
    if not recs:
        return None
    total = sum(Decimal(str(r["value"])) for r in recs)
    st = {r["source"].get("source_type") for r in recs}
    st1 = st.pop() if len(st) == 1 else "blandet"
    datoer = sorted((r.get("valid") or {}).get("as_of") or "" for r in recs)
    return {"value": float(total), "display": _kr(total), "share": None, "source_type": st1,
            "source_da": KILDE_DA.get(st1, "flere kilder"), "as_of": datoer[-1] or None,
            "refs": [r["info_id"] for r in recs]}


def _beloeb(concept: str):
    def f(k: _Kilde):
        r = k.rec(concept)
        return _fra_rec(r, _kr(r["value"])) if r and isinstance(r["value"], (int, float)) else None
    return f


def _md(concept: str):
    def f(k: _Kilde):
        r = k.rec(concept)
        if not r or not isinstance(r["value"], (int, float)):
            return None
        out = _fra_rec(r, _kr(r["value"]) + " pr. md.")
        if r.get("subject") == "household":
            out["label_suffix"] = ", husstand"
        return out
    return f


def _realkredit(k: _Kilde):
    r = _sum(k, ["housing.mortgage.balance"])
    if r:
        return r
    r = _sum(k, ["housing.mortgage.balance_customer_share"])
    if r:
        r["label_suffix"] = ", kundens andel"
    return r


def _tekst(concept: str):
    def f(k: _Kilde):
        r = k.rec(concept)
        return _fra_rec(r, str(r["value"])) if r and isinstance(r["value"], str) else None
    return f


def _calc(navn: str, enhed: str = "kr"):
    def f(k: _Kilde):
        c = k.calc(navn)
        if not c:
            return None
        v = Decimal(str(c["result"]["value"]))
        vis = pct(v) if enhed == "pct" else _kr(v) + (" pr. md." if enhed == "md" else "")
        hh = any("_hh" in i or i.endswith(("net_a", "net_b")) for i in c.get("inputs", []))
        return {"label_suffix": ", husstand" if hh else "","value": float(v), "display": vis, "share": float(v) / 100 if enhed == "pct" else None,
                "source_type": "calculation", "source_da": "beregnet", "as_of": None, "refs": [c["calc_id"]],
                "expression": c.get("expression")}
    return f


def _legitimation(k: _Kilde):
    r = k.rec("kyc.id_document")
    if not r or not isinstance(r["value"], dict):
        return None
    v = r["value"]
    return _fra_rec(r, f"{v.get('type', 'ID')}, gyldig til {_dmy(v['expires'])}" if v.get("expires") else v.get("type"))


def _brug(k: _Kilde):
    r = k.rec("kyc.expected_deposits_count")
    return _fra_rec(r, "Oplyst") if r else None


def _depot(k: _Kilde):
    r = k.rec("investment.custody_value_own_bank")
    if r:
        return _fra_rec(r, _kr(r["value"]))
    pos = [p for p in k.recs("investment.position.market_value") if isinstance(p["value"], dict)]
    if not pos:
        return None
    total = sum(Decimal(str(p["value"].get("market_value") or 0)) for p in pos)
    return {"value": float(total), "display": _kr(total), "share": None, "source_type": "bank_system",
            "source_da": "banksystem", "as_of": max((p.get("valid") or {}).get("as_of") or "" for p in pos) or None,
            "refs": [p["info_id"] for p in pos]}


def _pension(k: _Kilde):
    r = k.rec("pension.total_value")
    if r:
        return _fra_rec(r, _kr(r["value"]))
    ag = [a for a in k.recs("pension.agreement") if isinstance(a["value"], dict) and a["value"].get("value")]
    if not ag:
        return None
    total = sum(Decimal(str(a["value"]["value"])) for a in ag)
    return {"value": float(total), "display": _kr(total), "share": None, "source_type": "document",
            "source_da": "dokument", "as_of": None, "refs": [a["info_id"] for a in ag]}


def _rente(k: _Kilde):
    r = k.rec("housing.mortgage.rate")
    if not r:
        return None
    v = Decimal(str(r["value"]))
    v = v * 100 if v < 1 else v
    return _fra_rec(r, pct(v.normalize()), raw=float(v))


def _dato(concept: str):
    def f(k: _Kilde):
        r = k.rec(concept)
        return _fra_rec(r, _dmy(r["value"])) if r and isinstance(r["value"], str) else None
    return f


def _antal(concept: str, ental: str, flertal: str):
    def f(k: _Kilde):
        r = k.rec(concept)
        if not r or not isinstance(r["value"], (int, float)):
            return None
        n = int(r["value"])
        return _fra_rec(r, f"{n} {ental if n == 1 else flertal}")
    return f


def _aar(concept: str):
    def f(k: _Kilde):
        r = k.rec(concept)
        return _fra_rec(r, f"{int(r['value'])} år") if r and isinstance(r["value"], (int, float)) else None
    return f


def _beloeb_aar(concept: str):
    def f(k: _Kilde):
        r = k.rec(concept)
        return _fra_rec(r, _kr(r["value"]) + " pr. år") if r and isinstance(r["value"], (int, float)) else None
    return f


def _hrg(k: _Kilde):
    r = k.rec("bank.hrg")
    if not r or not isinstance(r["value"], (int, float)):
        return None
    return _fra_rec(r, f"{int(r['value'])} af 10", share=int(r["value"]) / 10)


def _sammenligning(k: _Kilde) -> dict | None:
    """Aktieandel mod profilens ramme som én sammenligning (UX-overdragelse 8/12: samme skala for ramme, faktisk
    andel og afvigelse). Rammen hentes fra den antagelse, motoren selv brugte (calc-parametre: A-040/A-052), og
    mærkes med antagelsens status. Uden beregnet afvigelse eller kendt ramme gives ingen sammenligning: så vises
    tallene hver for sig, og der drages ingen konklusion."""
    andel, gap = k.calc("inv-aktieandel"), k.calc("inv-profilafvigelse")
    prof = k.rec("investment.profile.name")
    if not (andel and gap and prof and gap.get("result_status") == "calculated" and gap.get("parameters")):
        return None
    aid, navn = gap["parameters"][0], str(prof["value"])
    try:
        p = Parameters()
        lo, hi = p.dec(aid, navn, "equity_min_pct"), p.dec(aid, navn, "equity_max_pct")
        status = str(p._data[aid].get("status", ""))
    except KeyError:
        return None
    v, g = Decimal(str(andel["result"]["value"])), Decimal(str(gap["result"]["value"]))
    hvor = "over" if g > 0 else "under" if g < 0 else "inden for"
    return {"kind": "range", "profile": navn, "low": float(lo), "high": float(hi), "actual": float(v),
            "gap_pp": float(g), "position": hvor, "parameter": aid, "parameter_status": status,
            "range_da": f"{navn} {lo}–{hi} %", "gap_da": (f"{pct(abs(g)).replace(' %', '')} procentpoint {hvor} rammen"
                                                          if g else "inden for rammen"),
            "refs": [gap["calc_id"]], "expression": gap.get("expression")}


# id, gruppe, label, emner, beregning. Rækkefølgen er prioriteten inden for et emne.
KATALOG = [
    ("kyc.legitimation", "kyc", "Legitimation", ["kyc"], _legitimation),
    ("kyc.skattehjemsted", "kyc", "Skattemæssigt hjemsted", ["kyc", "tax"], _tekst("kyc.tax_residence")),
    ("kyc.brug_af_konti", "kyc", "Forventet brug af konti", ["kyc"], _brug),
    ("kyc.pep", "kyc", "Politisk eksponeret person (PEP)", ["kyc"], None),
    ("eng.indlaan", "engagement", "Indlån i banken", ["budget", "investment"],
     lambda k: _sum(k, ["savings.balance_own_bank", "savings.savings_accounts_own_bank", "savings.balance"])),
    ("eng.udlaan", "engagement", "Udlån i banken", ["budget", "housing"],
     lambda k: _sum(k, ["debt.bank_loan.balance", "debt.car_loan.balance_own_bank"])),
    ("eng.realkredit", "engagement", "Realkreditlån", ["housing"],
     _realkredit),
    ("eng.depot", "engagement", "Depot i banken", ["investment", "tax"], _depot),
    ("eng.ask", "engagement", "Aktiesparekonto", ["investment", "tax"], _beloeb("investment.ask.market_value")),
    ("eng.pension", "engagement", "Pension i alt", ["pension"], _pension),
    ("eng.boerneopsparing", "engagement", "Børneopsparing, indskud i alt", ["tax"],
     _beloeb("savings.child_savings_deposits_total")),
    ("ext.indlaan", "external", "Indlån i andre banker", ["budget"],
     lambda k: _sum(k, ["external.deposits", "savings.savings_accounts_external"])),
    ("ext.gaeld", "external", "Gæld uden for banken", ["budget"],
     lambda k: _sum(k, ["debt.external_other", "debt.car_loan.balance_external", "debt.su_loan.balance"])),
    ("ext.depot", "external", "Depot i andre banker", ["investment"], _beloeb("external.custody_value")),
    ("oek.netto", "economy", "Nettoindkomst", ["budget", "housing"], _md("income.net_monthly")),
    ("oek.raadighed", "economy", "Rådighedsbeløb", ["budget", "housing"], _calc("budget-raadighed", "md")),
    ("oek.faste", "economy", "Faste udgifter", ["budget"], _md("budget.fixed_costs_monthly")),
    ("bol.afdragsfrihed", "housing", "Afdragsfrihed udløber", ["housing"], _dato("housing.mortgage.interest_only_end_date")),
    ("bol.rente", "housing", "Rente på realkreditlån", ["housing"], _rente),
    ("bol.lantype", "housing", "Rentetype", ["housing"], _tekst("housing.mortgage.rate_type")),
    ("bol.koebspris", "housing", "Aftalt købspris", ["housing"], _beloeb("housing.agreed_price")),
    ("bol.forhaand", "housing", "Foreløbigt realkreditlån", ["housing"], _beloeb("housing.financing.preliminary_mortgage")),
    ("inv.aktieandel", "investment", "Aktieandel i depotet", ["investment"], _calc("inv-aktieandel", "pct")),
    ("inv.profil", "investment", "Investeringsprofil", ["investment"], _tekst("investment.profile.name")),
    ("inv.egnethed", "investment", "Egnethedstest senest opdateret", ["investment"],
     _dato("investment.suitability.last_updated")),
    ("pen.ordninger", "pension", "Pensionsordninger", ["pension"], _antal("pension.agreement_count", "ordning", "ordninger")),
    ("pen.tilbagetraek", "pension", "Planlagt tilbagetrækning", ["pension"], _aar("pension.planned_retirement_age")),
    ("skat.rentefradrag", "tax", "Rentefradrag, skatteværdi", ["tax", "housing"], _calc("skat-rentefradrag")),
    ("skat.personlig", "tax", "Personlig indkomst pr. år", ["tax"], _beloeb("tax.personal_income_yearly")),
    ("bank.kren", "bank", "KREN, bankens indtjening pr. år", ["earnings"], _beloeb_aar("bank.kren_yearly")),
    ("bank.hrg", "bank", "HRG, bonitet (1-10, 10 er bedst)", ["budget", "housing"], _hrg),
    ("bank.kundeafgang", "bank", "Risiko for kundeafgang", [], None),
    ("bank.score", "bank", "Score (sikret/blanco)", [], None),
]


def beregn(info: list[dict], calcs: list[dict], moede: dict, plan_items: list[dict]) -> dict:
    """→ {'version','assumption','items':[...],'suggested':[ids]}. plan_items: alle items fra prioriteringen."""
    k = _Kilde(info, calcs)
    direkte = list(moede.get("direct_topics") or [])
    afledt = list(moede.get("derived_topics") or [])
    kyc_krav = any("KYC" in (it["card"].get("facets") or []) and it.get("outcome") == "prioritize" for it in plan_items)
    items = []
    for fid, gruppe, label, emner, fn in KATALOG:
        res = fn(k) if fn else None
        it = {"id": fid, "group": gruppe, "group_da": GRUPPER[gruppe], "label": label, "topics": emner,
              "status": "known" if res else ("not_in_dataset" if fn is None else "missing")}
        it.update(res or {"display": "Ikke i testdata" if fn is None else "Ikke oplyst"})
        it["label"] = label + it.pop("label_suffix", "")
        if fid == "inv.aktieandel" and res:
            cmp_ = _sammenligning(k)
            if cmp_:
                it["compare"] = cmp_
        items.append(it)
    kendte = [x for x in items if x["status"] == "known"]
    forslag: list[tuple[str, str]] = []
    if kyc_krav:   # også når legitimationen mangler: så er manglen selve pointen
        forslag.append(("kyc.legitimation", "Lovkrav om kundekendskab er prioriteret i mødeplanen."))
    kendte = [x for x in kendte if x.get("value") not in (0, 0.0)]   # nul-beløb foreslås ikke, men kan fremsøges
    for liste, hvorfor in ((direkte, "kunden beder selv om {}"), (afledt, "følger af mødeønsket: {}")):
        for emne in liste:
            for x in kendte:
                if len(forslag) >= MAKS_FORSLAG:
                    break
                if emne in x["topics"] and x["id"] not in dict(forslag):
                    forslag.append((x["id"], "Relevant, fordi " + hvorfor.format(TOPIC_DA.get(emne, emne)) + "."))
    if any(it.get("business_opportunity") for it in plan_items):
        for x in kendte:
            if x["id"] == "bank.kren" and x["id"] not in dict(forslag):
                if len(forslag) >= MAKS_FORSLAG:
                    forslag.pop()
                forslag.append((x["id"], "Mødeplanen har punkter med potentiel indtjening; KREN viser bankens "
                                         "nuværende indtjening på kunden."))
    grund = dict(forslag)
    for x in items:
        if x["id"] in grund:
            x["suggested_reason"] = grund[x["id"]]
    return {"version": VERSION, "assumption": "A-059",
            "note": "Nøgletal fra kundeoplysninger og beregninger. KREN og HRG er opfundet til demo; øvrige bankinterne "
                    "tal (fx score) findes ikke i testdata.",
            "items": items, "suggested": [i for i, _ in forslag]}
