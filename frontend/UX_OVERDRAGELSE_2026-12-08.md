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

## Mangler
- Koncentration som sammensætning (stablet søjle) er ikke lavet: der findes ingen koncentrationsberegning som nøgletal i backend.
