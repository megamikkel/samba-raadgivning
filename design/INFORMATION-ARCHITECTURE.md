# Informationsarkitektur

Version 0.1 · 7. december 2026

## 1. Hvad der skal skelnes

| Type | Kilde i data | Hvordan det vises |
|---|---|---|
| Kundens mødeønske | `meeting.request_text` | Citat, altid øverst. Kort med `relation: direct` får mærket «Vedrører mødeønsket». |
| Agentobservationer | Kort v2, `card_type: observation` | Rådgiverkort med opmærksomhedsklasse udledt af `observation_kind`. |
| Regulatoriske krav | `observation_kind: legal_requirement`, lov-/regelgrundlag | Klassen «Lovkrav»; grundlag i «Se hvorfor». |
| Økonomiske muligheder | Skatteagentens OPT-kort | Klassen «Mulighed»; ingen fremhævning. |
| Manglende dokumentation | Testkundens `known_gaps`, kortets `missing`, `data_gap`-kort | Datakvalitetslag, «Før mødet»-tjekliste (B), mangler-variant af kortet. |
| Bankens forretning | `card_type: product_proposal` | Adskilt sektion/klasse; forretningsværdi altid «ukendt». |

## 2. Informationsniveauer

| Niveau | Indhold | Mål |
|---|---|---|
| 1 Overblik | Mødeønske, mødetidspunkt, forberedelsesstatus, datagrundlag (leveret/afgørende mangler/modstrid), antal «Håndtér først» og deres type | 10 sekunder |
| 2 Økonomi | Netto, faste udgifter, motorens rådighedsbeløb, registrerede aktiver og gæld, pension, profil mod allokering, frister | 30 sekunder |
| 3 Forberedelse | Rådgiverkort i P-22's tre sektioner, spørgsmål til kunden, mangler, tværfaglige sammenhænge | 2 minutter |
| 4 Dokumentation | Beregninger, datagrundlag med kilde og dato, antagelser, lov-/regelgrundlag, blind kontrol, rå kortkontrakt | Efter behov |

Niveau 1 er altid synligt. Niveau 4 åbnes kun med «Se hvorfor» (eller vises i detaljepanelet i A).

## 3. Udfordring af den foreslåede arkitektur

Det oprindelige oplæg lagde økonomi (niveau 2) før forberedelse (niveau 3). Testene viser, at rådgiveren først har brug for **hvad der skal gøres**, og at økonomien er kontekst til det. Derfor placerer A og B niveau 3 som hovedflade og niveau 2 i en visning/sidespalte, mens C bevidst afprøver den modsatte rækkefølge (økonomi som flade, kort som detalje). Sammenligningen findes i DESIGN-COMPARISON.md.

Desuden er **datagrundlaget hævet fra niveau 4 til niveau 1** som signal (antal afgørende mangler og modstrid), fordi en kritisk mangel ellers kan skjules bag mange dokumenterede felter.

## 4. Retningernes struktur

**A · Command Center**
```
[Sagshoved + faner]
[Møder]  [Statuslinje: ønske | møde | forberedelse | datagrundlag | håndtér først]   [Valgt punkt
         [Opmærksomhed | Økonomi | Datagrundlag | Spørgsmål] [søg]                   + Se hvorfor
         [filtre pr. klasse, mødeønske, skjul gennemgåede]                            (niveau 4
         [Håndtér først / Prioriterede forslag / Kræver afklaring som tabel]          inline)]
```
Navigation: liste–detalje, tastatur (j/k, 1–4, x, /, Enter).

**B · Mødebriefing**
```
[Sagshoved + faner]
[Fortegnelse]  [Brief: dato · ønske · resumé]                      [Kunden
 med status    [Før mødet: håndtér først + afgørende mangler]       nøgletal
               [Kundens ønske] [Øvrige emner pr. område]            profilmåler
               [Spørgsmål] [Kræver afklaring] [Produktforslag]      frister
                                                                     materiale]
```
Navigation: læs oppefra; fortegnelse og n/p.

**C · Kundearbejdsflade**
```
[Sagshoved + faner]
[Ønske | møde | håndtér først | datagrundlag | Økonomi/Datastatus]
[Husstand]   [Fliser pr. område: nøgletal, graf, tællere, mangler]   [Valgt områdes kort
[Frister]    (forbundne områder fremhæves)                           + «påvirker også»]
[Opgaver]
```
Navigation: vælg område (klik eller 1–8, Esc for alle).

## 5. Sammenhænge på tværs

Et kort er «forbundet» med et andet område, når dets belæg (`evidence_refs`) peger på oplysninger fra det område. Eksempel: TK-07's skattekort om aktiesparekonto bygger på depotoplysninger og vises derfor også under Investering. Det er udledt af data, ikke opfundet.

## 6. Samba-placeringen

Fanen «Mødeforberedelse» ligger ved siden af Beskeder og Opgaver (ARCHITECTURE §13). Opgavefanen viser kundens otte leverancer; flueben = kunden har leveret, hvilket ikke er det samme som dokumenteret (vist med egen statusmarkering).
