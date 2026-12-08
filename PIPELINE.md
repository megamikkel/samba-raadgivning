# Mødeforberedelse end-to-end (pipeline v0.1)

**Status:** prototype på fiktive data. Regelkatalog, profilrammer (A-052), koncentrationsgrænse (A-054) og prioriteringsvægte (A-053) er **ikke godkendt** af banken.

```
python -m samba_pipeline            # alle testkunder → output/TK-xx.json + output/index.json
python -m samba_pipeline TK-06      # én sag
python -m pytest -q                 # alle tests
```

## Kæden

| Trin | Modul | Hvad det gør |
|---|---|---|
| 1. Mødeindgang | `samba_agenter/moedeindgang.py` | Klassificerer mødeønsket i emner én gang (ordlister). Alle kort får relationen herfra (F-016). |
| 2. Fælles opslag | `samba_agenter/opslag.py` | Ukendt ≠ 0, konflikter (R-D04), partneradgang kræver `access_basis` (R-D06). |
| 3. Fagagenter (lag 1) | `budgetagent.py`, `boligagent.py`, `pensionsagent.py`, `investeringsagent.py`, `skatteagent.py` | Deterministiske regler. Alle tal fra `samba_motor`. Kort efter kortkontrakt v2 og behov (`need`). |
| 4. Bankprodukt (lag 2) | `samba_produkt/agent.py` | Produktforslag kun til registrerede behov. |
| 5. Lovkontrol | `samba_agenter/lovkontrol.py`, `regelkatalog/regelkatalog_v0.json` | L-001 fortrydelse, L-002 kreditværdighed, L-003 legitimation, L-004 egnethed, L-005 § 19 (variabel rente/afdragsfrihed). Udkast. |
| 5b. Mødehistorik | `samba_agenter/moedehistorik.py` | Læser sagens `meeting_history` (tidligere møder, emner, drøftede punkter, opgaver løst/mangelfuld/ikke løst). Giver kontekst pr. kort til motoren og danner opfølgningskort for uløste opgaver, som intet kort dækker (A-055). |
| 6. Kvalitetsport | `samba_agenter/kvalitet.py` | Confidence afledes af inputstatus (F-012), tal skal have reference, forbudte formuleringer og skemafejl tilbageholdes, konflikt- og adgangskort dannes. |
| 7. Prioritering | `samba_prioritering/motor.py` | Regler før vægte (se nedenfor). |

Ingen sprogmodel indgår i tal, fund eller rangering. Samme input giver byte-identisk output (`content_hash`).

## Prioritering (A-053, foreløbig)

1. **Håndtér først:** kort med dokumenteret kritisk forhold (`critical_flag`): lovkrav der blokerer (legitimation, egnethed), løbende frister (fortrydelse, deponering, forbehold), negativt rådighedsbeløb. Ordnet efter frist.
2. **Kræver afklaring:** `unresolved`, konflikter, datamangler og produktforslag, der ikke er `ready`.
3. **Prioriterede forslag:** resten, ordnet efter kundeværdiklasse (K1 direkte svar på mødeønsket → K2 risiko → K3 muligheder), nærhed til mødeønsket, frist, korttype, antal beregnede tal. **Forretningsværdi bruges kun som tie-breaker inden for samme klasse** (F-036). En egenskabstest sikrer, at bankværdi aldrig flytter et kort på tværs af klasser eller sektioner.

**Mødehistorik (A-055, foreløbig, vindue 3 måneder):** et kort, hvis emne eller kortnøgle er drøftet på et møde inden for vinduet, lægges sidst i sin sektion og er ikke forvalgt (`history.effect = "demoted"`). Undtaget er kort, kunden selv har bedt om i mødeønsket (`requested_again`, kun ved samme punkt), "Håndtér først", lovkrav og frister (`kept`) og kort med en uløst opgave. Kort med en uløst eller mangelfuld opgave fra et tidligere møde (også uden for vinduet) løftes først i deres kundeværdiklasse (`lifted`). Uløste opgaver uden kort bliver opfølgningskort (facet `OPFOELGNING`, K1 hvis emnet er direkte, ellers K2). Historikken flytter aldrig kort ind i eller ud af "Håndtér først" og ændrer ikke kortenes indhold.

P-22-scoren vises kun som delscorer (K og T). Ø, S, F og I kræver LSB-data, så scoren er altid `provisional`.

## Udfald og afhængigheder (format 1.2, A-057, foreløbig)

Dispositionens tre udfald lægges oven på sektionerne (som bevares):

| Udfald | Regel |
|---|---|
| `prioritize` – Prioritér til mødet | Håndtér først; et kort, som en K1-vurdering afhænger af (indhent før vurdering); uafklarede K1-kort med direkte relation (det manglende står i `prepare_da`); højst 3 forvalgte K1/K2-forslag |
| `include_if` – Medtag, hvis | Kort med `dependencies` (betingelse: det, de afhænger af, er afklaret); øvrige uafklarede kort og ikke-klare produktforslag; øvrige K1/K2 (hvis der er tid); nyligt drøftet (hvis kunden spørger) |
| `omit` – Udelad fra overblikket | K3 uden relation til mødeønsket og uden frist, lovkrav, konflikt eller afhængighed |

`default_selected` = udfald `prioritize`. Et kort med `dependencies` står altid efter det, det afhænger af. Agenterne sætter `dependencies` (fx pensionsagentens PEN-UDBET, PEN-STOP og PEN-OVERF → PEN-VILKAAR).

**Aktualitet (A-056):** `Kundedata(meeting_date=…)` giver dokumenterede oplysninger, der er ældre end grænsen, status `outdated` (en kopi med `staleness_rule`). De står i `outdated_information` og på `document_checklist` som `outdated:<info_id>`.

**Pensionsregler (PBL §§ 1 a, 41, 41 A, 42 A; LBK 1243/2024, læst 7/12 2026, [verificeres af Compliance]):** `samba_motor.pension.statutory_payout_age` og `payout_age_after_transfer`. Stk. 3–4 i § 42 A er ikke implementeret.

## Outputformat `samba.cue_cards` v1.2 (til frontenden)

Nyt i 1.2: `outcome_order`, `outcome_labels`, `outdated_information`; pr. item `outcome`, `outcome_da`, `outcome_rank`, `condition_da`, `prepare_da`, `omit_reason_da`, `depends_on`, `prerequisite_for`.


v1.1 (7/12 2026) er additiv i forhold til v1.0: `meeting_history` og `items[].history` er nye; intet eksisterende felt er ændret.

Én JSON-fil pr. møde: `output/TK-xx.json`. Indeks: `output/index.json`.

| Felt | Indhold |
|---|---|
| `format`, `format_version` | `"samba.cue_cards"`, `"1.1"` |
| `fictional`, `status` | Altid `true` og en prototype-tekst, der skal vises |
| `versions` | Motor-, agent-, kvalitets-, prioriterings- og katalogversion samt `git_sha` |
| `case` | `customer_case_id`, `title`, `testkunde_id` |
| `meeting` | `meeting_id`, `date`, `request_text`, `topics` (`direct_topics`, `derived_topics`, `relations`, `topics_da`) |
| `meeting_history` | `reminder_da` (påmindelse til arbejdsfladen), `last_meeting`, `window_months`, `window_start`, `recent_topics`, `unresolved_tasks[]` (med `linked_card_id`), `effects[]` (kort, virkning, begrundelse), `meetings[]` (nyeste først; `days_before`, `within_window`, `topics_da`, `summary`, `discussed_points`, `tasks[]` med `status`/`status_da`, `owner_da`, `note`, `linked_card_id`). Uden historik: `meetings = []` og `reminder_da = "Ingen tidligere møder registreret."` |
| `section_order`, `section_labels` | `["handle_first","prioritized","needs_clarification"]` og danske navne |
| `sections.<sektion>[]` | Liste af **items** i rækkefølge (se nedenfor) |
| `document_checklist[]` | Afgørende mangler på tværs af kort: `field`, `description`, `who_can_supply`, `card_ids` |
| `calculations[]` | Beregningsposter (calc_id → `result.value`, `expression`, `inputs`, `parameters`) |
| `legal_instances[]` | Lovkort-anvendelser (frist, status, handling) |
| `needs[]`, `product_screening[]` | Behov fra lag 1 og bankproduktagentens screening |
| `quality_log[]` | Hvad kvalitetsporten ændrede eller tilbageholdt, og hvorfor |
| `trace[]` | Trin, versioner og antal |
| `content_hash` | Hash af indholdet (uden versioner) |

**Item** (ét kort i en sektion):

| Felt | Indhold |
|---|---|
| `card` | Kortet efter kortkontrakt v2 (`headline`, `finding`, `significance`, `first_question`, `why`, `confidence`, `missing_fields`, `deadline`, `amounts`, `evidence_refs`, …) |
| `rank`, `section`, `section_da` | Placering |
| `priority_reasons[]` | 1–3 begrundelser for placeringen (vises under "Se hvorfor") |
| `customer_value_class` | K1/K2/K3 |
| `deadline` | Dato (ISO) eller `null` |
| `default_selected` | Forvalg: alle "Håndtér først" og højst 3 prioriterede (K1/K2). **Rådgiveren kan vælge alle kort til og fra.** |
| `data_basis` | Til rådgiverens valg: `calculated[]` (calc_id), `documented[]`, `customer_stated[]`, `assumed[]` (info_id), `missing[]`, `decisive_missing[]`, `summary_da` (fx "2 beregnet, 1 kundeoplyst, 1 afgørende mangler") |
| `advisory_priority_score` | Foreløbige delscorer, altid `provisional` |
| `business_value` | `unknown` indtil LSB leverer økonomidata |
| `history` | Kun når historikken berører kortet: `effect` (`demoted`/`lifted`/`requested_again`/`kept`), `reason` (også sidste linje i `priority_reasons`), `note_da` (kort linje til listen), `meeting_id`, `date`, evt. `task_ids` |

`card.confidence` vises som: `sufficient` = Tilstrækkeligt belyst, `conditional` = Betinget, `unresolved` = Uafklaret.

## Samlet risikoprofil og oplysningspligter (7/12 2026, aften)
- **INV-SAMLET** (investeringsagenten, `r_samlet`): depot + aktiesparekonto + pension ses samlet (BEK nr. 760 af 14/06/2024 § 9). Kendes pensionens aktieandel ikke, vises et interval (fx TK-07: 30,9–92,1 %). Mangler: pensionens investeringsprofil og kundens tabsevne. Confidence `conditional`. [verificeres af Compliance]
- **L-006** (MiFID II art. 24, stk. 4): oplysning før rådgivning om rådgivningens karakter, risici og omkostninger. Sættes på alle direkte investeringskort.
- **L-007** (MiFID II art. 25, stk. 6): erklæring om egnethed før handel. Kun på kort, hvor handel kan komme på tale (INV-SALG, INV-KONC, INV-ANDEL).
- Pligterne placeres på kortene (dispositionens pkt. 2), ikke som generel liste. Arbejdsfladen viser dem på rækken og samlet i mødematerialet.

## Facit og blind kontrol (7/12 2026)

- 50 facitpunkter fra testkundernes `expected_observations` er tests i `tests/test_pipeline.py`.
- En uafhængig kontrollant (Claude-subagent uden adgang til systemets output) genberegnede rådighedsbeløb (alle 7), TK-06's provenu, stresstest, udbetaling, overlap og fortrydelsesfrist, aktieandele og profilafvigelser, koncentration, TK-07's gevinster og skat ved salg (232.740) og rentefradrag for TK-03 og TK-04. **Alle tal stemmer.**
- Afvigelser fra testkundernes oprindelige facit:
  - Rentefradrag TK-04 er **13.112** (var 12.932) og TK-03 **11.201** (var 9.471): renterne sparer også bundskat af positiv kapitalindkomst (F-007; JV C.E.4.2.3.3 for ægtefæller). Forbehold for TK-03: kendes ægtefællens personfradragsudnyttelse ikke, kan besparelsen være mindre.
  - Børneopsparing (TK-03, TK-04) er `conditional`, ikke `sufficient`: antal børn er kundeoplyst (F-012).
  - TK-06's produktforslag (brofinansiering) dannes ikke: produktregistret har ingen behovstype for boligfinansiering (P-21 omfatter ikke bolig). Behovet står på boligkortene.
  - TK-07 "folkepensionsalder mangler" er `conditional` (skatteagentens OPT-09), ikke `unresolved`.

## Format 1.4: KREN-skøn (A-060, 8/12 2026)
- `business_opportunity.kren_estimate` (kun når volumen er kendt): `annual_low`, `annual_high`, `volume`, `volume_da`, `products[]` (`product_da`, `annual`, `one_off`, `expression`), `display_da`, `refs`, `assumption` = "A-060", `rates` = "fiktive".
- `kren_estimates` på topniveau: `count`, `annual_low`, `annual_high`, `note_da`.
- Regnemåde fra bankens indtjeningsark: volumen × årlig sats; udlån = (rente − mellemregningsrente) × udnyttelse; gebyr/kurtage/indskud én gang. Satserne i A-060 er fiktive. Skønnet ændrer ikke udfald, rækkefølge eller forvalg.

## Format 1.5: arbejdsopgaver og fagligt overblik (UX-iteration 2, A-062, 8/12 2026)
- Bagudkompatibelt: alle eksisterende felter er uændrede. Nyt pr. punkt: `task` = `task_id` (= card_id), `title_da` (kort handlingstitel, mål højst 50 tegn, ingen hård afkortning), `subtitle_da` (én linje, kun tal fra kortet), `area`, `areas_related`, `first_question_da`, `merged_card_ids`, `merged_into`, `critical`, `basis`.
- Nyt på topniveau: `task_overview` = `total` (dedupliceret), `areas[]` (`area`, `area_da`, `role` primary/related/derived/possible, `role_da`, `count`), `merged[]`.
- Sammenlægning (A-062, foreløbig): et lovkrav, hvis eneste kortbelæg er én observation i samme plan, samler observationen (TK-07: L-004 samler INV-EGNET). Begge kort står uændret i output; planen (udfald, rang, forvalg) ændres ikke. Frontend viser det samlede kort under opgaven.
- 0.2.0 (DD-35): `task.prerequisite_da` = `{title, detail}` for lovkrav (L-001–L-005), ellers null; kortere titler; skat ved salg har området skat. Bagudkompatibelt.
- Kode: `samba_prioritering/opgaver.py` (0.2.0), kaldt fra `samba_pipeline/orkestrator.py` og for nye kort fra assistenten. Ingen sprogmodelkald; LLM-cachen er uændret (287 svar).
