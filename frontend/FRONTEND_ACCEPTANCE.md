# FRONTEND_ACCEPTANCE – Samba Rådgivning

**Status:** v1.0 (7/12 2026). Designmålene er foreslåede og **skal valideres med faktiske rådgivere**. Indtil da måles stedfortrædere automatisk (Playwright, `app/e2e/arbejdsflade.spec.ts`).

| ID | Kriterium | Stedfortræder i dag | Status 7/12 |
|---|---|---|---|
| AK-01 | Mødeønsket forstås inden for 5 sek. | Mødeønsket står øverst i panelet (< 200 px fra top), 15 px, kundens egne ord | Bestået (test) |
| AK-02 | De vigtigste observationer findes inden for 15 sek. | Prioriteret rækkefølge; lovkrav og første observationer synlige uden rulning ved 1440×900; maks. 5 pr. sektion | Bestået (test + skærmbilleder) |
| AK-03 | Relevante mødeemner vælges inden for 30 sek. | Afkrydsning direkte i listen; tæller opdateres | Bestået (test) |
| AK-04 | Faglig baggrund med få handlinger | "Se hvorfor" = 1 klik (C: 2); 7 afsnit | Bestået (test) |
| AK-05 | Ingen unødig gentagelse | Valgte punkter kun i mødematerialet; tomme afsnit udelades; produktalternativer samlet | Bestået (test) |
| AK-06 | Samba genkendes | Venstre side følger skærmbilledet (farver, faner, knapper, felter, opgaver) | Visuel gennemgang; skal bekræftes af brugere |
| AK-07 | Obligatoriske forhold er tydelige | Lovkrav/afgørende mangel synlige lukket, ikke skjult af "Vis mere"/fold-ud | Bestået (test) |
| AK-08 | Afkrydsning, faglig vurdering og færdigbehandling er adskilte | Tre kontroller, tre tilstande | Bestået (enheds- og browsertest) |
| AK-09 | To områder, ingen tredje kolonne | Præcis to børn i arbejdsfladen; ingen vandret rulning ved 1366×768 | Bestået (test) |
| AK-10 | Simulering tydeligt markeret | "Simuleret sprogmodel" ved tekstfeltet og i hvert svar | Bestået (test) |
| AK-11 | Ingen numeriske relevansscorer | Ingen score i visningsmodel eller svar | Bestået (test) |
| AK-12 | Tilgængelighed | axe: ingen alvorlige/kritiske fejl i assistentpanelet (A/B/C) | Bestået (test) |
| AK-13 | Desktopopløsninger | Skærmbilleder 1920×1080, 1440×900, 1366×768 for A/B/C | Gennemgået 7/12 (`screenshots/`) |

## Brugervalidering (planlagt, ikke udført)
5–8 rådgivere, 3 testkunder, opgaver: (1) "Hvad vil kunden?" (tid), (2) "Peg på de tre vigtigste" (tid, træfsikkerhed mod facit), (3) "Vælg emner til mødet" (tid), (4) "Find hvorfor X" (klik), (5) "Spørg assistenten om Y". Mål: medianer inden for 5/15/30 sek.; ingen overset lovkrav. Sammenlign A/B/C inden for personer (roteret rækkefølge).

## Regression
Før en ændring merges: `npm run typecheck && npm run test:unit && npm run test:e2e` og `python -m pytest -q` grønne; nye skærmbilleder gennemgået i 1366×768 og 1920×1080.
