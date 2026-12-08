// Diskret tekstfelt "Mangler du et opmærksomhedspunkt?" og svarvisning, der kan åbnes, undersøges og lukkes.
// Ingen permanent chat: svaret vises over feltet og lukkes igen; tidligere spørgsmål ligger som én linje hver.

import { useRef, useState } from 'react'
import type { CaseModel } from '../../domain/adapter'
import { toObsItem } from '../../domain/adapter'
import { isSelected, proposalState, type Conversation, type WorkState } from '../../domain/state'
import type { AssistantAnswer } from '../../domain/types'
import { WHO_DA } from '../../domain/labels'
import { DecisiveLine, MarkerText } from './parts'

const OUTCOME_CLASS: Record<string, string> = {
  relevant: 'oc-relevant', potentielt_relevant: 'oc-relevant', allerede_identificeret: 'oc-neutral',
  begraenset_relevans: 'oc-neutral', utilstraekkeligt_datagrundlag: 'oc-gap', uden_for_omraade: 'oc-neutral',
}

interface AskProps {
  examples: string[]
  busy: boolean
  onAsk: (q: string) => void
  simulated: boolean
  /** Navn på den rigtige sprogmodel, når svarene er forudberegnet med den. */
  llm?: string | null
}

export function AskBox({ examples, busy, onAsk, simulated, llm }: AskProps) {
  const [q, setQ] = useState('')
  const [focus, setFocus] = useState(false)
  const ref = useRef<HTMLInputElement>(null)
  const submit = (text: string) => {
    if (!text.trim() || busy) return
    onAsk(text.trim())
    setQ('')
    ref.current?.blur()
  }
  return (
    <div className="ra-ask" onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node)) setFocus(false) }}>
      {focus && !q && (
        <ul className="ra-suggest" aria-label="Eksempler">
          {examples.map((e) => (
            <li key={e}><button type="button" onMouseDown={(ev) => ev.preventDefault()} onClick={() => submit(e)}>{e}</button></li>
          ))}
        </ul>
      )}
      <form onSubmit={(e) => { e.preventDefault(); submit(q) }} className="ra-ask-form">
        <label htmlFor="ra-ask-input" className="sr-only">Mangler du et opmærksomhedspunkt?</label>
        <input id="ra-ask-input" ref={ref} value={q} onChange={(e) => setQ(e.target.value)} onFocus={() => setFocus(true)}
          placeholder="Mangler du et opmærksomhedspunkt?" autoComplete="off" data-testid="ask-input" />
        <button type="submit" disabled={busy || !q.trim()} aria-label="Spørg">{busy ? '…' : 'Spørg'}</button>
      </form>
      {simulated && (llm
        ? <p className="ra-sim-note" data-testid="llm-note">Formuleret af {llm.split(' (')[0]}, forudberegnet på fiktive data · indholdet kommer fra fagagenterne</p>
        : <p className="ra-sim-note">Simuleret sprogmodel · svarene kommer fra fagagenterne</p>)}
    </div>
  )
}

interface DockProps {
  model: CaseModel
  state: WorkState
  busyQuestion: string | null
  onOpen: (id: number, open: boolean) => void
  onAdd: (a: AssistantAnswer) => void
  onDismiss: (cardId: string) => void
  onShow: (id: string) => void
}

export function AnswerDock({ model, state, busyQuestion, onOpen, onAdd, onDismiss, onShow }: DockProps) {
  const conv = state.conversation
  const open = conv.find((c) => c.open)
  if (!conv.length && !busyQuestion) return null
  return (
    <div className="ra-dock" data-testid="answer-dock">
      {conv.filter((c) => !c.open).slice(-3).map((c) => (
        <button key={c.id} type="button" className="ra-dock-row" onClick={() => onOpen(c.id, true)}>
          <span className="q">{c.answer.question}</span><span className="o">{c.answer.outcome_da}</span>
        </button>
      ))}
      {busyQuestion && (
        <div className="ra-answer" aria-live="polite">
          <p className="ra-answer-q">{busyQuestion}</p>
          <p className="ra-muted">Undersøger sagen med fagagenterne …</p>
        </div>
      )}
      {open && !busyQuestion && <Answer c={open} model={model} state={state} onClose={() => onOpen(open.id, false)} onAdd={onAdd} onDismiss={onDismiss} onShow={onShow} />}
    </div>
  )
}

function Answer({ c, model, state, onClose, onAdd, onDismiss, onShow }: { c: Conversation; model: CaseModel; state: WorkState; onClose: () => void; onAdd: (a: AssistantAnswer) => void; onDismiss: (id: string) => void; onShow: (id: string) => void }) {
  const a = c.answer
  const [how, setHow] = useState(false)
  const existing = [...new Set(a.existing_card_ids.map((id) => model.cardIndex[id]).filter(Boolean))]
  const prop = a.proposed_item
  const pstate = prop ? proposalState(state, prop.card.card_id) : null
  return (
    <div className="ra-answer" aria-live="polite" data-testid="answer">
      <div className="ra-answer-top">
        <p className="ra-answer-q">{a.question}</p>
        <button type="button" className="ra-close" onClick={onClose} aria-label="Luk svaret">×</button>
      </div>
      <p className={`ra-outcome ${OUTCOME_CLASS[a.outcome]}`} data-testid="outcome">{a.outcome_da}</p>
      <p className="ra-answer-sum">{a.summary}</p>
      {a.summary_source === 'claude' && <p className="ra-sim" data-testid="answer-llm">Sammenfatning skrevet af sprogmodellen og kontrolleret af vagten.</p>}
      {a.points.length > 0 && <ul className="ra-points">{a.points.slice(0, 4).map((p) => <li key={p}>{p}</li>)}</ul>}

      {prop && (
        <div className="ra-proposal" data-testid="proposal">
          <p className="ra-title"><MarkerText item={toObsItem(prop, 'assistant')} />{prop.card.headline}</p>
          <p className="ra-obs">{prop.card.finding}</p>
          <DecisiveLine item={toObsItem(prop, 'assistant')} />
          {pstate === 'ny' && (
            <div className="ra-proposal-actions">
              <button type="button" className="ra-btn-primary" onClick={() => onAdd(a)} data-testid="add-proposal">Tilføj til observationslisten</button>
              <button type="button" className="ra-btn-text" onClick={() => onDismiss(prop.card.card_id)}>Afvis</button>
            </div>
          )}
          {pstate === 'tilføjet' && (
            <p className="ra-muted">Tilføjet under "{model.sections.find((s) => s.key === prop.section)?.label}". <button type="button" className="ra-why" onClick={() => onShow(prop.card.card_id)}>Vis på listen</button></p>
          )}
          {pstate === 'afvist' && <p className="ra-muted">Afvist. Punktet er ikke tilføjet.</p>}
        </div>
      )}

      {existing.length > 0 && (
        <ul className="ra-existing" aria-label="Allerede på listen">
          {existing.slice(0, 6).map((o) => (
            <li key={o.id}>
              <button type="button" className="ra-linkrow" onClick={() => onShow(o.id)}>{o.title}</button>
              <span className="ra-muted">{isSelected(state, o.id) ? 'valgt' : 'ikke valgt'}</span>
            </li>
          ))}
          {existing.length > 6 && <li className="ra-muted">og {existing.length - 6} mere</li>}
        </ul>
      )}

      {a.missing.length > 0 && (
        <ul className="ra-missing compact">
          {a.missing.slice(0, 8).map((m) => (
            <li key={m.field} className={m.decisive ? 'decisive' : ''}>
              {m.decisive && <span className="ra-gaplabel">Afgørende</span>}{m.description} <span className="ra-muted">({WHO_DA[m.who_can_supply] ?? m.who_can_supply})</span>
            </li>
          ))}
        </ul>
      )}

      <button type="button" className="ra-how-toggle" aria-expanded={how} onClick={() => setHow(!how)}>Sådan er svaret dannet</button>
      {how && (
        <div className="ra-how" data-testid="how">
          <p>Mødeønske: relation {a.meeting_relation.relation}{a.meeting_relation.question_topics_da.length ? ` (${a.meeting_relation.question_topics_da.join(', ')})` : ''}.</p>
          <p>Hensigt: {a.intent.label}.</p>
          {a.agents_consulted.length > 0 && <p>Fagagenter: {a.agents_consulted.map((x) => x.label).join(', ')}.</p>}
          <p>Udfaldet er valgt af regler i orkestreringen, ikke af sprogmodellen. Ingen kundeoplysninger er ændret.</p>
          <ul>{a.guardrails.map((g) => <li key={g.check}>{g.ok ? '✓' : '✗'} {g.check}</li>)}</ul>
          <p className="ra-sim">{a.language_model}.</p>
          {a.simulation_note && <p className="ra-sim">{a.simulation_note}</p>}
        </div>
      )}
    </div>
  )
}
