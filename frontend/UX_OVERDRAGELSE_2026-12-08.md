# UX-overdragelse 8/12 2026: videreudvikling af Samba-arbejdsfladen

**Kun fiktive testkunder (TK-01–08). Ingen brugertest, juridisk validering eller bankintegration er udført.**

Grundlag: UX-overdragelsespakken (`CLAUDE-PROMPT.md`, `UX-specifikation.md`, `Noegletal.md`, `Arbejdsflow-og-accepttest.md`, skærmbillede af den nuværende arbejdsflade og en HTML-illustration). Opgaven var at videreudvikle den eksisterende arbejdsflade, ikke redesigne den. Prototypen i pakken er brugt som inspiration til funktion og informationshierarki; det visuelle udtryk er Sambas eget (tokens, pille-knapper, grå fliser, teal for valgt, ingen nye farver).

## 1. Kortlægning før ændring

| Del | Fil | Ændres? |
|---|---|---|
| Samba-sag (Advisor, Sag II, faner, opgaver, Gem sag og luk) | `ui/samba/SambaCase.tsx` | Nej |
| Nøgletal ved "Opgaver til …" | `ui/assistant/KeyFigures.tsx`, backend `samba_agenter/noegletal.py` | Ja (DD-24) |
| Mødeønske, sprogmodellens læsning, mødehistorik | `ui/assistant/AssistantPanel.tsx` | Kun emnelinjen erstattes af fagligt overblik (DD-23) |
| Mødeplan, udfald, godkendelse, log | `PlanBar`, `domain/state.ts` | Nej |
| Opmærksomhedspunkter (variant B) | `ui/assistant/ObservationList.tsx`, `parts.tsx` | Ja: filter, sammenlægning, type, første spørgsmål |
| Adapter backend → visning | `domain/adapter.ts` | Ja: sammenlægning (DD-22) |
| Se hvorfor, mødemateriale, Spørg Samba | `WhyView`, `MaterialView`, `Ask` | Kun mødematerialet (sammenlagte punkter, KREN adskilt) |
| Agenter, motorer, prioriteringsmotor, kontrakter | `samba_*` | Nej, bortset fra nøgletalsmodulet (additivt felt) |

Dataflow er uændret: agentkæde → prioriteringsmotor → `samba.cue_cards` (fixtures) → adapter → visning. Den rigtige sprogmodel (Claude Sonnet 5.5) er forudberegnet; ingen ændring kræver nye kald, så forudberegningen på Samba-pc'en skal ikke køres igen.

## 2. Hvad er ændret

### Mødets faglige overblik (DD-23)
Under kundens mødeønske: `Alle 11 · Investering primært 7 · Pension primært 4 · Skat afledt 5 · Privatøkonomi muligt 1` (TK-07). Roller udledes af motorens egne data (`domain/overview.ts`):
- **primært**: kunden nævner området (motorens direkte emner),
- **relateret**: ikke nævnt, men mindst ét punkt fra området står under "Prioritér til mødet",
- **afledt**: områdets punkter deler facet med et primært emne (fx skat ved salg),
- **muligt**: resten.

Et punkt tæller under sit eget område og under områderne i sine facetter; "Alle" tæller hvert punkt én gang. Klik filtrerer listen uden at ændre afkrydsning, udfald eller rækkefølge; lovkrav og frister fra andre områder står fortsat ("Obligatorisk forudsætning"). Flyt op/ned virker også under filter (byt med nærmeste synlige nabo i hele gruppen).

### Symbol og farve pr. fagområde (DD-25)
Brugerens ønske 8/12: hvert område har et fast symbol og en dæmpet farve, både i overblikkets knapper og under hvert punkts titel (fx ◆ Investering ▬ Skat ved "Gevinst og tab ved et salg"). Symbol og navn står altid sammen, så farven aldrig er eneste kendetegn.

### Sammenlægning af relaterede observationer (DD-22)
Regel: kort A henviser i sit belæg til kort B, B er en datamangel, en modstrid eller et lovkrav (eller A er et lovkrav), og de deler fagområde → én handling under det højest placerede kort. Rammer tre sager:

| Sag | Handling | Samler |
|---|---|---|
| TK-07 | Egnethedsvurderingen skal opdateres før investeringsrådgivning | L-004 (lovkrav) + INV-EGNET (datamangel: vurdering fra 2023, mål ændret) |
| TK-03 | Aktiesparekonto kræver fuld skattepligt til Danmark | OPT-02 (datamangel) + DQ-01 (modstridende skattehjemsted) |
| TK-01 | Kunden ønsker en kredit på 10.000 kr. som buffer | BUD-KREDIT + BUD-DOK (udgifter skal dokumenteres) |

Udfoldet viser punktet hver observation med type og fund, afgørende mangel, eventuel bankramme, første spørgsmål og oplysningspligt. "Se hvorfor" viser begge kort, alle kilder og beregninger. Intet kort forsvinder (enhedstest: alle kort findes præcis én gang).

### Mødeafhængige nøgletal (DD-24)
- Forslaget følger fortsat mødeemnet (backend, A-059): investeringstal for TK-07, bolig- og budgettal for TK-04.
- **Aktieandel mod profil på én skala** (0–100 % med rammen markeret): "78,4 % · 18,4 procentpoint over rammen · Ramme antaget (A-040)". Rammen hentes af `noegletal.py` fra den antagelse, investeringsmotoren selv brugte. Uden beregnet afvigelse: ingen skala og ingen konklusion.
- **Fastgør**: i "Alle nøgletal" kan rådgiveren fastgøre et nøgletal; det vises på alle sager oven i mødets forslag (skjuler intet) og kan fjernes fra én sag.
- **Kilde og dato** står én gang ("Kilde, medmindre andet står ved tallet"), når flere tal har samme kilde og dato; afvigende står ved tallet. Klik på et tal viser kilde, beregning og hvorfor det står der.
- **KREN og HRG** står adskilt som én diskret linje "Internt forretningsperspektiv … Vises ikke for kunden" og i mødematerialet under egen overskrift.

## 3. Accepttest (Arbejdsflow-og-accepttest.md)

| Test | Resultat | Hvordan |
|---|---|---|
| Åbn Hanne-casen: mødeønske og primært område uden udfoldning | Bestået | e2e "UX: Hanne-casen …" |
| Klik Skat: relevante handlinger uden ændring af afkrydsninger | Bestået | e2e (antal i mødemateriale uændret) |
| Vælg Alle: samlet plan uden dubletter | Bestået | e2e (unikke item-id'er) |
| Tværgående punkt bevarer id og status på tværs af filtre | Bestået | e2e (INV-SALG under Skat og Investering) |
| Egnethedsobservationer: samlet handling, begge i detaljer | Bestået | e2e + enhedstest |
| Manglende profilramme: ingen opdigtet afvigelse | Bestået | pytest `test_ingen_konklusion_uden_beregnet_afvigelse` |
| Modstridende datoer: individuel kilde og aktualitet synlig | Delvist | Afvigende kilde/dato står ved tallet; modstridende datoer for samme tal findes ikke i testdata |
| Fastgør nøgletal uden at skjule kritisk information | Bestået | e2e (fastgjort tal + boligsagens forslag) |
| Skift til boligcase: bolignøgletal i stedet for investering | Bestået | e2e (TK-04) |
| Forretningspotentiale adskilt, ændrer ikke prioritering | Bestået | KREN i egen linje; A-058-mærker flytter fortsat intet (eksisterende test) |
| Spørg Samba: kildegrundlag, usikkerhed eller mock-status | Uændret, bestået | Eksisterende assistent (forudberegnet, vagt-kontrolleret) |
| Nyt AI-forslag: ingen automatisk tilføjelse | Uændret, bestået | Eksisterende e2e |
| Tastatur og zoom | Bestået (automatisk) | axe uden alvorlige fejl; knapper med aria-pressed; 1366×768 uden vandret rulning |
| Gem sag og luk: eksisterende adfærd | Uændret | Samba-delen er ikke ændret |

Kørsel 8/12: `pytest` 349 bestået (1 sprunget over), `vitest` 52 bestået, `playwright` 27 bestået, `tsc` uden fejl.

## 4. Skærmbilleder før/efter (1440×900, variant B)
`screenshots/ux-overdragelse/`: `TK-07-foer/efter`, `TK-04-foer/efter`, `TK-03-foer/efter`, `TK-06-foer/efter` samt `TK-07-efter-samlet-handling`, `-filter-skat`, `-noegletal-detalje`, `-fastgoer` og `TK-03-efter-samlet-handling`. Gendan: `node scripts/shots-ux.mjs <mappe> [scale]` (efter-build på 4183, før-build på 4184).

## 5. Antagelser og mangler
- Rollerne (primært/relateret/afledt/muligt) er en præsentationsregel, ikke bankens. Skal valideres med rådgivere.
- Facet → fagområde (fx ASK → Investering) er en visningskortlægning i `overview.ts`.
- Sammenlægningen bruger kun agenternes egne krydshenvisninger. Andre overlap (fx koncentration og aktieandel i TK-07) samles ikke, fordi agenterne ikke har koblet dem, og spec'en holder dem adskilt.
- Ingen ny handlingstitel skrives (fx "Afklar kundens ændrede investeringsmål"): det ville kræve nye sprogmodelkald. Hovedkortets titel bruges.
- Koncentration som sammensætningsvisning (stablet søjle) er ikke lavet: der findes ingen koncentrationsberegning som nøgletal i backend, og frontenden regner ikke selv. Næste skridt: koncentrationsnøgletal i `noegletal.py`.
- Fastgjorte nøgletal gemmes i browseren, ikke i Samba (DD-O4).
- Spørg Samba er uændret; kontekstuel indgang pr. punkt (pkt. 6) er ikke lavet endnu.
