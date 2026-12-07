// Arbejdstilstand for én sag. Tre adskilte handlinger og tilstande (INTERACTION_SPEC §4):
//   valgt til mødemateriale  ≠  fagligt vurderet  ≠  færdigbehandlet
// Ingen af dem betyder, at noget vises for kunden.

import type { AssistantAnswer, PipelineItem } from './types'
import type { CaseModel, ObsItem } from './adapter'

export interface Selection { selected: boolean; by: 'forvalg' | 'rådgiver' }

export interface Conversation { id: number; answer: AssistantAnswer; open: boolean }

export interface WorkState {
  selection: Record<string, Selection>
  approved: Record<string, boolean>
  done: Record<string, boolean>
  added: PipelineItem[]
  dismissed: string[]
  conversation: Conversation[]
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

export function initialState(m: CaseModel): WorkState {
  const selection: Record<string, Selection> = {}
  for (const s of m.sections) for (const o of s.items) selection[o.id] = { selected: o.defaultSelected, by: 'forvalg' }
  return { selection, approved: {}, done: {}, added: [], dismissed: [], conversation: [] }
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
  }
}

export function isSelected(s: WorkState, id: string): boolean {
  return s.selection[id]?.selected ?? false
}

export function selectedItems(m: CaseModel, s: WorkState): ObsItem[] {
  return m.sections.flatMap((sec) => sec.items).filter((o) => isSelected(s, o.id))
}

export function proposalState(s: WorkState, cardId: string): 'ny' | 'tilføjet' | 'afvist' {
  if (s.added.some((x) => x.card.card_id === cardId)) return 'tilføjet'
  if (s.dismissed.includes(cardId)) return 'afvist'
  return 'ny'
}

const KEY = 'samba.arbejdsflade.v1.'

export function load(caseId: string, fallback: WorkState): WorkState {
  try {
    const raw = localStorage.getItem(KEY + caseId)
    if (!raw) return fallback
    const v = JSON.parse(raw) as WorkState
    return { ...fallback, ...v, selection: { ...fallback.selection, ...v.selection } }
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
