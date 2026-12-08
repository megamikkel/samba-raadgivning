// Fælles byggesten for observationslisten. Varianterne A/B/C bruger de samme dele og adskiller sig kun i layout.

import type { ObsItem } from '../../domain/adapter'
import type { PlanOutcome } from '../../domain/types'
import { DUTY_DA, DUTY_SHORT_DA } from '../../domain/labels'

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
  const k = item.kren
  return (
    <p className="ra-histline" data-testid={`oppline-${item.id}`}>
      <strong className="ra-tag-opp">Potentiel indtjening for banken:</strong> {item.opportunity}.{' '}
      {k ? <>Skøn for KREN: <b>{k.display_da}</b> ({k.products.map((p) => p.expression).join('; ')}). Bankens regnemåde med fiktive satser ({k.assumption}). </>
        : 'Intet skøn i kr., fordi beløbet ikke er kendt. '}
      Kundens behov går først.
    </p>
  )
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
/** Én beslutning pr. punkt (DD-31): Prioritér · Måske · Ikke relevant. Motorens forslag er forvalgt; et klik flytter punktet
 *  til den rette gruppe og logges. "Prioritér" = på dagsordenen og med i mødematerialet; rækkefølgen rettes i Mit mødeark. */
const CHOICES: { k: PlanOutcome; text: string; tid: string; title: string }[] = [
  { k: 'prioritize', text: 'Prioritér', tid: 'med', title: 'Prioritér: på dagsordenen og med i mødematerialet' },
  { k: 'include_if', text: 'Måske', tid: 'maaske', title: 'Måske: tages op, hvis der er tid, eller hvis kunden spørger' },
  { k: 'omit', text: 'Ikke relevant', tid: 'ikke', title: 'Ikke relevant: udeladt fra overblikket (intet slettes)' },
]

export function Choice({ item, outcome, onOutcome }: { item: ObsItem; outcome: PlanOutcome; onOutcome: (o: PlanOutcome) => void }) {
  return (
    <span className="ra-choice" role="radiogroup" aria-label={`Til mødet: ${item.title}`} data-testid={`choice-${item.id}`}>
      {CHOICES.map((c) => (
        <button key={c.k} type="button" role="radio" aria-checked={outcome === c.k} title={c.title}
          className={`${outcome === c.k ? 'is-on' : ''}${item.outcome === c.k ? ' is-engine' : ''}`}
          onClick={() => { if (outcome !== c.k) onOutcome(c.k) }} data-testid={`choice-${c.tid}-${item.id}`}>{c.text}</button>
      ))}
    </span>
  )
}

/** Kun markeringen af, at rådgiveren har ændret motorens forslag (valget sker i Choice). */
export function PlanControls({ item, changed }: { item: ObsItem; changed: boolean }) {
  if (!changed) return null
  return <span className="ra-plan"><span className="ra-changed" data-testid={`changed-${item.id}`}>Ændret af dig (motoren: {CHOICES.find((c) => c.k === item.outcome)?.text.toLowerCase()})</span></span>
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
