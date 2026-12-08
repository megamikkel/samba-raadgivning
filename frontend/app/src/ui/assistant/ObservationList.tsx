// Observationslisten i tre varianter inden for samme framework (UI_COMPONENTS.md §3):
//   A  Klassiske kompakte Cue Cards   (hver observation i sin egen lette boks)
//   B  Samlet observationsliste        (én liste, overskrifter der foldes ud; brugerens ønske 8/12)
//   C  Kompakt fold-ud-liste            (én linje pr. observation, fold ud for observation og "Se hvorfor")

import { useEffect, useRef, useState } from 'react'
import type { CaseModel, ObsItem } from '../../domain/adapter'
import { arrange, effectiveOutcome, isSelected, planChanged, type WorkState } from '../../domain/state'
import type { PlanOutcome } from '../../domain/types'
import { PensionTimeline, timelineTarget } from './PensionTimeline'
import type { PensionTimeline as PT } from '../../domain/types'
import { AddedNote, DecisiveLine, DutyLine, HistoryLine, OpportunityLine, Observation, PlanControls, PlanLine, SelectBox, Title, WhyLink } from './parts'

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
  /** DD-27: fremhæv punkter med ny forretning; de øvrige tones ned. Rækkefølgen ændres ikke (F-036). */
  oppFocus?: boolean
  onOppFocus?: (v: boolean) => void
}

interface PlanProps { outcome: PlanOutcome; changed: boolean; canUp: boolean; canDown: boolean; onOutcome: (o: PlanOutcome) => void; onMove: (d: -1 | 1) => void }

/** Altid synlige: lovkrav, frister, "skal håndteres", afgørende mangler og egne tilføjelser. */
function mustShow(o: ObsItem): boolean {
  return !!o.marker || o.decisiveMissing.length > 0 || o.origin === 'assistant'
}

export function ObservationList({ model, state, variant, onToggle, onWhy, onOutcome, onMove, highlight, openRows: or, setOpenRows: sor, oppFocus = false, onOppFocus }: Props) {
  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({})
  const [localOpen, setLocalOpen] = useState<Record<string, boolean>>({})
  const openRows = or ?? localOpen
  const setOpenRows = sor ?? setLocalOpen
  const groups = arrange(model, state)
  const plan = model.byOutcome && onOutcome && onMove
  const shown = groups.flatMap((g) => g.items.map((o) => o.id))
  const anyOpen = shown.some((id) => openRows[id])
  const pt = model.fixture.pipeline.pension_timeline ?? null
  const ptTarget = pt ? timelineTarget(groups.flatMap((g) => g.items.map((o) => o.id))) : null
  const nOpp = groups.reduce((n, g) => n + g.items.filter((o) => o.opportunity).length, 0)
  const ref = useRef<HTMLDivElement>(null)
  // Ved tænd: rul til det første punkt med ny forretning, så fremhævningen ses med det samme
  useEffect(() => {
    if (oppFocus) ref.current?.querySelector('.ra-item.is-opp')?.scrollIntoView?.({ block: 'center', behavior: 'smooth' })
  }, [oppFocus])
  return (
    <div ref={ref} className={`ra-list ra-list-${variant}${oppFocus && nOpp ? ' is-oppfocus' : ''}`} data-variant={variant}>
      {variant === 'B' && (
        <div className="ra-colhead">
          <span>Opmærksomhedspunkter · <button type="button" className="ra-why" onClick={() => setOpenRows(anyOpen ? {} : Object.fromEntries(shown.map((id) => [id, true])))} data-testid="toggle-all">
            {anyOpen ? 'Fold alle sammen' : 'Fold alle ud'}
          </button>{nOpp > 0 && <> · <button type="button" className={`ra-opp-toggle${oppFocus ? ' is-on' : ''}`} aria-pressed={oppFocus} onClick={() => onOppFocus?.(!oppFocus)} data-testid="opp-count">{nOpp} med potentiel indtjening</button></>}</span>
          <span aria-hidden="true">Til møde</span>
        </div>
      )}
      {groups.filter((s) => s.items.length).map((sec) => {
        const all = expandedSections[sec.key]
        // "Udelad fra overblikket": skjult, indtil rådgiveren folder gruppen ud (intet er slettet)
        const collapsed = sec.key === 'omit' && !all
        const visible = collapsed ? [] : all ? sec.items : sec.items.filter((o, i) => i < SHOW_FIRST || mustShow(o) || (oppFocus && !!o.opportunity))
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
                return <Row key={o.id} o={o} variant={variant} checked={isSelected(state, o.id)} onToggle={() => onToggle(o.id)} onWhy={onWhy} highlight={highlight === o.id} plan={pp} pt={o.id === ptTarget ? pt : null}
                  open={!!openRows[o.id] || highlight === o.id} onOpen={(v) => setOpenRows({ ...openRows, [o.id]: v })} />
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
function tags(o: ObsItem, plan?: PlanProps, pt?: PT | null): { text: string; kind?: 'gap' | 'opp' | 'pt'; title?: string }[] {
  const t: { text: string; kind?: 'gap' | 'opp' | 'pt'; title?: string }[] = []
  if (pt) t.push({ text: `Tidligste udbetaling: ${pt.earliest_payout.display}`, kind: 'pt', title: pt.attention_da ?? 'Pensionens aldre vises, når punktet foldes ud (A-061)' })
  if ((plan?.outcome === 'prioritize' && o.prepare) || (!plan && o.decisiveMissing.length)) t.push({ text: 'Afgørende mangel', kind: 'gap' })
  if (plan?.outcome === 'include_if' && o.condition) t.push({ text: o.dependsOn.length ? 'Afhænger af et andet punkt' : 'Betinget' })
  if (o.duties.length) t.push({ text: 'Oplysningspligt' })
  if (o.historyNote) t.push({ text: 'Drøftet for nylig' })
  if (o.opportunity) t.push({
    text: o.kren ? `Potentiel indtjening ${o.kren.display_da.replace(' pr. år', '/år')}` : 'Potentiel indtjening', kind: 'opp',
    title: `Potentiel indtjening for banken: ${o.opportunity}${o.kren ? `. Skøn for KREN (fiktive satser, ${o.kren.assumption}): ${o.kren.products.map((p) => p.expression).join('; ')}` : ''} (A-058, flytter ikke punktet op)`,
  })
  if (o.origin === 'assistant') t.push({ text: 'Tilføjet fra assistenten' })
  return t
}

function Row({ o, variant, checked, onToggle, onWhy, highlight, plan, open: openB, onOpen, pt }: { o: ObsItem; variant: Variant; checked: boolean; onToggle: () => void; onWhy: (id: string) => void; highlight: boolean; plan?: PlanProps; open?: boolean; onOpen?: (v: boolean) => void; pt?: PT | null }) {
  const [open, setOpen] = useState(mustShow(o))
  const gap = plan && (plan.outcome === 'include_if' ? !!o.condition : plan.outcome === 'prioritize' ? !!o.prepare : false)
    ? <PlanLine item={o} outcome={plan!.outcome} /> : plan?.outcome === 'omit' ? <PlanLine item={o} outcome="omit" /> : <DecisiveLine item={o} />
  const ctl = plan ? <PlanControls item={o} {...plan} /> : null
  const cls = `ra-item ra-item-${variant}${o.marker ? ` has-marker marker-${o.marker.kind}` : ''}${checked ? ' is-selected' : ''}${highlight ? ' is-highlight' : ''}${o.opportunity ? ' is-opp' : ''}`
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
    const tg = tags(o, plan, pt)
    return (
      <li className={`${cls}${isOpen ? ' is-open' : ''}`} data-testid={`item-${o.id}`}>
        <div className="ra-main">
          <button type="button" className="ra-b-toggle" aria-expanded={isOpen} onClick={() => onOpen?.(!isOpen)} data-testid={`fold-${o.id}`}>
            <span className="ra-chev" aria-hidden="true">{isOpen ? '▾' : '▸'}</span>
            <Title item={o} />
          </button>
          {!isOpen && tg.length > 0 && (
            <p className="ra-tags">{tg.map((x) => <span key={x.text} title={x.title} data-testid={x.kind === 'opp' ? `opp-${o.id}` : x.kind === 'pt' ? 'pt-tag' : undefined} className={x.kind ? `ra-tag ra-tag-${x.kind}` : 'ra-tag'}>{x.text}</span>)}</p>
          )}
          {isOpen && (
            <div className="ra-b-body">
              <Observation item={o} clamp={false} />
              {gap}
              <DutyLine item={o} />
              {pt && <PensionTimeline t={pt} />}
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
