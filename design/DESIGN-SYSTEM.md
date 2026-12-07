# Designsystem · Samba Rådgivning v0.1

Version 0.1 · 7. december 2026 · **Alle visuelle valg er FORELØBIGE.** Lån & Spars brandmanual er ikke tilgængelig for projektet. Ingen farve eller skrift her er en brandfarve eller en officiel designregel. Kilde i kode: `app/src/design-system/tokens.css`.

## 1. Tokens

| Gruppe | Tokens | Værdi |
|---|---|---|
| Skrift | `--font-sans` | Inter (variabel, latin og latin-ext), fallback Segoe UI og systemskrift. Valgt for tabulære cifre og læsbarhed i små størrelser. Foreløbig. |
| Skriftstørrelser | `--fs-xs … --fs-3xl` | 12 · 13 · 14 · 16 · 18 · 22 · 28 px |
| Vægte | `--fw-regular … --fw-bold` | 420 · 520 · 600 · 680 |
| Spacing | `--sp-1 … --sp-10` | 4 px-grid: 4, 8, 12, 16, 20, 24, 32, 40 |
| Radius | `--radius-sm/--radius/--radius-lg` | 3 · 4 · 6 px (bevidst små) |
| Kontrolhøjde | `--ctl-h-sm/--ctl-h/--ctl-h-lg` | 28 · 32 · 40 px |
| Række | `--row-h` | 36 px (tæt tabel), 44 px i A's liste |
| Layout | `--rail-w`, `--pane-w` | 232 og 440 px (A) |
| Elevation | `--shadow-1…3` | 1: hover; 2: tooltip; 3: sidepanel. Flader har ingen skygge, kun 1 px linje. |
| Motion | `--dur-fast`, `--dur`, `--ease-out` | 120 ms, 180 ms, decelererende. 0 ms ved `prefers-reduced-motion`. |

## 2. Farvesystem

**Neutraler** bærer 90 % af fladen: `--ink #151a22` (17,5:1 på hvid), `--ink-2 #3b4453` (9,8:1), `--muted #5a6372` (6,1:1), linjer `#e1e4ea`/`#c9ced8`, lærred `#f3f4f7`, flade `#ffffff`. `--faint` bruges aldrig til tekst.

**Interaktion:** `--accent #1f4fb3` (7,4:1) til links, valgt tilstand og fokusring. Foreløbig.

**Semantik (opmærksomhedsklasser):** hver har tekstfarve, baggrund og linje. Alle tekstfarver er målt til ≥ 5,3:1 mod både hvid og lærred.

| Klasse | Ikon (Lucide) | Farve | Betydning | Visuel vægt |
|---|---|---|---|---|
| Kritisk | OctagonAlert | rød `#b42318` | Agentens kritiske flag | Højest; kun ét kort i datasættet |
| Frist | CalendarClock | okker `#8f5a00` | Tidsfrist | Datoblok; farvet kant kun i «Håndtér først» |
| Lovkrav | Scale | violet `#5b3cc4` | Lovpligtigt, ikke en fejl | Rolig farve, ingen alarm |
| Modstrid | GitCompareArrows | magenta `#b0195f` | Oplysninger modsiger hinanden | Signal også i statuslinjen |
| Mangler | FileQuestionMark | skifer `#4b5565` | Hul i datagrundlaget | Stiplet kant (= hul) |
| Økonomisk risiko | TrendingDown | orange `#b54708` | Kan skade kundens økonomi | Ikon og tekst |
| Mulighed | TrendingUp | grøn `#08714a` | Mulig forbedring | Ikon og tekst, ingen fremhævning |
| Observation | CircleDot | grå `#5a6372` | Nøgletal eller fagligt fund | Neutral |
| Produktforslag | Package | petrol `#0b6b84` | Forretningsmulighed | Egen, tonet flade; adskilt |

**Datastatus** (form + tekst): dokumenteret = fyldt grøn cirkel; kundeoplyst = halvfyldt blå; mangler = stiplet ring; modstridende = magenta rude; antaget/ufuldstændig = okker ring; beregnet = mørk firkant.

**Datavisualisering:** `--viz-1…3` (blå skala til indkomst/aktiver), `--viz-neg`, `--viz-neg-2` (brun skala til udgifter/gæld), `--viz-range` (profilramme). Ingen rød/grøn-kodning i grafer.

## 3. Typografisk hierarki

| Niveau | Størrelse/vægt | Bruges til |
|---|---|---|
| Sidetitel | 28/700 | Oversigt |
| Sagsemne | 18–22/600 | Sagshovedet |
| Mødeønske | 16–21/520 | Citat, altid øverst |
| Sektion | 14–18/680 | «Håndtér først», «Før mødet» |
| Korttitel | 15,5/600 | Rådgiverkort |
| Brødtekst | 14 (A, C) / 16 (B) | Fund og forklaringer |
| Label | 13/520 | Tabeller, filtre |
| Metadata | 12/420 muted | Oprindelse, kilde, dato. Aldrig brødtekst. |

Tal har altid `font-variant-numeric: tabular-nums` (`.num`). Beløb skrives med hårdt mellemrum før «kr.», så de ikke knækker.

## 4. Grid og tæthed

4 px-grid. Tre tætheder: **tæt** (A: rækker 44 px, 13–14 px tekst), **normal** (C: fliser og kort), **læsbar** (B: 16 px læsetekst, maks. 760 px spalte). Tætheden er et retningsvalg, ikke en brugerindstilling i v0.1.

## 5. Border og elevation

Flader adskilles med 1 px linje (inset box-shadow, så layoutet ikke flytter sig ved fokus). Skygge kun på lag over arbejdsfladen (tooltip, sidepanel). Valgt række/flise: 2 px accentkant + let blå flade.

## 6. Fokus og interaktionstilstande

Fokusring 2 px `--focus` med 2 px afstand på alle interaktive elementer; rækker i A får indvendig ring. Tilstande: hvile, hover (`--hover`), valgt (`--selected` + accentkant), trykket (`aria-pressed`), gennemgået (62 % opacitet, fuld ved hover/fokus), deaktiveret (ikke brugt).

## 7. Prioritetsmarkering

Prioritet vises **ikke** som tal. Den vises gennem placering (sektion), vægt (fremhævning kun i «Håndtér først») og tekst (sektionens begrundelse i «Se hvorfor»). Når prioriteringsmotoren findes, kan `advisory_priority_score` vises i «Se hvorfor» med `score_breakdown`, ikke som stort tal på kortet (P-22 §8: «Vis ikke alene et tal»).

## 8. Motion

Kun tre bevægelser: detalje glider ind (180 ms), sidepanel glider ind fra højre (180 ms), indhold fader ind ved udfoldning (180 ms). Ingen animation ved indlæsning af data ud over et rolig skelet. Alt slås fra med `prefers-reduced-motion`.

## 9. Ikonografi

Lucide, 12–16 px, stregtykkelse 2–2,2. Ét ikon pr. opmærksomhedsklasse og pr. fagområde. Ingen robot- eller AI-ikoner; agent-oprindelse vises med et neutralt workflow-ikon.

## 10. Åbne punkter

- Udskift accent, neutraler og skrift, når banken leverer sin visuelle identitet [LSB leverer: brandmanual].
- Mørk tilstand er ikke designet (desktop-arbejdsplads i lyst miljø).
- Tætheden som brugerindstilling (kompakt/normal) er ikke bygget.
