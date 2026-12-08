// Mødets faglige overblik (UX-overdragelse 8/12 2026, DD-23). Viser, hvilke fagområder mødet berører, og hvilken
// rolle hvert område har for kundens ønske. Fagområder er ikke agenter: et område samler punkter fra kortets eget
// domæne og fra kortets facetter (fx et investeringskort med facetten SKAT tæller også under Skat).
//
// Roller (præsentationsregel; ingen ny faglig vurdering, kun motorens og agenternes egne data):
//   primært  · kunden nævner selv området i mødeønsket (motorens direkte emner)
//   relateret · ikke nævnt, men motoren har mindst ét punkt fra området under "Prioritér til mødet"
//   afledt   · områdets punkter hænger sammen med et primært emne (fælles facet), fx skat ved et salg
//   muligt   · resten: kun betingede eller udeladte punkter uden kobling til mødeønsket
// Kun områder med punkter vises (primære områder altid). Tallene er unikke punkter; et tværgående punkt tæller under
// flere områder, mens "Alle" tæller det én gang.

import type { CaseModel, ObsItem } from './adapter'
import type { PipelineItem } from './types'

export type AreaRole = 'primary' | 'related' | 'derived' | 'possible'

export const ROLE_DA: Record<AreaRole, string> = {
  primary: 'primært', related: 'relateret', derived: 'afledt', possible: 'muligt',
}
export const ROLE_LONG_DA: Record<AreaRole, string> = {
  primary: 'Primært mødeemne: kunden nævner det selv i mødeønsket',
  related: 'Relateret emne: ikke nævnt af kunden, men motoren prioriterer punkter herfra til mødet',
  derived: 'Afledt behov: følger af en beslutning om et primært emne',
  possible: 'Muligt behov: kræver afklaring, før det tages op',
}

const AREA_DA: Record<string, string> = {
  investment: 'Investering', pension: 'Pension', tax: 'Skat', housing: 'Bolig', budget: 'Privatøkonomi', products: 'Bankprodukter',
}
const AREA_ORDER = ['investment', 'pension', 'housing', 'budget', 'tax', 'products']

/** Facetter → fagområde. Facetter uden fagområde (fx BOERN, KYC, OPFOELGNING) giver ingen ekstra plads. */
const FACET_AREA: Record<string, string> = {
  INVESTERING: 'investment', EGNETHED: 'investment', ASK: 'investment',
  PENSION: 'pension', SKAT: 'tax', AEGTEFAELLE: 'tax', SAMLEVER: 'tax',
  BOLIG: 'housing', BUDGET: 'budget', KREDIT: 'budget', GAELD: 'budget',
}

export interface Area {
  key: string
  label: string
  role: AreaRole
  /** Punkter (ObsItem-id) i området, i listens rækkefølge. */
  ids: string[]
  /** Antal punkter, der ikke er udeladt fra overblikket (det tal, der står på knappen). */
  count: number
}

export interface Overview {
  areas: Area[]
  /** Unikke punkter i alt, ikke udeladt (deduplikeret). */
  total: number
  /** Punkter, der tæller under mere end ét område. */
  crossCutting: number
}

function homeArea(it: PipelineItem): string {
  return it.card.card_type === 'product_proposal' ? 'products' : (it.card.domain ?? 'budget')
}

/** Fagområder for ét punkt: hjemområdet for hvert kort i punktet og områderne fra kortenes facetter. */
export function areasOf(o: ObsItem): string[] {
  const s = new Set<string>()
  for (const it of o.items) {
    s.add(homeArea(it))
    if (it.card.card_type !== 'product_proposal') for (const f of it.card.facets ?? []) if (FACET_AREA[f]) s.add(FACET_AREA[f])
  }
  return AREA_ORDER.filter((a) => s.has(a))
}

export function buildOverview(m: CaseModel): Overview {
  const direct = new Set(m.fixture.pipeline.meeting.topics.direct_topics)
  const items = m.sections.flatMap((s) => s.items)
  const members = new Map<string, ObsItem[]>()
  for (const o of items) for (const a of areasOf(o)) members.set(a, [...(members.get(a) ?? []), o])
  for (const d of direct) if (!members.has(d)) members.set(d, [])
  const live = (o: ObsItem) => o.outcome !== 'omit'
  const areas: Area[] = AREA_ORDER.filter((k) => members.has(k)).map((key) => {
    const its = members.get(key)!
    let role: AreaRole = 'possible'
    if (direct.has(key)) role = 'primary'
    else if (its.some((o) => o.outcome === 'prioritize' && o.items.some((it) => homeArea(it) === key))) role = 'related'
    else if (its.some((o) => areasOf(o).some((a) => direct.has(a)))) role = 'derived'
    return { key, label: AREA_DA[key] ?? key, role, ids: its.map((o) => o.id), count: its.filter(live).length }
  })
  // Rækkefølge: primære først, derefter relateret, afledt, muligt (inden for rollen: fast områdeorden)
  const rank: Record<AreaRole, number> = { primary: 0, related: 1, derived: 2, possible: 3 }
  areas.sort((a, b) => rank[a.role] - rank[b.role])
  const shown = areas.filter((a) => a.role === 'primary' || a.count > 0)
  const liveItems = items.filter(live)
  return {
    areas: shown,
    total: liveItems.length,
    crossCutting: liveItems.filter((o) => areasOf(o).length > 1).length,
  }
}

/** Obligatoriske forudsætninger forbliver synlige under et filter: lovkrav og frister med retsvirkning. */
export function isMandatory(o: ObsItem): boolean {
  return o.marker?.kind === 'lovkrav' || o.marker?.kind === 'frist'
}

/** Punkter, der vises under et områdefilter: områdets egne punkter plus obligatoriske forudsætninger. */
export function filterIds(m: CaseModel, ov: Overview, area: string | null): Set<string> | null {
  if (!area) return null
  const a = ov.areas.find((x) => x.key === area)
  if (!a) return null
  const ids = new Set(a.ids)
  for (const s of m.sections) for (const o of s.items) if (isMandatory(o)) ids.add(o.id)
  return ids
}
