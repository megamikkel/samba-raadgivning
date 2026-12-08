# Frontendarkitektur

Version 0.1 · 7. december 2026

## 1. Udgangspunkt og valg

Repoet havde ingen frontend: motorerne er Python (`samba_motor/`), og den tidligere demo (PR #3) er én HTML-fil genereret af `demo/byg_demo.py`. Samba er bankens eget system, og dets frontendteknologi og feltkatalog kendes ikke [LSB leverer: Samba-feltkatalog og integrationsmulighed, Q-52].

| Valg | Begrundelse | Fravalgt |
|---|---|---|
| React 19 + TypeScript (strict) | Komponentbaseret, typesikkert, udbredt i bankers frontendmiljøer, let at indlejre som fane/mikrofrontend. | Next.js: ingen server-rendering eller routing-behov; fanen lever inde i Samba. |
| Vite 8 | Hurtig udvikling; kan bygge både almindelig app og én selvstændig HTML-fil (`--mode single`) til demo. | – |
| Ren CSS med design tokens (custom properties), én fil pr. komponent | Ingen build-afhængighed af et CSS-framework, tokens kan overtages af bankens system. | Tailwind: ville sprede designbeslutninger ud i markup; shadcn/ui: ikke nødvendigt for så få primitiver. |
| Radix UI (Dialog, Tabs, Tooltip) | Tilgængelige primitiver med fokusstyring. | Egen dialog. |
| Lucide-ikoner | Neutralt, konsistent stregikonsæt. | – |
| Egne SVG/HTML-grafer | Fire små grafer med præcis kontrol over etiketter og tilgængelighed; ingen 100 kB-bibliotek. | Recharts/D3: overdimensioneret nu; kan tilføjes ved flere grafer. |
| Vitest + Playwright + axe-core | Enhedstest af datalaget, browsertests, WCAG-kontrol. | Storybook (se COMPONENT-REGISTRY). |

## 2. Lag

```
fixtures/ (rå data)        →  data/pipeline.ts  →  data/adapter.ts  →  data/repository.ts  →  state/hooks.ts  →  komponenter
pipeline/TK-0*.json (kort)    samba.cue_cards →     visningsmodel        list() / get(id)       useCase, useCaseChoices
testkunder/TK-0*.json            rå kortform        (types.ts)           (async, kan erstattes af API)
demo_data.json (kun opgaver/fakta)
```

- **Præsentationslaget** (`design-system/`, `components/`, `directions/`, `shell/`) kender kun typerne i `data/types.ts`.
- **Adapteren** oversætter kontrakter til visningsmodel: løser belæg (`evidence_refs`) til oplysninger, klassificerer opmærksomhedsklasse, udleder forbundne områder, samler spørgsmål og grupperer datakvalitet. Den regner **ikke** fagtal.
- **Repository** er grænsefladen til backend. `FixtureRepository` læser fiktive filer; en `ApiRepository` mod orkestratoren kan sættes ind uden ændringer i UI.
- **Ingen agent- eller motorlogik** i frontend. Sektioner, rækkefølge (rank), forvalg (default_selected) og grundlag (data_basis) kommer fra agentkæden. Scoren læses ikke ind i visningen (vægtene A-053 er foreløbige).

## 3. Data, der bruges

| Fil | Kilde | Bemærkning |
|---|---|---|
| `fixtures/pipeline/TK-0*.json` | Agentkædens output, format `samba.cue_cards` v1.0, `python -m samba_pipeline` på grenen `claude/project-thread-pcslil` (PR 6), commit 4110975 | Kort, sektioner, rækkefølge, forvalg, grundlag, beregninger, lovinstanser, dokumentliste. Se `fixtures/pipeline/KILDE.md` |
| `fixtures/pipeline/antagelser.json` | `parametre/parametre.json` fra samme commit | Titel og status for A-numre |
| `fixtures/testkunder/TK-0*.json` | `testdata/testkunder/` fra samme commit | Oplysninger (kontrakt v2) til datagrundlag og nøgletal |
| `fixtures/demo_data.json` | PR #3 (motor-commit 281e518) | Bruges nu **kun** til Samba-opgaverne og husstandsfakta, som agentkæden ikke leverer |

Når kæden køres igen, kopieres `output/*.json` ind igen. Datalaget har 10 enhedstests, der bl.a. sikrer, at alle kort, sektioner og motorens rækkefølge bevares, at ingen score slipper ud i visningen, og at en manglende oplysning aldrig vises som 0.

## 4. Krav til backend, som frontend har afdækket

1. **Strukturerede resultatværdier i motorkort.** Rådighedsbeløb og aktieandel læses i dag ud af overskriften med et regulært udtryk (`adapter.ts`). Motoren bør aflevere `result.value`, `unit` og `range` pr. beregningspost.
2. **Formue og nettoformue** fra `kredit.py` bør afleveres som beregningspost, så frontend ikke summerer.
3. **Prioriteringsmotorens output** bruges nu: `rank` styrer rækkefølgen, `priority_reasons` vises under «Se hvorfor», `default_selected` er forvalget til «Med på mødet». Scoren vises ikke, før vægtene (A-053) er godkendt.
6. **Samba-opgaver og husstandsfakta** findes ikke i `samba.cue_cards`. De læses stadig fra `demo_data.json`. Kæden bør levere dem, så den gamle fixtur kan slettes.
7. **Modstrid i `data_basis`:** v1.0 har ingen egen liste for modstridende oplysninger; frontenden tæller dem fra oplysningernes status.
4. **Belæg, der peger på beregningsposter** (fx `TK-01/calc/skat-ask-diff`), findes ikke i testkundefilen og vises som «henvisning uden for testkundens fil». Orkestratoren bør levere beregningsposterne sammen med kortene.
5. **Tekstfejl i demo-skabelonen:** TK-07's motorkort siger «Én enkeltaktie (Fiktiv Global Aktier Udl. (investeringsforening)) udgør 84 %», men det er en investeringsforening, og 84 % er samlet aktieandel inkl. ASK-koncentration. Skabelonen i `byg_demo.py` bør rettes (ikke rørt her).

## 5. Revisionsfund, der påvirker frontenden (audit 7/12)

360°-revisionen (`samba/audit/`, risikoregister) har fund, som frontenden arver fra datalaget. Frontenden viser agent- og motoroutput uændret og retter dem ikke selv:

| Fund | Betydning for visningen | Status i prototypen |
|---|---|---|
| F-031 | `demo_data.json` er bygget fra motor-commit 281e518, som ikke findes i repoet | **Løst for kortene:** de kommer nu fra agentkæden (commit 4110975, PR 6). Fuldt løst, når PR 6 er merget og opgaver/fakta leveres af kæden |
| F-010 | TK-07 viser to forskellige skatteværdier ved salg (investering A-041 og skattemotoren) | Vises uændret; rettes i backend (PR 1) |
| F-012 | Kort er `sufficient`, selv om input er kundeoplyst | Kortet markerer «Bygger på kundeoplyste tal» |
| F-016 | Mødeønsket fortolkes med nøgleord; «Vedrører mødeønsket» er derfor upålideligt | Mærket vises som data; rettes med én mødeindgang |
| F-018 | Prioriteringsmotoren findes ikke | Findes nu i agentkæden (PR 6). Rækkefølgen bruges; scoren vises ikke (A-053 foreløbig) |
| F-032 | TK-07's forældede egnethedstest står sidst i «Kræver afklaring», men er en forudsætning | Vises som data; bør flyttes til «Håndtér først» af prioriteringen |
| F-033 / AB-070 | For mange fremhævede kort | Kun «Håndtér først» fremhæves; B viser øvrige emner kompakt. Rådgivertest mangler |

## 6. Integration i Samba (fase 7)

Fanen kan leveres som en selvstændig bundle (web component eller iframe), der får sags-ID fra Samba og henter `CaseFile` fra orkestratoren. `CaseShell` er kun en efterligning til demo og udgår ved integration. Forberedelsesstatus gemmes i dag i browserens localStorage; i produktion skal den gemmes på sagen.

## 7. Kørsel

```
cd design/app
npm ci
npm run dev            # udvikling
npm run build:single   # én HTML-fil i dist-single/
npm run test:unit      # datalag (Vitest)
npm run test:e2e       # Playwright inkl. axe og opgavetests
```

Responsivitet: optimeret til 1280–2560 px bredde. Under 1366 px skjules møde-/husstandsspalten; under 1180 px (A) og 1100 px (B) skjules sidekolonner; under 900 px stables alt. Ikke designet til mobil.
