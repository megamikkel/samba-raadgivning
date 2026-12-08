# UX-iteration 2: koncentreret mødeforberedelse (8/12 2026)

Grundlag: brugerens overdragelsespakke v2 (`CLAUDE-ITERATION-2.md`, `design/UX-iteration-2.md`; har forrang ved modstrid) og brugerens principper: genkendelighed i Samba, minimal kognitiv belastning, handlingsorienteret information, faglighed uden visuel støj, intelligens i baggrunden. Fokus: højre side (venstre side er uændret). Beslutning: DD-34. Antagelse: A-062. Format: 1.5.

## Resultat
Synlig tekst i højre side er **50 % mindre** på tværs af de otte fiktive testkunder (2.626 → 1.321 ord), uden at funktioner, kilder eller dokumentation er fjernet. Det ligger bag udfoldning, "Se hvorfor" og "Se grundlaget for mødeplanen". Fem af otte sager kan nu ses uden at rulle (før: én).

| Sag | Ord før | Ord efter | Ændring | Synlige kontroller før → efter | Skærmhøjder før → efter |
|---|---|---|---|---|---|
| TK-01 | 247 | 138 | −44 % | 31 → 23 | 1,00 → 1,00 |
| TK-02 | 351 | 188 | −46 % | 47 → 29 | 1,32 → 1,01 |
| TK-03 | 290 | 155 | −47 % | 36 → 28 | 1,14 → 1,00 |
| TK-04 | 392 | 203 | −48 % | 64 → 34 | 1,68 → 1,15 |
| TK-05 | 326 | 161 | −51 % | 32 → 24 | 1,18 → 1,00 |
| TK-06 | 358 | 180 | −50 % | 56 → 30 | 1,58 → 1,10 |
| TK-07 | 369 | 153 | −59 % | 53 → 24 | 1,61 → 1,00 |
| TK-08 | 293 | 143 | −51 % | 28 → 20 | 1,11 → 1,00 |

Måling: Chromium, 1440 × 900, zoom 100 %, Lato, variant B, samlet opstilling, standardtilstand (intet foldet ud), samme fiktive data. Ord = synlige tekstord i panelet "Mødeforberedelse" (hoved, liste, bund). Kontroller = synlige knapper, felter og links i panelet. Skærmhøjder = rulleområdets højde / synlig højde. Skærmbilleder: `/mnt/project-files/samba/arbejdsflade/ux-iteration-2/foer/` og `efter/` (+ `TK-07-udfoldet.png`, `TK-07-filter-skat.png`), måltal i `maal.json`.

## Hvad er ændret (højre side, oppefra)
1. **Kundens mødeønske**: uændret originaltekst. AI-resumé er flyttet til grundlaget (ingen gentagelse).
2. **Fagligt overblik** (ny, én tekstlinje i stedet for emnelinjen): fx "Investering (primært) 6 · Pension (relateret) 4 · Skat (afledt) 5 · Privatøkonomi (afledt) 1 · Formue (muligt) 2". Kun områder med opgaver. Primært område med fed (eksisterende markering, ingen nye farver). Klik filtrerer; "Alle" og "Vis alle" nulstiller. Filteret ændrer ikke status, rækkefølge eller valg; kritiske forhold vises altid.
3. **Kompakt mødehistorik**: "Seneste møde 12. nov. · 1 uafsluttet opgave · Mødehistorik". Den fulde sætning står i værktøjstip og i historikvisningen.
4. **Mødeplan som korte arbejdsopgaver**: titel (handling, mål ≤ 50 tegn) og én undertekst med kortets tal. Mærker kun ved betydning: Lovkrav, Afgørende mangel, Drøftet for nylig, Potentiel indtjening (+ KREN-skøn), tidligste udbetaling. "Oplysningspligt" og "Betinget" er flyttet ind i detaljen (generiske mærker).
5. **Én statusvælger pr. række** (erstatter tre knapper): Prioritér / Måske / Ikke relevant, status som tekst. Motorens forslag mærkes "(forslag)", når rådgiveren har ændret det. Lovkrav kan ikke sættes til Ikke relevant her.
6. **Øvrige rådgivningsmuligheder** sammenfoldet med antal og områder (Måske + Ikke relevant). Afgørende mangler, lovkrav, egne tilføjelser og rådgiverens ændringer står fremme (fx TK-08's fælde). Ikke relevante kan genfindes.
7. **Se grundlaget for mødeplanen**: AI-resumé, AI-forslag, motorens begrundelse og ændringslog. Godkend / Fortryd godkendelse er bevaret.
8. **Spørg Samba** nederst som før (eksisterende integration), med navnet "Spørg Samba".
9. **Detaljer ved udfoldning**: kortets egen overskrift og fund, første spørgsmål, mangler, betingelse, oplysningspligter, pensionens aldre, historik, forretningsmulighed, sammenlagte kort med egne "Se hvorfor".

## Agentkontrakt og prioriteringsmotor (format 1.5, bagudkompatibelt)
- `items[].task`: `task_id`, `title_da`, `subtitle_da`, `area`, `areas_related`, `first_question_da`, `merged_card_ids`, `merged_into`, `critical`, `basis`. `task_overview` på topniveau (dedupliceret total, områder med rolle og antal, sammenlægninger). Se PIPELINE.md.
- **Overlap (A-062, foreløbig)**: et lovkrav, hvis eneste kortbelæg er én observation i samme plan, samler observationen. TK-07: L-004 (egnethed før investeringsrådgivning) + INV-EGNET (vurdering fra 2023, ændrede mål) = "Afklar kundens ændrede investeringsmål", med begge observationer, mangler og første spørgsmål i detaljen. Koncentration, aktieandel, skat ved salg og pension forbliver selvstændige opgaver. Ingen samlet score; udfald og rang er uændrede. Effekt: mødematerialet i TK-07 har 5 punkter i stedet for 6 (samme indhold).
- Titler og undertekster dannes deterministisk af `samba_prioritering/opgaver.py` ud fra kortenes egne tekster; en test sikrer, at hvert tal i titel/undertekst står i kortet. Ukendte kort beholder deres overskrift (ingen hård afkortning).
- **Ingen nye sprogmodelkald.** LLM-cachen er uændret (287 svar, alle fra Claude Sonnet 5.5). Samba-pc'en skal ikke tændes for denne ændring.

## Accepttest
| Krav (pakke v2) | Resultat | Test |
|---|---|---|
| Mødeønske og primært område uden udfoldning | Bestået | e2e "UX2: mødeønske og fagligt overblik …" |
| Klik Skat: relevante handlinger, mødeplanens valg uændrede | Bestået | e2e "UX2: filter på fagområde …" |
| Vælg Alle: samlet plan uden dubletter | Bestået | e2e "UX2: overlappende egnethedsobservationer …" + enhedstest |
| Tværgående punkt bevarer id og status på tværs af filtre | Bestået | e2e "UX2: filter …" |
| Egnethedsobservationer: én handling, begge observationer i detaljen | Bestået | e2e + pytest `test_tk07_egnethed_samles…` |
| Kritiske forhold synlige under filter og sammenfoldning | Bestået | e2e "UX2: filter …", "UX2: områderne … (TK-08)" |
| Alle tre statustilstande; bevares ved filter, udfoldning, genindlæsning | Bestået | e2e "én statusvælger …" |
| Godkendelse og mødemateriale virker | Bestået | e2e "disposition sag 3 (TK-08) …", "mødemateriale …" |
| Fagområder dynamisk (bolig, pension, blandede, tomme data, lange titler) | Bestået | e2e "UX2: områderne …", pytest `test_tomme_data_og_ukendt_kort`, `test_boligcase…` |
| Manglende profilramme: ingen opdigtet afvigelse | Uændret og bestået | e2e "UX: aktieandel mod profil …" (rammen mærket A-040) |
| Forretningspotentiale adskilt; ændrer ikke prioritering | Bestået | e2e "ny forretning …", "potentiel indtjening …" |
| Spørg Samba: kildegrundlag eller mock-status | Bestået (eksisterende) | e2e "assistenten …" |
| Nyt AI-forslag tilføjes ikke automatisk | Bestået | e2e "assistenten: nyt punkt …" |
| Tastatur, fokus, labels; axe uden alvorlige fejl | Bestået | e2e "UX2: tastatur …", "tilgængelighed (axe)" |
| Smal højre kolonne uden vandret rulning (1366 × 768) | Bestået | e2e "samlet opstilling …", "egen kolonne …" |
| Venstre side og eksisterende funktioner uden regression | Bestået | hele e2e-suiten (36), vitest (55), pytest (402) |
| Ingen eksterne kald med kundedata | Bestået | den selvstændige fil laver 0 netværkskald |
| Brugertest med rådgivere (5–10 s / 30–60 s) | **Ikke udført** | Kræver rådgivere; tiderne er mål |

## Antagelser, mangler og afvigelser fra specifikationen
- **Område pr. række vises ikke** (eksemplets kolonne "Område"). Filteret dækker behovet og sparer tekst; området står i datakontrakten og kan vises, hvis I ønsker det.
- **Statusvælgeren er en almindelig rullemenu** (semantisk, tastaturvenlig). Den erstatter de tre knapper fra DD-31, som specifikationen beder om.
- **Lovkrav kan ikke sættes til Ikke relevant** i listen. Der er ikke opfundet en bankregel for dokumentation af undtagelser; det kræver bankens egne regler.
- **Tal følger agenternes data, ikke eksemplerne i pakken**: Medico er 540.000 kr. (depotets egne tal; pakkens 540.200 kr. er 29,2 % × 1.850.000 afrundet). Skat ved salg viser motorens beregning (232.740 kr.), fordi anskaffelsesværdien findes i testdata.
- **Første spørgsmål** kommer fra agenterne (fx "Hvad er dit mål med pengene nu, og hvor store udsving kan du leve med?"), ikke pakkens eksempelspørgsmål.
- **Lovkrav-markeringen på L-004** bygger på regel L-004 (MiFID II art. 25, stk. 2) i regelkataloget, ikke på vurderingens alder (A-042 har ingen aldersgrænse).
- **Nøgletal (venstre side)** er ikke ændret: mødeafhængige forslag, fastgør, kilde/dato pr. tal og KREN adskilt findes allerede (A-059, DD-24).
- **Ikke bygget**: grupperet visning (specifikationen kalder den et alternativ), kontekstuel "Spørg Samba" pr. opgave, korte titler i Mødemateriale og plancher (de bruger kortenes overskrifter), opgaverækker i varianterne A og C (de er kun til sammenligning).
- **Zoom 200 %** og skærmlæser er ikke testet automatisk.
- Rækkefølgen rettes fortsat i Mødemateriale (træk og slip), som specifikationen beskriver.
