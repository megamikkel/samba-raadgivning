# Samba Rådgivning – arbejdsflade med rådgivningsassistent (prototype v0.2)

**Kun fiktive testkunder (TK-01–07). Simuleret sprogmodel. Regler, vægte og hensigter er ikke godkendt af banken.**

Samba-tro udvidelse: venstre side er det eksisterende Samba-sagsbillede, højre side er rådgivningsassistenten med prioriterede opmærksomhedspunkter, "Se hvorfor", afkrydsning til mødemateriale og et diskret tekstfelt til faglig sparring. Tre varianter af listen (A kompakte Cue Cards, B samlet observationsliste, C kompakt fold-ud-liste) kan sammenlignes i prototypevisningen. **B er valgt som standard (DD-15, 7/12)**; A og C bevares kun til sammenligning. Tidligere prototyper (PR #3 `demo/`, PR #5 `design/app`) er ikke ændret.

## Styrende dokumenter (framework)
| Dokument | Indhold |
|---|---|
| [UX_PRINCIPLES.md](UX_PRINCIPLES.md) | 11 principper; gælder al frontendudvikling |
| [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) | Samba-tokens, typografi, layout, tilgængelighed |
| [UI_COMPONENTS.md](UI_COMPONENTS.md) | Komponentregister og arkitektur |
| [INTERACTION_SPEC.md](INTERACTION_SPEC.md) | Handlinger, tilstande, udfald, mødemateriale |
| [LLM_ORCHESTRATION.md](LLM_ORCHESTRATION.md) | Sprogmodellens rolle, otte trin, kontrollag, integrationslag |
| [FRONTEND_ACCEPTANCE.md](FRONTEND_ACCEPTANCE.md) | Acceptkriterier AK-01–13 og plan for brugervalidering |
| [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md) | Trufne (DD-01–24) og åbne beslutninger (DD-O1–O8) |
| [UX_OVERDRAGELSE_2026-12-08.md](UX_OVERDRAGELSE_2026-12-08.md) | Videreudvikling efter UX-overdragelsen: fagligt overblik, nøgletal, sammenlægning, accepttest, før/efter |

## Kør
```
python -m samba_assistent.byg_frontend          # (repo-rod) agentkæde + assistentsvar → frontend/app/fixtures/cases/
cd frontend/app && npm ci
npm run dev                                     # udvikling
npm run build:single                            # én selvstændig fil: dist-single/index.html (virker offline)
npm run typecheck && npm run test:unit && npm run test:e2e
npm run build && npm run preview & npm run shots   # skærmbilleder → frontend/screenshots/
python -m samba_assistent TK-07 "Har jeg overset noget?"   # backend-orkestratoren direkte (repo-rod)
```
Prototypevisning: `#/?v=B&tk=TK-07` (variant A/B/C, testkunde TK-01–07). "Nulstil" gendanner forvalget.

## Hvad er ændret (7/12 2026)
- **Ny backendmodul `samba_assistent/`**: orkestrator med de otte trin, hensigtskatalog (`hensigter.json`), `SimuleretSprogmodel`, `GodkendtSprogmodel` (stik), `Vagt` (kontrollag), CLI og fixture-bygger. Genbruger agentkæden, motorerne, kvalitetsporten og prioriteringsmotoren uændret. Nye kort har agentkædens itemformat.
- **Ny app `frontend/app/`** (React 19 + TS + Vite): Samba-sagsbillede, assistentpanel, tre listevarianter, Se hvorfor, svarvisning, mødemateriale, prototypebjælke. Domænelag (`adapter`, `state`) adskilt fra præsentation.
- **7 styrende dokumenter** (ovenfor).
- Tests: `tests/test_assistent.py` (56), `src/**/*.test.ts` (30), `e2e/arbejdsflade.spec.ts` (15).

## Testresultater (7/12 2026, 20:20 UTC)
| Sæt | Resultat |
|---|---|
| `python -m pytest -q` (hele repo) | 272 bestået (216 eksisterende + 56 nye) |
| `npm run typecheck` | ingen fejl |
| `npm run test:unit` (Vitest) | 30 bestået, heraf 20 paritetstests Python ↔ frontend |
| `npm run test:e2e` (Playwright, Chromium) | 15 bestået: A/B/C, assistent, mødemateriale, 1366×768, alle 7 kunder × 3 varianter, axe |
| Skærmbilleder | 1920×1080, 1440×900, 1366×768 for A/B/C + interaktioner, gennemgået; se `screenshots/` |

Rettet efter gennemgang af skærmbilleder: skattemæssige årsskiftefrister var røde som lovkrav (nu nedtonet, DD-09); titler i C blev afkortet (nu ombrudt); statuskolonne i svar brød linjen; sammenfatning gentog forslagets titel; kontrast på hjælpetekst (4,47:1 → AA).

## Tekniske begrænsninger
- Sprogmodellen er simuleret (ordlister + skabeloner). Frontenden slår svar op, som backend har beregnet på forhånd for hver hensigt; beløb skrevet i spørgsmålet regnes ikke med i browseren (det står i svaret).
- Arbejdstilstanden gemmes i browserens `localStorage`, ikke i Samba.
- Samba-siden er en genskabelse efter skærmbillede; knapperne i Samba-delen er attrapper.
- Fiktive navne og Samba-opgaver er en demo-kortlægning (`byg_frontend.py`), ikke Samba-data.
- Den selvstændige fil er ca. 1,6 MB (alle syv kunder og forudberegnede svar er indlejret).
- Kun Chromium er testet. Brugermålene (5/15/30 sek.) er kun målt via stedfortrædere.
