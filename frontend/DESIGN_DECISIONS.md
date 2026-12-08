# DESIGN_DECISIONS – Samba Rådgivning

**Status:** log over frontendbeslutninger. Nye funktioner tilpasses frameworket; den overordnede retning (DD-01–DD-03) ændres kun af projektejeren.

## Trufne
| ID | Dato | Beslutning | Begrundelse |
|---|---|---|---|
| DD-01 | 7/12 2026 | Retningen skifter fra dashboard (PR #5, retning A/B/C) til en Samba-tro tosporet arbejdsflade. Tidligere prototyper (PR #3, PR #5) bevares urørt. | Brugerens krav 7/12: for mange bokse og signaler; Samba skal udvides, ikke redesignes. |
| DD-02 | 7/12 | To områder: Samba til venstre, assistent til højre. Se hvorfor, svar og mødemateriale erstatter indhold i stedet for at åbne en tredje kolonne. | Brugerens krav. |
| DD-03 | 7/12 | Farver aflæses fra Samba; kun to faglige farver (lovkrav/frist rød, afgørende mangel brun). | UX P6. |
| DD-04 | 7/12 | Ny app i `frontend/app` med samme stak som PR #5 (React 19, TypeScript, Vite, Vitest, Playwright), ingen UI-bibliotek, ingen ikonpakke. | Undersøgt eksisterende kode; samme stak sparer læring; færre afhængigheder. |
| DD-05 | 7/12 | Lato bundlet lokalt (`@fontsource/lato`). | Skærmbilledets skrift ligner Lato; ingen netværk i banken. Skal bekræftes (DD-O1). |
| DD-06 | 7/12 | Sektioner og rækkefølge fra prioriteringsmotoren vises uændret; frontend tilføjer ingen prioritering. | Adskil præsentation og forretningslogik. |
| DD-07 | 7/12 | Forvalg (`default_selected`) vises afkrydset; mødematerialet viser "Forvalgt af assistenten" / "Valgt af dig". | Brugerens beslutning 7/12 ("AI first"; rådgiverens til-/fravalg er kontrollen). |
| DD-08 | 7/12 | Produktforslag til samme behov samles i én linje "Produktmuligheder: …". | Færre bokse (TK-01 havde 4 næsten ens). |
| DD-09 | 7/12 | Tidsfrister uden lovkrav (fx skattemæssig årsskiftefrist) vises nedtonet "Inden 31. dec.", ikke rødt. | Rød er forbeholdt lovkrav og frister med retsvirkning. |
| DD-10 | 7/12 | Maks. 5 punkter pr. sektion før "Vis n mere"; obligatoriske altid synlige. | AK-02 og AK-07. |
| DD-11 | 7/12 | Nye punkter fra assistenten tilføjes listen efter rådgiverens godkendelse, men afkrydses ikke automatisk. | Afkrydsning er rådgiverens eget valg (AK-08). |
| DD-12 | 7/12 | Assistentens svar dannes i backend (Python) med de eksisterende agenter; frontendens simulering slår forudberegnede svar op. Samme hensigtskatalog i begge, paritetstestet. | Kravet om at genbruge agenter og validerede beregninger; robust demo uden netværk. |
| DD-13 | 7/12 | Fiktive visningsnavne og sagsemner til TK-01–07 (fx "Hanne Testrup"), mærket "fiktiv" i kundenummeret. | Samba viser navn og nummer; ingen rigtige data må bruges. |
| DD-15 | 7/12 | **Variant B (samlet observationsliste) er standard.** A og C bevares kun i prototypevisningen til sammenligning; ny funktionalitet bygges til B. | Projektejerens valg 7/12 kl. 21.35. Skal stadig bekræftes ved brugertest (FRONTEND_ACCEPTANCE). |
| DD-16 | 7/12 | **Mødehistorik:** påmindelse om seneste møde som én nedtonet linje under mødeønsket; nedtonede/løftede punkter får én nedtonet linje; historikken åbnes i stedet for listen. Ingen ny farve, boks eller badge. Rækkefølgen kommer fortsat uændret fra motoren (A-055). | Brugerens ønske 7/12 om at blive mindet om møder inden for 3 måneder og om uløste opgaver; UX P2, P5, P6. |
| DD-17 | 7/12 | **Dispositionens udfald og hybrid intelligens:** listen grupperes efter motorens udfald (Prioritér til mødet · Medtag, hvis … · Udeladt fra overblikket, foldet sammen). Hvert punkt har en lille udfaldsvælger og ↑/↓. Rådgiverens ændringer markeres "Ændret af dig (motoren: …)" og logges; "Godkend mødeplan" over listen. En ændring efter godkendelse kræver ny godkendelse. Mødematerialet viser godkendelsen og loggen. | Dispositionens pkt. 3: motoren foreslår, rådgiveren godkender eller ændrer, før planen bruges (Sherson 2026). |
| DD-14 | 7/12 | Hjælpetekst bruger #6f6f6f i assistenten; Sambas #777 bevares i Sambas egen opgaveliste. | #777 giver 4,47:1 (under AA). |
| DD-18 | 8/12 | **Samlet opstilling og overskrifter, der kan foldes ud.** Mødeforberedelsen står i sagens indholdsfelt til højre for Advisor/Sag II-boksene (samme top, sticky, ingen vandret rulning ved 1366 px) i stedet for en egen kolonne. Variant B viser kun overskrift og højst fire korte mærker (Afgørende mangel, Betinget, Oplysningspligt, Drøftet for nylig); observation, mangel, oplysningspligt og historik foldes ud pr. punkt eller med "Fold alle ud". Den tidligere egen kolonne kan vælges i prototypen (`l=kolonne`). | Brugerens ønske 8/12: udnyt den tomme plads centralt, og færre informationer pr. punkt. UX P1, P2, AK-01. |
| DD-19 | 8/12 | **Assistenten svarer på kundens historik** ("Hvad talte vi om sidst?", "Er der uløste opgaver?"). Svaret bygges af reglerne fra mødehistorikken (A-055): seneste møde, uløste opgaver, nedtonede punkter og ældre møder; sprogmodellen formulerer kun sammenfatningen. | Brugerens ønske 8/12. Historikken er opfundet til demo [verificeres af Compliance]. |
| DD-20 | 8/12 | **Potentiel indtjening synlig:** punkter med en forretningsmulighed (A-058) får mærket "Potentiel indtjening" (Samba-teal, fed), antallet står i listens kolonnehoved, og det udfoldede punkt siger "Potentiel indtjening for banken: …". Intet kronebeløb, før banken leverer indtjeningssatser [LSB leverer]. Mærket flytter ikke punktet op (F-036). | Brugerens ønske 8/12 om at synliggøre indtjeningen for banken. |
| DD-21 | 8/12 | **Nøgletal til mødet (A-059):** i Samba-sagen til højre for "Opgaver til …" (flyttet fra panelet 8/12 efter brugerens ønske; stables under opgaverne på smalle skærme) vises op til 6 nøgletal som rolige fliser (værdi, kilde, dato; procent/andel med en tynd bjælke), foreslået ud fra mødeønskets emner og mødeplanen. "Alle nøgletal" åbner en søgbar liste i mødeforberedelsens panel, hvor rådgiveren tager nøgletal med; de valgte står også i mødematerialet. Manglende oplysning vises som "Mangler" i mangelfarven; tal, der ikke findes i testdata, opfindes ikke. | Brugerens ønske 8/12: slippe for at skifte mellem Salgsoverblik og mødeforberedelse. |
| DD-24 | 8/12 | **Mødeafhængige nøgletal, videreudviklet:** (1) aktieandel og profil vises på én vandret skala med profilens ramme og afvigelsen, når motoren har beregnet afvigelsen; rammen mærkes "antaget (A-040/A-052)". Uden beregnet afvigelse vises tallene hver for sig uden konklusion. (2) Rådgiveren kan fastgøre nøgletal; de vises på alle sager oven i mødets forslag (gemmes i browseren) og kan fjernes fra en enkelt sag. (3) Kilde og dato står én gang under fliserne, når de er ens, ellers ved tallet; klik på et tal viser kilde, beregning og hvorfor det står der. (4) KREN og HRG står adskilt som én diskret linje "Internt forretningsperspektiv" og i mødematerialet under en egen overskrift. | UX-overdragelse 8/12 (pkt. 3, Noegletal.md). Rammen hentes i backend (`noegletal.py` 0.2.0) fra den antagelse, motoren selv brugte. |

## Åbne (kræver projektejer, LSB eller brugertest)
| ID | Spørgsmål | Anbefaling |
|---|---|---|
| DD-O1 | Bekræft Sambas farver og skrift mod Sambas stylesheet. | Hent CSS-variabler fra Samba-teamet. |
| DD-O3 | Skal forvalg være afkrydset (DD-07) eller kun foreslået? | Behold afkrydset, men test om rådgivere forstår forskellen på forvalg og eget valg. |
| DD-O4 | Hvor gemmes valg, vurdering og færdigbehandling i Samba (sag, aktivitet, audit-log)? | På sagen med tidsstempel og bruger (dokumentationspligt). |
| DD-O5 | Skal "Fagligt vurderet" kræve kommentar eller fire-øjne? | Afklar med compliance. |
| DD-O6 | Hvilken sprogmodel, hvor hostes den, og hvilke hensigter godkendes? | Se LLM_ORCHESTRATION §7. |
| DD-O7 | Må tilføjede punkter fra assistenten gemmes som en del af sagens dokumentation? | Ja, med oprindelse "assistent" og rådgiverens godkendelse. |
| DD-O8 | Panelbredde 380–460 px: nok ved 1366 px? | Ja i test; bekræft ved brugertest med rigtige skærme og zoom. |
