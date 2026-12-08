# UX_PRINCIPLES – Samba Rådgivning

**Status:** gældende ramme for al frontendudvikling (v1.0, 7/12 2026). Ændres kun ved en registreret beslutning i `DESIGN_DECISIONS.md`.

Målet er ikke mest mulig funktionalitet på én skærm. Målet er at gøre rådgiverens arbejdsdag lettere.

## P1 Udvid Samba, redesign det ikke
Rådgiveren skal genkende Samba uden at lære et nyt system. Farver, typografi, faner, knapper, sagsoplysninger, Advisor/Sag II, kundeopgaver og den luftige, enkle opbygning bevares. Nyt indhold bruger Sambas eksisterende formsprog (grå paneler, versal-knapbjælker, teal feltlabels, røde primærhandlinger). Nye mønstre indføres kun, når Samba ikke har et.

## P2 To områder, ikke tre
Arbejdsfladen har præcis to områder: venstre = eksisterende Samba, højre = rådgivningsassistenten. Detaljer ("Se hvorfor"), svar og mødemateriale åbnes *i stedet for* noget, ikke *ved siden af*. Ingen permanent tredje kolonne, ingen permanent chat.

## P3 Mødeønsket først
Kundens mødeønske står øverst i assistenten med kundens egne ord. Alt andet læses i forhold til det.

## P4 Prioritér, vis mindre
Listen viser prioriteringsmotorens rækkefølge uden at omfortolke den. De fem første punkter pr. sektion vises; resten bag "Vis n mere". Lovkrav, frister, kritiske forhold, afgørende mangler og egne tilføjelser vises altid (P7).

## P5 Ingen unødig gentagelse
Samme oplysning står ét sted. Afsnit uden indhold udelades. Valgte punkter gentages ikke permanent på forberedelsessiden; de ligger i mødematerialet. Produktalternativer til samme behov samles i én linje.

## P6 Farve kun med faglig betydning
Neutral er standard. Rød (`--s-legal`) betyder lovkrav, frist eller forhold, der skal håndteres. Brun (`--s-gap`) betyder afgørende mangel eller utilstrækkeligt datagrundlag. Teal er Sambas handlingsfarve (afkrydsning, knapper). Ingen dekorative ikoner, badges, agentnavne, scorer eller tekniske id'er i listen.

## P7 Det obligatoriske kan ikke overses
Lovkrav og afgørende mangler er synlige i lukket tilstand (markør + én linje), kan ikke skjules af "Vis mere" eller fold-ud, og står i mødematerialets "Skal indhentes".

## P8 Fagligheden er ét klik væk
"Se hvorfor" viser begrundelse, kundeoplysninger med status, mangler, beregninger, datakvalitet, kilder/lovgrundlag og spørgsmål. Ingen tal uden kilde.

## P9 Rådgiveren er den menneskelige kontrol
Assistenten foreslår; rådgiveren vælger. Afkrydsning, faglig vurdering og færdigbehandling er tre adskilte handlinger og tilstande. Intet vises for kunden automatisk.

## P10 Ærlig om det usikre
Antaget, kundeoplyst og manglende skelnes overalt. Simulering er tydeligt markeret. Systemet giver ingen købs-/salgsanbefaling (D-11) og ingen kreditafgørelse (R-L04).

## P11 Kun PC
Desktop 1366–1920 px bredde. Mobil er ikke en del af opgaven.
