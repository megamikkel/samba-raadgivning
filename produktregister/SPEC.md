# Bankproduktagent · spec v0.1 (7/12 2026)

Status: **implementeret prototype, ikke fagligt godkendt.** Modenhed 4 (STATUS-skalaen): kode og tests, ingen godkendelse fra LSB.

## Mandat

Bankproduktagenten ejer ét versioneret produktregister (ARCHITECTURE: "Ét versioneret produktregister ejet af bankproduktagent/produktfunktion") og danner produktforslag i lag 2 (D-27) for kategorierne konti og opsparing, lån og kredit (ikke bolig), forsikring og betaling og service.

Agenten må:
- slå kildebelagte vilkår, priser, gebyrer og renter op for andre agenter (`ProductRegister.fee/rate/facts`),
- beregne årlig indlånsrente efter rentetrin, forretningsomfang og fritagelse for konto- og kortgebyr,
- foreslå produkter til et **registreret behov** (handover `need`) med status `ready`, `conditional` eller `insufficient_data`.

Agenten må ikke:
- opfinde behov eller foreslå produkter uden `need` (P-22 §1),
- rangere, score eller prioritere (D-03); alle forslag til samme behov er indbyrdes `alternative`,
- træffe kreditafgørelse (R-L04) eller gøre kredit betinget af en forsikring (kombinationssalg, VM-C 2.6),
- bruge en pris, der ikke står i registret, eller et register, der er for gammelt (se Aktualitet).

## Input
- `need` efter handover.schema v2.0.
- `need_type`: nøgle i `produktregister.json/need_types` (fx `credit.liquidity_buffer`, `card.travel`). Behovskontrakten har intet typefelt endnu, så kalderen angiver typen (se OPEN_QUESTIONS).
- Oplysningsposter (information.schema). Agenten bruger `person.birth_year`, `person.union_member`, `income.employment_type` og den post, som `need.amount_ref` peger på.
- Mødedato (alder og aktualitet regnes på mødedatoen).

## Output
- Produktforslagskort efter card.schema v2.0 med `product_id`, `product_register_version`, kilder som `evidence_refs`, `missing_fields`, `conditions`, `alternatives_or_conflicts` og `notes_for_adviser` (registrets uoverensstemmelser og ukendte felter).
- Screeningslog: hvert kandidatprodukt som `proposed` eller `excluded` med begrundelse.

## Statusregler
| Situation | Status |
|---|---|
| Behovet er `unresolved` | `insufficient_data` |
| Egnethed ukendt (fx medlemskab, alder på grænsen), behovet `conditional`, prisen forældet eller renten ukendt | `conditional` |
| Alt kendt og behovet `sufficient` | `ready` |
| Egnethed afkræftet eller produktet nyetableres ikke | Intet kort; står i screeningsloggen |

Alder kendes kun som fødselsår, så alderen er én af to værdier. Ligger grænsen imellem, er egnetheden ukendt (`person.birth_date` mangler), ikke gættet.

## Aktualitet
Et prisfakta får status `outdated`, hvis opslagsdatoen ligger før prislistens "gældende fra", eller mere end `max_age_days` (30) efter hentedatoen. Forslag med forældede priser bliver højst `conditional` med betingelsen "kontrollér mod aktuel prisliste". 30 dage er et forslag og har endnu intet A-nummer.

## Kilder
Gebyrlisten (gældende fra 1/12 2026), rentelisten (gældende fra 21/10 2026), prissiden for kort og konti og 40 produktsider på lsb.dk, alle hentet 7/12 2026 med Claude in Chrome. Uddrag i `kilder/`. Registreret i SOURCES §8.

## Kendte huller og uoverensstemmelser (udvalg)
- Renter mangler for Mastercard Guld og Platin, campingvogns- og motorcykellån; præmier mangler for alle forsikringer.
- Lån til elbil: produktsiderne kræver medlemskab, men rentelisten har også ikke-medlemssatser.
- Dankort- og Visa/Dankort-siderne nævner 2,50 kr. for hævning i KONTANTENS automater aften/weekend; det står ikke i gebyrlisten.
- Opsparingskonto MedlemsKunde: det fremgår ikke, om 0,50 % over 500.000 kr. gælder hele saldoen.
- Budgetkonto-siden henviser til LSBprivat®, som rentelisten mærker "nyetableres ikke".
- Sundhedsforsikring (PFA) og Helbredsforsikring (Letpension) kan være samme produkt.
- Tab af erhvervsevne og børneforsikring giver skattefradrag og er sandsynligvis knyttet til pensionsordninger (P-21's afgrænsningsnote).
- Navne er afstemt med lsb.dk, ikke med bankens interne katalog (Q-43).
