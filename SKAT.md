# Skattemotor og skatteagent (fase 4, udkast)

Vidensgrundlag: `samba/viden/VM-F_skat.md` v0.2 i projektmappen (optimeringskatalog OPT-01–OPT-09, kilder S-01–S-21).

| Fil | Indhold |
|---|---|
| `parametre/skattesatser.json` | Lovbestemte satser 2026 og 2027 med kilde-ID. `2027_aftale` = skattereformaftalen 12/11 2026, **ikke vedtaget** |
| `samba_motor/skat.py` | Deterministiske beregninger: personskat og marginalskat, pensionsfradrag (inkl. ekstra pensionsfradrag; lønomlægning giver ingen AM-besparelse), ratepension- og aldersopsparingsloft, aktieskat (ægtefæller, realisering over årsskiftet), rentefradragets værdi, ASK-rum og ASK mod frit depot, gaveafgift pr. giver, børneopsparing, parcelhusregel-screening |
| `samba_agenter/skatteagent.py` | Fagagent (lag 1): læser oplysninger (kontrakt v2), kører OPT-reglerne og returnerer observationskort v2 + beregningsposter. Ingen rangering, ingen endelig skatterådgivning |
| `tests/test_skat.py` | 29 facittests (håndregnet facit ved hver test) + skemavalidering af kort og beregninger + testkunderne i projektmappen, hvis de findes |

Grænser: beregningerne er illustrative skatteeffekter til mødeforberedelse, ikke en skatteopgørelse. Ukendt input giver `unknown`/`None`. Mangler kundens kommuneskat, bruges landsgennemsnittet, og resultatet er `conditional`. Ikke modelleret: ægtefællers fælles mellemskat af kapitalindkomst, skatteloft for kapitalindkomst, seniorfradrag, enlige forsørgere, virksomhedsordningen, udenlandsk indkomst.
