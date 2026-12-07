# Testrapport · fase 2 (motorversion 0.1.0, 7/12 2026)

Kørsel: `python3 -m pytest -q -p no:cacheprovider tests` → **42 bestået, 0 fejlet.**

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

## Ikke dækket i v0.1

- Opsparingsbehov med andet afkast end 0 %. Det kræver en godkendt afkastmetode [LSB leverer].
- Tillægslån og omlægning (BOL §5 pkt. 4–5). Der er ingen facit, og beregningen kræver institutdata.
- Kreditmæssigt rådighedsbeløb (2.2). Formlen mangler, og der findes kun et referat.
