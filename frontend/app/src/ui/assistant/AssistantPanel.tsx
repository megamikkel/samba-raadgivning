// Højre side: rådgivningsassistenten. Mødeønske → opmærksomhedspunkter → (Se hvorfor) → tekstfelt.

import { useEffect, useRef, useState } from 'react'
import type { CaseModel } from '../../domain/adapter'
import { effectiveOutcome, isSelected, selectedItems, type Action, type WorkState } from '../../domain/state'
import type { AssistantProvider } from '../../assistant/provider'
import { shortDate } from '../../domain/format'
import { ObservationList, type Variant } from './ObservationList'
import { WhyView } from './WhyView'
import { HistoryView } from './HistoryView'
import { FiguresView } from './KeyFigures'
import { AnswerDock, AskBox } from './Ask'

interface Props {
  model: CaseModel
  state: WorkState
  dispatch: (a: Action) => void
  variant: Variant
  provider: AssistantProvider
  onOpenMaterial: () => void
  /** Står i Sambas indholdsfelt (samlet layout) i stedet for som egen kolonne. */
  embedded?: boolean
  /** 'Alle nøgletal' (A-059): åbnes fra nøgletallene i Samba-sagen og vises her. */
  figsOpen?: boolean
  onFigsOpen?: (v: boolean) => void
  /** Rådgiverens fastgjorte nøgletal (på tværs af sager). */
  pinned?: string[]
  onPin?: (id: string, value: boolean) => void
  /** DD-27: punkter med ny forretning fremhævet (styres fra KREN eller listens hoved). */
  oppFocus?: boolean
  onOppFocus?: (v: boolean) => void
}

export function AssistantPanel({ model, state, dispatch, variant, provider, onOpenMaterial, embedded, figsOpen, onFigsOpen, pinned, onPin, oppFocus, onOppFocus }: Props) {
  const [why, setWhy] = useState<string | null>(null)
  const [hist, setHist] = useState(false)
  const [figsLocal, setFigsLocal] = useState(false)
  const figs = figsOpen ?? figsLocal
  const setFigs = onFigsOpen ?? setFigsLocal
  const [busy, setBusy] = useState<string | null>(null)
  const [highlight, setHighlight] = useState<string | null>(null)
  const [openRows, setOpenRows] = useState<Record<string, boolean>>({})   // foldede punkter bevares ved Se hvorfor
  const scroller = useRef<HTMLDivElement>(null)
  const listScroll = useRef(0)
  const n = selectedItems(model, state).length
  const whyItem = why ? model.byId[why] : null

  useEffect(() => { setWhy(null); setHist(false); setFigs(false) }, [model.id]) // eslint-disable-line react-hooks/exhaustive-deps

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
  useEffect(() => {
    if (figs) { setWhy(null); setHist(false); requestAnimationFrame(() => scroller.current?.scrollTo({ top: 0 })) }
  }, [figs])
  const back = () => {
    setWhy(null)
    setHist(false)
    setFigs(false)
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
    <aside className={`ra-panel${embedded ? ' ra-embedded' : ''}`} aria-label="Rådgivningsassistent">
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
        ) : figs ? (
          <FiguresView model={model} state={state} dispatch={dispatch} onBack={back} pinned={pinned} onPin={onPin} />
        ) : (
          <>
            <section className="ra-request" aria-label="Kundens mødeønske">
              <h3 className="ra-label">Kundens mødeønske</h3>
              <p className="ra-request-text" data-testid="meeting-request">{model.meeting.request}</p>
              <p className="ra-topics">
                {model.meeting.topics.join(' · ')}
                {model.meeting.derived.length > 0 && <span className="ra-muted">{model.meeting.topics.length ? ' · ' : ''}Også relevant: {model.meeting.derived.join(', ').toLowerCase()}</span>}
              </p>
              <LlmReading model={model} />
              {model.history && (
                <p className="ra-history" data-testid="history-reminder">
                  {model.history.reminder_da}{' '}
                  {model.history.meetings.length > 0 && (
                    <button type="button" className="ra-why" onClick={openHist} data-testid="open-history">Mødehistorik</button>
                  )}
                </p>
              )}
            </section>
            {model.byOutcome && <PlanBar brief={model.fixture.language_model?.plan_brief} state={state} onApprove={() => dispatch({ type: 'approvePlan', at: new Date().toISOString() })} onUnapprove={() => dispatch({ type: 'unapprovePlan', at: new Date().toISOString() })} />}
            <ObservationList model={model} state={state} variant={variant} openRows={openRows} setOpenRows={setOpenRows} onToggle={(id) => dispatch({ type: 'toggle', id })} onWhy={openWhy} highlight={highlight} oppFocus={oppFocus} onOppFocus={onOppFocus}
              onOutcome={(o, to) => dispatch({ type: 'setOutcome', id: o.id, title: o.title, from: effectiveOutcome(state, o), to, at: new Date().toISOString() })} />
          </>
        )}
      </div>

      <footer className="ra-foot">
        <AnswerDock model={model} state={state} busyQuestion={busy}
          onOpen={(id, open) => dispatch({ type: 'openAnswer', id, open })}
          onAdd={(a) => a.proposed_item && dispatch({ type: 'add', item: a.proposed_item })}
          onDismiss={(cardId) => dispatch({ type: 'dismiss', cardId })}
          onShow={show} />
        <AskBox examples={model.fixture.assistant.examples} busy={!!busy} onAsk={ask} simulated={provider.simulated}
          llm={Object.values(model.fixture.assistant.answers).some((a) => a.summary_source === 'claude') ? (model.fixture.language_model?.model ?? null) : null} />
      </footer>
    </aside>
  )
}

/** Hybrid intelligens: motoren foreslår rækkefølge og udfald; rådgiveren ændrer og godkender, før planen bruges. */
/** Sprogmodellens læsning af mødeønsket: en anden læsning ved siden af reglerne. Uenighed vises, men ændrer ikke planen. */
function LlmReading({ model }: { model: CaseModel }) {
  const m = model.fixture.language_model?.meeting_request
  if (!m?.reading_da) return null
  return (
    <div className="ra-llm" data-testid="llm-reading">
      <p><span className="ra-llm-tag" title="Skrevet af AI ud fra kundens egne ord. Det er en sammenfatning, ikke en vurdering. Mødeplanen følger bankens regler.">AI-resumé</span> {m.reading_da}</p>
      {m.differs_da && m.differs_da.length > 0 && (
        <p className="ra-muted" data-testid="llm-differs">Læser emnerne anderledes end reglerne ({m.differs_da.join('; ')}). Planen følger reglerne; vurdér selv.</p>
      )}
    </div>
  )
}

function PlanBar({ state, onApprove, onUnapprove, brief }: { state: WorkState; onApprove: () => void; onUnapprove: () => void; brief?: { source: string; brief_da: string | null } }) {
  const [open, setOpen] = useState(false)
  const n = state.log.length
  const ok = state.planApproved
  const re = !ok ? state.planReopened : null
  return (
    <section className={`ra-planbar${ok ? ' is-approved' : ''}`} aria-label="Mødeplan" data-testid="planbar">
      {brief?.brief_da && (
        <p className="ra-plan-brief" data-testid="plan-brief"><span className="ra-llm-tag" title="Skrevet af AI ud fra motorens mødeplan. Rækkefølgen kommer fra bankens regler; AI formulerer kun teksten. Rådgiveren godkender.">AI-forslag</span> {brief.brief_da}</p>
      )}
      <p className="ra-planbar-text" data-testid="plan-status">
        {ok
          ? <>Mødeplan godkendt {timeDa(ok.at)}{ok.changes ? ` med ${ok.changes} ${ok.changes === 1 ? 'ændring' : 'ændringer'}` : ' uden ændringer'} af motorens forslag.</>
          : re
          ? <span data-testid="plan-reopened">{re.why === 'ændret' ? 'Godkendelsen er ophævet, fordi du ændrede planen' : 'Godkendelsen er fortrudt'} {timeDa(re.at)}. Ret det, der skal rettes, og godkend igen.</span>
          : <>Motorens forslag til mødeplan{n ? ` · ${n} ${n === 1 ? 'ændring' : 'ændringer'} af dig` : ''}. Vælg Prioritér, Måske eller Ikke relevant ved punkterne, ret rækkefølgen i mødematerialet, og godkend.</>}
        {n > 0 && <button type="button" className="ra-why" onClick={() => setOpen(!open)} data-testid="plan-log-toggle">{open ? 'Skjul log' : 'Vis log'}</button>}
      </p>
      {!ok && <button type="button" className="ra-btn-primary" onClick={onApprove} data-testid="approve-plan">{re ? 'Godkend mødeplan igen' : 'Godkend mødeplan'}</button>}
      {ok && <button type="button" className="ra-btn-secondary" onClick={onUnapprove} data-testid="unapprove-plan" title="Ophæver godkendelsen. Dine valg og din rækkefølge bliver stående.">Fortryd godkendelse</button>}
      {open && n > 0 && <PlanLog state={state} />}
    </section>
  )
}

export function PlanLog({ state }: { state: WorkState }) {
  return (
    <ol className="ra-planlog" data-testid="plan-log">
      {state.log.map((l, i) => (
        <li key={i}>{timeDa(l.at)} · {l.title}: {l.kind === 'udfald' ? 'udfald' : 'flyttet'} {l.from.replace(' …', '')} → {l.to.replace(' …', '')}</li>
      ))}
    </ol>
  )
}

function timeDa(iso: string): string {
  const d = new Date(iso)
  return `${d.getDate()}/${d.getMonth() + 1} kl. ${String(d.getHours()).padStart(2, '0')}.${String(d.getMinutes()).padStart(2, '0')}`
}
