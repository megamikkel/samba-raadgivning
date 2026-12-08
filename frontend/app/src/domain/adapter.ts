// Adapter: backendens format → frontendens visningsmodel. Ingen faglige regler her; kun gruppering og udvælgelse
// af felter til visning. Rækkefølge, udfald og sektioner kommer uændret fra prioriteringsmotoren. Fra format 1.2
// grupperes listen efter dispositionens tre udfald (prioritér · medtag, hvis · udelad); ældre output efter sektion.

export type GroupKey = SectionKey | PlanOutcome

import type { AreaKey, Calculation, CaseFixture, InfoRecord, KrenEstimate, LegalInstance, MeetingHistory, PipelineItem, PlanOutcome, SectionKey } from './types'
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
  /** A-060: KREN-skøn (fiktive satser) for forretningsmuligheden, hvis volumen er kendt. */
  kren: KrenEstimate | null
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
  /** UX-iteration 2 (format 1.5): kort handlingstitel og undertekst. Faldback: kortets overskrift. */
  short: string
  sub: string | null
  area: AreaKey | null
  areas: AreaKey[]
  firstQuestion: string | null
  /** Lovkrav, kritisk forhold eller afgørende mangel: skjules aldrig af filter eller sammenfoldning. */
  critical: boolean
  /** Kort, som opgaven samler (A-062). De vises under opgaven, ikke som egne rækker. */
  merged: ObsItem[]
  prereq: { title: string; detail: string } | null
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
    kren: it.business_opportunity?.kren_estimate ?? null,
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
    short: it.task?.title_da ?? (isProduct ? productTitle(c.headline) : c.headline),
    sub: it.task?.subtitle_da ?? null,
    area: it.task?.area ?? null,
    areas: it.task ? [it.task.area, ...it.task.areas_related] : [],
    firstQuestion: it.task?.first_question_da ?? c.first_question ?? null,
    critical: it.task?.critical ?? (c.observation_kind === 'legal_requirement' || !!c.critical_flag?.is_critical || decisive(it).length > 0),
    merged: [],
    prereq: it.task?.prerequisite_da ?? null,
  }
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
        g.kren = g.kren ?? it.business_opportunity?.kren_estimate ?? null   // A-060: skønnet hører til behovet, ikke ét alternativ
        const names = g.items.map((x) => productTitle(x.card.headline))
        g.title = `Produktmuligheder: ${c.need_description ?? 'behov'}`
        g.observation = `${names.length} alternativer: ${names.join(', ')}.`
        g.short = 'Vælg produkt til behovet'
        g.sub = `${c.need_description ?? 'Behov'} · ${names.length} alternativer`
        g.critical = g.critical || !!it.task?.critical
        if (g.opportunity) g.opportunity = `produktforslag: ${names.join(' eller ')}`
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
  const mergedAway = new Set<string>()
  if (byOutcome) {
    const raw = p.section_order.flatMap((k) => p.sections[k])
    // A-062: kort, der er lagt ind under en anden opgave, er ikke egne rækker; de hænges på forælderen nedenfor
    for (const it of raw) if (it.task?.merged_into) mergedAway.add(it.card_id)
    const all = raw.filter((it) => !mergedAway.has(it.card_id))
    sections = p.outcome_order!.map((key) => {
      const its = all.filter((it) => it.outcome === key).sort((a, b) => (a.outcome_rank ?? 0) - (b.outcome_rank ?? 0))
      const base = groupProducts(its)
      for (const a of added) {
        const o = toObsItem(a, 'assistant')
        if (!a.default_selected) o.outcome = 'include_if'   // DD-31: tilføjet fra assistenten = Måske, til rådgiveren vælger Med
        if (o.outcome === key) base.push(o)
      }
      return { key, label: OUTCOME_DA[key] ?? p.outcome_labels?.[key] ?? key, items: base }
    })
  } else {
    sections = p.section_order.map((key) => {
      const base = groupProducts(p.sections[key])
      for (const a of added.filter((x) => x.section === key)) {
        const o = toObsItem(a, 'assistant')
        base.splice(Math.min(Math.max(a.rank - 1, 0), base.length), 0, o)
      }
      return { key, label: SECTION_DA[key] ?? p.section_labels[key], items: base }
    })
  }
  const byId: Record<string, ObsItem> = {}
  const cardIndex: Record<string, ObsItem> = {}
  for (const s of sections) for (const o of s.items) {
    byId[o.id] = o
    for (const it of o.items) cardIndex[it.card.card_id] = o
  }
  if (mergedAway.size) {
    const raw = p.section_order.flatMap((k) => p.sections[k])
    for (const it of raw) {
      if (!mergedAway.has(it.card_id)) continue
      const parent = byId[it.task!.merged_into!]
      if (!parent) continue
      const child = toObsItem(it)
      parent.merged.push(child)
      byId[child.id] = child          // "Se hvorfor" virker også for det samlede kort
      cardIndex[it.card_id] = parent  // henvisninger (assistent, historik) peger på opgaven
    }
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
