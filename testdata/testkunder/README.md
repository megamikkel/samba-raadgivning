# Testkunder fra fiktivt kundedatasæt (udkast)

Version 0.4 · 7. december 2026 · **Udkast, ikke godkendt.** Kilde: P-23, `kilder/Fiktive_kundedata_P-23.xlsx` (lavet med ChatGPT, bekræftet fiktivt af projektejeren 7/12).

| Fil | Indhold |
|---|---|
| `TK-01_K001.json` … `TK-05_K017.json` | Fem testkunder fra datasættet i oplysningskontrakt v2 med mødeønske, mangler og forventede observationer (facit-udkast) |
| `TK-06_OPFUNDET.json`, `TK-07_OPFUNDET.json` | To helt opfundne testkunder (bolighandel og stort frit depot), der dækker hullerne i de fem første |
| `testkunder_def.json` | Det opfundne pr. testkunde: mødeønske, ekstra felter, mangler og forventede observationer |
| `byg_testkunder.py` | Bygger testkunderne fra regnearket og validerer dem mod fase 1-skemaerne |

Kør: `python3 -I byg_testkunder.py ../kilder/Fiktive_kundedata_P-23.xlsx ../fase1 .` Resultat 7/12 (v0.3): alle 7 validerer (374 oplysninger, 166 opfundne felter, 37 mangler). Skatteagentens tests (PR #1, 29 tests) består mod dem.

## 1. Vurdering af datasættet

**Indhold:** 20 kunder (K001–K020), 22–74 år, opgjort 2/12 2026. Fire ark: Kundedata (74 kolonner), Depoter (63 positioner i 5 værdipapirer), Profilkontrol og Papirer. Ingen navne eller CPR-numre.

**Regnemæssigt hænger det sammen.** Alle summer stemmer: investeringer = eget + eksternt depot, aktier + obligationer + andet = i alt, opsparingskonti, billån, depotlinjer mod depotværdier, og profilkontrollens procenter og afvigelser. Manglende oplysninger står som tomme felter eller "Uoplyst", ikke som 0 (godt, jf. R-D03).

**Men mange tal er lavet med en fast formel, så de tester ikke agenterne:**

| # | Fund | Hvorfor det betyder noget |
|---|---|---|
| 1 | Faste udgifter er præcis 37,0 % af husstandens netto hos alle 11 ejere (heraf 2 pensionister). Lejere ligger på 36–62 %. | Budgetagenten kan ikke finde urealistiske udgifter. Udgifterne er ikke delt op i poster. |
| 2 | Personlig indkomst 2025 = 92 % × nuværende månedsløn × 12 for alle lønmodtagere. | Kun AM-bidrag er trukket fra. Ingen egen pensionsandel og ingen lønudvikling. |
| 3 | Pensionsindbetaling = 11,25 % af bruttolønnen for alle lønmodtagere. | Ingen variation at teste på. |
| 4 | Alle fastforrentede lån har 4 % og alle variable 3,25 %. Alle depoter består af de samme 5 papirer. | Ingen variation. |
| 5 | Gifte og samlevende har en husstandsnetto, der er større end kundens egen bruttoløn. Partnerens oplysninger findes ikke. | Partnerens indkomst er gemt i et husstandstal uden adgangsgrundlag (R-D06, VM-C 1.2). |
| 6 | Selvstændige (K010, K013) har bruttoløn 0. | 0 betyder her "ikke relevant", ikke 0 kr. Testkunderne registrerer det som mangler. |
| 7 | K001 har netto 9.100 kr. og bruttoløn 4.200 kr. Forskellen er formentlig SU, som der ikke er et felt til. | Indkomstkilde mangler. |
| 8 | K009 har skattemæssigt hjemsted Sverige, men danske lønsedler og SKAT-data. Nettoindkomsten (64.900 kr.) er husstandens og større end kundens bruttoløn (53.000 kr.). | God konflikt til test, men uklart om den er tilsigtet. I TK-03 er nettoindkomsten registreret som husstandens, og kundens egen netto står som afgørende mangel. |
| 9 | K017 er på 25 timer, men indkomsten for 2025 svarer præcis til den nuværende løn. | Uklart, hvornår kunden gik ned i tid. |
| 10 | "Kundens realkreditrestgæld" kan være kundens andel eller hele lånet. Renteudgifterne svarer til 88–114 % af restgæld × rente. | Hæftelse og ydelse kan ikke udledes. |
| 11 | Profilkontrollens rammer (Lav 0–30 %, Middel 30–70 %, Høj 70–100 %) er "demorammer". De passer ikke med A-040 (Moderat 40–60 %). | Rammerne skal have et A-nummer, før en motor må bruge dem. Foreslået som A-052 i OPEN_QUESTIONS Q-53. |
| 12 | K011 har profil Lav, og det kendte depot i egen bank har alene 65 % aktier. Kontrollen siger "Uafklaret", fordi det eksterne depot er ukendt. | Afhænger af, om profilen gælder pr. depot eller samlet (Q-32). |
| 13 | Status og kilde står kun pr. dokumentgruppe (legitimation, lønsedler, SKAT, pension), ikke pr. felt. Kolonnerne "Septemberløn modtaget" osv. kan være udbetalingsdato eller modtagelsesdato. | Kortlægningen til kontrakten kræver de regler, der står i afsnit 3. |
| 14 | Datasættet indeholder afledte kolonner (summer og andele). | Motorerne skal selv beregne dem (R-B01). Testkunderne bruger dem kun som kontroltal. |

**Passer det til kontrakterne?** Ja, efter en kortlægning. Hver kolonne bliver til én oplysning med kilde, dato og status. "Modtaget/Hentet" bliver `documented`, "Oplyst" bliver `customer_stated`, og "Uoplyst/Afventer" bliver `missing` med `null`. En modstrid (K009) bliver `conflicting`. Felter uden angivet kilde er sat til `customer_stated`, så intet ser bedre dokumenteret ud, end det er.

## 2. Det mangler for at dække agenternes input

**Afgørende for alle agenter**
- **Mødeønske, mødedato og emne** (D-01, INV D01). Det findes ikke i datasættet, så alle fem mødeønsker er opfundet.
- **Partnerens oplysninger og adgangsgrundlag** (R-D06) hos gifte og samlevende.
- **Dokument-ID pr. dokument** og modtagelsestidspunkt.
- **Kreditoplysninger:** betalingsanmærkninger, overtræk, kassekreditter og kreditkort med rammer. Uden dem kan faresignaler (VM-C06/C10) ikke testes.

| Agent | Mangler i datasættet |
|---|---|
| Bolig | Ejendomsværdi, boligtype, lånetype, restløbetid, ydelse, bidragssats, udløb af afdragsfrihed, hele lånet eller kundens andel, långiver. **Ingen kunde har en bolighandel** (købsaftale, salg, provenu), så boligagentens kerne kan ikke testes. |
| Budget | Udgifter pr. post, øvrigt forbrug, SU og andre overførsler, børnebidrag, kendte fremtidige ændringer, mål og kundens ønskede reserve. |
| Investering | Formål og horisont, egnethed (viden og erfaring, tabsevne, bæredygtighedspræferencer), depottype (frit depot, aktiesparekonto, børneopsparing), anskaffelsessum til skat ved salg, omkostninger og KID. |
| Pension | Type pr. ordning, udbyder, arbejdsgiver eller privat, udbetalingsalder, prognose, dækninger (tab af erhvervsevne, død, kritisk sygdom), begunstigelse og folkepensionsalder. |
| Skat | Kommune- og kirkeskat, kapital- og aktieindkomst, fradrag, forskudsopgørelse 2027, ejendomsværdiskat, fuld eller begrænset skattepligt. |
| Kredit og familie | Ægtepagt og særeje, testamente, kaution, fælles hæftelse. |
| Produktforslagslaget | Kundens nuværende produkter i egen bank (kontotyper, kort, kreditrammer) og forsikringer. Datasættet kender kun beløb. |

**Huller i VIDENSMATRIX, som testkunderne dækker:** VM-C04 (TK-01), VM-C05 og VM-A05 (TK-02), VM-F01/F02 (TK-03, TK-05), VM-E07 (TK-05).
**Med TK-06 og TK-07 også:** bolighandel (VM-B03, B05, B06) og investering (VM-D02, D05, F02). **Stadig ikke dækket:** konvertering og byggeri (VM-B02, B07), faresignaler (VM-C06/C10), arv og begunstigelse (VM-E04, VM-G01; K019, der er enke, kunne bruges), forsikring (VM-H).

## 3. Kortlægningsregler (datasæt → oplysningskontrakt)

| Kolonnegruppe | Status | Kilde |
|---|---|---|
| Person, husstand, bolig, SU, bil, eksterne banker ("Oplyst"), realkredit | `customer_stated` | Kundeoplysning. Datasættet angiver ingen kilde. |
| Eksterne banker "Uoplyst" | `missing`, `null` | – |
| Legitimation "Modtaget", skatteerklæring "Besvaret", lønsedler, SKAT "Hentet" | `documented` | Dokument-ID `P-23:<kunde>:<dok>`, dokumentdato fra arket |
| Afventer/Uoplyst i samme grupper | `missing` | – |
| Indestående, opsparingskonti, depot og billån i egen bank, profil, samtykke, Letpension-status | `documented` | Banksystem, dato = opgørelsesdato |
| Pension "Oplyst" | `customer_stated` | Kundens pensionsoversigt, dato = "Pension opgjort" |
| Samba-opgave med flueben | `documented`, `received_at` = flueben-dato | Projektejeren har bekræftet, at et flueben betyder, at kunden har leveret (7/12) |
| Skattemæssigt hjemsted ≠ Danmark og danske SKAT-data eller lønsedler | `conflicting` | Begge kilder refereres (R-D04) |
| Selvstændig med bruttoløn 0 | `missing` | R-D03 |
| Afledte kolonner | Ikke kortlagt | Står i `not_mapped_columns` som kontroltal |

**Opfundne felter** har `/OPF/` i `info_id`, kilden siger "[OPFUNDET]", og de står i `invented_fields` med begrundelse. Mødeønsker er også mærket [OPFUNDET] i `meeting`. I TK-06 og TK-07 er alle felter opfundet; opfundne dokumenter har dokument-ID med `OPF:`, og værdipapirerne er fiktive (ID `XF-…`).

## 4. De fem testkunder

| ID | Række | Situation (mødeønske opfundet) | Tester |
|---|---|---|---|
| TK-01 | K001 | Studerende, 22 år, ønsker kassekredit på 10.000 kr. Rådighedsbeløb 3.444 kr./md. | Budget, kredit, T-C02, VM-C 1.1.8 |
| TK-02 | K007 | Fraskilt, 36 år, vil samle gæld. Billån med tidligere ægtefælle, legitimation mangler. | Fælles hæftelse (T-C05), kundekendskab, ukendt gæld |
| TK-03 | K009 | Gift, 40 år, spørger om aktiesparekonto og rentebinding. Skattemæssigt hjemsted Sverige. | Modstrid, skattepligt, variabel rente (T-C08) |
| TK-04 | K010 | Selvstændig, 42 år, afdragsfrihed udløber. 51 % af depotet i én aktie. | Ydelse efter afdragsfrihed, R-D03, samleverindkomst (T-C01), profilafvigelse |
| TK-05 | K017 | 61 år på nedsat tid, overvejer pension. 100 % aktier mod profil Middel. | Pension, profilafvigelse, 7-årsgrænsen (T-F01) |
| TK-06 | Opfundet | Par køber hus før salg af lejlighed. Betinget salgsaftale, fortrydelsesfrist 11/12, deponering 212.500 kr. 18/12, 31 dages overlap, seks manglende dokumenter. | Boligagentens kerne: provenustatus (A-024/A-025), stresstest (A-020), frist med og uden dokumenteret start (L-001, R-K05), dobbelt boligøkonomi (A-021), overlevering til budget |
| TK-07 | Opfundet | 57-årig med frit depot på 1,85 mio. kr. og aktiesparekonto. 78,4 % aktier mod Moderat 40–60 %, 29,2 % i én aktie, gevinster og tab pr. position. | Investeringsagentens kerne: profilafvigelse (A-040, Q-32), koncentration, gevinst ved salg (T-F04), aktiesparekonto (T-F02), gammel egnethedstest (A-042), intet salgsråd (D-11) |

`expected_observations` er facit. Der er ingen menneskelig godkendelse; hver observation er i stedet kontrolleret blindt (afsnit 6). Ingen af dem er en kreditafgørelse eller en anbefaling.

## 5. Skattefelter (v0.3)

Tilføjet til alle syv efter skatteagentens feltliste (PR #1). Alle er opfundne (`/OPF/`) og kommer fra en opfundet forskudsopgørelse 2026, bankens systemer eller kundens oplysning.

| Begreb | TK-01 | TK-02 | TK-03 | TK-04 | TK-05 | TK-06 (a / b) | TK-07 |
|---|---|---|---|---|---|---|---|
| Kommuneskat / kirkeskat (%) | 24,6 / 0 | 25,3 / 0,83 | 24,9 / 0,65 | 25,6 / 0,9 | 26,1 / 1,0 | 24,4 / 0,7 og 0 | 25,0 / 0,8 |
| Arbejdsgiverbidrag, ratepension (kr./år) | 0 | 32.400 | 47.700 | 0 (privat 12.000) | 28.800 | 39.840 / 33.792 | 52.080 (privat 20.000) |
| Nettokapitalindkomst (kr./år) | −747 | −2.182 | −31.264 | −36.332 | −1.600 | −26.000 / −22.000 | +1.200 |
| Aktieindkomst 2026 hidtil (kr.) | 0 | 0 | 4.800 | 0 | 0 | 0 | 35.000 |
| Aldersopsparing 2026 / inden for 7 år | 0 / nej | 0 / nej | 0 / nej | 0 / nej | 30.000 / ja (grænsetilfælde: 68 − 61 = 7) | 0 / nej | 0 / nej |
| Særligt | – | Børneopsparing | Ægtefælles kapitalindkomst +14.000 og aktieindkomst 20.000 (samtykke opfundet) | Børneopsparing | Folkepensionsalder 68 (kundeoplyst) | Planlagt gave 2 × 80.600 kr. fra forældre; børneopsparing | Løn 744.000 kr. (over mellemskattegrænsen), planlagt gevinst 570.000 kr., ASK (primo 98.000, indskud i år 10.000) |

TK-01 til TK-06 har ingen aktiesparekonto; TK-07 har.

Forventede skatteobservationer (`agent: "tax"`, med kort-ID) er skrevet ind fra skatteagent v0.1 (PR #1, commit 643152a). Se afsnit 6 for kontrollen.

## 6. Blind kontrol af facit (7/12 2026)

Hver forventet observation har feltet `verification` med status, note og dato. Kontrollen er lavet uden at bruge agentens kode: alle tal er regnet igen fra testkundens data, og satser og regler er slået op i primærkilder (Skatteministeriets satsoversigter S-01, S-02, S-03, S-08, Den juridiske vejledning S-11, S-19, S-20, S-24 og lov 1123/2015).

| Status | Antal | Betydning |
|---|---|---|
| `verified` | 28 | Tallet er regnet igen, og reglen er bekræftet i primærkilde, i projektets egne kontraktregler eller i en navngiven antagelse |
| `verified_numbers_rule_secondary` | 13 | Tallet er regnet igen, men reglen står kun i et vidensmodul (gengivet, ikke læst ordret) eller i et LSB-referat (A-020–A-027) |
| `uncertain` | 8 | Noget kunne ikke verificeres. Det står i noten |

**Rettet efter kontrollen** (skatteagenten rettet i commit a28571f):
- TK-07 OPT-01: ratepensionsloftet tæller arbejdsgiverbidraget efter AM-bidrag (S-24). Ingen overskridelse; 786 kr. rum. PI 664.480 kr., 23.280 kr. over mellemskattegrænsen.
- Rentefradrag: nedslaget på 8 % regnes af negativ nettokapitalindkomst (S-02). TK-04 er 12.932 kr. (før 13.052), TK-03 er 9.471 kr. (før 10.623).

**Usikre punkter:**
- Ægtepar og nedslag (TK-03, TK-06 OPT-05): at nedslaget regnes af parrets samlede nettokapitalindkomst, er ikke bekræftet i primærkilde. TK-06 er nu 8.606 + 7.128 = 15.734 kr. for parret (agent rettet i commit 06da2b9). Reglen om, at den ene ægtefælles positive kapitalindkomst mindsker grundlaget (TK-03), er udledt af PSL § 11 [verificeres].
- Folkepensionsalder 68 for TK-05 er opfundet og ikke kontrolleret mod loven.
- Demorammerne for profil (TK-03, TK-04, TK-05) har intet A-nummer (Q-53).
- Hvidvask og solidarisk hæftelse (TK-02) hviler på gengivelser og udledning.
