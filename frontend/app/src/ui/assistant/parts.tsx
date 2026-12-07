// Fælles byggesten for observationslisten. Varianterne A/B/C bruger de samme dele og adskiller sig kun i layout.

import type { ObsItem } from '../../domain/adapter'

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
