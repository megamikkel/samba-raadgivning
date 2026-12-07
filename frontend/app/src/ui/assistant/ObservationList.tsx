// Observationslisten i tre varianter inden for samme framework (UI_COMPONENTS.md §3):
//   A  Klassiske kompakte Cue Cards   (hver observation i sin egen lette boks)
//   B  Samlet observationsliste        (én liste, diskrete skillelinjer)
//   C  Kompakt fold-ud-liste            (én linje pr. observation, fold ud for observation og "Se hvorfor")

import { useState } from 'react'
import type { CaseModel, ObsItem } from '../../domain/adapter'
import { arrange, effectiveOutcome, isSelected, planChanged, type WorkState } from '../../domain/state'
import type { PlanOutcome } from '../../domain/types'
import { AddedNote, DecisiveLine, DutyLine, HistoryLine, Observation, PlanControls, PlanLine, SelectBox, Title, WhyLink } from './parts'

export type Variant = 'A' | 'B' | 'C'
const SHOW_FIRST = 5

interface Props {
  model: CaseModel
  state: WorkState
  variant: Variant
  onToggle: (id: string) => void
  onWhy: (id: string) => void
  /** Rådgiverens ændringer af udfald og rækkefølge (format 1.2). */
  onOutcome?: (o: ObsItem, to: PlanOutcome) => void
  onMove?: (group: string, ids: string[], o: ObsItem, from: number, to: number) => void
  highlight?: string | null
}

interface PlanProps { outcome: PlanOutcome; changed: boolean; canUp: boolean; canDown: boolean; onOutcome: (o: PlanOutcome) => void; onMove: (d: -1 | 1) => void }

/** Altid synlige: lovkrav, frister, "skal håndteres", afgørende mangler og egne tilføjelser. */
function mustShow(o: ObsItem): boolean {
  return !!o.marker || o.decisiveMissing.length > 0 || o.origin === 'assistant'
}

export function ObservationList({ model, state, variant, onToggle, onWhy, onOutcome, onMove, highlight }: Props) {
  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({})
  const groups = arrange(model, state)
  const plan = model.byOutcome && onOutcome && onMove
  return (
    <div className={`ra-list ra-list-${variant}`} data-variant={variant}>
      {variant === 'B' && (
        <div className="ra-colhead" aria-hidden="true"><span>Opmærksomhedspunkter</span><span>Til møde</span></div>
      )}
      {groups.filter((s) => s.items.length).map((sec) => {
        const all = expandedSections[sec.key]
        // "Udelad fra overblikket": skjult, indtil rådgiveren folder gruppen ud (intet er slettet)
        const collapsed = sec.key === 'omit' && !all
        const visible = collapsed ? [] : all ? sec.items : sec.items.filter((o, i) => i < SHOW_FIRST || mustShow(o))
        const hidden = sec.items.length - visible.length
        return (
          <section key={sec.key} className={`ra-section ra-section-${sec.key}`} aria-label={sec.label}>
            <h3 className="ra-section-h">
              {sec.label} <span className="ra-count">{sec.items.length}</span>
            </h3>
            <ul className="ra-items">
              {visible.map((o) => {
                const idx = sec.items.indexOf(o)
                const ids = sec.items.map((x) => x.id)
                const pp: PlanProps | undefined = plan ? {
                  outcome: effectiveOutcome(state, o), changed: planChanged(o, state),
                  canUp: idx > 0, canDown: idx < sec.items.length - 1,
                  onOutcome: (to) => onOutcome!(o, to),
                  onMove: (d) => {
                    const n = [...ids]; const j = idx + d
                    ;[n[idx], n[j]] = [n[j], n[idx]]
                    onMove!(sec.key, n, o, idx + 1, j + 1)
                  },
                } : undefined
                return <Row key={o.id} o={o} variant={variant} checked={isSelected(state, o.id)} onToggle={() => onToggle(o.id)} onWhy={onWhy} highlight={highlight === o.id} plan={pp} />
              })}
            </ul>
            {hidden > 0 && (
              <button type="button" className="ra-more" onClick={() => setExpandedSections({ ...expandedSections, [sec.key]: true })} data-testid={`more-${sec.key}`}>
                {collapsed ? `Vis ${hidden} udeladte` : `Vis ${hidden} mere`}
              </button>
            )}
          </section>
        )
      })}
    </div>
  )
}

function Row({ o, variant, checked, onToggle, onWhy, highlight, plan }: { o: ObsItem; variant: Variant; checked: boolean; onToggle: () => void; onWhy: (id: string) => void; highlight: boolean; plan?: PlanProps }) {
  const [open, setOpen] = useState(mustShow(o))
  const gap = plan && (plan.outcome === 'include_if' ? !!o.condition : plan.outcome === 'prioritize' ? !!o.prepare : false)
    ? <PlanLine item={o} outcome={plan!.outcome} /> : plan?.outcome === 'omit' ? <PlanLine item={o} outcome="omit" /> : <DecisiveLine item={o} />
  const ctl = plan ? <PlanControls item={o} {...plan} /> : null
  const cls = `ra-item ra-item-${variant}${o.marker ? ` has-marker marker-${o.marker.kind}` : ''}${checked ? ' is-selected' : ''}${highlight ? ' is-highlight' : ''}`
  if (variant === 'C') {
    return (
      <li className={cls} data-testid={`item-${o.id}`}>
        <div className="ra-c-head">
          <SelectBox item={o} checked={checked} onToggle={onToggle} />
          <button type="button" className="ra-c-toggle" aria-expanded={open} onClick={() => setOpen(!open)}>
            <Title item={o} />
            <span className="ra-chev" aria-hidden="true">{open ? '▾' : '▸'}</span>
          </button>
        </div>
        {open && (
          <div className="ra-c-body">
            <Observation item={o} />
            {gap}
            <DutyLine item={o} />
            <HistoryLine item={o} />
            <div className="ra-actions"><WhyLink item={o} onWhy={onWhy} /><AddedNote item={o} />{ctl}</div>
          </div>
        )}
      </li>
    )
  }
  return (
    <li className={cls} data-testid={`item-${o.id}`}>
      <div className="ra-main">
        <Title item={o} />
        <Observation item={o} />
        {gap}
        <DutyLine item={o} />
        <HistoryLine item={o} />
        <div className="ra-actions"><WhyLink item={o} onWhy={onWhy} /><AddedNote item={o} />{ctl}</div>
      </div>
      <SelectBox item={o} checked={checked} onToggle={onToggle} />
    </li>
  )
}
