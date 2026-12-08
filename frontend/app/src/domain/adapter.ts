// Adapter: backendens format → frontendens visningsmodel. Ingen faglige regler her; kun gruppering og udvælgelse
// af felter til visning. Rækkefølge, udfald og sektioner kommer uændret fra prioriteringsmotoren. Fra format 1.2
// grupperes listen efter dispositionens tre udfald (prioritér · medtag, hvis · udelad); ældre output efter sektion.

export type GroupKey = SectionKey | PlanOutcome

import type { Calculation, CaseFixture, InfoRecord, LegalInstance, MeetingHistory, PipelineItem, PlanOutcome, SectionKey } from './types'
import { DUTY_DA, OUTCOME_DA, SECTION_DA } from './labels'
import { shortDate, stripInvented } from './format'

export type Marker = { kind: 'lovkrav' | 'frist' | 'kritisk'; text: string } | null

export interface ObsItem {
  id: string
  section: SectionKey
  /** Motorens udfald (A-057). Rådgiveren kan ændre det; ændringen ligger i arbejdstilstanden, ikke her. */
  outcome: PlanOutcome
  /** "Medtag, hvis": betingelsen. */
  condition: string | null
  /** "Prioritér" med afgørende mangel: hvad der skal indhentes før mødet. */
  prepare: string | null
  omitReason: string | null
  /** A-058: mulighed for banken (fx "samling af pensionsordninger hos banken"). */
  opportunity: string | null
  /** card_id'er, punktet afhænger af / som afhænger af punktet. */
  dependsOn: string[]
  prerequisiteFor: string[]
  rank: number
  title: string
  observation: string
  marker: Marker
  /** Tidspunkt uden lovkrav (fx skattemæssig årsskiftefrist): vises nedtonet, ikke som obligatorisk. */
  timing: string | null
  decisiveMissing: string[]
  /** Neutral linje fra mødehistorikken (A-055), fx "Drøftet 8/10 2026: tag kun op, hvis kunden spørger". */
  historyNote: string | null
  /** Oplysningspligter (MiFID II art. 24-25), placeret på de kort hvor de bliver relevante. */
  duties: string[]
  defaultSelected: boolean
  origin: 'agent' | 'assistant'
  /** Ét kort, eller flere produktforslag til samme behov (alternativer) samlet i én linje. */
  items: PipelineItem[]
  /** Sammenlagte observationer (DD-22): card_id'er, der er lagt sammen med punktets hovedkort. Tom, når intet er samlet. */
  merged: string[]
  /** Første spørgsmål til kunden fra hovedkortet (agentens forslag). */
  firstQuestion: string | null
}

export interface CaseModel {
  id: string
  fixture: CaseFixture
  meeting: { date: string; request: string; topics: string[]; derived: string[] }
  history: MeetingHistory | null
  sections: { key: GroupKey; label: string; items: ObsItem[] }[]
  /** true, når listen er grupperet efter udfald (format 1.2). */
  byOutcome: boolean
  byId: Record<string, ObsItem>
  cardIndex: Record<string, ObsItem>
  info: Record<string, InfoRecord>
  calcs: Record<string, Calculation>
  legal: Record<string, LegalInstance>
}

const TOPIC_DA: Record<string, string> = {
  housing: 'Bolig', budget: 'Privatøkonomi og kredit', investment: 'Investering', pension: 'Pension', tax: 'Skat',
}

function productTitle(h: string): string {
  return h.replace(/^Forslag:\s*/, '').replace(/\s*\([^()]*\)\s*$/, '')
}

function marker(it: PipelineItem): Marker {
  const c = it.card
  if (c.observation_kind === 'legal_requirement') {
    return { kind: 'lovkrav', text: it.deadline ? `Lovkrav · frist ${shortDate(it.deadline)}` : 'Lovkrav' }
  }
  if (c.observation_kind === 'deadline') {
    return { kind: 'frist', text: it.deadline ? `Frist ${shortDate(it.deadline)}` : 'Løbende frist' }
  }
  if (c.critical_flag?.is_critical || it.section === 'handle_first') return { kind: 'kritisk', text: 'Skal håndteres' }
  return null
}

function decisive(it: PipelineItem): string[] {
  return it.card.missing_fields.filter((m) => m.decisive && m.field !== 'need.confidence').map((m) => m.description)
}

export function toObsItem(it: PipelineItem, origin: 'agent' | 'assistant' = it.origin ?? 'agent'): ObsItem {
  const c = it.card
  const isProduct = c.card_type === 'product_proposal'
  return {
    id: c.card_id,
    section: it.section,
    outcome: it.outcome ?? (it.section === 'handle_first' ? 'prioritize' : it.default_selected ? 'prioritize' : 'include_if'),
    condition: it.condition_da ?? (it.outcome ? null : it.section === 'needs_clarification' ? 'Når de afgørende mangler er indhentet' : null),
    prepare: it.prepare_da ?? null,
    omitReason: it.omit_reason_da ?? null,
    opportunity: it.business_opportunity?.label_da ?? null,
    dependsOn: it.depends_on ?? [],
    prerequisiteFor: it.prerequisite_for ?? [],
    rank: it.rank,
    title: isProduct ? productTitle(c.headline) : c.headline,
    observation: isProduct ? (c.why ?? '') : (c.finding ?? c.why),
    marker: marker(it),
 timing: it.deadline && !['deadline', 'legal_requirement'].includes(c.observation_kind ?? '') ? `Inden ${shortDate(it.deadline)}` : null,
    decisiveMissing: decisive(it),
    // Opfølgningskort siger det selv i titlen; ingen gentagelse (UX P5)
    historyNote: c.facets?.includes('OPFOELGNING') ? null : (it.history?.note_da ?? null),
    duties: c.legal.map((l) => l.split('/').pop() ?? '').filter((r) => r in DUTY_DA),
    defaultSelected: it.default_selected,
    origin,
    items: [it],
    merged: [],
    firstQuestion: c.first_question ?? null,
  }
}

// ---------------------------------------------------------------------------------------------------------------
// Sammenlægning af relaterede observationer (DD-22, UX-overdragelse 8/12). Kun når agenten selv har koblet dem:
// et kort henviser i sit belæg (evidence_refs) til et andet kort, og det andet kort er en datamangel, en modstrid
// eller et lovkrav inden for samme fagområde. Så er de to kort én handling for rådgiveren. Hovedkortet er det,
// motoren har placeret højest; det andet kort bevares uændret bag "Samler n observationer" og i "Se hvorfor".
// Ingen tekst omskrives, ingen prioritering ændres, og produktforslag lægges aldrig sammen med observationer.
// ---------------------------------------------------------------------------------------------------------------

const MERGE_KINDS = ['data_gap', 'conflict', 'legal_requirement']
const OUTCOME_POS: Record<string, number> = { prioritize: 0, include_if: 1, omit: 2 }

function placement(it: PipelineItem): number {
  return (OUTCOME_POS[it.outcome ?? ''] ?? 3) * 1000 + (it.outcome_rank ?? it.rank)
}

function sameArea(a: PipelineItem, b: PipelineItem): boolean {
  if (a.card.domain && a.card.domain === b.card.domain) return true
  const fa = new Set(a.card.facets ?? [])
  return (b.card.facets ?? []).some((f) => fa.has(f))
}

/** → kort-id for hvert kort, der lægges ind under et hovedkort (medlem → hoved). Transitivt, så en kæde bliver én handling. */
export function mergePlan(items: PipelineItem[]): Record<string, string> {
  const byId = new Map(items.map((it) => [it.card.card_id, it]))
  const parent = new Map<string, string>()
  const root = (id: string): string => { let r = id; while (parent.has(r)) r = parent.get(r)!; return r }
  for (const a of items) {
    if (a.card.card_type !== 'observation') continue
    for (const ref of a.card.evidence_refs) {
      const b = byId.get(ref.ref_id)
      if (!b || b === a || b.card.card_type !== 'observation') continue
      const linked = MERGE_KINDS.includes(b.card.observation_kind ?? '') || a.card.observation_kind === 'legal_requirement'
      if (!linked || !sameArea(a, b)) continue
      const ra = root(a.card.card_id), rb = root(b.card.card_id)
      if (ra === rb) continue
      // Det højest placerede kort bliver hoved (motorens rækkefølge bevares)
      const [head, member] = placement(byId.get(ra)!) <= placement(byId.get(rb)!) ? [ra, rb] : [rb, ra]
      parent.set(member, head)
    }
  }
  const out: Record<string, string> = {}
  for (const id of parent.keys()) out[id] = root(id)
  return out
}

function absorb(head: ObsItem, member: PipelineItem): void {
  const m = toObsItem(member)
  head.items.push(member)
  head.merged.push(member.card.card_id)
  head.decisiveMissing = [...new Set([...head.decisiveMissing, ...m.decisiveMissing])]
  head.duties = [...new Set([...head.duties, ...m.duties])]
  head.marker = head.marker ?? m.marker
  head.prepare = head.prepare ?? m.prepare
  head.defaultSelected = head.defaultSelected || m.defaultSelected
  head.firstQuestion = head.firstQuestion ?? m.firstQuestion
  head.opportunity = head.opportunity ?? m.opportunity
  head.historyNote = head.historyNote ?? m.historyNote
}

/** Produktforslag til samme behov vises som én linje med alternativer (færre bokse, samme indhold bag "Se hvorfor"). */
function groupProducts(items: PipelineItem[]): ObsItem[] {
  const out: ObsItem[] = []
  const groups = new Map<string, ObsItem>()
  for (const it of items) {
    const c = it.card as PipelineItem['card'] & { need_id?: string; need_description?: string }
    if (c.card_type === 'product_proposal' && c.need_id) {
      const g = groups.get(c.need_id)
      if (g) {
        g.items.push(it)
        const names = g.items.map((x) => productTitle(x.card.headline))
        g.title = `Produktmuligheder: ${c.need_description ?? 'behov'}`
        g.observation = `${names.length} alternativer: ${names.join(', ')}.`
        continue
      }
      const o = toObsItem(it)
      o.id = `gruppe:${c.need_id}`
      groups.set(c.need_id, o)
      out.push(o)
      continue
    }
    out.push(toObsItem(it))
  }
  return out
}

export function buildCase(fx: CaseFixture, added: PipelineItem[] = []): CaseModel {
  const p = fx.pipeline
  const byOutcome = !!p.outcome_order
  let sections: CaseModel['sections']
  const everything = p.section_order.flatMap((k) => p.sections[k])
  const plan = mergePlan(everything)
  const members = everything.filter((it) => plan[it.card.card_id])
  const keep = (its: PipelineItem[]) => its.filter((it) => !plan[it.card.card_id])
  if (byOutcome) {
    const all = keep(everything)
    sections = p.outcome_order!.map((key) => {
      const its = all.filter((it) => it.outcome === key).sort((a, b) => (a.outcome_rank ?? 0) - (b.outcome_rank ?? 0))
      const base = groupProducts(its)
      for (const a of added) {
        const o = toObsItem(a, 'assistant')
        if (o.outcome === key) base.push(o)
      }
      return { key, label: OUTCOME_DA[key] ?? p.outcome_labels?.[key] ?? key, items: base }
    })
  } else {
    sections = p.section_order.map((key) => {
      const base = groupProducts(keep(p.sections[key]))
      for (const a of added.filter((x) => x.section === key)) {
        const o = toObsItem(a, 'assistant')
        base.splice(Math.min(Math.max(a.rank - 1, 0), base.length), 0, o)
      }
      return { key, label: SECTION_DA[key] ?? p.section_labels[key], items: base }
    })
  }
  const byId: Record<string, ObsItem> = {}
  const cardIndex: Record<string, ObsItem> = {}
  for (const s of sections) for (const o of s.items) byId[o.id] = o
  for (const it of members.sort((a, b) => placement(a) - placement(b))) {
    const head = byId[plan[it.card.card_id]]
    if (head) absorb(head, it)
  }
  for (const s of sections) for (const o of s.items) {
    byId[o.id] = o
    for (const it of o.items) cardIndex[it.card.card_id] = o
  }
  const calcs: Record<string, Calculation> = {}
  for (const c of p.calculations) calcs[c.calc_id] = c
  for (const a of added) for (const c of a.calculations ?? []) calcs[c.calc_id] = c
  const legal: Record<string, LegalInstance> = {}
  for (const l of p.legal_instances) legal[l.legal_instance_id] = l
  return {
    id: fx.samba.case_id,
    fixture: fx,
    meeting: {
      date: p.meeting.date,
      request: stripInvented(p.meeting.request_text),
      topics: p.meeting.topics.direct_topics.map((t) => TOPIC_DA[t] ?? t),
      derived: p.meeting.topics.derived_topics.map((t) => TOPIC_DA[t] ?? t),
    },
    history: p.meeting_history ?? null,
    sections,
    byOutcome,
    byId,
    cardIndex,
    info: fx.information,
    calcs,
    legal,
  }
}

/** Oplysninger, et kort bygger på: direkte referencer og input til kortets beregninger. */
export function infoForItem(m: CaseModel, it: PipelineItem): { id: string; rec: InfoRecord }[] {
  const ids = new Set<string>()
  const refs = [...(it.card.amounts ?? []), ...it.card.evidence_refs.map((e) => e.ref_id)]
  for (const r of refs) {
    if (m.info[r]) ids.add(r)
    const c = m.calcs[r]
    if (c) for (const i of c.inputs) if (m.info[i]) ids.add(i)
  }
  for (const k of ['documented', 'customer_stated', 'assumed'] as const) for (const i of it.data_basis[k] ?? []) if (m.info[i]) ids.add(i)
  return [...ids].filter((i) => m.info[i].concept !== 'meeting.request_text').map((id) => ({ id, rec: m.info[id] }))
}

export function calcsForItem(m: CaseModel, it: PipelineItem): Calculation[] {
  const ids = new Set<string>([...(it.card.amounts ?? []), ...it.card.evidence_refs.map((e) => e.ref_id)])
  return [...ids].map((i) => m.calcs[i]).filter(Boolean)
}
