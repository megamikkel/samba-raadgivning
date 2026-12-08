// Arbejdstilstand for én sag. Tre adskilte handlinger og tilstande (INTERACTION_SPEC §4):
//   valgt til mødemateriale  ≠  fagligt vurderet  ≠  færdigbehandlet
// Ingen af dem betyder, at noget vises for kunden.

import type { AssistantAnswer, KeyFigure, PipelineItem, PlanOutcome } from './types'
import type { CaseModel, GroupKey, ObsItem } from './adapter'
import { OUTCOME_DA } from './labels'

export interface Selection { selected: boolean; by: 'forvalg' | 'rådgiver' }

export interface Conversation { id: number; answer: AssistantAnswer; open: boolean }

/** Rådgiverens ændring af motorens forslag (hybrid intelligens: motoren foreslår, rådgiveren godkender eller ændrer). */
export interface PlanChange {
  at: string
  id: string
  title: string
  kind: 'udfald' | 'flyttet'
  from: string
  to: string
}

export interface WorkState {
  /** Rådgiverens udfald pr. punkt, når det afviger fra motorens. */
  outcome: Record<string, PlanOutcome>
  /** Rådgiverens rækkefølge pr. gruppe (id'er), når den afviger fra motorens. */
  order: Record<string, string[]>
  log: PlanChange[]
  /** Godkendt mødeplan. Nulstilles, når planen ændres bagefter. */
  planApproved: { at: string; changes: number } | null
  /** Sat, når en godkendelse er ophævet (af rådgiveren eller af en ændring bagefter), så det kan ses. */
  planReopened?: { at: string; why: 'fortrudt' | 'ændret' } | null
  selection: Record<string, Selection>
  approved: Record<string, boolean>
  done: Record<string, boolean>
  added: PipelineItem[]
  dismissed: string[]
  conversation: Conversation[]
  /** A-059: nøgletal med i mødeforberedelsen og mødematerialet (forvalg = motorens forslag). */
  figures: Record<string, boolean>
  /** Plancher til kunden: rådgiverens til/fra og rækkefølge (forslaget dannes af domain/slides.ts). */
  slides?: { on: Record<string, boolean>; order: string[] }
}

export type Action =
  | { type: 'toggle'; id: string }
  | { type: 'approve'; id: string; value: boolean }
  | { type: 'done'; id: string; value: boolean }
  | { type: 'add'; item: PipelineItem }
  | { type: 'dismiss'; cardId: string }
  | { type: 'answer'; answer: AssistantAnswer }
  | { type: 'openAnswer'; id: number; open: boolean }
  | { type: 'closeAll' }
  | { type: 'reset'; state: WorkState }
  | { type: 'setOutcome'; id: string; title: string; from: PlanOutcome; to: PlanOutcome; at: string }
  | { type: 'reorder'; group: string; ids: string[]; id: string; title: string; from: number; to: number; at: string }
  | { type: 'approvePlan'; at: string }
  | { type: 'unapprovePlan'; at: string }
  | { type: 'figure'; id: string; value: boolean }
  | { type: 'slideOn'; id: string; value: boolean }
  | { type: 'slideOrder'; ids: string[] }
  | { type: 'slideReset' }

export function initialState(m: CaseModel): WorkState {
  const selection: Record<string, Selection> = {}
  for (const s of m.sections) for (const o of s.items) selection[o.id] = { selected: o.defaultSelected, by: 'forvalg' }
  const figures: Record<string, boolean> = {}
  for (const id of m.fixture.pipeline.key_figures?.suggested ?? []) figures[id] = true
  return { outcome: {}, order: {}, log: [], planApproved: null, selection, approved: {}, done: {}, added: [], dismissed: [], conversation: [], figures }
}

export function reducer(s: WorkState, a: Action): WorkState {
  switch (a.type) {
    case 'toggle': {
      const cur = s.selection[a.id]?.selected ?? false
      return { ...s, selection: { ...s.selection, [a.id]: { selected: !cur, by: 'rådgiver' } } }
    }
    case 'approve':
      return { ...s, approved: { ...s.approved, [a.id]: a.value } }
    case 'done':
      return { ...s, done: { ...s.done, [a.id]: a.value } }
    case 'add':
      if (s.added.some((x) => x.card.card_id === a.item.card.card_id)) return s
      // Tilføjelse til listen er ikke det samme som at vælge til mødemateriale: rådgiveren krydser selv af.
      return { ...s, added: [...s.added, a.item], selection: { ...s.selection, [a.item.card.card_id]: { selected: false, by: 'rådgiver' } } }
    case 'dismiss':
      return { ...s, dismissed: [...s.dismissed, a.cardId] }
    case 'answer': {
      const id = (s.conversation.at(-1)?.id ?? 0) + 1
      return { ...s, conversation: [...s.conversation.map((c) => ({ ...c, open: false })), { id, answer: a.answer, open: true }] }
    }
    case 'openAnswer':
      return { ...s, conversation: s.conversation.map((c) => (c.id === a.id ? { ...c, open: a.open } : { ...c, open: a.open ? false : c.open })) }
    case 'closeAll':
      return { ...s, conversation: s.conversation.map((c) => ({ ...c, open: false })) }
    case 'reset':
      return a.state
    case 'setOutcome': {
      if (a.from === a.to) return s
      const outcome = { ...s.outcome, [a.id]: a.to }
      const sel = a.to === 'prioritize'   // DD-31: Med = på dagsordenen; Måske og Ikke med er ikke
      return {
        ...s, outcome, planApproved: null, planReopened: reopened(s, a.at),
        selection: { ...s.selection, [a.id]: { selected: sel, by: 'rådgiver' } },
        log: [...s.log, { at: a.at, id: a.id, title: a.title, kind: 'udfald', from: OUTCOME_DA[a.from], to: OUTCOME_DA[a.to] }],
      }
    }
    case 'reorder':
      return {
        ...s, order: { ...s.order, [a.group]: a.ids }, planApproved: null, planReopened: reopened(s, a.at),
        log: [...s.log, { at: a.at, id: a.id, title: a.title, kind: 'flyttet', from: `nr. ${a.from}`, to: `nr. ${a.to}` }],
      }
    case 'approvePlan':
      return { ...s, planApproved: { at: a.at, changes: s.log.length }, planReopened: null }
    case 'unapprovePlan':
      return s.planApproved ? { ...s, planApproved: null, planReopened: { at: a.at, why: 'fortrudt' } } : s
    case 'figure':
      return { ...s, figures: { ...s.figures, [a.id]: a.value } }
    case 'slideOn':
      return { ...s, slides: { on: { ...(s.slides?.on ?? {}), [a.id]: a.value }, order: s.slides?.order ?? [] } }
    case 'slideOrder':
      return { ...s, slides: { on: s.slides?.on ?? {}, order: a.ids } }
    case 'slideReset': {
      const { slides: _drop, ...rest } = s
      void _drop
      return rest
    }
  }
}

/** En ændring efter godkendelsen ophæver den synligt; ellers bevares en tidligere besked. */
function reopened(s: WorkState, at: string): WorkState['planReopened'] {
  return s.planApproved ? { at, why: 'ændret' } : (s.planReopened ?? null)
}

export function isSelected(s: WorkState, id: string): boolean {
  return s.selection[id]?.selected ?? false
}

export function effectiveOutcome(s: WorkState, o: ObsItem): PlanOutcome {
  return s.outcome[o.id] ?? o.outcome
}

/** Listen som rådgiveren ser den: motorens forslag med rådgiverens udfald og rækkefølge lagt ovenpå. */
export function arrange(m: CaseModel, s: WorkState): { key: GroupKey; label: string; items: ObsItem[] }[] {
  if (!m.byOutcome) return m.sections
  const all = m.sections.flatMap((sec) => sec.items)
  return m.sections.map((sec) => {
    const its = all.filter((o) => effectiveOutcome(s, o) === sec.key)
    const ord = s.order[sec.key]
    if (ord) {
      const idx = (id: string) => { const i = ord.indexOf(id); return i < 0 ? Number.MAX_SAFE_INTEGER : i }
      its.sort((a, b) => idx(a.id) - idx(b.id))
    }
    return { ...sec, items: its }
  })
}

/** Nøgletal med i mødeforberedelsen: motorens forslag først, så rådgiverens fastgjorte, så øvrige tilvalg.
 *  Et fastgjort nøgletal er med på alle sager, medmindre rådgiveren har fjernet det fra netop denne sag. */
export function selectedFigures(m: CaseModel, s: WorkState, pinned: string[] = []): KeyFigure[] {
  const kf = m.fixture.pipeline.key_figures
  if (!kf) return []
  const on = (id: string) => s.figures?.[id] ?? pinned.includes(id)
  const sug = kf.suggested.filter(on)
  const pin = pinned.filter((id) => on(id) && !sug.includes(id))
  const rest = kf.items.filter((f) => on(f.id) && !sug.includes(f.id) && !pin.includes(f.id)).map((f) => f.id)
  const by = Object.fromEntries(kf.items.map((f) => [f.id, f]))
  return [...sug, ...pin, ...rest].map((id) => by[id]).filter(Boolean)
}

/** Rådgiverens personlige, fastgjorte nøgletal (på tværs af sager). Gemmes i browseren, ikke i Samba (DD-O4). */
const PIN_KEY = 'samba.noegletal.fastgjort.v1'

export function loadPinned(): string[] {
  try {
    const v = JSON.parse(localStorage.getItem(PIN_KEY) ?? '[]')
    return Array.isArray(v) ? v.filter((x) => typeof x === 'string') : []
  } catch {
    return []
  }
}

export function savePinned(ids: string[]): void {
  try { localStorage.setItem(PIN_KEY, JSON.stringify(ids)) } catch { /* privat tilstand */ }
}

export function selectedItems(m: CaseModel, s: WorkState): ObsItem[] {
  return arrange(m, s).flatMap((sec) => sec.items).filter((o) => isSelected(s, o.id))
}

export function planChanged(o: ObsItem, s: WorkState): boolean {
  return !!s.outcome[o.id] && s.outcome[o.id] !== o.outcome
}

export function proposalState(s: WorkState, cardId: string): 'ny' | 'tilføjet' | 'afvist' {
  if (s.added.some((x) => x.card.card_id === cardId)) return 'tilføjet'
  if (s.dismissed.includes(cardId)) return 'afvist'
  return 'ny'
}

const KEY = 'samba.arbejdsflade.v2.'

export function load(caseId: string, fallback: WorkState): WorkState {
  try {
    const raw = localStorage.getItem(KEY + caseId)
    if (!raw) return fallback
    const v = JSON.parse(raw) as WorkState
    return { ...fallback, ...v, selection: { ...fallback.selection, ...v.selection }, figures: v.figures ?? fallback.figures }
  } catch {
    return fallback
  }
}

export function save(caseId: string, s: WorkState): void {
  try {
    localStorage.setItem(KEY + caseId, JSON.stringify(s))
  } catch {
    /* privat tilstand: ingen lagring */
  }
}
