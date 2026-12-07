# Designresearch

Version 0.1 · 7. december 2026 · udkast

Dette dokument samler den viden, designet bygger på, og hvad der konkret er taget med. Kilderne er etablerede, offentligt tilgængelige designsystemer og forskningsområder. De er gengivet fra eksisterende viden og ikke genlæst den 7/12; links er til de offentlige hovedsider. Ingen løsning er kopieret.

## 1. Rådgiverens situation (udgangspunkt)

Rådgiveren har flere møder samme dag og bliver afbrudt. Forberedelsen sker i korte ryk, ofte få minutter før mødet. Det giver tre krav, som går igen i alle beslutninger:

1. **Genoptagelse efter afbrydelse.** Skærmen skal vise, hvor man var (forberedelsesstatus, kort taget med eller fravalgt), ikke kræve, at man husker det.
2. **Skelnen mellem «skal» og «kan».** En lovpligtig kreditvurdering og en skattefordel må ikke se lige vigtige ud.
3. **Tillid uden blind tillid.** Rådgiveren skal kunne se, hvad der er dokumenteret, beregnet, antaget og mangler, før noget siges til kunden.

## 2. Kognition og perception

| Område | Kerne | Brugt i Samba |
|---|---|---|
| Cognitive Load Theory (Sweller) | Arbejdshukommelsen er lille; ekstern belastning fra layout og støj skal ned, så kapaciteten går til fagligheden. | Ét fast kortskelet, så rådgiveren ikke skal lære hvert kort at kende. Begrundelser foldes ind bag «Se hvorfor». |
| Gestalt (nærhed, lighed, fælles område) | Det, der står tæt og ligner hinanden, opfattes som samme gruppe. | Sektioner som afgrænsede grupper; samme ikon og farve pr. opmærksomhedsklasse i alle retninger. |
| Preattentive attributter (Treisman, Healey) | Farve, form, position og størrelse opfattes på under 250 ms, men kun hvis få ting skiller sig ud. | Kun «Håndtér først» får farvet kant og tonet mærke. Resten er neutrale med et lille farvet ikon. |
| F- og Z-mønster (NN/g) | Skærmlæsning starter øverst til venstre og scanner venstre kant. | Opmærksomhedsklasse i fast venstre kolonne (A), mødeønsket øverst til venstre (alle tre). |
| Hick's Law | Valgtid stiger med antallet af valg. | Højst fire visninger i A, ingen faner i B, ét valg ad gangen i C. |
| Fitts's Law | Små og fjerne mål er langsomme. | Hele rækken/flisen er klikbar; «Se hvorfor» står samme sted på hvert kort. |
| Recognition over recall | Vis muligheder, kræv ikke hukommelse. | Spørgsmål til kunden samlet og kan kopieres; tastaturgenveje står på skærmen (A, B). |
| Signal/støj | Alt, der ikke bærer information, konkurrerer med det, der gør. | Ingen gradienter, illustrationer eller dekorative grafer; hver graf besvarer ét spørgsmål. |

## 3. Beslutningsstøtte og menneske–AI

| Område | Kerne | Brugt i Samba |
|---|---|---|
| Decision Support Systems | Systemet forbereder beslutningen; mennesket træffer den. | Ingen kort siger «sælg» eller «bevilg». Produktforslag står adskilt med status og betingelser. |
| Human-AI Interaction (Amershi m.fl. 2019, Microsoft HAX) | Gør klart, hvad systemet kan, og hvor godt; vis hvorfor; gør det let at rette. | Oprindelsesmærke (agent, motor, facit-udkast), belæg i tre trin, blind kontrol pr. kort. |
| Explainable AI | Forklaringer skal være lokale (dette kort), kontrastive og på brugerens sprog. | «Se hvorfor» svarer i fast rækkefølge: hvorfor vises det, frist, beregning, datagrundlag, antagelser, mangler, hvorfor i denne sektion. |
| Automation bias (Parasuraman & Manzey) | Brugere overtager forslag ukritisk, især under tidspres. | Usikkerhed vises i selve kortet (belæg, «afgørende mangel»), ikke kun i detaljen. Betingede kort er ikke farvet som sikre. |
| Alert fatigue (klinisk beslutningsstøtte) | For mange advarsler gør, at alle ignoreres. | Kritisk rød bruges kun til agentens kritiske flag (én i hele datasættet). Lovkrav er violet og rolige, ikke alarm. |
| Falsk præcision | Decimaltal og point skaber autoritet, data ikke bærer. | Ingen score. Motorens 28-cifrede decimaler vises med én decimal. Spænd vises som spænd. |

## 4. Forbilleder (principper, ikke udseende)

| Kilde | Princip vi har brugt | Hvad vi bevidst ikke har brugt |
|---|---|---|
| IBM Carbon (carbondesignsystem.com) | Token-baseret system, 4/8 px-grid, tydelige fokusstilstande, datatabeller med tæthed som valg. | Carbons visuelle sprog og farver. |
| SAP Fiori (experience.sap.com/fiori-design-web) | «Object page»: et objekt (kunden) med sektioner og nøgletal i hovedet; semantiske statusfarver altid med ikon og tekst. | Fioris tunge skaller og menuer. |
| Microsoft Fluent 2 (fluent2.microsoft.design) | Rolig typografi, få niveauer af elevation, motion der forklarer tilstandsskift. | Acryl/akryl og glas-effekter. |
| Nielsen Norman Group (nngroup.com) | Progressive disclosure, F-mønster, dashboards der besvarer spørgsmål, tomme tilstande der forklarer. | – |
| Linear | Tastatur først, liste og detalje side om side, lav visuel støj, hurtig respons. | Mørkt tema og produktspecifikke mønstre. |
| Stripe Dashboard | Tal med tabulære cifre, tydelig skelnen mellem beløb og metadata, rolige tabeller. | Marketingagtig farvebrug. |
| Bloomberg Terminal | Informationstæthed er en styrke for eksperter, hvis struktur og placering er stabil. | Terminalens æstetik og sorte baggrund. |
| Rådgivningsplatforme (fx Salesforce Financial Services Cloud, Avaloq-klientportaler) | Kundens husstand og økonomi som samlet billede (C). | CRM-tæthed med felter uden prioritet. |

## 5. Tilgængelighed (WCAG 2.2 AA)

Kriterier, der har formet designet: 1.4.1 farve som eneste bærer (ikon + tekst på alle klasser), 1.4.3/1.4.11 kontrast (alle tekstfarver ≥ 4,5:1, kontrolleret), 2.1.1 tastatur (alle funktioner), 2.4.7 og 2.4.11 synligt fokus, der ikke dækkes, 2.5.3 label i navn (rettet efter axe-fund i C), 2.5.8 målstørrelse (mindst 24 px), 2.3.3 bevægelse fra interaktion (prefers-reduced-motion).

## 6. Arbejdsredskaber under tidspres

Fra human factors og kontrolrumsdesign: stabil placering (ting flytter sig ikke mellem kunder), «overview first, details on demand» (Shneiderman), tydelig systemstatus og genoptagelse efter afbrydelse. Det er grunden til, at alle tre retninger har samme statuslinje øverst (mødeønske, møde, forberedelse, datagrundlag, håndtér først) i hver deres form.

## 7. Værktøjer brugt i arbejdet

Playwright (Chromium) til screenshots og tests, axe-core til tilgængelighed, Vitest til datalaget. Designskills til kritik og tilgængelighedsgennemgang blev ikke kaldt; den visuelle gennemgang er lavet direkte på screenshots (VISUAL-QA.md).
