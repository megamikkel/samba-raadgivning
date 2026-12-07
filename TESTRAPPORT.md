# Testrapport · fase 2 (motorversion 0.2.1, 7/12 2026)

Kørsel: `python3 -m pytest -q -p no:cacheprovider tests` → **77 bestået, 0 fejlet** (42 facit fra overdragelsen + 17 fiktive facit på antagelser + 18 investeringstests fra PR #4, hvor FUND-B01–B05 er rettet).

## Facit fra overdragelsen (alle reproduceret)

| Område | Facit | Test |
|---|---|---|
| Kalender | 6. hverdag efter mandag 7/12 2026 = tirsdag 15/12 2026; ukendt start → ingen slutdato | `test_sjette_hverdag…`, `test_ukendt_start…` |
| Investering | 270.000 kr. eksponering = 67,5 %; 7,5 procentpoint over 40–60 %; interval 35–85 % krydser grænsen → uafklaret; 390.000 kr. efter illustrativ reserve | `test_look_through_675` m.fl. |
| Budget | 22.000 / 5.000 kr. pr. md.; loft 140.000 (sen bil) og 80.000 kr. (tidlig bil); 10.000 kr. ud over øremærkning; bil tidligst måned 26 (feb. 2029) | `test_loft_…`, `test_tidligste_bilmaaned_26` |
| Pension | 280.000 kr. ultimo 2029; laveste 160.000 kr. dec. 2034; 700.000/964.000 kr.; behov 340.000, margin 60.000; følsomhed 88.000 og 112.000; reserven nås juni 2031; 232.000 mod 40.000 kr., forskel 192.000 | `test_test_a…`, `test_test_b…`, `test_jobskifte…` |
| Pension, jobskifte | Prognose P1 dokumenterer ikke retten; efter G2 har kun G1 60-årsret, N1 forbliver 65 | `test_jobskifte_trin1/2…` |
| Bolig | 800/700/600.000 kr.; stresstest 280.000 kr.; betinget aftale → intet disponibelt; buffer 62.000, ramme 682.000; byggesagkyndig over 500.000, intet udfald ved præcis 500.000; tag 270/620/420/150.000; 31 dages overlap; 450.000 disponibelt / 150.000 tilbageholdt | `test_provenu…`, `test_stresstest…` m.fl. |

## Tværgående krav

- **Ukendt er aldrig 0:** test for ukendt bildato, ukendt rate, manglende kategori og manglende fondsfordeling.
- **Ændret antagelse slår kun igennem på det afhængige:** stresstest 25 % → 150.000 kr., provenu og buffer uændrede.
- **Resultater er gyldige beregningsposter** efter fase 1-kontrakten (information.schema.json).

## Syntetiske tests (ingen facit i overdragelsen)

Købers kontantbehov, mellemfinansiering og opsparingsbehov ved to starttidspunkter. Der findes ingen gennemregnede eksempler, så tallene er mine egne enkle testtal. De tester formlen, ikke en bankregel.

## Fiktive facit på antagelser fra offentlige kilder (v0.2)

Overdragelsen har ingen facit for disse beregninger. Tallene er Claudes egne udregninger med parametrene pr. 7/12 2026 (A-026, A-048–A-051). De er regressionstest, ikke bankens facit.

| Område | Fiktivt facit |
|---|---|
| Standardydelse | 2.000.000 kr. ved 4 % over 30 år: 28.694 kr. pr. termin. Bidrag 0,645 %, i alt 10.640 kr. pr. måned i første år |
| Tillægslån | Rum: 80 % × 3.000.000 − 1.900.000 = 500.000 kr. Negativt rum giver 0. Nettobehov 300.000 kr. + omkostninger 15.000 kr. ved kurs 95,56 kræver hovedstol 329.636 kr. Ukendte omkostninger giver "ukendt" |
| Omlægning | 1.500.000 kr. 1 %-lån til indfrielseskurs 80, ny hovedstol 1.276.685 kr. Restgælden falder 223.315 kr., og ydelsen stiger fra 6.320 til 7.256 kr. pr. måned. Indfrielseskurs over 100 regnes som 100 |
| Kreditmæssigt rådighedsbeløb | 55.000 − 15.200 − 10.640 = 29.160 kr. pr. måned. En manglende udgiftskategori giver "ukendt" |
| Gældsfaktor og formue | 2,42. Kort med 100 % revolvering udelades. Formue 1.200.000 kr., soliditet 35,3 %. Flag under −150.000 kr. |
| Opsparing med afkast | 50 % aktier, 0,8 % omkostninger, efter PAL: 3,5574 % p.a. Mål 500.000 kr. om 120 måneder med 100.000 kr. i dag kræver 2.497 kr. pr. måned. 0 % afkast giver samme resultat som den simple metode |

## Ikke dækket i v0.2

- Skatteberegning (fase 4). Kreditberegningen kræver nettoindkomst efter skat som input.
- LSB's mindstebeløb for vedligehold og brændstof (2.2) [LSB leverer].
- Omkostninger ved tillægslån og omlægning (lånesagsgebyr, kursskæring, tinglysning). De er input, ikke parametre.
- Afkast for andre aktivklasser end obligationer og globale aktier.
