# Visuel kvalitetssikring

Version 0.1 · 7. december 2026. Screenshots er taget med Playwright (Chromium) af den byggede app og gennemgået visuelt. Filerne ligger i `screenshots/` (navngivet `<retning>-<kunde>_<bredde>x<højde>.png`).

## Opløsninger dækket

| Opløsning | A | B | C |
|---|---|---|---|
| 1024 × 768 (mindre skærm) | ✓ | ✓ | ✓ |
| 1280 × 720 | ✓ | ✓ | ✓ |
| 1366 × 768 | ✓ | ✓ | ✓ |
| 1440 × 900 | ✓ (TK-03, 04, 06, 07) | ✓ | ✓ |
| 1920 × 1080 | ✓ | ✓ | ✓ |
| 2560 × 1440 | ✓ | ✓ | ✓ |

Plus «Se hvorfor» i alle tre retninger, C med valgt område og C i datastatus.

## Runde 1 (første build)

| Fund | Retning | Rettelse |
|---|---|---|
| Lange titler blev afskåret med «…» og skjulte det vigtigste (fx «ydelsen stiger …») | A | Titler må fylde to linjer. |
| Fristkolonnen var okker også for mulighedernes årsfrist (31/12) og konkurrerede med rigtige frister | A | Kun frist og kritisk får farvet dato; andre er grå. |
| Detaljepanelet flød 11 px ud over skærmen ved 1280 | A | `min-width: 0` og fast tabellayout i «Se hvorfor». |
| Datoer vist som ISO (2027-10-01) | Alle | Dansk datoformat i datalaget. |
| «Påvirker belåningsgrad (a-051)»: små bogstaver ødelagde A-numre | B, C | Ingen tvungen omdannelse til små bogstaver. |
| Tidslinjens etiketter «I dag» og «Møde» overlappede i smal spalte | B | Aksen skjules i sidespalten; listen bærer informationen. |
| Fliseværdier knækkede midt i ord («Ejerlejlighe-d») | C | Fliser min. 320 px ved 1280–1500; ingen tvungen ordbrydning. |
| Etiketten «motor» overlappede søjlen i fliser | C | Kort etiket med stjerne og forklaring under grafen. |
| Datoblokken stjal bredde i smalle kort | C | Containerforespørgsel: datoblokken lægger sig vandret under 470 px. |

## Runde 2

| Fund | Retning | Rettelse |
|---|---|---|
| Statuskolonne og kildekolonne i «Se hvorfor» løb sammen («DokumenteretMail fra …») | A (smalt panel) | Status flyttet under værdien; tre kolonner i stedet for fire. |
| «39.840 kr./ år» knækkede mellem «kr.» og «/år» | C | Hårdt mellemrum og samlet enhed. |
| «1 børn hjemme» | B, C | Ental/flertal. |
| Sagshovedet brugte ca. 120 px ved 1366 × 768 | Alle | Kompakt hoved under 820 px højde. |
| Sidespaltens frister: datoen knækkede over to linjer | B | Bredere datokolonne, ingen ombrydning. |
| «Ingen frister i kortene», selv om der var årsfrister for muligheder | B, C | «Ingen tvingende frister i kortene». |

## Runde 3 (vurdering af slutbilledet)

| Kriterium | Vurdering |
|---|---|
| Alignment | Fælles 4 px-grid; kolonner flugter. Ved 2560 bliver A's liste meget bred; listen er nu begrænset til 1.400 px. |
| Spacing | Ensartet 10–14 px mellem kort, 16–24 px mellem sektioner. B har mest luft (læsning), A mindst (scanning). |
| Hierarki | Mødeønsket og «Håndtér først» er tydeligst i alle tre. I C konkurrerer fliserne om opmærksomheden, når mange har tællere. |
| Farvebalance | Neutral flade med farve kun på mærker og første sektion. TK-06 har flest farver (kritisk, frister, mangler), hvilket afspejler sagen. |
| Typografi | Inter med tabulære tal; fire hovedstørrelser i brug pr. skærm. |
| Konsistens | Samme kortskelet og mærker i alle retninger og komponentbiblioteket. |
| Tæthed | A: høj (5 af 11 punkter synlige ved 1366 × 768), B: lav, C: middel. |
| Støj | Ingen dekoration, gradienter eller AI-symboler. Den mørke designvælger er bevidst adskilt fra produktet. |

## Kendte, ikke rettede forhold

- TK-07's motorkort har en tekstfejl fra demo-skabelonen (se FRONTEND-ARCHITECTURE §4.5). Teksten vises uændret, fordi frontend ikke må omskrive agent- og motoroutput.
- Under 900 px stables alle retninger; det er brugbart, men ikke designet. Mobil er ikke et mål.
- Sagshovedet er en neutral efterligning og bliver erstattet af Samba ved integration.
