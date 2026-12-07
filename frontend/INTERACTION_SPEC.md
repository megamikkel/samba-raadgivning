# INTERACTION_SPEC – Samba Rådgivning

**Status:** v1.0 (7/12 2026).

## 1 Åbning af sag
Samba-sagen vises til venstre som i dag (fane Opgaver). Assistenten til højre viser mødeønske og observationsliste med forvalg fra prioriteringsmotoren (`default_selected`: alle "Håndtér først" og højst 3 prioriterede). Forvalg vises som afkrydset og markeres i mødematerialet som "Forvalgt af assistenten".

## 2 Observationslisten
| Handling | Resultat |
|---|---|
| Klik på afkrydsning | Punktet kommer med i / ud af mødematerialet. Tælleren i "MØDEMATERIALE n" opdateres. Intet andet ændres. |
| "Se hvorfor" | Listen erstattes af baggrunden for punktet i samme panel. Rulleposition huskes. |
| "‹ Tilbage" | Listen vises igen på samme rulleposition. |
| "Vis n mere" | Sektionen viser alle punkter. |
| (C) klik på titel | Fold ud/ind. Punkter med markør eller afgørende mangel starter foldet ud. |

## 3 Rådgivningsassistenten
1. Fokus i tekstfeltet viser eksempelspørgsmål; klik stiller spørgsmålet.
2. Mens der arbejdes: "Undersøger sagen med fagagenterne …".
3. Svaret vises over tekstfeltet med et af seks udfald (§3.1). Ingen numerisk score.
4. "×" lukker svaret; det ligger derefter som én linje og kan åbnes igen. Et nyt spørgsmål lukker det forrige.
5. Ved et nyt punkt: "Tilføj til observationslisten" indsætter punktet i den sektion og på den plads, prioriteringsmotoren gav det, markeret "Tilføjet fra assistenten". Det vælges **ikke** automatisk til mødematerialet. "Afvis" lukker forslaget.
6. Ved eksisterende punkter: link til punktet (listen ruller hen og fremhæver det kort) og status valgt/ikke valgt.

### 3.1 Udfald
| Udfald | Betydning | Farve |
|---|---|---|
| Relevant | Nyt punkt, tilstrækkeligt grundlag, direkte relation til mødeønsket | teal |
| Potentielt relevant | Nyt punkt, men betinget/uafklaret eller indirekte | teal |
| Allerede identificeret | Findes på listen | neutral |
| Begrænset relevans | Agenterne finder intet til dette møde | neutral |
| Utilstrækkeligt datagrundlag | Kan ikke vurderes uden manglende oplysninger | brun |
| Uden for fagligt område | Ingen fagagent; eller købs-/salgsanbefaling (D-11) | neutral |

## 4 Tre adskilte tilstande
| Tilstand | Hvor | Betydning | Betyder ikke |
|---|---|---|---|
| Valgt (afkrydset) | Liste, Se hvorfor, mødemateriale | Rådgiveren vil arbejde videre med punktet på mødet | Godkendt, korrekt, må vises for kunden |
| Fagligt vurderet | Kun mødematerialet | Rådgiveren har vurderet punktet fagligt | Færdigt; vist for kunden |
| Færdigbehandlet | Kun mødematerialet | Punktet er håndteret | Fjernet fra materialet |

Fjernes afkrydsningen, bevares vurdering og færdigbehandling (de vises igen, hvis punktet vælges igen).

## 5 Mødemateriale
Åbnes fra "MØDEMATERIALE n". Erstatter arbejdsfladen (ingen tredje kolonne); "Tilbage til sagen" vender tilbage. Viser kun valgte punkter i listens rækkefølge. "Skal indhentes før mødet" samler de afgørende mangler. "Udskriv" bruger en printvenlig visning uden kontroller.

## 6 Lagring
Arbejdstilstanden gemmes pr. sag i browserens `localStorage` (prototype). I Samba skal den gemmes på sagen (åben beslutning DD-O4). "Nulstil" i prototypebjælken gendanner forvalget.

## 7 Tastatur
Tab-rækkefølge: hoved → mødeønske → liste (afkrydsning, Se hvorfor) → svar → tekstfelt. Enter i tekstfeltet stiller spørgsmålet. Alle handlinger er knapper eller checkboxe.
