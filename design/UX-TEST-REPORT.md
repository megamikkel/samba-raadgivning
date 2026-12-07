# UX-testrapport

Version 0.1 · 7. december 2026

**Vigtigt:** Der er ikke gennemført tests med rådgivere eller andre mennesker. Alt nedenfor er enten automatiserede tests eller **simulerede opgavetests**, hvor en browser måler klik, rul og synlighed. Resultaterne er designhypoteser, ikke dokumenteret brugeradfærd. Tidsmålene på 10 sekunder, 30 sekunder og 2 minutter kan kun efterprøves med mennesker (se afsnit 5).

> **7/12, senere:** Frontenden er koblet på agentkædens output (PR 6). Opgavetestene er kørt igen; resultaterne ligger i `app/reports/opgavetest.json`. Tabellerne nedenfor er fra den første kørsel på demo-data og er ikke opdateret.

## 1. Automatiserede tests

| Suite | Antal | Resultat 7/12 | Hvad den viser |
|---|---|---|---|
| Datalag (Vitest, `src/data/adapter.test.ts`) | 8 | 8 bestået | Alle 59 kort, sektioner og oprindelsesmærker bevares fra demo-datalaget; manglende oplysninger vises aldrig som 0; rådighedsbeløb og profilafvigelse kommer fra motorkort; afgørende mangler forsvinder ikke i datakvaliteten; ukendt sag giver fejl. |
| Røgtest (`tests/smoke.spec.ts`) | 23 | 23 bestået | Alle 3 retninger × 7 kunder viser mødeønsket og præcis det antal kort, datalaget har, uden konsolfejl. Oversigt, komponentbibliotek og fejltilstand. |
| Interaktion (`tests/interaktion.spec.ts`) | 6 | 6 bestået | A: filter, j/k, x, visninger 2–3, søgning, skift møde, Enter åbner forklaring og Esc giver fokus tilbage. B: fortegnelse, Se hvorfor, afkrydsning opdaterer status. C: områdevalg, forbundne områder, datastatus, Esc. Forberedelsesstatus deles mellem retninger. |
| Tilgængelighed (axe-core, `tests/a11y.spec.ts`) | 10 | 10 bestået, **0 fund på alle niveauer** | WCAG 2.0/2.1/2.2 A og AA på oversigt, komponentbibliotek og alle retninger for TK-06 og TK-03, «Se hvorfor»-dialogen, og at fokus er synligt. |
| Simulerede opgavetests (`tests/opgavetest.spec.ts`) | 27 | 27 kørt | Se afsnit 2. |

Fund rettet undervejs: axe fandt «label-content-name-mismatch» på fliserne i C (aria-label afveg fra synlig tekst); rettet. Enter i A's liste åbnede og lukkede straks dialogen (Enter ramte luk-knappen); rettet. Fokus vendte ikke tilbage efter dialog uden udløserknap; rettet i `SidePanel`.

axe dækker kun det maskinelt målbare. Skærmlæser (NVDA/JAWS/VoiceOver), zoom til 200 % og manuel tastaturgennemgang af hele forløbet er ikke testet.

## 2. Simulerede opgavetests (1366 × 768)

Målt: klik og om svaret er synligt uden at rulle. «Rul» = pixel, der skal rulles, før svaret er synligt. Rå data: `app/reports/opgavetest.json`.

| Opgave | Kunde | A | B | C |
|---|---|---|---|---|
| 1 Kundens ønske og første prioritet | TK-04 | 0 klik, synligt | 0 klik, synligt | 0 klik, synligt |
| 2 Likviditet slår ikke til¹ | TK-06 | synligt | synligt | synligt |
| 3 Allokering afviger fra profil | TK-07 | 1 klik, synligt | 0 klik, synligt (sidespalte) | 0 klik, synligt (flise) |
| 4 Afgørende dokumentation mangler | TK-02 | synligt | synligt | synligt |
| 5 Flere samtidige muligheder | TK-07 | 4 af 4 synlige | 0 af 4 synlige | 1 af 4 synlige |
| 6 Mange observationer | TK-04 | 5 af 11 synlige | 1 af 11 synlige | 2 af 11 synlige |
| 7 Kritisk frist øverst | TK-06 | kritisk står først | kritisk står først | kritisk står først |
| 8 Modstridende oplysninger | TK-03 | signal synligt; kort 51 px nede | signal synligt; kort 2.001 px nede | signal synligt; kort 976 px nede |
| 9 Ingen væsentlige punkter | – | ikke testbar² | ikke testbar² | ikke testbar² |
| 10 Forstå grundlaget for en observation | TK-07 | 1 klik; beregning 104 px nede i panelet | 1 klik, synligt | 1 klik, synligt |

¹ Ingen testkunde ønsker investering uden tilstrækkelig likviditet. TK-06's deponering (mangler 32.500 kr.) er brugt som nærmeste. ² Alle syv testkunder har punkter. Tomme tilstande findes som komponenter (se `#komponenter`), og B viser «Ingen frister, lovkrav eller afgørende mangler kræver handling før mødet», men det er ikke afprøvet med en kunde uden punkter. En testkunde uden væsentlige punkter bør tilføjes (Q-52).

**Tolkning (hypoteser):**
- Alle tre opfylder 10-sekunders-målet maskinelt: mødeønske, kritisk frist og afgørende mangler er synlige uden klik i alle syv kunder.
- A giver mest overblik på én skærm (opgave 5 og 6), men kræver et klik for at se profilmåleren.
- B prioriterer gennem rækkefølge: det vigtigste er øverst, resten kræver rul. Modstrid i TK-03 ligger i «Kræver afklaring» langt nede; derfor blev modstrid tilføjet til resuméet øverst (runde 2).
- C viser økonomien uden klik, men observationer ligger i et smalt panel, hvor få kort ses ad gangen.

## 3. Ændringer efter opgavetestene

| Fund | Ændring |
|---|---|
| Modstrid (TK-03) var ikke synlig i overblikket i nogen retning | Antal modstridende oplysninger vises nu i A's statuslinje, B's resumé og C's datagrundlagsfelt. |
| Beregningen lå 283 px nede i A's detaljepanel | «Hvorfor står det i sektionen» flyttet efter datagrundlaget; nu 104 px. |
| Sagshovedet tog for meget højde ved 1366 × 768 | Kompakt sagshoved ved skærmhøjde under 820 px. |
| Revisionens F-033 (for mange kort, alarmtræthed) | B viser «Øvrige emner» kompakt (titel og belæg); fund og spørgsmål ligger under «Se hvorfor» og i spørgsmålslisten. Modstridskortet i TK-03 rykkede fra 2.423 til 2.001 px. |
| Revisionens F-012 (kort kaldt tilstrækkelige, selv om input er kundeoplyst) | Kortet viser «Bygger på kundeoplyste tal», når belægget er tilstrækkeligt, men mindst én oplysning er kundeoplyst. |

## 4. Risiko for fejlfortolkning (ekspertgennemgang, ikke test)

| Risiko | Afbødning |
|---|---|
| Rådighedsbeløbet læses som netto minus faste udgifter | Note under grafen: «fra budgetmotoren; ikke netto minus faste udgifter». |
| Summer af aktiver læses som nettoformue | Ingen nettoformue vises; note «sum af registrerede poster»; ukendte poster stiplede. |
| Sektionerne læses som bankens prioritering | Linje under listen/briefen og i «Se hvorfor»: demo-regel, ingen score. |
| Facit-udkast læses som agentresultat | Oprindelsesmærke på hvert kort med forklaring. |
| Flueben i Samba læses som «dokumenteret» | Opgavefanen forklarer forskellen; datastatus vises separat. |
| Husstandsindkomst læses som kundens (TK-03) | Nøgletal mærkes «Husstandens tal». |

## 5. Forslag til tests med rådgivere (ikke gennemført)

5–6 rådgivere, 30 minutter hver, hver retning med to forskellige kunder i roteret rækkefølge. Opgaver som i afsnit 2 med stopur: tid til første rigtige svar, fejl, antal klik, og efterfølgende NASA-TLX (kognitiv belastning) og SUS. Gennemfør før valget af retning bliver endeligt.
