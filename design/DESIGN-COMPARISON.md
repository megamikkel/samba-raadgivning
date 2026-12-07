# Sammenligning af designretningerne

Version 0.1 · 7. december 2026. Vurderingen er Claudes, baseret på de simulerede opgavetests, axe, den visuelle gennemgang og designprincipperne. Den er ikke valideret med rådgivere. Den endelige retning vælges af projektejeren.

## 1. Retningerne kort

| | A · Advisor Command Center | B · Mødebriefing | C · Kundearbejdsflade |
|---|---|---|---|
| Idé | Tæt arbejdsredskab, liste + detalje | Kurateret dokument i mødets rækkefølge | Kundens økonomi som flade, områder med kort |
| Første skærm | Statuslinje + hele listen i tre sektioner + valgt punkt forklaret | Mødeønske, resumé og «Før mødet» | Statuslinje + fliser med nøgletal + alle kort i panel |
| Navigation | Tastatur, filtre, søgning, 4 visninger | Rul, fortegnelse, n/p | Vælg område, Esc, datastatus |
| Prioritet bæres af | Grupper og kolonner | Placering i dokumentet | Tællere pr. område og fremhævning |

## 2. Vurdering (1–10)

| Kriterium | Vægt | A | B | C |
|---|---:|---:|---:|---:|
| Hastighed i mødeforberedelsen | 20 % | 9 | 7 | 7 |
| Kognitiv belastning (høj = lav belastning) | 15 % | 6 | 9 | 7 |
| Visuelt informationshierarki | 15 % | 7 | 9 | 7 |
| Bankfaglig anvendelighed | 15 % | 8 | 8 | 9 |
| Professionelt udtryk | 10 % | 8 | 8 | 8 |
| Forklarlighed og tillid | 10 % | 9 | 8 | 8 |
| Teknisk kvalitet | 5 % | 8 | 8 | 8 |
| Tilgængelighed | 5 % | 7 | 8 | 7 |
| Skalerbarhed | 5 % | 9 | 6 | 7 |
| **Vægtet** | | **7,85** | **8,00** | **7,55** |

## 3. Begrundelser

**Hastighed.** A viser 5 af 11 punkter for TK-04 og alle fire muligheder for TK-07 uden rul ved 1366 × 768; B viser 1 af 11 og C 2 af 11. Alle tre viser mødeønske, kritisk frist og afgørende mangler uden klik. A kræver ét klik for profilmåleren, B og C ingen.

**Kognitiv belastning.** B stiller én ting ad gangen i en fast rækkefølge og har ingen faner. A kræver, at rådgiveren kender filtre, visninger og genveje, og har tre kolonner med information samtidigt. C har mange fliser med hver deres tællere.

**Hierarki.** B's placering bærer prioriteten: «Før mødet» er øverst og det eneste fremhævede. I A er sektionerne tydelige, men rækkerne ligner hinanden. I C kan fliser med mange tællere tage opmærksomhed fra «Håndtér først».

**Bankfaglig anvendelighed.** C viser bedst sammenhænge (fx at skattekortet om aktiesparekonto bygger på depotet) og kundens samlede økonomi. B samler spørgsmål og mangler som en mødeagenda. A er stærk til den erfarne rådgiver med mange møder (mødelisten).

**Forklarlighed.** A viser «Se hvorfor» direkte ved siden af listen; B og C bruger et sidepanel, hvor beregningen står øverst uden rul.

**Skalerbarhed.** A tåler 30+ punkter med filtre og søgning. B bliver lang ved komplekse kunder (modstrid i TK-03 ligger 2.001 px nede). C skalerer i antal områder, men panelet er smalt.

**Tilgængelighed.** Alle tre har 0 axe-fund. A's liste er et ARIA-grid med egen tastaturstyring, som bør afprøves med skærmlæser; B er semantisk enklest.

## 4. Anbefaling

**Anbefalet retning: B · Mødebriefing som grundlag**, fordi den bedst understøtter opgaven «forbered dig til dette møde» under tidspres: lavest kognitiv belastning, tydeligst hierarki, og den læses som det, rådgiveren skal bruge i mødet (hvad skal ske først, hvad vil kunden, hvad skal jeg spørge om).

To elementer fra de andre retninger bør overvejes i den endelige version:
1. Fra A: en kompakt «arbejdsliste»-visning med filtre og tastatur som alternativ visning for erfarne rådgivere og komplekse kunder (B's svaghed ved TK-03 og TK-04).
2. Fra C: områdefliserne som sidespalte i stedet for den nuværende nøgletalsboks, så sammenhænge på tværs af områder bliver synlige.

Valget bør bekræftes med 5–6 rådgivere (UX-TEST-REPORT §5), og retningen er ikke den, der isoleret set ser mest imponerende ud (det er C).

## 5. Brugerens valg og opfølgning (7/12)

Brugeren foretrækker **C · Kundearbejdsflade** og ønsker infografik, hvor det er muligt, uden at miste teksten. C er derfor hovedsporet; scorerne i §2 står uændret som den oprindelige vurdering.

Ændret efter valget (gælder alle tre retninger, hvor intet andet er nævnt):
- **Til- og fravalg af kort** erstatter «Markér gennemgået». Valget deles på tværs af retningerne og vises som «Med på mødet» (A: visning 5 og tasterne m/f; B: højre spalte; C: venstre spalte).
- **Grundlagslinje** på hvert kort: beregnet / dokumenteret / kundeoplyst / antaget / modstrid / mangler.
- **C:** kortene bruger infografik-varianten (fratrækningsbjælke, beregnet resultat, profilmåler, datoblok for alle frister), og brødteksten ligger bag «Læs teksten». Se `screenshots/c-tk-06_valg-og-infografik.png`.

Næste skridt i C: bring flere af B's styrker ind (summary-sætning og spørgsmålsliste), og test infografikken med rådgivere.

## 6. Koblet på agentkæden (7/12)

Kortene kommer nu fra agentkædens output (`samba.cue_cards` v1.0, PR 6) i stedet for demo-datalaget fra PR #3. Det giver flere kort pr. kunde (fx TK-04: 14 mod 11) og motorens egen rækkefølge. Hvert kort viser kædens eget grundlag (`data_basis`), og kædens forslag til «Med på mødet» står som forvalg markeret «Foreslået af agenten». Rådgiveren kan bekræfte, fjerne eller fravælge det. Ingen score vises. Opgavetestene er kørt igen på de nye data (`app/reports/opgavetest.json`); tallene i UX-TEST-REPORT §3 er fra kørslen på demo-data.
