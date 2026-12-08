// Observationslisten i tre varianter inden for samme framework (UI_COMPONENTS.md §3):
//   A  Klassiske kompakte Cue Cards   (hver observation i sin egen lette boks)
//   B  Samlet observationsliste        (én liste, overskrifter der foldes ud; brugerens ønske 8/12)
//   C  Kompakt fold-ud-liste            (én linje pr. observation, fold ud for observation og "Se hvorfor")

import { useState } from 'react'
import type { CaseModel, ObsItem } from '../../domain/adapter'
import { arrange, effectiveOutcome, isSelected, planChanged, type WorkState } from '../../domain/state'
import type { PlanOutcome } from '../../domain/types'
import { areasOf } from '../../domain/overview'
import { AreaMarks } from './AreaMark'
import { AddedNote, DecisiveLine, DutyLine, HistoryLine, KindLine, MergedList, OpportunityLine, Observation, PlanControls, PlanLine, QuestionLine, SelectBox, Title, WhyLink } from './parts'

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
  /** Foldede punkter (variant B); ejes af panelet, så de bevares ved Se hvorfor. */
  openRows?: Record<string, boolean>
  setOpenRows?: (r: Record<string, boolean>) => void
  /** Fagligt overblik (DD-23): kun disse punkter vises. Ændrer ikke afkrydsning, udfald eller rækkefølge. */
  filter?: { ids: Set<string>; area: Set<string> } | null
}

interface PlanProps { outcome: PlanOutcome; changed: boolean; canUp: boolean; canDown: boolean; onOutcome: (o: PlanOutcome) => void; onMove: (d: -1 | 1) => void }

/** Altid synlige: lovkrav, frister, "skal håndteres", afgørende mangler og egne tilføjelser. */
function mustShow(o: ObsItem): boolean {
  return !!o.marker || o.decisiveMissing.length > 0 || o.origin === 'assistant'
}

export function ObservationList({ model, state, variant, onToggle, onWhy, onOutcome, onMove, highlight, openRows: or, setOpenRows: sor, filter }: Props) {
  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({})
  const [localOpen, setLocalOpen] = useState<Record<string, boolean>>({})
  const openRows = or ?? localOpen
  const setOpenRows = sor ?? setLocalOpen
  const full = arrange(model, state)
  const groups = filter ? full.map((g) => ({ ...g, items: g.items.filter((o) => filter.ids.has(o.id)) })) : full
  const plan = model.byOutcome && onOutcome && onMove
  const shown = groups.flatMap((g) => g.items.map((o) => o.id))
  const anyOpen = shown.some((id) => openRows[id])
  const nOpp = groups.reduce((n, g) => n + g.items.filter((o) => o.opportunity).length, 0)
  return (
    <div className={`ra-list ra-list-${variant}`} data-variant={variant}>
      {variant === 'B' && (
        <div className="ra-colhead">
          <span>Opmærksomhedspunkter · <button type="button" className="ra-why" onClick={() => setOpenRows(anyOpen ? {} : Object.fromEntries(shown.map((id) => [id, true])))} data-testid="toggle-all">
            {anyOpen ? 'Fold alle sammen' : 'Fold alle ud'}
          </button>{nOpp > 0 && <> · <span className="ra-tag-opp" data-testid="opp-count">{nOpp} med potentiel indtjening</span></>}</span>
          <span aria-hidden="true">Til møde</span>
        </div>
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
                // Flyt op/ned sker i hele gruppen, også under et filter: byt med nærmeste synlige nabo
                const all = full.find((g) => g.key === sec.key)!.items
                const ids = all.map((x) => x.id)
                const idx = ids.indexOf(o.id)
                const fi = sec.items.indexOf(o)
                const pp: PlanProps | undefined = plan ? {
                  outcome: effectiveOutcome(state, o), changed: planChanged(o, state),
                  canUp: fi > 0, canDown: fi < sec.items.length - 1,
                  onOutcome: (to) => onOutcome!(o, to),
                  onMove: (d) => {
                    const j = ids.indexOf(sec.items[fi + d].id)
                    const n = [...ids]
                    ;[n[idx], n[j]] = [n[j], n[idx]]
                    onMove!(sec.key, n, o, idx + 1, j + 1)
                  },
                } : undefined
                const extra = filter && !filter.area.has(o.id)
                return <Row key={o.id} o={o} variant={variant} checked={isSelected(state, o.id)} onToggle={() => onToggle(o.id)} onWhy={onWhy} highlight={highlight === o.id} plan={pp}
                  open={!!openRows[o.id] || highlight === o.id} onOpen={(v) => setOpenRows({ ...openRows, [o.id]: v })} mandatoryExtra={!!extra} />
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

/** Korte mærker til den foldede linje: kun det, rådgiveren skal se uden at folde ud. */
function tags(o: ObsItem, plan?: PlanProps, mandatoryExtra?: boolean): { text: string; kind?: 'gap' | 'opp'; title?: string }[] {
  const t: { text: string; kind?: 'gap' | 'opp'; title?: string }[] = []
  if (mandatoryExtra) t.push({ text: 'Obligatorisk forudsætning', title: 'Vises under alle filtre, fordi det er et lovkrav eller en frist' })
  if (o.merged.length) t.push({ text: `Samler ${o.items.length} observationer`, title: o.items.map((it) => it.card.headline).join('\n') })
  if ((plan?.outcome === 'prioritize' && o.prepare) || (!plan && o.decisiveMissing.length)) t.push({ text: 'Afgørende mangel', kind: 'gap' })
  if (plan?.outcome === 'include_if' && o.condition) t.push({ text: o.dependsOn.length ? 'Afhænger af et andet punkt' : 'Betinget' })
  if (o.duties.length) t.push({ text: 'Oplysningspligt' })
  if (o.historyNote) t.push({ text: 'Drøftet for nylig' })
  if (o.opportunity) t.push({ text: 'Potentiel indtjening', kind: 'opp', title: `Potentiel indtjening for banken: ${o.opportunity} (A-058, flytter ikke punktet op)` })
  if (o.origin === 'assistant') t.push({ text: 'Tilføjet fra assistenten' })
  return t
}

function Row({ o, variant, checked, onToggle, onWhy, highlight, plan, open: openB, onOpen, mandatoryExtra }: { o: ObsItem; variant: Variant; checked: boolean; onToggle: () => void; onWhy: (id: string) => void; highlight: boolean; plan?: PlanProps; open?: boolean; onOpen?: (v: boolean) => void; mandatoryExtra?: boolean }) {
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
  if (variant === 'B') {
    const isOpen = !!openB
    const tg = tags(o, plan, mandatoryExtra)
    return (
      <li className={`${cls}${isOpen ? ' is-open' : ''}`} data-testid={`item-${o.id}`}>
        <div className="ra-main">
          <button type="button" className="ra-b-toggle" aria-expanded={isOpen} onClick={() => onOpen?.(!isOpen)} data-testid={`fold-${o.id}`}>
            <span className="ra-chev" aria-hidden="true">{isOpen ? '▾' : '▸'}</span>
            <Title item={o} />
          </button>
          <p className="ra-tags" data-testid={`tags-${o.id}`}><AreaMarks areas={areasOf(o)} />{!isOpen && tg.map((x) => <span key={x.text} title={x.title} data-testid={x.kind === 'opp' ? `opp-${o.id}` : undefined} className={x.kind ? `ra-tag ra-tag-${x.kind}` : 'ra-tag'}>{x.text}</span>)}</p>
          {isOpen && (
            <div className="ra-b-body">
              {o.merged.length ? <MergedList item={o} /> : <Observation item={o} clamp={false} />}
              {gap}
              <KindLine item={o} />
              <QuestionLine item={o} />
              <DutyLine item={o} />
              <HistoryLine item={o} />
              <OpportunityLine item={o} />
              <div className="ra-actions"><WhyLink item={o} onWhy={onWhy} /><AddedNote item={o} />{ctl}</div>
            </div>
          )}
        </div>
        <SelectBox item={o} checked={checked} onToggle={onToggle} />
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
