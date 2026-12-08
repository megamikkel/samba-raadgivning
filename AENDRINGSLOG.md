# Ændringslog for kode/ (D-30)

Koden ligger i projektmappen uden versionshistorik. Hver ændring noteres her med dato, motorversion og hvad der er ændret.

| Dato | Motorversion | Ændring |
|---|---|---|
| 7/12 2026 | 0.1.0 | Fase 2 påbegyndt: motorramme, parameterfil fra ASSUMPTIONS, fristkalender, investering. |
| 7/12 2026 | – | D-30 rettet: koden flyttes til et privat GitHub-repository, når det er oprettet. |
| 7/12 2026 | 0.1.0 | Budget, pension, bolig tilføjet. `to_calculation` kræver input-ID'er. 42 facittests bestået. |
| 7/12 2026 | 0.1.0 | Flyttet til GitHub-repositoriet megamikkel/samba-raadgivning (D-30). Fase 1-kontrakter ligger i kontrakter/. |
| 7/12 2026 | 0.1.1 | Investeringsmotor: FUND-B01–B05 fra PR #4 rettet (interval under/inden for rammen, ukendt profil, aktieandel uden for 0–100 %, ingen skattereserve ved tab). |
| 7/12 2026 | 0.2.0 | Realkredit (standardydelse, tillægslån, omlægning), kreditmæssigt rådighedsbeløb/gældsfaktor/formue og opsparing med afkast. Parametre A-026, A-048–A-051 fra offentlige kilder pr. 7/12 2026. 59 tests. |
| 7/12 2026 | 0.2.1 | fix-investeringsmotor og fase2-antagelser merget i main. |
| 7/12 2026 | 0.2.1 | Bankproduktagent: `samba_produkt/` (register, rente- og gebyrmotor, produktforslag efter kortkontrakt v2) og `produktregister/` v0.2.0-lsbdk-20261207 (53 produkter fra P-21 beriget med lsb.dk's gebyrliste 1/12, renteliste 21/10 og produktsider, hentet 7/12). 22 nye tests. |
| 7/12 2026 | – | Rådgivningsassistent `samba_assistent/` (orkestrator med 8 trin, hensigtskatalog, simuleret sprogmodel, kontrollag; genbruger agentkæde, motorer, kvalitetsport og prioriteringsmotor) og Samba-tro arbejdsflade `frontend/` (varianter A/B/C, 7 styrende dokumenter). 56 nye Python-tests, 30 enhedstests, 15 browsertests. Motoren er uændret. |
| 7/12 2026 | 0.2.1 | `pct()` afrunder lange beregnede decimaler til én i udtrykstekster (78,378… % → 78,4 %); satser med op til 2 decimaler og værdierne i Result er uændrede. Fund fra brugeren i "Se hvorfor". |
| 7/12 2026 | 0.2.1 | Mødehistorik (A-055): fiktiv `meeting_history` i TK-01–07, `samba_agenter/moedehistorik.py`, prioriteringsmotor 0.2.0 (nedtoning af emner drøftet inden for 3 måneder, løft af uløste/mangelfulde opgaver, opfølgningskort), output `samba.cue_cards` 1.1 (additivt), påmindelse og historikvisning i arbejdsfladen (DD-16). 26 nye Python-tests, 3 enhedstests, 1 browsertest. Beregningsmotoren er uændret. |
| 8/12 2026 | 0.2.1 | UX-overdragelse, nøgletal (DD-24): nøgletal 0.2.0 med `compare` (aktieandel mod profilramme på én skala), fastgjorte nøgletal, fælles kilde og adskilt forretningsperspektiv (KREN/HRG). Fagligt overblik, symboler og sammenlægning af punkter blev prøvet og fravalgt af brugeren samme dag (for meget på skærmen). Ingen nye sprogmodelkald. Beregningsmotoren er uændret. |
| 8/12 2026 | – | Mødemateriale: faner "Mit mødeark" og "Plancher til kunden" (DD-26). Plancher foreslås fra mødeplanen, til/fra og rækkefølge, PowerPoint dannes i browseren (pptxgenjs). 5 nye enhedstests, 1 ny browsertest. Motoren er uændret. |
| 8/12 2026 | – | Blikfang på ny forretning (DD-27): KREN-linjen viser antal muligheder og fremhæver punkterne i listen. 1 ny browsertest. Motoren er uændret. |
| 8/12 2026 | – | KREN-skøn pr. forretningsmulighed: `samba_agenter/kren.py` 0.1.0, parameter A-060 (bankens regnemåde, fiktive satser), outputformat 1.4 (`kren_estimates`, `business_opportunity.kren_estimate`). Vises i mærket og ved KREN (DD-28). 12 nye pytest, 1 ny browsertest. Prioriteringsmotoren er uændret. |
| 8/12 2026 | – | Arbejdsflade: AI-mærker (AI-resumé, AI-forslag, DD-30) og én beslutning pr. punkt med Prioritér · Måske · Ikke relevant; dagsordenen rykkes i Mit mødeark (DD-31). 2 nye browsertests. Motoren er uændret. |
| 8/12 2026 | – | Arbejdsflade: godkendelsen af mødeplanen kan fortrydes, og en ændring efter godkendelsen vises som ophævet (DD-32). 1 ny enhedstest, browsertesten for TK-08 udvidet. |
| 8/12 2026 | – | Arbejdsflade: plancher til kunden flyttes med træk og slip i stedet for pile (DD-33). Browsertesten for plancher bruger træk og tastatur. |
| 8/12 2026 | – | UX-iteration 2 (DD-34): format 1.5 med `task` og `task_overview` (samba_prioritering/opgaver.py 0.1.0, A-062 sammenlægning af lovkrav og underliggende observation); højre side med fagligt overblik, kompakt historik, korte opgaver, én statusvælger, sammenfoldede øvrige muligheder og grundlaget for mødeplanen. 50 % færre synlige ord (TK-01–08). 18 nye Python-tests, 5 nye browsertests. Ingen nye sprogmodelkald. |
| 8/12 2026 | opgaver 0.2.0 | DD-35: højre side som kategorier pr. fagområde (foldet ind) med ét flueben pr. punkt og lovkrav i egen boks. `samba_prioritering/opgaver.py` 0.2.0: kortere titler, INV-SALG under skat, `task.prerequisite_da` for lovkrav (L-001–L-005). Fixturer genbygget (TZ=Europe/Copenhagen). Motorens udfald og rækkefølge er uændrede. |
