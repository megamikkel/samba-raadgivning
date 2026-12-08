# UX-overdragelse 8/12 2026: nøgletal til mødet, videreudviklet

**Kun fiktive testkunder (TK-01–08). Ingen brugertest, juridisk validering eller bankintegration er udført.**

Grundlag: UX-overdragelsespakken (`CLAUDE-PROMPT.md`, `UX-specifikation.md`, `Noegletal.md`, `Arbejdsflow-og-accepttest.md`, skærmbillede og HTML-illustration). Opgaven var at videreudvikle den eksisterende arbejdsflade, ikke redesigne den.

## Hvad blev beholdt: mødeafhængige nøgletal (DD-24)
- Forslaget følger fortsat mødeemnet (backend, A-059): investeringstal for TK-07, bolig- og budgettal for TK-04.
- **Aktieandel mod profil på én skala** (0–100 % med rammen markeret): "78,4 % · 18,4 procentpoint over rammen · Ramme antaget (A-040)". Rammen hentes af `samba_agenter/noegletal.py` (0.2.0, felt `compare`) fra den antagelse, investeringsmotoren selv brugte. Uden beregnet afvigelse: ingen skala og ingen konklusion. Profilen står i sammenligningen og ikke som egen flise.
- **Fastgør**: i "Alle nøgletal" kan rådgiveren fastgøre et nøgletal; det vises på alle sager oven i mødets forslag (skjuler intet) og kan fjernes fra én sag. Gemmes i browseren (DD-O4).
- **Kilde og dato** står én gang ("Kilde, medmindre andet står ved tallet"), når flere tal har samme kilde og dato; afvigende står ved tallet. Klik på et tal viser kilde, beregning og hvorfor det står der.
- **KREN og HRG** står adskilt som én diskret linje "Internt forretningsperspektiv … Vises ikke for kunden" og i mødematerialet under egen overskrift.

Ingen nye sprogmodelkald; de forudberegnede Claude-svar er uændrede.

## Hvad blev prøvet og fravalgt (brugeren 8/12 kl. 10.09: "nu sker der for meget igen")
- Mødets faglige overblik (fagområder med rolle primært/relateret/afledt/muligt som filterknapper under mødeønsket).
- Symbol og farve pr. fagområde ved hvert punkt.
- Sammenlægning af relaterede observationer (fx TK-07 L-004 + INV-EGNET) og ekstra linjer i udfoldede punkter (type, første spørgsmål).

Koden ligger i historikken på grenen `claude/project-thread-exumdv` (commits "UX-overdragelse: fagligt overblik …" og "Fagområdets symbol …"), hvis noget af det skal genbruges i en roligere form.

## Accepttest (nøgletal)
| Test | Resultat | Hvordan |
|---|---|---|
| Fastgør nøgletal uden at skjule kritisk information | Bestået | e2e (fastgjort tal + boligsagens forslag) |
| Skift til boligcase: bolignøgletal i stedet for investering | Bestået | e2e (TK-04) |
| Manglende profilramme: ingen opdigtet afvigelse | Bestået | pytest `test_ingen_konklusion_uden_beregnet_afvigelse` |
| Forretningspotentiale adskilt, ændrer ikke prioritering | Bestået | KREN i egen linje; e2e |
| Modstridende datoer: individuel kilde synlig | Delvist | Afvigende kilde/dato står ved tallet; modstridende datoer for samme tal findes ikke i testdata |

## Skærmbilleder før/efter
`screenshots/ux-overdragelse/`: `TK-07`, `TK-04`, `TK-03`, `TK-06` før/efter samt `TK-07-efter-noegletal-detalje` og `TK-07-efter-fastgoer`. Gendan: `node scripts/shots-ux.mjs <mappe> [scale]`.

## Mødemateriale: mødeark og plancher til kunden (DD-26)
Mødematerialet har to faner. **Mit mødeark** er rådgiverens arbejdspapir: før mødet (hvad skal indhentes og af hvem), dagsorden med "Spørg kunden" og oplysningspligter, nøgletal (internt adskilt), kan printes. **Plancher til kunden** foreslår plancher ud fra mødeplanen; rådgiveren slår til/fra, flytter op/ned, ser planchen og henter de valgte som PowerPoint (pptxgenjs, indlejret i den selvstændige fil, dannes lokalt). Valget gemmes pr. sag i browseren; "Gendan forslag" nulstiller.

Kontrol: enhedstests (ingen interne tal, lovkrav eller mangler på plancher; forvalg følger mødeplanen; TK-07 viser skalaen; til/fra, flyt, nulstil; filen har det rigtige antal plancher og gyldig metadata) og en browsertest, der henter filen og tæller plancherne. Alle 8 testkunders filer er åbnet og omdannet til PDF i LibreOffice uden fejl. Fundet undervejs: pptxgenjs escaper ikke '&' i firmanavn, hvilket gjorde filen ugyldig; rettet.

Ikke lavet: bankens egen PowerPoint-skabelon [LSB leverer], redigering af planchetekst, plancher for produktforslag.

## Blikfang på ny forretning (DD-27)
KREN-linjen i nøgletallene viser antallet af punkter med en forretningsmulighed. Klik fremhæver dem i listen og toner resten ned; rækkefølgen er uændret, og der vises intet beløb (KREN kommer fra bankens systemer, og løftet kræver indtjeningssatser fra banken). Browsertest: TK-02 har 4 muligheder, rækkefølgen er uændret, og det første fremhævede punkt er synligt.

## Mangler
- Koncentration som sammensætning (stablet søjle) er ikke lavet: der findes ingen koncentrationsberegning som nøgletal i backend.
