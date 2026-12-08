// Pensionens aldre på én akse (A-061): alder i dag, ønsket stop, tidligste udbetaling og folkepensionsalder.
// Alle tal kommer fra backend (pensionsagentens beregninger); komponenten tegner kun.
import type { PensionTimeline as PT } from '../../domain/types'

export function PensionTimeline({ t }: { t: PT }) {
  const e = t.earliest_payout
  const ages = [...t.markers.map((m) => m.age), e.low, e.high].filter((x): x is number => x != null)
  if (ages.length < 2) return null
  const lo = Math.min(...ages) - 1
  const hi = Math.max(...ages) + 1
  const x = (a: number) => `${((a - lo) / (hi - lo)) * 100}%`
  const stop = t.planned_stop
  const short = stop != null && e.high != null && stop < e.high
  return (
    <figure className="pt" data-testid="pension-timeline" aria-label="Pensionens aldre">
      <figcaption className="pt-head">Pensionens aldre</figcaption>
      <div className="pt-axis" role="img" aria-label={[...t.markers.map((m) => m.label), `Tidligste udbetaling ${e.display}`].join('. ')}>
        <span className="pt-line" />
        {e.low != null && e.high != null && e.status === 'range' && (
          <span className="pt-bracket" style={{ left: x(e.low), width: `calc(${x(e.high)} - ${x(e.low)})` }} />
        )}
        {[...new Set([e.low, e.high])].filter((a): a is number => a != null).map((a) => (
          <span key={`e${a}`} className="pt-mark pt-e" style={{ left: x(a) }} data-testid="pt-band"><span className="pt-dot" /><span className="pt-age">{a}</span></span>
        ))}
        {stop != null && e.high != null && short && (
          <span className="pt-short" style={{ left: x(Math.max(stop, e.low ?? stop)), width: `calc(${x(e.high)} - ${x(Math.max(stop, e.low ?? stop))})` }} />
        )}
        {t.markers.map((m) => (
          <span key={m.id} className={`pt-mark pt-${m.id}`} style={{ left: x(m.age) }} data-testid={`pt-${m.id}`}>
            <span className="pt-dot" /><span className="pt-age">{m.age}</span>
          </span>
        ))}
      </div>
      <ul className="pt-legend">
        {t.markers.map((m) => (
          <li key={m.id} className={`pt-l-${m.id}`}><span className="pt-key" />{m.label} <span className="pt-src">({m.source_da})</span></li>
        ))}
        <li className={`pt-l-earliest${e.status === 'unknown' ? ' is-unknown' : ''}`} data-testid="pt-earliest"><span className="pt-key" />Tidligste udbetaling: <b>{e.display}</b> <span className="pt-src">({e.basis})</span></li>
      </ul>
      {t.attention_da && <p className="pt-attn" data-testid="pt-attention">{t.attention_da}</p>}
      <p className="pt-note">{e.condition_da}{t.years_without_state_pension != null && t.years_without_state_pension > 0 ? ` ${t.years_without_state_pension} år fra ønsket stop til folkepension.` : ''}</p>
    </figure>
  )
}

/** Det ene pensionspunkt, tidslinjen hører til: tidligste udbetaling, ellers stop før folkepension. */
export function timelineTarget(ids: string[]): string | null {
  return ids.find((id) => id.endsWith('/PEN-UDBET')) ?? ids.find((id) => id.endsWith('/PEN-STOP')) ?? null
}
