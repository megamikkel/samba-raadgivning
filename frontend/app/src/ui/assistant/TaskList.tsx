// UX-iteration 2 (DD-34): mødeplanen som korte arbejdsopgaver i variant B.
//   Prioritér til mødet  ->  korte rækker med én statusvælger pr. række
//   Øvrige rådgivningsmuligheder  ->  Måske + Ikke relevant, sammenfoldet; kritiske forhold står altid fremme
// Detaljer (observation, første spørgsmål, mangler, pligter, kilder via "Se hvorfor", sammenlagte kort) ved udfoldning.
// Filter på fagområde ændrer hverken status, rækkefølge eller valg; kritiske forhold vises altid.

import { useEffect, useRef, useState } from 'react'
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
  area: AreaKey | null
  onClearArea: () => void
  areaName: (a: AreaKey) => string
}

/** Skal altid kunne ses: lovkrav, kritisk forhold, afgørende mangel, egne tilføjelser og rådgiverens ændringer. */
function mustShow(o: ObsItem, s: WorkState): boolean {
  return o.critical || !!o.marker || o.decisiveMissing.length > 0 || o.origin === 'assistant' || planChanged(o, s)
}

export function TaskList({ model, state, onWhy, onOutcome, highlight, openRows, setOpenRows, oppFocus = false, onOppFocus, area, onClearArea, areaName }: Props) {
  const [otherOpen, setOtherOpen] = useState(false)
  const [omitOpen, setOmitOpen] = useState(false)
  const groups = arrange(model, state)
  const get = (k: PlanOutcome) => groups.find((g) => g.key === k)?.items ?? []
  const inArea = (o: ObsItem) => !area || o.areas.includes(area) || (o.area === null)
  const filt = (its: ObsItem[]) => its.filter((o) => inArea(o) || (o.critical && effectiveOutcome(state, o) !== 'omit'))
  const prio = filt(get('prioritize'))
  const maybeAll = filt(get('include_if'))
  const omitAll = filt(get('omit'))
  const pt = model.fixture.pipeline.pension_timeline ?? null
  const ptTarget = pt ? timelineTarget(groups.flatMap((g) => g.items.map((o) => o.id))) : null
  const nOpp = groups.reduce((n, g) => n + g.items.filter((o) => o.opportunity).length, 0)
  const shown = [...prio, ...maybeAll, ...omitAll].map((o) => o.id)
  const anyOpen = shown.some((id) => openRows[id])
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (oppFocus) ref.current?.querySelector('.ra-item.is-opp')?.scrollIntoView?.({ block: 'center', behavior: 'smooth' })
  }, [oppFocus])
  // Øvrige: kritiske, ændrede og (ved fokus på ny forretning) muligheder står fremme; resten bag én fold
  const maybeShown = otherOpen ? maybeAll : maybeAll.filter((o) => mustShow(o, state) || (oppFocus && !!o.opportunity) || highlight === o.id)
  const hiddenN = maybeAll.length - maybeShown.length + (otherOpen ? 0 : omitAll.length)
  const otherAreas = [...new Set([...maybeAll, ...omitAll].map((o) => o.area).filter((a): a is AreaKey => !!a))].map(areaName)
  const total = maybeAll.length + omitAll.length
  const row = (o: ObsItem) => (
    <TaskRow key={o.id} o={o} state={state} onWhy={onWhy} onOutcome={(to) => onOutcome(o, to)} highlight={highlight === o.id}
      pt={o.id === ptTarget ? pt : null} open={!!openRows[o.id] || highlight === o.id} onOpen={(v) => setOpenRows({ ...openRows, [o.id]: v })}
      offArea={!!area && !inArea(o)} />
  )
  return (
    <div ref={ref} className={`ra-list ra-list-B ra-tasks${oppFocus && nOpp ? ' is-oppfocus' : ''}`} data-variant="B">
      <div className="ra-colhead">
        <span>Mødeplan · <button type="button" className="ra-why" onClick={() => setOpenRows(anyOpen ? {} : Object.fromEntries(shown.map((id) => [id, true])))} data-testid="toggle-all">
          {anyOpen ? 'Fold alle sammen' : 'Fold alle ud'}
        </button>{nOpp > 0 && <> · <button type="button" className={`ra-opp-toggle${oppFocus ? ' is-on' : ''}`} aria-pressed={oppFocus} onClick={() => onOppFocus?.(!oppFocus)} data-testid="opp-count">{nOpp} med potentiel indtjening</button></>}</span>
        <span aria-hidden="true">Status</span>
      </div>
      {area && (
        <p className="ra-filternote" data-testid="area-note" role="status">
          Viser {areaName(area).toLowerCase()}. Afgørende forhold vises altid. <button type="button" className="ra-why" onClick={onClearArea} data-testid="area-clear">Vis alle</button>
        </p>
      )}
      <section className="ra-section ra-section-prioritize" aria-label="Prioritér til mødet">
        <h3 className="ra-section-h">Prioritér til mødet <span className="ra-count">{prio.length}</span></h3>
        {prio.length ? <ul className="ra-items">{prio.map(row)}</ul> : <p className="ra-muted ra-empty">Ingen prioriterede opgaver{area ? ' i dette område' : ''}.</p>}
      </section>
      {total > 0 && (
        <section className="ra-section ra-section-other" aria-label="Øvrige rådgivningsmuligheder">
          <h3 className="ra-section-h">
            <button type="button" className="ra-other-toggle" aria-expanded={otherOpen} onClick={() => setOtherOpen(!otherOpen)} data-testid="other-toggle">
              <span className="ra-chev" aria-hidden="true">{otherOpen ? '▾' : '▸'}</span> Øvrige rådgivningsmuligheder <span className="ra-count">{total}</span>
            </button>
            {otherAreas.length > 0 && <span className="ra-other-areas"> · {otherAreas.join(', ')}</span>}
          </h3>
          {maybeShown.length > 0 && <ul className="ra-items" data-testid="other-maybe">{maybeShown.map(row)}</ul>}
          {!otherOpen && hiddenN > 0 && maybeShown.length > 0 && (
            <button type="button" className="ra-more" onClick={() => setOtherOpen(true)} data-testid="more-other">Vis {hiddenN} flere</button>
          )}
          {otherOpen && omitAll.length > 0 && (
            <div className="ra-omit">
              <button type="button" className="ra-other-toggle ra-omit-h" aria-expanded={omitOpen} onClick={() => setOmitOpen(!omitOpen)} data-testid="omit-toggle">
                <span className="ra-chev" aria-hidden="true">{omitOpen ? '▾' : '▸'}</span> Ikke relevant <span className="ra-count">{omitAll.length}</span>
              </button>
              {omitOpen && <ul className="ra-items">{omitAll.map(row)}</ul>}
            </div>
          )}
        </section>
      )}
    </div>
  )
}

const STATUS: { k: PlanOutcome; text: string }[] = [
  { k: 'prioritize', text: 'Prioritér' },
  { k: 'include_if', text: 'Måske' },
  { k: 'omit', text: 'Ikke relevant' },
]

/** Én statusvælger pr. række (UX-iteration 2): Prioritér · Måske · Ikke relevant. Status står som tekst.
 *  Et lovkrav kan ikke sættes til "Ikke relevant" her; det håndteres efter bankens egne regler. */
export function StatusSelect({ o, outcome, onOutcome }: { o: ObsItem; outcome: PlanOutcome; onOutcome: (o: PlanOutcome) => void }) {
  const lovkrav = o.marker?.kind === 'lovkrav'
  return (
    <span className={`ra-status-wrap is-${outcome}`}>
      <select className="ra-statussel" value={outcome} aria-label={`Status: ${o.short}`} data-testid={`status-${o.id}`}
        title={lovkrav ? 'Lovkrav kan ikke sættes til Ikke relevant her. Håndteres efter bankens regler.' : 'Prioritér: på dagsordenen · Måske: hvis der er tid eller kunden spørger · Ikke relevant: udeladt (intet slettes)'}
        onChange={(e) => onOutcome(e.target.value as PlanOutcome)}>
        {STATUS.map((s) => <option key={s.k} value={s.k} disabled={s.k === 'omit' && lovkrav && outcome !== 'omit'}>{s.text}{o.outcome === s.k && planChangedText(o, outcome) ? ' (forslag)' : ''}</option>)}
      </select>
    </span>
  )
}

function planChangedText(o: ObsItem, outcome: PlanOutcome): boolean { return o.outcome !== outcome }

function subTags(o: ObsItem, outcome: PlanOutcome, pt?: PT | null): { text: string; kind?: 'gap' | 'opp' | 'pt'; title?: string }[] {
  const t: { text: string; kind?: 'gap' | 'opp' | 'pt'; title?: string }[] = []
  if (pt) t.push({ text: `Tidligste udbetaling: ${pt.earliest_payout.display}`, kind: 'pt', title: pt.attention_da ?? 'Pensionens aldre vises, når punktet foldes ud (A-061)' })
  if ((outcome === 'prioritize' && o.prepare) || (outcome !== 'prioritize' && o.decisiveMissing.length)) t.push({ text: 'Afgørende mangel', kind: 'gap' })
  if (o.historyNote) t.push({ text: 'Drøftet for nylig' })
  if (o.opportunity) t.push({ text: o.kren ? `Potentiel indtjening ${o.kren.display_da.replace(' pr. år', '/år')}` : 'Potentiel indtjening', kind: 'opp', title: `Potentiel indtjening for banken: ${o.opportunity}${o.kren ? ` (skøn ${o.kren.display_da}, fiktive satser)` : ''}. Flytter ikke punktet op.` })
  if (o.origin === 'assistant') t.push({ text: 'Tilføjet fra assistenten' })
  return t
}

function TaskRow({ o, state, onWhy, onOutcome, highlight, open, onOpen, pt, offArea }: { o: ObsItem; state: WorkState; onWhy: (id: string) => void; onOutcome: (to: PlanOutcome) => void; highlight: boolean; open: boolean; onOpen: (v: boolean) => void; pt?: PT | null; offArea?: boolean }) {
  const outcome = effectiveOutcome(state, o)
  const changed = planChanged(o, state)
  const tg = subTags(o, outcome, pt)
  const gap = (outcome === 'include_if' && o.condition) || (outcome === 'prioritize' && o.prepare) || outcome === 'omit'
    ? <PlanLine item={o} outcome={outcome} /> : <DecisiveLine item={o} />
  const cls = `ra-item ra-item-B ra-task${o.marker ? ` has-marker marker-${o.marker.kind}` : ''}${highlight ? ' is-highlight' : ''}${o.opportunity ? ' is-opp' : ''}${open ? ' is-open' : ''}${offArea ? ' is-offarea' : ''}`
  return (
    <li className={cls} data-testid={`item-${o.id}`}>
      <div className="ra-main">
        <button type="button" className="ra-b-toggle" aria-expanded={open} onClick={() => onOpen(!open)} data-testid={`fold-${o.id}`}>
          <span className="ra-chev" aria-hidden="true">{open ? '▾' : '▸'}</span>
          <span className="ra-title"><MarkerText item={o} />{o.short}</span>
        </button>
        {(o.sub || o.timing || tg.length > 0) && (
          <p className="ra-subline" data-testid={`sub-${o.id}`}>
            {o.sub && <span className="ra-subtext">{o.sub}</span>}
            {o.timing && <span className="ra-subtext">{o.timing}</span>}
            {tg.map((x) => <span key={x.text} title={x.title} data-testid={x.kind === 'opp' ? `opp-${o.id}` : x.kind === 'pt' ? 'pt-tag' : undefined} className={x.kind ? `ra-tag ra-tag-${x.kind}` : 'ra-tag'}>{x.text}</span>)}
          </p>
        )}
        {open && (
          <div className="ra-b-body" data-testid={`body-${o.id}`}>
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
      <StatusSelect o={o} outcome={outcome} onOutcome={(to) => { if (to !== outcome) onOutcome(to) }} />
    </li>
  )
}
