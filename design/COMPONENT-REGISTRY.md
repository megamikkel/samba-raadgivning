# Komponentregister

Version 0.1 · 7. december 2026. Alle komponenter kan ses levende under `#komponenter` i prototypen. Komponenter modtager data fra datalaget (`app/src/data/types.ts`); ingen har kunder, beløb eller prioriteter indbygget.

## Designsystem (`app/src/design-system/`)

| Komponent | Formål | Varianter og tilstande | Tilgængelighed |
|---|---|---|---|
| `Button` | Handlinger | primary, secondary, ghost, link; sm/md; `aria-pressed` | Native knap, synligt fokus |
| `KindTag` | Opmærksomhedsklasse | 9 klasser; normal/fremhævet/kompakt | Ikon + tekst; `title` forklarer klassen |
| `ProvenanceTag` | Oprindelse (agent, motor, facit-udkast) | 3 | Fokuserbar, tooltip med forklaring |
| `ConfidenceMark` | Belæg | tilstrækkeligt, betinget, uafklaret | Tre trin + tekst |
| `InfoStatusMark` | Datastatus pr. oplysning | 6 statusser + ufuldstændig | Form + tekst (eller skærmlæsertekst) |
| `Tag`, `Kbd` | Neutrale mærker, tastaturgenveje | neutral, strong, accent | – |
| `Hint` | Tooltip | – | Radix Tooltip, også via fokus |
| `Segmented` | Skift visning | sm/md, med tæller | `radiogroup`/`radio` |
| `Disclosure` | Fold ud | lukket/åben | `aria-expanded`, `aria-controls` |
| `SidePanel` | «Se hvorfor» og datagrundlag | bredde | Radix Dialog: fokusfælde, Esc, fokus tilbage til åbner |
| `EmptyState`, `ErrorState`, `Skeleton` | Tom, fejl, indlæsning | – | `status`, `alert`, `aria-live` |
| `KeyFigure` | Nøgletal | sm/md/lg; ukendt | Oprindelse (oplysning/motor/sum) og status vises |
| `SectionTitle` | Sektionsoverskrift med tæller | – | Rigtig overskrift |

## Domænekomponenter (`app/src/components/`)

| Komponent | Formål | Data | Varianter |
|---|---|---|---|
| `AdvisorCard` | Rådgiverkort | `AdvisorCard` | Skelet: type · område · mødeønske · oprindelse / titel / fund / første spørgsmål / belæg + mangler / Markér gennemgået · Se hvorfor. **Frist og kritisk:** datoblok (lægger sig vandret i smalle containere). **Mangler:** stiplet kant og leverandørliste. **Produkt:** produktnavn, behov, status, volumen, forretningsværdi «ukendt». **Profilafvigelse:** indlejret `AllocationGauge`. Tætheder: full/compact. Tilstande: fremhævet, gennemgået. |
| `Explanation` («Se hvorfor») | Niveau 4 for ét kort | kort + løste belæg | Hvorfor vises det (2–3 grunde), frist, beregning (motorudtryk, formelreference, status, manglende input), datagrundlag (oplysning, værdi, status, kilde, dato, opfundet), antagelser, mangler, produktbetingelser, lovgrundlag, note, hvorfor i denne sektion, oprindelse og blind kontrol, rå kortkontrakt |
| `MeetingRequest`, `MeetingWhen` | Mødeønske og tidspunkt | `meeting` | sm/md/lg |
| `TaskChecklist` | Samba-opgaver (flueben = leveret) | `tasks` | normal/kompakt |
| `GapList` | Mangler | `gaps` | afgørende/øvrige, med «påvirker» |
| `DataQualityPanel` | Datagrundlag | hele sagen | Afgørende mangler og modstrid øverst; tabel pr. område med statusstribe og ældste dato; analyser der kun kan laves delvist; øvrige mangler |
| `QuestionList` | Spørgsmål til kunden | kortenes `first_question` + mangler hos kunden | Kopiér-knap, link til kort |

## Visualiseringer (`app/src/components/charts.tsx`)

| Graf | Rådgiverens spørgsmål | Datakilde | Valgt form og hvorfor |
|---|---|---|---|
| `CashflowBars` | Hvor meget er der tilbage hver måned? | `income.net_monthly`, `budget.fixed_costs_monthly`, budgetmotorens kort | Tre vandrette søjler på fælles skala. Ikke stablet, fordi motorens rådighedsbeløb ikke er netto minus faste. |
| `BalanceBars` | Hvordan er formue og gæld sammensat? | Registrerede indeståender, depoter, pension, bolig, bil; realkredit, lån | To stablede søjler på fælles skala + forklaring. Ukendte poster vises stiplet. Ingen nettoformue. |
| `AllocationGauge` | Passer depotet til profilen? | Motorens investeringskort | Skala 0–100 % med profilrammen som bånd og faktisk andel som markør; afvigelse i tekst. |
| `DeadlineTimeline` | Hvad skal ske hvornår? | Kort med frist | Tidsakse fra i dag til efter mødet + liste. Kun tvingende frister (frist, kritisk, «Håndtér først»). |
| `StatusStrip` | Hvor solidt er grundlaget i området? | Oplysningernes status | Stribe med form-kodede segmenter; tal ved siden af. Erstatter en procent. |

## Ramme og retninger

| Komponent | Fil |
|---|---|
| `CaseShell` (Samba-sagsbillede: hoved, sagsfelter, faner Beskeder/Opgaver/Mødeforberedelse) | `app/src/shell/CaseShell.tsx` |
| `CommandCenter` (A), `MeetingList`, `AttentionTable`, `DetailPane`, `EconomyView` | `app/src/directions/a/` |
| `Briefing` (B), `GapChecklist` | `app/src/directions/b/` |
| `Workspace` (C), `Tile` | `app/src/directions/c/` |
| `DevBar`, `Overview` (designvælger, kun demo), `ComponentGallery` | `app/src/chooser/` |

Storybook er fravalgt i denne fase: komponentbiblioteket er en rute i appen med rigtige fiktive data, så det kan vises uden ekstra værktøj. Det kan flyttes til Storybook uden ændringer i komponenterne.
