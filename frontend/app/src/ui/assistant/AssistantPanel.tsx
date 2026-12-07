// Højre side: rådgivningsassistenten. Mødeønske → opmærksomhedspunkter → (Se hvorfor) → tekstfelt.

import { useEffect, useRef, useState } from 'react'
import type { CaseModel } from '../../domain/adapter'
import { isSelected, selectedItems, type Action, type WorkState } from '../../domain/state'
import type { AssistantProvider } from '../../assistant/provider'
import { shortDate } from '../../domain/format'
import { ObservationList, type Variant } from './ObservationList'
import { WhyView } from './WhyView'
import { HistoryView } from './HistoryView'
import { AnswerDock, AskBox } from './Ask'

interface Props {
  model: CaseModel
  state: WorkState
  dispatch: (a: Action) => void
  variant: Variant
  provider: AssistantProvider
  onOpenMaterial: () => void
}

export function AssistantPanel({ model, state, dispatch, variant, provider, onOpenMaterial }: Props) {
  const [why, setWhy] = useState<string | null>(null)
  const [hist, setHist] = useState(false)
  const [busy, setBusy] = useState<string | null>(null)
  const [highlight, setHighlight] = useState<string | null>(null)
  const scroller = useRef<HTMLDivElement>(null)
  const listScroll = useRef(0)
  const n = selectedItems(model, state).length
  const whyItem = why ? model.byId[why] : null

  useEffect(() => { setWhy(null); setHist(false) }, [model.id])

  const openWhy = (id: string) => {
    listScroll.current = scroller.current?.scrollTop ?? 0
    setWhy(id)
    requestAnimationFrame(() => scroller.current?.scrollTo({ top: 0 }))
  }
  const openHist = () => {
    listScroll.current = scroller.current?.scrollTop ?? 0
    setHist(true)
    requestAnimationFrame(() => scroller.current?.scrollTo({ top: 0 }))
  }
  const back = () => {
    setWhy(null)
    setHist(false)
    requestAnimationFrame(() => scroller.current?.scrollTo({ top: listScroll.current }))
  }
  const show = (cardOrItemId: string) => {
    const o = model.byId[cardOrItemId] ?? model.cardIndex[cardOrItemId]
    if (!o) return
    dispatch({ type: 'closeAll' })
    setWhy(null)
    setHist(false)
    setHighlight(o.id)
    requestAnimationFrame(() => document.querySelector(`[data-testid="item-${CSS.escape(o.id)}"]`)?.scrollIntoView({ block: 'center' }))
    setTimeout(() => setHighlight(null), 2200)
  }
  const ask = async (q: string) => {
    setBusy(q)
    try {
      const a = await provider.ask(model.fixture, q)
      dispatch({ type: 'answer', answer: a })
    } finally {
      setBusy(null)
    }
  }

  return (
    <aside className="ra-panel" aria-label="Rådgivningsassistent">
      <header className="ra-head">
        <div>
          <h2>Mødeforberedelse</h2>
          <p className="ra-sub">Møde {shortDate(model.meeting.date)}</p>
        </div>
        <button type="button" className="ra-material-btn" onClick={onOpenMaterial} data-testid="open-material">
          Mødemateriale <span className="ra-material-n" data-testid="material-count">{n}</span>
        </button>
      </header>

      <div className="ra-scroll" ref={scroller}>
        {whyItem ? (
          <WhyView model={model} item={whyItem} checked={isSelected(state, whyItem.id)} onToggle={() => dispatch({ type: 'toggle', id: whyItem.id })} onBack={back} />
        ) : hist ? (
          <HistoryView model={model} onBack={back} onShow={show} />
        ) : (
          <>
            <section className="ra-request" aria-label="Kundens mødeønske">
              <h3 className="ra-label">Kundens mødeønske</h3>
              <p className="ra-request-text" data-testid="meeting-request">{model.meeting.request}</p>
              <p className="ra-topics">
                {model.meeting.topics.join(' · ')}
                {model.meeting.derived.length > 0 && <span className="ra-muted">{model.meeting.topics.length ? ' · ' : ''}Også relevant: {model.meeting.derived.join(', ').toLowerCase()}</span>}
              </p>
              {model.history && (
                <p className="ra-history" data-testid="history-reminder">
                  {model.history.reminder_da}{' '}
                  {model.history.meetings.length > 0 && (
                    <button type="button" className="ra-why" onClick={openHist} data-testid="open-history">Mødehistorik</button>
                  )}
                </p>
              )}
            </section>
            <ObservationList model={model} state={state} variant={variant} onToggle={(id) => dispatch({ type: 'toggle', id })} onWhy={openWhy} highlight={highlight} />
          </>
        )}
      </div>

      <footer className="ra-foot">
        <AnswerDock model={model} state={state} busyQuestion={busy}
          onOpen={(id, open) => dispatch({ type: 'openAnswer', id, open })}
          onAdd={(a) => a.proposed_item && dispatch({ type: 'add', item: a.proposed_item })}
          onDismiss={(cardId) => dispatch({ type: 'dismiss', cardId })}
          onShow={show} />
        <AskBox examples={model.fixture.assistant.examples} busy={!!busy} onAsk={ask} simulated={provider.simulated} />
      </footer>
    </aside>
  )
}
