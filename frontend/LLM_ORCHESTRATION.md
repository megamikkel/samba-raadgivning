# LLM_ORCHESTRATION – Rådgivningsassistenten

**Status:** v1.0 (7/12 2026). Prototype med **simuleret sprogmodel**. Ingen rigtig LLM er tilsluttet.

## 1 Grundregel
Sprogmodellen er en indgang til de eksisterende fagagenter, ikke en rådgivningsmotor. Den må:
- fortolke rådgiverens spørgsmål til en hensigt fra kataloget (`samba_assistent/hensigter.json`) og to parametre (tidshorisont, beløb nævnt af rådgiveren);
- formulere en kort sammenfatning af et færdigt resultat.

Den må **ikke**: ændre kundeoplysninger, beregne, vælge udfald, danne kort, opfinde regler, tilsidesætte agenternes afgrænsninger eller præsentere antagelser som fakta. Rådgiverens oplysninger i spørgsmålet (fx "bilkøb om tre år") er rådgiverens oplysning, ikke en kundeoplysning, og står sådan på kortet.

## 2 De otte trin (`samba_assistent/orkestrator.py`)
| Trin | Hvad | Hvem |
|---|---|---|
| 1 Hensigt | Spørgsmål → hensigt + parametre | Sprogmodel → `Vagt` |
| 2 Mødeønske | Spørgsmålets emner mod mødeønskets direkte/afledte emner (direkte · afledt · hele sagen · ingen) | Mødeindgangen (samme ordlister som agentkæden) |
| 3 Fagagenter | Hensigt → agenter | Hensigtskataloget |
| 4 Analyser | Agentkæden (`samba_pipeline.koer`) og motorfunktioner (`samba_motor`) | Eksisterende kode |
| 5 Dokumentation | Status pr. oplysning; ukendt ≠ 0 | `Kundedata` |
| 6 Relevans | Nye kort → kvalitetsport → prioriteringsmotor (sektion, rang, kundeværdiklasse) | Eksisterende kode |
| 7 Dublet | Findes punktet allerede? → "Allerede identificeret" | Orkestrator |
| 8 Svar | Udfald (regel) + sammenfatning (sprogmodel → `Vagt`) | Orkestrator |

## 3 Udfald (valgt af regler)
| Udfald | Regel |
|---|---|
| Relevant | Nyt kort er dannet, ikke uafklaret, relation direkte |
| Potentielt relevant | Nyt kort er dannet, men betinget/uafklaret eller indirekte |
| Allerede identificeret | Et eksisterende kort dækker spørgsmålet |
| Begrænset relevans | Agenterne er kørt og fandt intet til mødet |
| Utilstrækkeligt datagrundlag | Spørgsmålet kan ikke vurderes, og intet kort kan dannes (eller kvalitetsporten tilbageholdt det) |
| Uden for fagligt område | Ingen fagagent, eller købs-/salgsanbefaling (D-11) |

## 4 Hensigter v0.1 (udkast, ikke godkendt)
| Hensigt | Kilde til svaret |
|---|---|
| Gæld eller investering | Gældsposter i kundedata; nyt datamangelkort "renten mangler", hvis gæld findes uden rente. Ingen regel om hvornår gæld bør afvikles (ikke godkendt). |
| Planlagt bilkøb | `samba_motor.budget.lump_sum_cap` (loft for engangsbeløb med mål). Nyt kort; tal kun fra motoren. |
| Aktiesparekonto | Skatteagentens OPT-02-kort |
| Skat | Skatteagentens kort |
| Manglende oplysninger | Agentkædens dokumentmangelliste + øvrige mangler |
| Har jeg overset noget | Ikke-forvalgte punkter med risiko/lovkrav/direkte relation, tilbageholdte kort, områder uden fund |
| Købs-/salgsanbefaling | Altid "Uden for fagligt område" (D-11) |
| Fagområde (reserve) | Mødeindgangens emneord → eksisterende kort i området |

## 5 Kontrollag (`Vagt`)
- Fortolkning: hensigten skal findes i kataloget; kun tilladte parametre. Ellers bruges den simulerede model.
- Tekst: alle tal i sammenfatningen skal findes i resultatet; ingen forbudte formuleringer (`kvalitet.FORBUDT`: købs-/salgsanbefaling, garanti, kreditafgørelse); højst 320 tegn. Ellers bruges skabelonen.
- Kundeoplysninger sammenlignes før og efter (`Kundeoplysninger uændrede`).
- Nye kort skal igennem kvalitetsporten (skema, tal med reference, forbudte formuleringer) og prioriteringsmotoren.
Resultatet af kontrollerne står i svaret (`guardrails`) og vises under "Sådan er svaret dannet".

## 6 Datastruktur
Svarformat `samba.assistent.svar` v0.1 (`intent`, `meeting_relation`, `agents_consulted`, `outcome`, `summary`, `points`, `existing_card_ids`, `proposed_item`, `missing`, `guardrails`, `trace`). `proposed_item` har **samme struktur som agentkædens items** (`samba.cue_cards` v1.0) plus `origin: "assistant"` og `calculations`. Det er sat `default_selected: false`.

## 7 Integrationslag
| Lag | Prototype | Senere |
|---|---|---|
| Python | `SimuleretSprogmodel` | `GodkendtSprogmodel` (stik, rejser `NotImplementedError`) |
| Frontend | `SimulatedProvider`: samme hensigtskatalog; slår forudberegnede svar op (bygget af `python -m samba_assistent.byg_frontend` med de rigtige agenter) | `HttpProvider`: `POST {case_id, question}` → `samba.assistent.svar` |

Forudsætninger før en rigtig model tilsluttes: godkendt model og databehandleraftale, ingen træning på kundedata, logning af prompt/svar, samme `Vagt`, samme hensigtskatalog og evalueringssæt (`tests/test_assistent.py` + paritetstesten i `provider.test.ts`), compliance-godkendelse af hensigter og formuleringer.

## 8 Kendte begrænsninger
- Simuleringen genkender kun kataloget. Andre formuleringer falder til "Fagområde" eller "Uden for fagligt område".
- Frontendens simulering regner ikke med beløb, rådgiveren skriver; det står i svaret. Backend-CLI'en gør (`python -m samba_assistent TK-07 "…"`).
- "Relevant" kræver fuldt grundlag; testkunderne har ikke øvrigt forbrug, så bilkøb ender som "Potentielt relevant". Vist i test med dokumenteret forbrug.
