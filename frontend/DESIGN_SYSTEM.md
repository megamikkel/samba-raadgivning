# DESIGN_SYSTEM – Samba Rådgivning

**Status:** v1.0 (7/12 2026). Tokens i `app/src/styles/tokens.css` er den eneste kilde til farver, typografi og mål. Komponenter bruger tokens, aldrig hårdkodede værdier.

## 1 Kilde
Aflæst fra skærmbillede af det rigtige Samba (Lån & Spar, sagsbillede "Opgaver", 1920 px). Skærmbilledet indeholder rigtige personoplysninger og ligger derfor ikke i repo; kun de aflæste værdier er gemt. Værdierne skal bekræftes mod Sambas eget stylesheet (åben beslutning DD-O1).

## 2 Farver

| Token | Værdi | Brug |
|---|---|---|
| `--s-page` | #f8f8f8 | Sidebaggrund |
| `--s-surface` | #ffffff | Arket under fanerne, assistentpanelet |
| `--s-panel` | #e2e8e7 | Advisor/Sag II, fanebjælke, panelhoved, noter |
| `--s-panel-bar` | #c6d1cf | Versal-knapbjælker (ÅBN SAG, MØDEMATERIALE) |
| `--s-line` / `--s-line-strong` | #dfe4e3 / #c6d1cf | Diskrete skillelinjer |
| `--s-text-strong` | #000 | Sidetitel |
| `--s-text` | #4a4a4a | Værdier, brødtekst |
| `--s-text-muted` | #6f6f6f | Hjælpetekst (AA). Sambas egen #777 (`--s-text-task`) bruges kun i Sambas opgaveliste |
| `--s-text-panel` | #585c5c | Tekst i grå bokse |
| `--s-label` | #005462 | Feltlabels, sektionsoverskrifter, tekstlinks ("Se hvorfor") |
| `--s-teal` | #39645d | Sekundær handling, afkrydsning, "Spørg", "Tilføj" |
| `--s-red` | #e12325 | Primær handling ("Gem sag og luk"), aktiv fane |
| `--s-legal` | #b3191b | **Faglig betydning:** lovkrav, frist, skal håndteres |
| `--s-gap` | #8a5300 | **Faglig betydning:** afgørende mangel, utilstrækkeligt datagrundlag |
| `--s-sim` | #5b4a8a | Mærkning af simuleret sprogmodel (prototype) |

Regel: `--s-legal` og `--s-gap` må kun bruges, når data bærer betydningen (markør fra adapteren). Sambas røde handlingsfarve og den faglige røde er bevidst forskellige toner.

## 3 Typografi
Lato (400/700/900, bundlet lokalt, ingen netværk), fallback Segoe UI/Arial. Samba-skalaen er lille og tæt:

| Rolle | Størrelse/vægt |
|---|---|
| Sidetitel | 22 px / 900 |
| H2 ("Opgaver til …") | 18 px / 900 |
| Mødeønske | 15 px / 400, sort |
| Observationstitel | 13 px / 700 |
| Observation, brødtekst | 12,5 px / 400, linjehøjde 1,4 |
| Feltlabel, sektionsoverskrift | 11,5 px / 700, `--s-label` |
| Knapbjælke (versaler) | 8,5 px / 700, spatiering .14em |

## 4 Layout
- Arbejdsflade: grid med to kolonner: Samba `minmax(0, 996px)` + assistent `clamp(380px, 30vw, 460px)`, mellemrum 28 px, centreret.
- Assistenten er klæbende (`position: sticky`) i fuld højde med egen rulning; hoved og tekstfelt ligger fast.
- Afstande: 4/8/12/16/22/32 px. Ingen skygger undtagen forslagsmenuen.
- Mødemateriale: fuld bredde (maks. 1180 px), Samba-sidehoved, liste + højre spalte "Skal indhentes" i samme hvide ark.

## 5 Ikoner
Kun Sambas egne (redigér, stjerne, flueben, fane-ikoner). Assistenten bruger ingen ikoner; betydning bæres af tekst ("Lovkrav", "Afgørende mangel").

## 6 Tilgængelighed
WCAG 2.1 AA: kontrast ≥ 4,5:1 for tekst i assistenten (axe-test), synligt fokus (`--s-focus`), alle afkrydsninger er rigtige checkboxe med tilgængeligt navn, svar annonceres med `aria-live`.
