// Lån & Spars mødekoncept 2026 (brugerens valg 8/12: "Opbygning og overskrifter"). Kun slidenumre og overskrifter;
// bankens tekst, billeder og satser kopieres ikke. Samba danner de faste mødeslides og henviser til modulslides,
// som rådgiveren selv indsætter fra bankens deck.

import type { ObsItem } from './adapter'

export interface ConceptRef { no: number; name: string }

/** De faste slides, som Samba udfylder (konceptets "Skal altid bruges", slide 2–9). */
export const FIXED = {
  velkommen: { no: 2, name: 'Velkommen' },
  dagsorden: { no: 3, name: 'Dagsorden' },
  forventninger: { no: 4, name: 'Forventninger til mødet' },
  fremtid: { no: 7, name: 'Ønsker for fremtiden' },
  anbefaling: { no: 8, name: 'Optimering af økonomien – min personlige anbefaling' },
  afslutning: { no: 9, name: 'Afslutning af mødet' },
} satisfies Record<string, ConceptRef>

/** Faste slides uden kundedata: indsættes fra bankens deck. */
export const STANDARD: ConceptRef[] = [
  { no: 5, name: 'Lån & Spar – en del af noget særligt' },
  { no: 6, name: 'Lån & Spar bakker op om bæredygtig udvikling' },
]

const M = (no: number, name: string): ConceptRef => ({ no, name })
const MEDLEM = M(15, 'Medlemsfordele')
const EJERBOLIG = M(24, 'Lån til ejerbolig')
const BOLIGKOEB = M(25, 'Når man køber bolig sker denne del uden for banken')
const SALG = M(36, 'Salg af din bolig')
const OM_PENSION = M(37, 'Om pension')
const FORS_PENSION = M(39, 'Forsikring og pension')
const RAAD = M(40, 'Få råd til fremtiden – eller lev på minderne')
const INDTAEGT = M(41, 'Hvor kommer indtægten fra?')
const UDBETALING = M(42, 'Udbetaling af pension')
const AKTIV = M(44, 'Tag aktiv stilling')
const INVESTERING = M(47, 'Investering')
const RISIKO = M(49, 'Risikoprofil')
const FORMUEBALANCE = M(51, 'FormueBalance')
const BEVISER = M(53, 'Investeringsbeviser')
const ASK = M(55, 'Aktiesparekonto')

/** Kortkode (sidste led af card_id) → modulslides i mødekonceptet. */
const MODULES: [RegExp, ConceptRef[]][] = [
  [/^INV-ANDEL$/, [RISIKO]],
  [/^INV-KONC/, [BEVISER]],
  [/^INV-(EGNET|SALG)$/, [INVESTERING]],
  [/^L-004$/, [INVESTERING]],
  [/^INV-SAMLET$/, [FORMUEBALANCE]],
  [/^OPT-02$/, [ASK]],
  [/^OPT-07$/, [M(20, 'Børneprodukter')]],
  [/^OPT-0[19]$/, [RAAD]],
  [/^OPT-0[46]$/, [AKTIV]],
  [/^OPT-05$/, [EJERBOLIG]],
  [/^PEN-UDBET$/, [UDBETALING]],
  [/^PEN-(STOP|VILKAAR|OVERF)$/, [INDTAEGT]],
  [/^PEN-FLERE$/, [OM_PENSION]],
  [/^PEN-SELVST$/, [FORS_PENSION]],
  [/^(BOL-AFDRAG|BOL-RENTE|L-005)$/, [EJERBOLIG]],
  [/^(BOL-DEPON|BOL-UDB|BOL-FORBEH|L-001)$/, [BOLIGKOEB]],
  [/^(BOL-PROVENU|BOL-STRESS|BUD-DOBB)$/, [SALG]],
  [/^(BUD-OPSP|LSB\.KREDIT\.(KASSEKREDIT|LSBUNG)|LSB\.LAAN\.PRIVAT)$/, [MEDLEM]],
  [/^LSB\.KREDIT\.STUDIE$/, [M(16, 'Studiekonto')]],
  [/^LSB\.KREDIT\.MASTERCARD$/, [M(22, 'Betalingskort og udlandet')]],
]

export function modulesFor(o: ObsItem): ConceptRef[] {
  const out: ConceptRef[] = []
  for (const it of [...o.items, ...o.merged.flatMap((m) => m.items)]) {
    const code = it.card.card_id.split('/').pop() ?? ''
    for (const [re, refs] of MODULES) if (re.test(code)) out.push(...refs)
  }
  return [...new Map(out.map((r) => [r.no, r])).values()]
}

/** Modulslides foreslået for mødet: ud fra de punkter, der er med på mødet. Sorteret efter slidenummer. */
export function suggestModules(items: ObsItem[]): { ref: ConceptRef; because: string[] }[] {
  const by = new Map<number, { ref: ConceptRef; because: string[] }>()
  for (const o of items) for (const r of modulesFor(o)) {
    const e = by.get(r.no) ?? { ref: r, because: [] }
    if (!e.because.includes(o.short)) e.because.push(o.short)
    by.set(r.no, e)
  }
  return [...by.values()].sort((a, b) => a.ref.no - b.ref.no)
}
