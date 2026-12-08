# Samba Rådgivning · frontend og designsystem (v0.1, udkast)

Tre fungerende designretninger for fanen **Mødeforberedelse** i Samba-sagsbilledet (D-32, ARCHITECTURE §13), bygget på samme datalag, samme fiktive testkunder (TK-01 til TK-07) og samme komponentbibliotek. Den endelige retning vælges af projektejeren efter gennemgang.

| Mappe / fil | Indhold |
|---|---|
| `app/` | React + TypeScript + Vite. Datalag, designsystem, komponenter, retning A, B og C, designvælger og komponentbibliotek. Se `app/README.md`. |
| `screenshots/` | 34 skærmbilleder: tre retninger i fem opløsninger (TK-06), tre kunder pr. retning ved 1440 × 900, «Se hvorfor» og 1024 × 768. |
| `DESIGN-RESEARCH.md` | Den viden og de forbilleder, designet bygger på, og hvad der er brugt fra hvert. |
| `DESIGN-PRINCIPLES.md` | Ti principper med begrundelse. |
| `DESIGN-SYSTEM.md` | Tokens, farver, typografi, spacing, prioritetsmarkering, motion. |
| `INFORMATION-ARCHITECTURE.md` | Informationsniveauer, og hvordan hver retning realiserer dem. |
| `COMPONENT-REGISTRY.md` | Alle komponenter med formål, data, varianter og tilstande. |
| `FRONTEND-ARCHITECTURE.md` | Teknologivalg, lag, datakontrakt, integration og krav til backend. |
| `UX-TEST-REPORT.md` | Automatiserede tests og simulerede opgavetests. Ingen tests med mennesker endnu. |
| `VISUAL-QA.md` | Visuel gennemgang af screenshots, fund og rettelser i tre runder. |
| `DESIGN-COMPARISON.md` | Vurdering 1–10 på de ni kriterier og anbefaling. |

**Grænser, der gælder hele mappen:** Kun fiktive testkunder. Ingen kreditafgørelse eller anbefaling. Prioriteringsmotoren er ikke bygget, så ingen skærm viser en rådgivningsscore eller forretningsværdi; sektionerne kommer fra demo-reglen i datalaget (PR #3). Lån & Spars brandmanual er ikke tilgængelig, så farver og skrift er foreløbige. Ingen motor- eller agentkode er ændret.
