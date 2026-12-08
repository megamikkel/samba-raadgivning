// Mødets faglige indhold (DD-35): opgaverne grupperet pr. fagområde, foldet ind fra start.
//   Lovkrav står i en lille boks over kategorierne, så de aldrig er skjult.
//   Kategoriens overskrift: ikon, navn, mærker (potentiel indtjening, afgørende mangel, frist), antal punkter.
//   Ét flueben pr. punkt: afkrydset = med på mødet og i mødematerialet (Prioritér). Måske / Ikke relevant ligger i detaljen.
//   Ikke relevante punkter står samlet nederst, sammenfoldet. Rækkefølgen på tværs styres i Mødemateriale.

import { useEffect, useRef } from 'react'
import type { CaseModel, ObsItem } from '../../domain/adapter'
import { arrange, effectiveOutcome, planChanged, type WorkState } from '../../domain/state'
import type { AreaKey, PensionTimeline as PT, PlanOutcome } from '../../domain/types'
import { PensionTimeline, timelineTarget } from './PensionTimeline'
import { AddedNote, DecisiveLine, DutyLine, HistoryLine, MarkerText, Observation, OpportunityLine, PlanControls, PlanLine, WhyLink } from './parts'

interface Props {
  model: CaseModel
  state: WorkState
  onWhy: (id: string) => void
  onOutcome: (o: ObsItem, to: PlanOutcome) => void
  highlight?: string | null
  openRows: Record<string, boolean>
  setOpenRows: (r: Record<string, boolean>) => void
  oppFocus?: boolean
  onOppFocus?: (v: boolean) => void
  areaName: (a: AreaKey) => string
  /** Udfoldede kategorier; ligger i panelet, så de bevares ved "Se hvorfor". */
  openGroups: Record<string, boolean>
  setOpenGroups: (f: (g: Record<string, boolean>) => Record<string, boolean>) => void
}

type GroupKey = AreaKey | 'other'
const AREA_ORDER: GroupKey[] = ['investment', 'pension', 'tax', 'wealth', 'budget', 'housing', 'other']

const isLegal = (o: ObsItem) => o.marker?.kind === 'lovkrav'
const hasGap = (o: ObsItem, outcome: PlanOutcome) => (outcome === 'prioritize' && !!o.prepare) || (outcome !== 'prioritize' && o.decisiveMissing.length > 0)

export function TaskList({ model, state, onWhy, onOutcome, highlight, openRows, setOpenRows, oppFocus = false, onOppFocus, areaName, openGroups: openG, setOpenGroups: setOpenG }: Props) {
  const all = arrange(model, state).flatMap((g) => g.items)
  const out = (o: ObsItem) => effectiveOutcome(state, o)
  const legal = all.filter((o) => isLegal(o) && out(o) !== 'omit')
  const omitted = all.filter((o) => out(o) === 'omit')
  const rest = all.filter((o) => !isLegal(o) && out(o) !== 'omit')
  const keyOf = (o: ObsItem): GroupKey => o.area ?? 'other'
  const ov = model.fixture.pipeline.task_overview
  const order = [...(ov?.areas.map((a) => a.area as GroupKey) ?? []), ...AREA_ORDER]
  const keys = [...new Set(order)].filter((k) => rest.some((o) => keyOf(o) === k))
  // Inden for en kategori: med på mødet først, derefter måske; ellers motorens rækkefølge
  const groups = keys.map((k) => {
    const its = rest.filter((o) => keyOf(o) === k)
    return { key: k, items: [...its.filter((o) => out(o) === 'prioritize'), ...its.filter((o) => out(o) !== 'prioritize')] }
  })
  const omitOpen = !!openG.__omit
  const setOmitOpen = (v: boolean) => setOpenG((g) => ({ ...g, __omit: v }))
  const pt = model.fixture.pipeline.pension_timeline ?? null
  const ptTarget = pt ? timelineTarget(all.map((o) => o.id)) : null
  const nOpp = all.filter((o) => o.opportunity).length
  const ref = useRef<HTMLDivElement>(null)

  // Fremhævning (fra assistenten) og fokus på ny forretning folder de berørte kategorier ud
  useEffect(() => {
    if (!highlight) return
    const o = all.find((x) => x.id === highlight)
    if (!o) return
    if (out(o) === 'omit') setOmitOpen(true)
    else if (!isLegal(o)) setOpenG((g) => ({ ...g, [keyOf(o)]: true }))
  }, [highlight]) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!oppFocus) return
    setOpenG((g) => ({ ...g, ...Object.fromEntries(groups.filter((x) => x.items.some((o) => o.opportunity)).map((x) => [x.key, true])) }))
    requestAnimationFrame(() => ref.current?.querySelector('.ra-item.is-opp')?.scrollIntoView?.({ block: 'center', behavior: 'smooth' }))
  }, [oppFocus]) // eslint-disable-line react-hooks/exhaustive-deps

  const allOpen = groups.length > 0 && groups.every((g) => openG[g.key])
  const name = (k: GroupKey) => (k === 'other' ? 'Øvrigt' : areaName(k))
  const row = (o: ObsItem) => (
    <TaskRow key={o.id} o={o} state={state} onWhy={onWhy} onOutcome={(to) => onOutcome(o, to)} highlight={highlight === o.id}
      pt={o.id === ptTarget ? pt : null} open={!!openRows[o.id] || highlight === o.id} onOpen={(v) => setOpenRows({ ...openRows, [o.id]: v })} />
  )
  return (
    <div ref={ref} className={`ra-list ra-list-B ra-tasks ra-cats${oppFocus && nOpp ? ' is-oppfocus' : ''}`} data-variant="B">
      <div className="ra-colhead">
        <span>Mødets faglige indhold</span>
        <span>
          {nOpp > 0 && <><button type="button" className={`ra-opp-toggle${oppFocus ? ' is-on' : ''}`} aria-pressed={oppFocus} onClick={() => onOppFocus?.(!oppFocus)} data-testid="opp-count">{nOpp} med potentiel indtjening</button> · </>}
          <button type="button" className="ra-why" onClick={() => setOpenG((x) => ({ __omit: !!x.__omit, ...(allOpen ? {} : Object.fromEntries(groups.map((g) => [g.key, true]))) }))} data-testid="toggle-all">
            {allOpen ? 'Fold alle sammen' : 'Fold alle ud'}
          </button>
        </span>
      </div>

      {legal.length > 0 && (
        <section className="ra-legalbox" aria-label="Skal afklares først" data-testid="legal-box">
          <h3 className="ra-legalbox-h">Skal afklares først</h3>
          <ul className="ra-items">{legal.map(row)}</ul>
        </section>
      )}

      <div className="ra-catlist">
        {groups.map((g) => {
          const open = !!openG[g.key]
          const nOppG = g.items.filter((o) => o.opportunity).length
          const gap = g.items.some((o) => hasGap(o, out(o)))
          const frist = g.items.some((o) => o.marker?.kind === 'frist')
          const nMed = g.items.filter((o) => out(o) === 'prioritize').length
          return (
            <section key={g.key} className={`ra-cat${open ? ' is-open' : ''}`} data-testid={`cat-${g.key}`} aria-label={name(g.key)}>
              <h3 className="ra-cat-h">
                <button type="button" className="ra-cat-btn" aria-expanded={open} onClick={() => setOpenG((x) => ({ ...x, [g.key]: !open }))} data-testid={`grp-${g.key}`}>
                  <AreaIcon k={g.key} />
                  <span className="ra-cat-name">{name(g.key)}</span>
                  <span className="ra-cat-tags">
                    {frist && <span className="ra-pill ra-pill-legal">Frist</span>}
                    {gap && <span className="ra-pill ra-pill-gap" data-testid={`cat-gap-${g.key}`}>Afgørende mangel</span>}
                    {nOppG > 0 && <span className="ra-pill ra-pill-opp" data-testid={`cat-opp-${g.key}`} title="Potentiel indtjening for banken. Flytter ikke punkterne op.">Potentiel indtjening{nOppG > 1 ? ` · ${nOppG}` : ''}</span>}
                  </span>
                  <span className="ra-cat-n" data-testid={`cat-n-${g.key}`}>
                    {nMed > 0 && <span className="ra-cat-med" title={`${nMed} med på mødet`}><span aria-hidden="true">✓</span> {nMed}<span className="ra-sr"> med på mødet</span> · </span>}
                    {g.items.length} {g.items.length === 1 ? 'punkt' : 'punkter'}
                  </span>
                  <span className="ra-cat-chev" aria-hidden="true">{open ? '⌃' : '⌄'}</span>
                </button>
              </h3>
              {open && <ul className="ra-items">{g.items.map(row)}</ul>}
            </section>
          )
        })}
      </div>

      {omitted.length > 0 && (
        <div className="ra-omit">
          <button type="button" className="ra-other-toggle ra-omit-h" aria-expanded={omitOpen} onClick={() => setOmitOpen(!omitOpen)} data-testid="omit-toggle">
            <span className="ra-chev" aria-hidden="true">{omitOpen ? '▾' : '▸'}</span> Ikke relevant <span className="ra-count">{omitted.length}</span>
          </button>
          {omitOpen && <ul className="ra-items">{omitted.map(row)}</ul>}
        </div>
      )}
    </div>
  )
}

/** Enkle stregikoner pr. fagområde (Sambas petrol, ingen nye farver). */
function AreaIcon({ k }: { k: GroupKey }) {
  const p = {
    investment: <><path d="M3 17l5-5 4 3 7-8" /><path d="M14 7h5v5" /></>,
    pension: <><circle cx="12" cy="12" r="8" /><path d="M12 7v5l3 2" /></>,
    tax: <><path d="M6 3h12v18l-3-2-3 2-3-2-3 2z" /><path d="M9 9h6M9 13h6" /></>,
    wealth: <><ellipse cx="12" cy="6" rx="7" ry="2.5" /><path d="M5 6v6c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5V6" /><path d="M5 12v6c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5v-6" /></>,
    budget: <><rect x="3" y="6" width="18" height="13" rx="2" /><path d="M16 12h5M3 9h18" /></>,
    housing: <><path d="M3 11l9-7 9 7" /><path d="M5 10v10h14V10" /><path d="M10 20v-6h4v6" /></>,
    other: <><circle cx="6" cy="12" r="1.3" /><circle cx="12" cy="12" r="1.3" /><circle cx="18" cy="12" r="1.3" /></>,
  }[k]
  return <svg className="ra-cat-icon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{p}</svg>
}

const STATUS: { k: PlanOutcome; text: string }[] = [
  { k: 'prioritize', text: 'Med på mødet' },
  { k: 'include_if', text: 'Måske' },
  { k: 'omit', text: 'Ikke relevant' },
]

/** Status i detaljen: Med på mødet · Måske · Ikke relevant. Et lovkrav kan ikke sættes til "Ikke relevant" her. */
function StatusChoice({ o, outcome, onOutcome }: { o: ObsItem; outcome: PlanOutcome; onOutcome: (o: PlanOutcome) => void }) {
  const lovkrav = isLegal(o)
  return (
    <div className="ra-seg" role="radiogroup" aria-label={`Status: ${o.short}`} data-testid={`status-${o.id}`}>
      {STATUS.map((s) => (
        <button key={s.k} type="button" role="radio" aria-checked={outcome === s.k} className={`ra-seg-b${outcome === s.k ? ' is-on' : ''}`}
          disabled={s.k === 'omit' && lovkrav && outcome !== 'omit'} title={s.k === 'omit' && lovkrav ? 'Lovkrav kan ikke sættes til Ikke relevant her. Håndteres efter bankens regler.' : undefined}
          onClick={() => outcome !== s.k && onOutcome(s.k)} data-testid={`status-${o.id}-${s.k}`}>
          {s.text}{o.outcome === s.k && o.outcome !== outcome ? ' (forslag)' : ''}
        </button>
      ))}
    </div>
  )
}

function rowTags(o: ObsItem, outcome: PlanOutcome, pt?: PT | null): { text: string; kind?: 'gap' | 'opp' | 'pt'; title?: string }[] {
  const t: { text: string; kind?: 'gap' | 'opp' | 'pt'; title?: string }[] = []
  if (pt) t.push({ text: `Tidligste udbetaling: ${pt.earliest_payout.display}`, kind: 'pt', title: pt.attention_da ?? 'Pensionens aldre vises, når punktet foldes ud (A-061)' })
  if (hasGap(o, outcome)) t.push({ text: 'Afgørende mangel', kind: 'gap' })
  if (o.opportunity) t.push({ text: o.kren ? `Potentiel indtjening ${o.kren.display_da.replace(' pr. år', '/år')}` : 'Potentiel indtjening', kind: 'opp', title: `Potentiel indtjening for banken: ${o.opportunity}${o.kren ? ` (skøn ${o.kren.display_da}, fiktive satser)` : ''}. Flytter ikke punktet op.` })
  if (o.historyNote) t.push({ text: 'Drøftet for nylig' })
  if (o.origin === 'assistant') t.push({ text: 'Tilføjet fra assistenten' })
  return t
}

function TaskRow({ o, state, onWhy, onOutcome, highlight, open, onOpen, pt }: { o: ObsItem; state: WorkState; onWhy: (id: string) => void; onOutcome: (to: PlanOutcome) => void; highlight: boolean; open: boolean; onOpen: (v: boolean) => void; pt?: PT | null }) {
  const outcome = effectiveOutcome(state, o)
  const changed = planChanged(o, state)
  const tg = rowTags(o, outcome, pt)
  const on = outcome === 'prioritize'
  const sub = isLegal(o) && o.prereq ? o.prereq.title : o.sub
  const gap = (outcome === 'include_if' && o.condition) || (outcome === 'prioritize' && o.prepare) || outcome === 'omit'
    ? <PlanLine item={o} outcome={outcome} /> : <DecisiveLine item={o} />
  const cls = `ra-item ra-item-B ra-task ra-crow is-${outcome}${o.marker ? ` marker-${o.marker.kind}` : ''}${highlight ? ' is-highlight' : ''}${o.opportunity ? ' is-opp' : ''}${open ? ' is-open' : ''}`
  return (
    <li className={cls} data-testid={`item-${o.id}`} data-outcome={outcome}>
      <label className="ra-check ra-incl" title={on ? 'Med på mødet og i mødematerialet' : 'Ikke med på mødet endnu'}>
        <input type="checkbox" checked={on} onChange={() => onOutcome(on ? 'include_if' : 'prioritize')} aria-label={`Med på mødet: ${o.short}`} data-testid={`incl-${o.id}`} />
        <span className="ra-check-box" aria-hidden="true" />
      </label>
      <div className="ra-main">
        <button type="button" className="ra-b-toggle ra-crow-btn" aria-expanded={open} onClick={() => onOpen(!open)} data-testid={`fold-${o.id}`}>
          <span className="ra-crow-text">
            <span className="ra-title"><MarkerText item={o} />{o.short}</span>
            {(sub || o.timing) && <span className="ra-subtext" data-testid={`sub-${o.id}`}>{[sub, o.timing].filter(Boolean).join(' · ')}</span>}
          </span>
          <span className="ra-chev ra-crow-chev" aria-hidden="true">{open ? '⌃' : '›'}</span>
        </button>
        {tg.length > 0 && (
          <p className="ra-subline">
            {tg.map((x) => <span key={x.text} title={x.title} data-testid={x.kind === 'opp' ? `opp-${o.id}` : x.kind === 'pt' ? 'pt-tag' : undefined} className={x.kind ? `ra-tag ra-tag-${x.kind}` : 'ra-tag'}>{x.text}</span>)}
          </p>
        )}
        {open && (
          <div className="ra-b-body" data-testid={`body-${o.id}`}>
            <StatusChoice o={o} outcome={outcome} onOutcome={onOutcome} />
            {isLegal(o) && o.prereq && <p className="ra-firstq"><b>{o.prereq.title}:</b> {o.prereq.detail}</p>}
            {o.short !== o.title && <p className="ra-obs-h">{o.title}</p>}
            <Observation item={o} clamp={false} />
            {o.firstQuestion && <p className="ra-firstq" data-testid={`q-${o.id}`}><b>Første spørgsmål:</b> {o.firstQuestion}</p>}
            {gap}
            <DutyLine item={o} />
            {pt && <PensionTimeline t={pt} />}
            <HistoryLine item={o} />
            <OpportunityLine item={o} />
            {o.merged.length > 0 && (
              <div className="ra-merged" data-testid={`merged-${o.id}`}>
                <p className="ra-merged-h">Samler {o.merged.length === 1 ? 'også denne observation' : `også ${o.merged.length} observationer`} (A-062):</p>
                {o.merged.map((m) => (
                  <div key={m.id} className="ra-merged-item" data-testid={`merged-item-${m.id}`}>
                    <p><b>{m.title}.</b> {m.observation}</p>
                    {m.firstQuestion && m.firstQuestion !== o.firstQuestion && <p className="ra-firstq"><b>Spørgsmål:</b> {m.firstQuestion}</p>}
                    {!m.decisiveMissing.every((d) => (o.prepare ?? '').includes(d.replace(/\.$/, '')) || o.decisiveMissing.includes(d)) && <DecisiveLine item={m} />}
                    <WhyLink item={m} onWhy={onWhy} />
                  </div>
                ))}
              </div>
            )}
            <div className="ra-actions"><WhyLink item={o} onWhy={onWhy} /><AddedNote item={o} /><PlanControls item={o} changed={changed} /></div>
          </div>
        )}
      </div>
    </li>
  )
}
