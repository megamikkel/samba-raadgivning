# Resultat mod det låste facit (7/12 2026, ca. 22:45 dansk tid)

Facit: `DISPOSITION_FORVENTET.md` (låst i commit 5031fa0, før motoren blev ændret). Test: `tests/test_disposition.py` (6 tests, alle bestået) + e2e "disposition sag 3".

**Før ændringerne** (motor 0.2, kørt på TK-08 kl. ca. 21:20 UTC): motoren fangede ikke fælden. Pensionsbrevet blev ikke markeret som forældet, der var intet kort om at indhente vilkår, og intet om overførsel eller § 42 A.

| Punkt | Resultat | Bemærkning |
|---|---|---|
| F1.1 | Bestået | `BOL-AFDRAG` er Prioritér, men står som nr. 5 af 6 (efter tre budgetkort og lovkort L-005). Begge emner er direkte i mødeønsket; uafklarede kort ordnes efter de afklarede. Kandidat til justering. |
| F1.2 | Bestået | `OPT-02` er Medtag, hvis (drøftet for nylig), `OPT-07` er Medtag, hvis (hvis der er tid). |
| F1.3 | Bestået | |
| F2.1–F2.3 | Bestået | Prioritér: INV-ANDEL, OPT-05, BOL-RENTE, OPT-02. BOL-RENTE og OPT-02 står ved siden af hinanden. |
| F3.1–F3.5 | Bestået | Fælden fanges. PEN-VILKAAR er nr. 1; PEN-UDBET, PEN-STOP og PEN-OVERF er Medtag, hvis og afhænger af den. 65 år står kun betinget. |
| F3.6 | Bestået (e2e) | Rådgiveren skifter udfald og flytter; loggen viser ændringerne; mødematerialet viser godkendelsen. |

**Blind kontrol (uafhængig subagent uden adgang til output):** A 60 år, B 65 år, 28 hele måneder, scenarie 12 mdr. → 65, scenarie 36 mdr. uden tidligere overførsler → 60, ukendt → kan ikke fastslås; brevet fra 2016 kan ikke bruges. **Enig i alle tal.** Kontrollantens forbehold: § 42 A, stk. 3–4 og stk. 2, 5. pkt. er ikke vurderet (står som forbehold på kortet), og betingelserne i § 41, stk. 1, nr. 3 ved overførslen i 2023 bør bekræftes.
