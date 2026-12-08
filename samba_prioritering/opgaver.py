"""Arbejdsopgaver til mødeplanen (UX-iteration 2, DD-34, format 1.5).

Bygger oven på prioriteringsmotorens output og ændrer hverken kort, udfald eller rækkefølge. Pr. punkt tilføjes et
bagudkompatibelt `task`-felt:

  task_id            stabilt ID (= card_id)
  title_da           kort, handlingsorienteret titel (mål: højst 50 tegn). Kortets egen overskrift bevares i card.headline.
  subtitle_da        kort undertekst (mål: én linje) med de tal, der står i kortet. Ingen nye tal.
  area / areas_related  fagområde (investment, pension, tax, budget, housing, wealth) og relaterede områder
  first_question_da  første spørgsmål (kortets eget, eller fra den sammenlagte observation)
  merged_card_ids    kort, som opgaven samler (fuld sporbarhed: kortene står uændret i output)
  merged_into        sat på et kort, der er lagt ind under en anden opgave; vises ikke som egen række
  critical           lovkrav, kritisk forhold eller afgørende mangel: må ikke skjules af filtre eller sammenfoldning

Sammenlægning (foreløbig regel, A-062): et lovkrav, hvis eneste kortbelæg er én observation i samme plan, samler
observationen. Eksempel TK-07: L-004 (egnethed før investeringsrådgivning) samler INV-EGNET (vurdering fra 2023,
ændrede mål). Selvstændige handlinger (koncentration, aktieandel, skat ved salg) bevares som egne opgaver.

Fagligt overblik (`task_overview`): områdernes rolle i forhold til mødeønsket
  primary   kundens eget emne (direkte emne med flest træffere i mødeønsket)
  related   andet direkte emne
  derived   afledt emne (mødeindgangens derived_topics)
  possible  andre områder med opgaver, og formue (tværgående)
Antal = unikke opgaver, der ikke er udeladt eller sammenlagt, med området som hoved- eller relateret område. En opgave
kan tælle under flere områder; `total` er dedupliceret.
"""
from __future__ import annotations

import re

VERSION = "0.2.0"

AREA_DA = {"investment": "Investering", "pension": "Pension", "tax": "Skat", "budget": "Privatøkonomi",
           "housing": "Bolig", "wealth": "Formue"}
ROLE_DA = {"primary": "primært", "related": "relateret", "derived": "afledt", "possible": "muligt"}
FACET_AREA = {"INVESTERING": "investment", "PENSION": "pension", "SKAT": "tax", "ASK": "tax", "BOLIG": "housing",
              "BUDGET": "budget", "KREDIT": "budget", "GAELD": "budget"}
WEALTH = {"inv/INV-SAMLET", "budget/BUD-OPSP"}   # tværgående formuebillede (ikke en egen agent)


def _m(rx: str, s: str | None, g: int = 1) -> str | None:
    x = re.search(rx, s or "")
    return x.group(g) if x else None


def _kode(card_id: str) -> str:
    return card_id.split("/", 1)[1] if "/" in card_id else card_id


def _titel(kode: str, c: dict, merged: list[dict]) -> tuple[str, str | None]:
    """Kort titel og undertekst ud fra kortets egne tekster og tal. Ukendt kode: kortets overskrift uændret."""
    h = c.get("headline") or ""
    f = c.get("finding") or ""
    dec = [m for m in c.get("missing_fields", []) if m.get("decisive")]
    if c.get("card_type") == "product_proposal":
        navn = re.sub(r"^Forslag:\s*", "", h)
        navn = re.sub(r"\s*\([^()]*\)\s*$", "", navn)
        return f"Overvej {navn}", c.get("need_description")
    if kode == "lov/L-004":
        if merged:
            aar = _m(r"(\d{4})-\d{2}-\d{2}", merged[0]["card"].get("finding")) or _m(r"fra (\d{4})", merged[0]["card"].get("headline"))
            return "Afklar kundens investeringsmål", f"Ændrede mål · profil fra {aar}" if aar else "Ændrede mål"
        return "Opdatér egnethedsvurderingen", "Påkrævet før investeringsrådgivning"
    if kode == "inv/INV-EGNET":
        aar = _m(r"fra (\d{4})", h)
        return "Afklar kundens investeringsmål", f"Ændrede mål · profil fra {aar}" if aar else "Ændrede mål"
    if kode.startswith("inv/INV-KONC"):
        navn, pct = _m(r"Koncentration: (.+?)(?: \([^)]*\))? er ([\d,]+ %)", h), _m(r"er ([\d,]+ %) af depotet", h)
        enkelt = " · enkeltaktie" if "enkeltaktie" in h else ""
        if navn and pct:
            kort = re.sub(r"^Fiktiv\s+", "", re.sub(r"\s+A/S$", "", navn))
            if enkelt:
                return f"Drøft {kort}-aktien", f"{pct} af depotet"
            return f"Drøft {kort}", f"{pct} af depotet"
    if kode == "inv/INV-ANDEL":
        pp, prof = _m(r"([\d,]+ procentpoint) over rammen", h), _m(r"profil (\w+)", h)
        if pp and prof:
            return "Vurdér investeringsrisikoen", f"Aktieandel {pp} over rammen for {prof}"
        andel = _m(r"Aktieandel ([\d,]+ %)", h)
        if andel and prof:
            return "Vurdér investeringsrisikoen", f"Aktieandel {andel} · profil {prof}"
    if kode == "inv/INV-SALG":
        gev, skat, aar = _m(r"aktiegevinsten ([\d.]+ kr\.)", f), _m(r"ved salg i \d{4}: ([\d.]+ kr\.)", f), _m(r"ved salg i (\d{4})", f)
        if gev and skat:
            return "Beregn skat ved salg", f"Skat {skat} ved salg i {aar}"
        return "Beregn skat ved salg", None
    if kode == "inv/INV-SAMLET":
        pct, formue = _m(r"er ([\d,]+ %) af formuen", h), _m(r"formuen på ([\d.]+ kr\.)", h)
        if pct and formue:
            return "Se formuen samlet", f"Frit depot er {pct} af {formue}"
    if kode == "pension/PEN-STOP":
        alder = _m(r"stoppe som (\d+)-årig", h)
        if alder:
            return f"Afklar pensionering som {alder}-årig", "Udbetalingsvilkår mangler" if dec else "Kræver ordningernes vilkår"
    if kode == "pension/PEN-FLERE":
        n, bel = _m(r"^(\d+) pensionsordninger", h), _m(r"\(([\d.]+ kr\.)\)", h)
        if n and bel:
            return "Vurdér samling af pensioner", f"{n} ordninger, {bel} · kan ikke vurderes endnu"
    if kode == "pension/PEN-VILKAAR":
        aar = _m(r"fra (\d{4})", h)
        return "Indhent aktuelle pensionsvilkår", f"Pensionsbrevet fra {aar} kan ikke bruges" if aar else None
    if kode == "pension/PEN-UDBET":
        a, b = _m(r"kan være (\d+) år", h), _m(r"ikke (\d+)", h)
        if a and b:
            return "Afklar tidligste udbetalingsalder", f"Kan være {a} år, ikke {b}; afhænger af overførslen"
    if kode == "pension/PEN-OVERF":
        return "Vurdér overførsel af ratepensionen", "Skattefri efter reglerne; tjek aldersgrænsen"
    if kode == "pension/PEN-SELVST":
        return "Afklar pension som selvstændig", "Ingen arbejdsgiverordning; dækning skal afklares"
    if kode.startswith("historik/OPF"):
        dato, opg = _m(r"mødet ([\d/ ]+\d{4}):", h), _m(r":\s*(.+)$", h)
        if opg:
            return f"Følg op: {opg[0].lower() + opg[1:]}", f"Uløst fra mødet {dato}" if dato else None
    if kode == "lov/L-001":
        d = _m(r"(udløber .+)$", h)
        return "Afklar fortrydelsesretten", f"Fristen {d}" if d else None
    if kode == "lov/L-002":
        return "Vurdér kreditværdigheden", "Påkrævet før en ny kredit"
    if kode == "lov/L-003":
        return "Indhent legitimation", "Ingen ny aftale før kundekendskabet er på plads"
    if kode == "lov/L-005":
        return "Vurdér ny afdragsfrihed", "Kunden skal kunne klare fastforrentet lån med afdrag"
    if kode == "budget/BUD-RAAD":
        bel = _m(r"er ([\d.]+ kr\. pr\. måned)", h)
        if bel:
            return ("Gennemgå husstandens rådighedsbeløb" if h.startswith("Husstand") else "Gennemgå rådighedsbeløbet"), bel
    if kode == "budget/BUD-KREDIT":
        bel = _m(r"kredit på ([\d.]+ kr\.)", h)
        return "Drøft ønsket om kredit", f"{bel} som buffer" if bel else None
    if kode == "budget/BUD-DOK":
        return "Dokumentér udgifterne", "Kundeoplyste; kræves før en kreditvurdering"
    if kode == "budget/BUD-GAELD":
        return "Kortlæg gæld og opsparing", "Også i andre banker"
    if kode == "budget/BUD-MEDL":
        return "Afklar hæftelsen på billånet", "Tidligere ægtefælle er medlåntager"
    if kode == "budget/BUD-NETTO":
        return "Afklar husstandens indkomst", ("Partnerens indkomst indgår" if "Partner" in h else "Kan ikke bruges som kundens egen")
    if kode == "budget/BUD-SELVST":
        return "Opgør indkomsten som selvstændig", "Ud fra virksomhedens resultat"
    if kode == "budget/BUD-DOBB":
        dage = _m(r"i (\d+) dage", h)
        return "Beregn perioden med to boliger", f"{dage} dage med dobbelt boligøkonomi" if dage else None
    if kode == "budget/BUD-OPSP":
        a, b = _m(r"Opsparing ([\d.]+ kr\.)", h), _m(r"reserve ([\d.]+ kr\.)", h)
        if a and b:
            return "Drøft opsparingen", f"{a}, heraf egen reserve {b}"
    if kode == "skat/OPT-01":
        return "Overvej pensionsfradrag", "Indkomst over mellemskattegrænsen"
    if kode == "skat/OPT-02":
        if "skattepligt" in h:
            return "Afklar aktiesparekonto", "Kræver fuld skattepligt til Danmark"
        return "Overvej aktiesparekonto", "Lavere skat på aktieafkast end i frit depot"
    if kode == "skat/OPT-03":
        return "Overvej salg hen over årsskiftet", "Gevinst over progressionsgrænsen"
    if kode == "skat/OPT-04":
        if h.startswith("Ægtepar"):
            return "Udnyt fælles skattegrænser", "Ægtefæller kan dele grænser og fradrag"
        return "Afklar skat for samlevende", "Deler ikke skattefordele som ægtefæller"
    if kode == "skat/OPT-05":
        return "Forklar rentefradragets værdi", "Mindre værd end mange tror"
    if kode == "skat/OPT-06":
        return "Afklar afgift på gave", "Afhænger af, hvem der giver"
    if kode == "skat/OPT-07":
        return "Overvej børneopsparing", "Skattefrit afkast og årligt indskudsrum"
    if kode == "skat/OPT-09":
        return "Overvej ekstra pensionsindbetaling", "Højere lofter tæt på folkepensionsalder"
    if kode == "skat/DQ-01":
        return "Afklar skattemæssigt hjemsted", "Uafklaret i data"
    if kode == "skat/SKAT-GRUNDLAG":
        return "Indhent skattegrundlag", "Nettokapitalindkomst mangler"
    if kode == "bolig/BOL-RENTE":
        r, bel = _m(r"\(([\d,]+ %)\)", h), _m(r"på ([\d.]+ kr\.)", h)
        if r and bel:
            return "Vurdér rentebinding", f"Variabel rente {r} på {bel}"
    if kode == "bolig/BOL-AFDRAG":
        d = _m(r"udløber ([\d/ ]+\d{4})", h)
        return "Forbered udløb af afdragsfrihed", f"Udløber {d}; ydelsen stiger" if d else None
    if kode == "bolig/BOL-DEPON":
        bel, d = _m(r"af ([\d.]+ kr\.)", h), _m(r"senest (.+)$", h)
        return "Klargør deponering", f"{bel} senest {d}" if bel and d else None
    if kode == "bolig/BOL-FORBEH":
        return "Afklar købers finansieringsforbehold", "Fristen kan være i gang"
    if kode == "bolig/BOL-PROVENU":
        bel = _m(r"provenu ([\d.]+ kr\.)", h)
        return "Afklar provenuet fra salget", f"{bel}, betinget og ikke disponibelt" if bel else None
    if kode == "bolig/BOL-STRESS":
        bel = _m(r"provenu ([\d.]+ kr\.)", h)
        return "Stresstest salget", f"Provenu {bel} ved lavere salgspris" if bel else None
    if kode == "bolig/BOL-UDB":
        bel = _m(r"mangler ([\d.]+ kr\.)", h)
        return "Find finansiering af udbetalingen", f"Mangler {bel} ud over den frie opsparing" if bel else None
    if kode == "bolig/BOL-DOK":
        n = _m(r"mangler (\d+) dokumenter", h)
        return "Indhent dokumenter til bolighandlen", f"{n} dokumenter mangler" if n else None
    return h, None


FORUDSAETNING = {   # lovkrav, der skal være på plads før en bestemt rådgivning (vises samlet øverst)
    "lov/L-001": ("Afklar før handlen", "Fortrydelsesfristen"),
    "lov/L-002": ("Afklar før ny kredit", "Kreditværdighedsvurdering"),
    "lov/L-003": ("Afklar før ny aftale", "Legitimation og kundekendskab"),
    "lov/L-004": ("Afklar før investeringsrådgivning", "Kundens investeringsmål og egnethedsoplysninger"),
    "lov/L-005": ("Afklar før ny afdragsfrihed", "Kan kunden klare et fastforrentet lån med afdrag"),
}


def _omraade(kode: str, c: dict) -> str:
    if kode in WEALTH:
        return "wealth"
    if kode == "inv/INV-SALG":   # skat ved salg: handlingen er skattemæssig (relateret: investering)
        return "tax"
    d = c.get("domain")
    if d in AREA_DA:
        return d
    return "budget"   # produktforslag i prototypen er kredit/lån (P-21); domæne mangler på kortet


def _sammenlaeg(items: list[dict]) -> dict[str, str]:
    """A-062: lovkrav med netop én observation som kortbelæg samler observationen (barn -> forælder)."""
    ids = {it["card_id"] for it in items}
    ud: dict[str, str] = {}
    for it in items:
        c = it["card"]
        if c.get("observation_kind") != "legal_requirement":
            continue
        refs = [e["ref_id"] for e in c.get("evidence_refs", []) if e.get("ref_type") == "card" and e["ref_id"] in ids]
        if len(refs) == 1 and refs[0] not in ud:
            ud[refs[0]] = it["card_id"]
    return ud


def byg(items: list[dict], moede: dict) -> dict:
    """Tilføjer `task` til hvert punkt (in place) og returnerer det faglige overblik. Ændrer ikke kort eller plan."""
    by = {it["card_id"]: it for it in items}
    flet = _sammenlaeg(items)
    boern: dict[str, list[dict]] = {}
    for barn, far in flet.items():
        boern.setdefault(far, []).append(by[barn])
    for it in items:
        c, kode = it["card"], _kode(it["card_id"])
        merged = boern.get(it["card_id"], [])
        titel, under = _titel(kode, c, merged)
        area = _omraade(kode, c)
        rel = sorted({FACET_AREA[f] for f in c.get("facets") or [] if f in FACET_AREA} - {area})
        for m in merged:
            rel = sorted(set(rel) | ({_omraade(_kode(m["card_id"]), m["card"])} - {area}))
        dec = any(m.get("decisive") and m.get("field") != "need.confidence" for m in c.get("missing_fields", []))
        kritisk = c.get("observation_kind") == "legal_requirement" or bool((c.get("critical_flag") or {}).get("is_critical")) \
            or it.get("section") == "handle_first" or dec
        q = next((m["card"].get("first_question") for m in merged if m["card"].get("first_question")), None) or c.get("first_question")
        it["task"] = {
            "task_id": it["card_id"], "title_da": titel, "subtitle_da": under,
            "area": area, "areas_related": rel, "first_question_da": q,
            "merged_card_ids": [m["card_id"] for m in merged], "merged_into": flet.get(it["card_id"]),
            "critical": kritisk,
            "prerequisite_da": ({"title": FORUDSAETNING[kode][0], "detail": FORUDSAETNING[kode][1]}
                                if kode in FORUDSAETNING and c.get("observation_kind") == "legal_requirement" else None),
            "basis": "A-062" if merged or it["card_id"] in flet else None,
        }
        if it["card_id"] in flet:   # det samlede kort arver forælderens kritiske markering ikke; det står under den
            it["task"]["critical"] = False
    return overblik(items, moede)


def overblik(items: list[dict], moede: dict) -> dict:
    direkte = list(moede.get("direct_topics") or [])
    traef = moede.get("matched_terms") or {}
    primaer = max(direkte, key=lambda t: (len(traef.get(t, [])), -direkte.index(t))) if direkte else None
    afledt = list(moede.get("derived_topics") or [])
    aktive = [it for it in items if it.get("outcome") != "omit" and not it["task"]["merged_into"]]
    taelling: dict[str, int] = {}
    for it in aktive:
        for a in {it["task"]["area"], *it["task"]["areas_related"]}:
            taelling[a] = taelling.get(a, 0) + 1
    rolle = {}
    for a in taelling:
        rolle[a] = ("primary" if a == primaer else "related" if a in direkte else
                    "derived" if a in afledt and a != "wealth" else "possible")
    orden = {"primary": 0, "related": 1, "derived": 2, "possible": 3}
    areas = [{"area": a, "area_da": AREA_DA[a], "role": rolle[a], "role_da": ROLE_DA[rolle[a]], "count": taelling[a]}
             for a in sorted(taelling, key=lambda a: (orden[rolle[a]], -taelling[a], AREA_DA[a]))]
    return {"version": VERSION, "basis": "A-062 (foreløbig)", "total": len(aktive), "areas": areas,
            "merged": [{"card_id": it["card_id"], "merged_into": it["task"]["merged_into"]} for it in items if it["task"]["merged_into"]]}
