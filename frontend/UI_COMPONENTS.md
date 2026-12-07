# UI_COMPONENTS – Samba Rådgivning

**Status:** v1.0 (7/12 2026). Komponentregister. Nye skærme bygges af disse; en ny komponent registreres her før brug.

Arkitektur: præsentation (`src/ui/**`) er adskilt fra forretningslogik (`src/domain/**`, `src/assistant/**`). Komponenter modtager en visningsmodel og afsender handlinger; de kender ikke backendformatet.

## 1 Samba (venstre) – `src/ui/samba/SambaCase.tsx`
| Del | Indhold |
|---|---|
| Brødkrumme | "‹ Salgsoverblik" |
| Sidetitel | Sagsemne + redigér-ikon |
| Kundelinje | "Kunde: navn (nr.)" + stjerne + redigér |
| Advisor / Sag II | Grå bokse med status og versal-knapbjælke |
| Tilføj aktivitet | Teal knap |
| Faner | Beskeder / Opgaver (aktiv: hvid fane, rød label, tidsfrist) |
| Sagsfelter | 3×2 gitter: Tidsfrist, Emne, Rådgiver, Kunde, Børn, Intern kommentar |
| Opgaveliste | "Opgaver til …" med flueben for leveret, "Afventer kunden" ellers |
| Sidefod | Annullér (pille) + Gem sag og luk (rød pille) |

## 2 Assistentpanel – `src/ui/assistant/AssistantPanel.tsx`
Rækkefølge: Hoved (Mødeforberedelse, mødedato, MØDEMATERIALE n) → Mødeønske (+ påmindelse om seneste møde) → Observationsliste *eller* Se hvorfor *eller* Mødehistorik → Svar (lukkeligt) → Tekstfelt.

Påmindelse (`ra-history`, DD-16): én nedtonet tekstlinje under mødeønskets emner med backendens `meeting_history.reminder_da` og tekstlinket "Mødehistorik". Ingen boks, farve eller badge.

## 3 Observationsliste – `ObservationList.tsx` + `parts.tsx`
Fælles dele (alle varianter): `Title` (markør + titel + nedtonet tidspunkt), `Observation` (maks. 2 linjer), `DecisiveLine` (én brun linje), `HistoryLine` (én nedtonet linje fra mødehistorikken, fx "Drøftet 8/10 2026: tag kun op, hvis kunden spørger"; udelades på opfølgningskort, hvis titel allerede siger det), `WhyLink` ("Se hvorfor"), `SelectBox` (afkrydsning til mødemateriale), `AddedNote` ("Tilføjet fra assistenten").

| Variant | Lukket punkt | Adskillelse |
|---|---|---|
| A Kompakte Cue Cards | titel, observation, mangel, Se hvorfor, afkrydsning | let boks pr. punkt; rød venstrekant ved markør |
| **B Samlet observationsliste (standard, DD-15)** | som A | én liste, 1 px skillelinjer, kolonnehoved "Til møde" |
| C Kompakt fold-ud-liste | afkrydsning + titel (fold ud for resten) | 1 px skillelinjer; punkter med markør/mangel er foldet ud fra start |

Sektioner: Håndtér først / Vigtigste observationer / Kræver afklaring (fra prioriteringsmotoren). Hver viser de første 5 + alle obligatoriske; "Vis n mere".

## 4 Se hvorfor – `WhyView.tsx`
Tilbage-link, titel, observation, afkrydsning (med label). Afsnit (kun hvis indhold): Faglig begrundelse · Kundeoplysninger (værdi + status) · Manglende oplysninger (afgørende først) · Beregninger (udtryk + motor + formel) · Datakvalitet · Kilder og lovgrundlag · Forslag til spørgsmål.

## 4b Mødehistorik – `HistoryView.tsx`
Åbnes fra påmindelsen i stedet for listen (som Se hvorfor). Tilbage-link, kort forklaring af reglen (A-055), ét afsnit pr. tidligere møde (nyeste først): dato · mødetype, emner · dage før mødet (evt. "uden for vinduet"), resumé, opgaver med ejer og status (løst dato / mangelfuld / ikke løst), note om det mangelfulde og "Vis punktet" for uløste opgaver med et kort.

## 5 Tekstfelt og svar – `Ask.tsx`
- `AskBox`: ét felt "Mangler du et opmærksomhedspunkt?", knap "Spørg", eksempelspørgsmål ved fokus, mærkning "Simuleret sprogmodel".
- `AnswerDock`: tidligere spørgsmål som én linje hver (maks. 3) + det åbne svar: spørgsmål, udfald (tekst), sammenfatning, maks. 4 punkter, evt. forslag (Tilføj/Afvis), eksisterende punkter (link + valgt/ikke valgt), mangler, "Sådan er svaret dannet" (relation, hensigt, fagagenter, kontroller, simulering).

## 6 Mødemateriale – `src/ui/material/MaterialView.tsx`
Samba-sidehoved, note om at afkrydsning ikke er godkendelse, statuslinje (valgt · fagligt vurderet · færdigbehandlet), punkter med observation, betydning, "Spørg kunden", kontroller (Fagligt vurderet, Færdigbehandlet, Fjern), oprindelse (forvalgt/valgt af dig). Højre spalte: "Skal indhentes før mødet".

## 7 Domæne og integration
| Modul | Ansvar |
|---|---|
| `domain/adapter.ts` | Backend → `ObsItem`; markør, tidspunkt, afgørende mangler, produktgruppering, tilføjede punkter |
| `domain/state.ts` | Arbejdstilstand og reducer; lagring pr. sag i `localStorage` |
| `domain/labels.ts`, `format.ts` | Danske navne og formater |
| `assistant/provider.ts` | `AssistantProvider`: `SimulatedProvider` (prototype) og `HttpProvider` (senere) |
| `prototype/PrototypeApp.tsx` | Prototypebjælke: variant, testkunde, nulstil |
