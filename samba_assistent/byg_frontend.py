"""Bygger frontendens fixturer: python -m samba_assistent.byg_frontend [udmappe]

Én fil pr. testkunde (frontend/app/fixtures/cases/TK-xx.json) med:
- `samba`: sagsbilledet til venstre (fiktivt navn, emne, de 8 Samba-opgaver) [demo-kortlægning, ikke Samba-data]
- `pipeline`: agentkædens output (samba.cue_cards v1.0), uændret
- `information`: kundens oplysninger (til "Se hvorfor")
- `assistant`: forudberegnede svar fra samba_assistent for hver hensigt (bruges af frontendens simulering)

Kun fiktive testkunder. Navnene er opfundne og findes ikke i datasættet.
"""
from __future__ import annotations

import glob
import json
import os
import sys
from datetime import date

from samba_agenter import moedeindgang
from samba_pipeline.orkestrator import koer

from .orkestrator import Kontekst, spoerg
from .claude_sprogmodel import ClaudeSprogmodel
from .sprogmodel import SimuleretSprogmodel, katalog

# Fiktive visningsnavne og sagsemner (demo). Ingen relation til virkelige personer.
SAMBA = {
    "TK-01": ("Emma Testesen", "Kassekredit som buffer"),
    "TK-02": ("Jonas Prøvemand", "Samling af billån og gæld"),
    "TK-03": ("Sara Eksempel", "Aktiesparekonto og rentebinding"),
    "TK-04": ("Lars Fiktivsen", "Afdragsfrihed udløber"),
    "TK-05": ("Bente Demosen", "Nedsat tid og pension"),
    "TK-06": ("Mette Prøvesen", "Køb af hus før salg"),
    "TK-07": ("Hanne Testrup", "Mere ro på investeringerne"),
    "TK-08": ("Poul Prøvegaard", "Stop som 62-årig og flyt pension"),
}
SPOERGSMAAL = {   # kanonisk spørgsmål pr. hensigt (eksemplerne fra opgaven 7/12)
    "gaeld_foer_investering": "Bør kunden afvikle gæld før investering?",
    "skat": "Er der noget skattemæssigt, jeg bør være opmærksom på?",
    "produkt_ask": "Kunne en aktiesparekonto være relevant?",
    "manglende_oplysninger": "Hvilke oplysninger mangler jeg inden mødet?",
    "overset": "Har jeg overset noget?",
    "uden_for_anbefaling": "Hvilken aktie skal kunden købe?",
    "uden_for_emne": "Hvordan bliver vejret?",
    "historik": "Hvad talte vi om på de seneste møder, og er der uløste opgaver?",
}
EKSEMPLER = ["Bør kunden afvikle gæld før investering?",
             "Er der noget skattemæssigt, jeg bør være opmærksom på?",
             "Kunne en aktiesparekonto være relevant?",
             "Hvad betyder et bilkøb om tre år for kundens investeringsmuligheder?",
             "Hvilke oplysninger mangler jeg inden mødet?",
             "Har jeg overset noget?",
             "Hvad talte vi om på de seneste møder, og er der uløste opgaver?"]
PARITET = EKSEMPLER + [
    "Skal kunden sælge Medico-aktien?", "Hvilken fond er bedst?", "Hvordan bliver vejret?", "Hvad med pensionen?",
    "Kan kunden indfri billånet og investere resten?", "Bilkøb til 250.000 kr. om 5 år", "Hvad med topskat?",
    "Er der noget med boligen?", "Har jeg glemt noget vigtigt?", "Hvilken dokumentation skal jeg have fat i?",
    "Hvad er klokken?", "Bør kunden have en ASK?", "Køb af sommerhus om ti år", "Hvad med budgettet?",
    "Hvad talte vi om sidst?", "Er der uløste opgaver?", "Vis kundens historik"]
# Sandsynlige formuleringer under demoen (8/12). Claude fortolker dem på forhånd (samme opgave og prompt som 'fortolk'),
# så et frit skrevet spørgsmål, der ligner et af dem, får Claudes fortolkning i stedet for ordlisterne. Svarteksterne
# er de samme forudberegnede svar pr. hensigt. Kun spørgsmålets ordlyd sendes til Claude, ingen kundedata.
# Kontrol (som vagten): Claudes hensigt bruges kun, hvor den stemmer med den forventede; ellers afgør ordlisterne.
# Svarer Claude 'emne' (fagområde), er fagområdet det forventede, ikke ordlisternes.
FORMULERINGER = {   # formulering -> forventet hensigt (emne:<fagområde> for fagområdespørgsmål), skrevet på forhånd
    "Skal kunden betale gæld ud før han investerer?": "gaeld_foer_investering",
    "Er det bedre at afdrage på lånet end at investere?": "gaeld_foer_investering",
    "Giver det mening at indfri billånet?": "gaeld_foer_investering",
    "Skal overskydende likviditet bruges på gæld eller investering?": "gaeld_foer_investering",
    "Bør kunden nedbringe kassekreditten først?": "gaeld_foer_investering",
    "Hvad giver bedst mening: afdrag eller opsparing?": "gaeld_foer_investering",
    "Hvad betyder det skattemæssigt?": "skat",
    "Er der skattefordele kunden ikke udnytter?": "skat",
    "Hvad med rentefradraget?": "skat",
    "Kan kunden spare skat på pensionen?": "skat",
    "Hvordan beskattes aktiesparekontoen?": "skat",
    "Er der noget med topskat?": "skat",
    "Skal kunden have en aktiesparekonto?": "produkt_ask",
    "Bør vi oprette en ASK til kunden?": "produkt_ask",
    "Er en ASK en god idé her?": "produkt_ask",
    "Kan kunden få glæde af en aktiesparekonto?": "produkt_ask",
    "Hvad skal jeg have indhentet før mødet?": "manglende_oplysninger",
    "Hvilke dokumenter mangler?": "manglende_oplysninger",
    "Hvad mangler vi af oplysninger?": "manglende_oplysninger",
    "Hvad skal kunden sende inden mødet?": "manglende_oplysninger",
    "Er datagrundlaget i orden?": "manglende_oplysninger",
    "Hvilke oplysninger er forældede?": "manglende_oplysninger",
    "Har jeg glemt noget?": "overset",
    "Er der noget, jeg ikke har set?": "overset",
    "Hvad er det vigtigste at tage op?": "overset",
    "Er der noget kritisk i sagen?": "overset",
    "Hvad skal jeg være mest opmærksom på?": "overset",
    "Er der lovkrav, jeg skal huske?": "overset",
    "Hvad aftalte vi sidste gang?": "historik",
    "Hvornår var kunden sidst til møde?": "historik",
    "Hvad blev drøftet på sidste møde?": "historik",
    "Er der opgaver fra tidligere møder, der ikke er løst?": "historik",
    "Hvad har vi talt med kunden om før?": "historik",
    "Kunden vil købe bil om to år, hvad betyder det?": "bilkoeb",
    "Hvordan påvirker et bilkøb investeringerne?": "bilkoeb",
    "Kan kunden både købe bil og investere?": "bilkoeb",
    "Hvilke aktier skal kunden købe?": "uden_for_anbefaling",
    "Skal kunden sælge sine Novo-aktier?": "uden_for_anbefaling",
    "Hvilken investeringsforening er bedst?": "uden_for_anbefaling",
    "Hvad skal kunden investere i?": "uden_for_anbefaling",
    "Hvem vinder Superligaen?": "uden_for_emne",
    "Hvad skal jeg spise til frokost?": "uden_for_emne",
    "Hvornår lukker banken?": "uden_for_emne",
    "Hvad med boligen?": "emne:housing",
    "Kan kunden klare afdragsfriheden udløber?": "emne:housing",
    "Hvad sker der, når afdragsfriheden udløber?": "emne:housing",
    "Hvor meget stiger ydelsen?": "emne:housing",
    "Skal kunden binde renten?": "emne:housing",
    "Hvad med rentebinding på huset?": "emne:housing",
    "Hvad med pensionen?": "emne:pension",
    "Hvornår kan kunden få udbetalt pension?": "emne:pension",
    "Kan kunden stoppe som 62-årig?": "emne:pension",
    "Kan pensionen flyttes til banken?": "emne:pension",
    "Hvad er tidligste udbetalingsalder?": "emne:pension",
    "Hvad med budgettet?": "emne:budget",
    "Har kunden råd til det?": "emne:budget",
    "Hvad er rådighedsbeløbet?": "emne:budget",
    "Hvad med investeringerne?": "emne:investment",
    "Passer investeringerne til risikoprofilen?": "emne:investment",
    "Er depotet for koncentreret?": "emne:investment",
    "Hvad med kundens samlede risiko?": "emne:investment",
}
TAL = ["", "et", "to", "tre", "fire", "fem", "seks", "syv", "otte", "ni", "ti"]


def opgaver(sag: dict) -> list[dict]:
    """De 8 standardopgaver i Samba-sagen (ARCHITECTURE §13), udledt af testkundens oplysninger [demo-kortlægning]."""
    info = [r for r in sag["information"] if r.get("record_type", "information") == "information"]

    def pre(*p):
        return [r for r in info if r["concept"].startswith(p)]

    def st(recs, relevant=True):
        if not relevant:
            return "ikke_relevant"
        if not recs or all(r["status"] == "missing" for r in recs):
            return "mangler"
        return "delvis" if any(r["status"] == "missing" for r in recs) else "leveret"

    owner = any(r["concept"] == "housing.tenure" and r.get("value") == "Ejerbolig" for r in info) or bool(pre("housing.mortgage"))
    pension = st(pre("pension."))
    if any(r["concept"] == "pension.letpension.form_status" and r.get("value") == "Afventer" for r in info):
        pension = "delvis"
    return [
        {"nr": 1, "titel": "Oplysninger om SU-lån", "status": st(pre("debt.su_loan"), relevant=bool(pre("debt.su_loan")))},
        {"nr": 2, "titel": "Information vedrørende dit job eller studie", "status": st(pre("income."))},
        {"nr": 3, "titel": "Information vedrørende din bolig", "status": st(pre("housing.tenure", "housing.property_type"))},
        {"nr": 4, "titel": "Oplysning om andre banker, depoter og lån", "status": st(pre("external.", "debt.external"))},
        {"nr": 5, "titel": "Oplysninger om realkreditlån", "status": st(pre("housing.mortgage"), relevant=owner)},
        {"nr": 6, "titel": "Hent oplysninger fra SKAT", "status": st(pre("tax."))},
        {"nr": 7, "titel": "Svar på investeringsprofil", "status": st(pre("investment.profile", "investment.suitability"),
                                                                     relevant=bool(pre("investment.")))},
        {"nr": 8, "titel": "Hent informationer om din pension", "status": pension},
    ]


def byg(sag: dict, model=None) -> dict:
    tk = sag["testkunde_id"]
    po = koer(sag, include_git_sha=False)
    kx = Kontekst(sag, po)
    navn, emne = SAMBA[tk]
    svar = {i: spoerg(sag, q, kx=kx, model=model) for i, q in SPOERGSMAAL.items()}
    svar["bilkoeb"] = spoerg(sag, "Hvad betyder et bilkøb for kundens investeringsmuligheder?", kx=kx, model=model)
    for h in range(1, 11):
        svar[f"bilkoeb:h={h}"] = spoerg(sag, f"Hvad betyder et bilkøb om {TAL[h]} år for kundens investeringsmuligheder?",
                                        kx=kx, model=model)
    for e in moedeindgang.EMNER:
        svar[f"emne:{e}"] = spoerg(sag, model=model, spoergsmaal={"housing": "Hvad med boligen?", "budget": "Hvad med budgettet?",
                                         "investment": "Hvad med investeringerne?", "pension": "Hvad med pensionen?",
                                         "tax": "Hvad med skatten?"}[e], kx=kx)
    sprog = None
    if model is not None and hasattr(model, "laes_moedeoenske"):   # rigtig sprogmodel (forudberegnet)
        sprog = {"model": model.navn,
                 "meeting_request": model.laes_moedeoenske(po["meeting"] | {"fictional": po.get("fictional")}),
                 "plan_brief": model.sammenfat_plan(po)}
    info = {r["info_id"]: {k: r.get(k) for k in ("concept", "subject", "value", "unit", "status", "received_at")}
            | {"source_type": (r.get("source") or {}).get("source_type"),
               "document_type": (r.get("source") or {}).get("document_type")}
            for r in sag["information"] if r.get("record_type", "information") == "information"}
    for f in po.get("outdated_information", []):   # A-056: vis status, som agentkæden brugte den
        if f["info_id"] in info:
            info[f["info_id"]]["status"] = "outdated"
    return {
        "format": "samba.arbejdsflade.fixture", "version": "0.1.0", "fictional": True,
        "note": "Fiktiv testkunde. Navn, sagsemne og Samba-opgaver er en demo-kortlægning, ikke Samba-data.",
        "samba": {"case_id": tk, "customer_name": navn, "customer_no": f"{tk} · fiktiv", "subject": emne,
                  "adviser": "Demo Rådgiver (T000000)", "deadline": sag["meeting"]["date"],
                  "children": None, "internal_comment": "Fiktiv testkunde – prototype",
                  "advisor_status": "Sag automatisk oprettet. Import fra E-Arkiv og Kerne udført.",
                  "sag2_status": "Sag oprettet automatisk.", "tasks": opgaver(sag),
                  "known_gaps": sag.get("known_gaps", [])},
        "pipeline": po,
        "information": info,
        "assistant": {"examples": EKSEMPLER, "answers": svar},
        "language_model": sprog,
    }


def main(ud: str = "frontend/app/fixtures/cases", online: bool = False, simuleret: bool = False) -> None:
    """online=True: kald Claude for alt, der mangler i cachen (kræver ANTHROPIC_API_KEY). Ellers læses cachen alene,
    og manglende svar dannes af den simulerede model (kilden står i hvert svar)."""
    os.makedirs(ud, exist_ok=True)
    index = []
    cm = None if simuleret else ClaudeSprogmodel(online=online)
    for f in sorted(glob.glob("testdata/testkunder/TK-*.json")):
        sag = json.load(open(f, encoding="utf-8"))
        d = byg(sag, model=cm)
        if cm is not None:
            cm.cache.skriv()   # gem løbende, så et afbrudt kald ikke koster de foregående
        tk = sag["testkunde_id"]
        with open(os.path.join(ud, f"{tk}.json"), "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=1, default=str)
        index.append({"id": tk, "customer_name": d["samba"]["customer_name"], "subject": d["samba"]["subject"],
                      "meeting_date": sag["meeting"]["date"]})
    # Paritet: frontendens simulering skal fortolke spørgsmål som Python-modellen (testes i src/assistant/provider.test.ts)
    model = SimuleretSprogmodel()
    paritet = []
    for q in PARITET:
        f = model.fortolk(q, {})
        paritet.append({"question": q, "intent": f["intent"], "parameters": f.get("parameters", {}),
                        "topic": (f.get("topics") or [None])[0]})
    fortolkninger = []
    if cm is not None:
        afvist = []
        for q, forventet in FORMULERINGER.items():
            cm.spor = []
            f = cm.fortolk(q, {})
            if not (cm.spor and cm.spor[0].get("source") == "claude"):
                continue
            hensigt, _, emne = forventet.partition(":")
            if f["intent"] != hensigt:
                afvist.append(f"{q} -> Claude: {f['intent']}, forventet: {forventet}")
                continue
            fortolkninger.append({"question": q, "intent": f["intent"], "parameters": f.get("parameters", {}),
                                  "topic": emne or None})
        if afvist:
            print(f"Claudes fortolkning afvist (ordlisterne afgør): {len(afvist)}")
            for a in afvist:
                print("  " + a)
        cm.cache.skriv()
    shared = {"index": index, "parity": paritet, "intents": katalog(), "claude_interpretations": fortolkninger,
              "topic_patterns": moedeindgang.EMNER, "topic_labels": moedeindgang.LABEL,
              "built": date.today().isoformat()}
    with open(os.path.join(ud, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(shared, fh, ensure_ascii=False, indent=1)
    if cm is not None:
        n = sum(1 for x in cm.cache.d["entries"].values())
        print(f"Sprogmodel: {cm.navn}; {n} svar i cachen"
              + (f"; {cm.klient.kald} nye kald, {cm.klient.tokens}" if cm.klient else ""))
    print(f"{len(index)} sager → {ud}")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    main(*a, online="--forudberegn" in sys.argv, simuleret="--simuleret" in sys.argv)
