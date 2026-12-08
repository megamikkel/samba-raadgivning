# Samba Rådgivning · mødeforberedelse

**Kør hele kæden:** `python -m samba_pipeline` → `output/TK-xx.json` (Cue Cards i tre sektioner). Se [PIPELINE.md](PIPELINE.md) for kæden, prioriteringen og outputformatet.

## Beregningsmotorer (fase 2)

Deterministiske motorer. Sprogmodellen må kun skrive forklaringen, aldrig tallene (R-B01). Kun fiktive data (A-001).

| Modul | Indhold |
|---|---|
| `samba_motor/core.py` | Parametre fra `parametre/parametre.json` (A-numre i ASSUMPTIONS.md) og resultattype, der kan skrives som beregningspost (fase1-kontrakten) |
| `samba_motor/kalender.py` | Fristkalender med danske helligdage og grundlovsdag |
| `samba_motor/investering.py` | Look-through-aktieandel, interval, profilafvigelse, salgsscenarie |
| `samba_motor/budget.py` | Faktisk rådighedsbeløb, opsparingsrum, betalingskalender, loft, tidligste betalingsmåned |
| `samba_motor/pension.py` | Månedlig husstandstidslinje med reserve |
| `samba_motor/realkredit.py` | Standardydelse, tillægslån og omlægning (A-048, A-051) |
| `samba_motor/kredit.py` | Kreditmæssigt rådighedsbeløb, gældsfaktor, formue (A-026, A-028) |
| `samba_motor/bolig.py` | Provenu, stresstest, provenustatus (D-15), byggebuffer, byggesagkyndig, betalingsscenarier |


## Bankproduktagent (`samba_produkt/`, `produktregister/`)

| Fil | Indhold |
|---|---|
| `produktregister/produktregister.json` | Versioneret produktregister: P-21's produkter med fælles `product_id`, renter, gebyrer, vilkår, egnethed, ukendte felter og uoverensstemmelser. Hvert tal har en kilde (URL, hentedato, gældende fra). |
| `produktregister/product_register.schema.json` | Skema for registret. Ukendt = `null` med status `unknown`, aldrig 0. |
| `produktregister/kilder/` | Tekstuddrag af gebyrlisten, rentelisten og prisside for kort og konti, hentet 7/12 2026. |
| `produktregister/SPEC.md` | Agentens mandat, input, output, regler og kendte huller. |
| `samba_produkt/register.py` | Indlæsning og integritetskontrol, kildebelagte opslag med aktualitetskontrol, årlig indlånsrente efter rentetrin, forretningsomfang og gebyrfritagelse. |
| `samba_produkt/agent.py` | `propose(need, need_type, information, register, ...)`: produktforslagskort (kontrakt v2) til et registreret behov, med screeningslog. |

Kør testene fra roden: `python3 -m pytest -q -p no:cacheprovider tests`
Validér kontrakteksemplerne: `python3 -I kontrakter/valider.py kontrakter`

`kontrakter/` er fase 1-kontrakterne (godkendt, D-29). Styringsfilerne (DECISIONS, ASSUMPTIONS m.fl.) ligger i projektmappen `samba/`. Parametrene i `parametre/parametre.json` skal svare til ASSUMPTIONS.md.

Regler: ukendt input giver status `unknown` og værdien `None`, aldrig 0. Bankparametre står aldrig i koden.
