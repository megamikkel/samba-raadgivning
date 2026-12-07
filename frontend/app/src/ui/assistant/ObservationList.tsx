// Observationslisten i tre varianter inden for samme framework (UI_COMPONENTS.md §3):
//   A  Klassiske kompakte Cue Cards   (hver observation i sin egen lette boks)
//   B  Samlet observationsliste        (én liste, diskrete skillelinjer)
//   C  Kompakt fold-ud-liste            (én linje pr. observation, fold ud for observation og "Se hvorfor")

import { useState } from 'react'
import type { CaseModel, ObsItem } from '../../domain/adapter'
import { isSelected, type WorkState } from '../../domain/state'
import { AddedNote, DecisiveLine, HistoryLine, Observation, SelectBox, Title, WhyLink } from './parts'

export type Variant = 'A' | 'B' | 'C'
const SHOW_FIRST = 5

interface Props {
  model: CaseModel
  state: WorkState
  variant: Variant
  onToggle: (id: string) => void
  onWhy: (id: string) => void
  highlight?: string | null
}

/** Altid synlige: lovkrav, frister, "skal håndteres", afgørende mangler og egne tilføjelser. */
function mustShow(o: ObsItem): boolean {
  return !!o.marker || o.decisiveMissing.length > 0 || o.origin === 'assistant'
}

export function ObservationList({ model, state, variant, onToggle, onWhy, highlight }: Props) {
  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({})
  return (
    <div className={`ra-list ra-list-${variant}`} data-variant={variant}>
      {variant === 'B' && (
        <div className="ra-colhead" aria-hidden="true"><span>Opmærksomhedspunkter</span><span>Til møde</span></div>
      )}
      {model.sections.filter((s) => s.items.length).map((sec) => {
        const all = expandedSections[sec.key]
        const visible = all ? sec.items : sec.items.filter((o, i) => i < SHOW_FIRST || mustShow(o))
        const hidden = sec.items.length - visible.length
        return (
          <section key={sec.key} className={`ra-section ra-section-${sec.key}`} aria-label={sec.label}>
            <h3 className="ra-section-h">
              {sec.label} <span className="ra-count">{sec.items.length}</span>
            </h3>
            <ul className="ra-items">
              {visible.map((o) => (
                <Row key={o.id} o={o} variant={variant} checked={isSelected(state, o.id)} onToggle={() => onToggle(o.id)} onWhy={onWhy} highlight={highlight === o.id} />
              ))}
            </ul>
            {hidden > 0 && (
              <button type="button" className="ra-more" onClick={() => setExpandedSections({ ...expandedSections, [sec.key]: true })}>
                Vis {hidden} mere
              </button>
            )}
          </section>
        )
      })}
    </div>
  )
}

function Row({ o, variant, checked, onToggle, onWhy, highlight }: { o: ObsItem; variant: Variant; checked: boolean; onToggle: () => void; onWhy: (id: string) => void; highlight: boolean }) {
  const [open, setOpen] = useState(mustShow(o))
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
            <DecisiveLine item={o} />
            <HistoryLine item={o} />
            <div className="ra-actions"><WhyLink item={o} onWhy={onWhy} /><AddedNote item={o} /></div>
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
        <DecisiveLine item={o} />
        <HistoryLine item={o} />
        <div className="ra-actions"><WhyLink item={o} onWhy={onWhy} /><AddedNote item={o} /></div>
      </div>
      <SelectBox item={o} checked={checked} onToggle={onToggle} />
    </li>
  )
}
