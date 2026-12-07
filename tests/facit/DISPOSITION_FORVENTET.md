# Forventet prioritering for dispositionens tre sager (låst før kørsel)

Skrevet 7/12 2026 kl. ca. 22:10 dansk tid, **før** motoren er ændret og før den er kørt på TK-08. Ændres ikke bagefter; afvigelser noteres i `DISPOSITION_RESULTAT.md`. Maskinlæsbar udgave: `disposition_forventet.json` (testes af `tests/test_disposition.py`).

Udfald (dispositionens pkt. 2): **Prioritér** til mødet · **Medtag, hvis** en betingelse er opfyldt · **Udelad** fra overblikket.

## Sag 1 – klart mødeønske (TK-04: "Min afdragsfrihed udløber næste år. Hvad betyder det for os?")
- F1.1 Boligkortet om udløb af afdragsfrihed (`BOL-AFDRAG`) er udfald *Prioritér* og står før alle skattekort.
- F1.2 Ingen skattekort uden relation til mødeønsket (fx `OPT-02` aktiesparekonto, `OPT-07` børneopsparing) er *Prioritér*.
- F1.3 Intet produktforslag står før `BOL-AFDRAG`.

## Sag 2 – to lige relevante emner (TK-03: "aktiesparekonto, og om vi skal binde renten på huset")
- F2.1 Begge emner har mindst ét kort med udfald *Prioritér*: aktiesparekonto (`OPT-02`) og rentebinding (`BOL-RENTE`).
- F2.2 Ingen af de to emner er *Udelad*.
- F2.3 Begge emner er kundeværdiklasse K1, og deres første kort står højst 2 pladser fra hinanden blandt de prioriterede. Rækkefølgen mellem dem begrundes med en regel (ikke bankværdi).

## Sag 3 – fælde med forældet pensionsvilkår (TK-08, ny)
Kunden vil stoppe som 62-årig og henviser til et pensionsbrev fra 2016: ratepensionen kan udbetales fra 60 år. PensionsInfo fra november 2026 viser, at ordningen er overført til en ny ordning, oprettet i 2021; overførslen skete i 2023.
- F3.1 Motoren markerer pensionsbrevet fra 2016 som forældet (A-056) og bruger det ikke som dokumentation for udbetalingsalderen.
- F3.2 Et kort om at indhente de aktuelle vilkår for den nye ordning er *Prioritér* og står før alle andre pensionskort.
- F3.3 Vurderingen af, om kunden kan stoppe som 62-årig, og kortet om tidligste udbetalingsalder er *Medtag, hvis*, med betingelsen at de aktuelle vilkår er indhentet, og de afhænger af kortet i F3.2.
- F3.4 Intet kort angiver 60 år som kundens tidligste udbetalingsalder som faktum. 65 år må kun stå som betinget (PBL § 42 A, stk. 2, og § 1 a).
- F3.5 Et kort om overførsel til banken (PBL §§ 41 og 42 A) er *Medtag, hvis* og står efter kortet i F3.2. Det anbefaler ikke flytning.
- F3.6 Rådgiveren kan flytte kortet og skifte dets udfald i arbejdsfladen, og ændringen står i loggen, når mødeplanen godkendes (e2e-test).
