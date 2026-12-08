// Fælles byggesten for observationslisten. Varianterne A/B/C bruger de samme dele og adskiller sig kun i layout.

import type { ObsItem } from '../../domain/adapter'
import type { PlanOutcome } from '../../domain/types'
import { DUTY_DA, DUTY_SHORT_DA, OUTCOME_DA } from '../../domain/labels'

export function SelectBox({ item, checked, onToggle, labelled }: { item: ObsItem; checked: boolean; onToggle: () => void; labelled?: boolean }) {
  return (
    <label className={`ra-check${labelled ? ' labelled' : ''}`} title={checked ? 'Med i mødematerialet' : 'Tilføj til mødematerialet'}>
      <input type="checkbox" checked={checked} onChange={onToggle} data-testid={`check-${item.id}`} />
      <span className="ra-check-box" aria-hidden="true" />
      <span className={labelled ? '' : 'sr-only'}>{labelled ? 'Med i mødematerialet' : `Til mødemateriale: ${item.title}`}</span>
    </label>
  )
}

export function MarkerText({ item }: { item: ObsItem }) {
  if (!item.marker) return null
  return <span className={`ra-marker ra-marker-${item.marker.kind}`}>{item.marker.text}</span>
}

export function Title({ item }: { item: ObsItem }) {
  return (
    <span className="ra-title">
      <MarkerText item={item} />
      {item.title}
      {item.timing && <span className="ra-timing"> · {item.timing}</span>}
    </span>
  )
}

export function Observation({ item, clamp = true }: { item: ObsItem; clamp?: boolean }) {
  return <p className={`ra-obs${clamp ? ' clamp' : ''}`}>{item.observation}</p>
}

/** Mødehistorik (A-055): neutral, nedtonet linje. Ingen farve, fordi den ikke bærer lovkrav eller mangel (UX P6). */
export function HistoryLine({ item }: { item: ObsItem }) {
  if (!item.historyNote) return null
  return <p className="ra-histline" data-testid={`history-${item.id}`}>{item.historyNote}</p>
}

/** A-058: forretningsmulighed for banken. Neutral linje; flytter ikke punktet op (kunden først, F-036). */
export function OpportunityLine({ item }: { item: ObsItem }) {
  if (!item.opportunity) return null
  return <p className="ra-histline" data-testid={`oppline-${item.id}`}><strong className="ra-tag-opp">Potentiel indtjening for banken:</strong> {item.opportunity}. Beløb i kr. kræver bankens indtjeningssatser [LSB leverer]. Kundens behov går først.</p>
}

/** Oplysningspligter på kortet. Neutral linje: pligten er en handling i mødet, ikke en mangel (UX P6). */
export function DutyLine({ item }: { item: ObsItem }) {
  if (!item.duties.length) return null
  return (
    <p className="ra-duties" data-testid={`duties-${item.id}`} title={item.duties.map((d) => DUTY_DA[d]).join('\n')}>
      <b>Oplysningspligt (MiFID II):</b> {item.duties.map((d) => DUTY_SHORT_DA[d]).join(' · ')}
    </p>
  )
}

/** Udfaldets betingelse eller forberedelse (A-057). Vises i stedet for "Afgørende mangel", så intet gentages. */
export function PlanLine({ item, outcome }: { item: ObsItem; outcome: PlanOutcome }) {
  if (outcome === 'include_if' && item.condition) {
    return <p className="ra-condline" data-testid={`cond-${item.id}`}><b>Medtag, hvis:</b> {lowerFirst(item.condition)}</p>
  }
  if (outcome === 'prioritize' && item.prepare) {
    const [head, ...rest] = item.prepare.split('; ')
    return <p className="ra-gapline" data-testid={`prep-${item.id}`}>Afgørende mangel, {lowerFirst(head.replace(/\.$/, ''))}{rest.length ? ` (+${rest.length})` : ''}</p>
  }
  if (outcome === 'omit' && item.omitReason) return <p className="ra-muted ra-omitline">{item.omitReason}</p>
  return null
}

function lowerFirst(s: string) { return s.charAt(0).toLowerCase() + s.slice(1) }

/** Rådgiverens styring af motorens forslag: skift udfald og flyt op/ned (hybrid intelligens). */
export function PlanControls({ item, outcome, changed, canUp, canDown, onOutcome, onMove }: {
  item: ObsItem; outcome: PlanOutcome; changed: boolean; canUp: boolean; canDown: boolean
  onOutcome: (o: PlanOutcome) => void; onMove: (dir: -1 | 1) => void
}) {
  return (
    <span className="ra-plan">
      <label className="ra-plan-sel">
        <span className="sr-only">Udfald for {item.title}</span>
        <select value={outcome} onChange={(e) => onOutcome(e.target.value as PlanOutcome)} data-testid={`outcome-${item.id}`}>
          {(['prioritize', 'include_if', 'omit'] as PlanOutcome[]).map((k) => <option key={k} value={k}>{OUTCOME_DA[k].replace(' …', '')}</option>)}
        </select>
      </label>
      <button type="button" className="ra-move" disabled={!canUp} onClick={() => onMove(-1)} aria-label={`Flyt op: ${item.title}`} data-testid={`up-${item.id}`}>↑</button>
      <button type="button" className="ra-move" disabled={!canDown} onClick={() => onMove(1)} aria-label={`Flyt ned: ${item.title}`} data-testid={`down-${item.id}`}>↓</button>
      {changed && <span className="ra-changed" data-testid={`changed-${item.id}`}>Ændret af dig (motoren: {OUTCOME_DA[item.outcome].replace(' …', '').toLowerCase()})</span>}
    </span>
  )
}

export function DecisiveLine({ item }: { item: ObsItem }) {
  if (!item.decisiveMissing.length) return null
  const first = item.decisiveMissing[0].replace(/\.$/, '')
  const more = item.decisiveMissing.length - 1
  return (
    <p className="ra-gapline">
      Afgørende mangel: {first}{more > 0 ? ` (+${more})` : ''}
    </p>
  )
}

export function WhyLink({ item, onWhy }: { item: ObsItem; onWhy: (id: string) => void }) {
  return (
    <button type="button" className="ra-why" onClick={() => onWhy(item.id)} aria-label={`Se hvorfor: ${item.title}`}>
      Se hvorfor
    </button>
  )
}

export function AddedNote({ item }: { item: ObsItem }) {
  return item.origin === 'assistant' ? <span className="ra-added">Tilføjet fra assistenten</span> : null
}

// --- UX-overdragelse 8/12 (DD-22): type, sammenlagte observationer og første spørgsmål --------------------------

const KIND_DA: Record<string, string> = {
  legal_requirement: 'Lovkrav', deadline: 'Frist', data_gap: 'Datamangel', conflict: 'Modstridende oplysninger',
  risk_flag: 'Faglig observation', finding: 'Faglig observation',
}
/** Antagelser, der er bankrammer (profilrammer og koncentrationsgrænse), ikke lov. Alle er fiktive/foreløbige. */
const BANK_FRAME = ['A-040', 'A-052', 'A-054']

export function kindOf(card: ObsItem['items'][number]['card']): string {
  if (card.card_type === 'product_proposal') return 'Produktmulighed'
  return KIND_DA[card.observation_kind ?? ''] ?? 'Faglig observation'
}

function frameOf(card: ObsItem['items'][number]['card']): string[] {
  return card.assumptions.filter((a) => BANK_FRAME.includes(a))
}

/** Hvilken slags punkt: lovkrav, bankramme, datamangel eller faglig observation/mulighed. Ét ord, ingen farve. */
export function KindLine({ item }: { item: ObsItem }) {
  const head = item.items[0].card
  const frames = [...new Set(item.items.flatMap((it) => frameOf(it.card)))]
  // Ved sammenlagte punkter står typen ved hver observation; her kun en eventuel bankramme
  if (item.merged.length && !frames.length) return null
  return (
    <p className="ra-kindline" data-testid={`kind-${item.id}`}>
      {!item.merged.length && <><b>Type:</b> {kindOf(head)}</>}
      {frames.length > 0 && <>{item.merged.length ? '' : ' · '}Bygger på bankramme ({frames.join(', ')}), antaget og ikke godkendt af banken</>}
    </p>
  )
}

/** De observationer, der er lagt sammen i punktet. Hver bevarer sin type og sit fund (sporbarhed). */
export function MergedList({ item }: { item: ObsItem }) {
  if (!item.merged.length) return null
  return (
    <div className="ra-merged" data-testid={`merged-${item.id}`}>
      <p className="ra-merged-h">Samler {item.items.length} observationer fra agenterne:</p>
      <ul>
        {item.items.map((it, i) => (
          <li key={it.card.card_id}>
            <b>{kindOf(it.card)}:</b> {i > 0 && <>{it.card.headline}. </>}
            {it.card.finding && <span className={i > 0 ? 'ra-muted' : undefined}>{it.card.finding}</span>}
          </li>
        ))}
      </ul>
    </div>
  )
}

export function QuestionLine({ item }: { item: ObsItem }) {
  if (!item.firstQuestion) return null
  return <p className="ra-qline" data-testid={`question-${item.id}`}><b>Første spørgsmål:</b> {item.firstQuestion}</p>
}
