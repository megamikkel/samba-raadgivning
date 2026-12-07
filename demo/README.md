# Demo: Cue Cards i sagsbilledet (9/12 2026)

En enkel webapp til præsentationen for bankens ledelse, der viser mødeforberedelseskort for de fiktive testkunder TK-01 til TK-07 i en neutral efterligning af Samba-sagsbilledet (ARCHITECTURE §13, D-32). Ingen bankens logo, navne eller kundenumre.

**Åbn:** `demo/dist/index.html` direkte i en browser. Siden har alle data indlejret og kræver ingen server.

## Hvad er beregnet, og hvad er forhåndsskrevet

Fanen "Cue Cards" åbner med "Mødet på ét blik". Fanen "Bag kortene" viser kæden fra oplysninger til kort, og "Se hvorfor" på hvert kort viser beregning, kilder, antagelser, mangler, sektionsbegrundelse og agentens rå kortkontrakt.

Hvert kort har et mærke:

| Mærke | Betyder |
|---|---|
| Agent-output | Kortet er skrevet af en agent: skatteagent v0.1 (`samba_agenter/skatteagent.py`) eller bankproduktagenten (`samba_produkt/agent.py`). Behovene, bankproduktagenten får, er forhåndsskrevet i `byg_demo.py` (`NEEDS`), fordi fagagenterne endnu ikke afleverer behov. |
| Beregnet af motor | Tallene kommer fra `samba_motor` (budget, investering, realkredit, bolig, kalender). Kortteksten er en demo-skabelon i `byg_demo.py`. |
| Forhåndsskrevet facit-udkast | Kortet er testkundens `expected_observations` (Claudes facit-udkast, ikke godkendt). Ingen beregning. |

Sektionerne (Håndtér først, Prioriterede forslag, Kræver afklaring) sættes af en demo-regel i `sektion()`, ikke af prioriteringsmotoren, som ikke er bygget. Der er ingen score. Forretningsværdi vises separat og er "ukendt", indtil banken leverer økonomidata (P-22 §5). Opgavelistens flueben er udledt af testkundens oplysninger.

Antagelser vises med status (fx "afventer bankgodkendelse"). Profilrammen for Lav/Middel/Høj er profilkontrollens demoramme (foreslået A-052, Q-53); Moderat bruger A-040.

## Byg igen

Generatoren skal bruge motorerne fra `main` samt grenene med tillægsantagelser, skatteagent og bankproduktagent. Indtil de er merget, flettes de lokalt i en separat checkout (pushes ikke):

```
git worktree add ../integ origin/main && cd ../integ
git merge origin/fase2-antagelser origin/claude/project-thread-jpq0i4 origin/claude/project-thread-yvpcdt
cd -
python3 -I demo/byg_demo.py --motor ../integ --testkunder <projektmappe>/samba/testkunder --ud demo/dist
```

Sidens fod viser byggetidspunkt og motor-commit.
