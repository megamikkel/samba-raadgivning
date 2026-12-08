// Separat prototypevisning: sammenlign varianterne A/B/C på samme fiktive kunde. Erstatter ikke tidligere prototyper.
// URL: #/?v=B&tk=TK-07

import { useEffect, useMemo, useState } from 'react'
import { CASES, CASE_IDS, INDEX } from '../domain/data'
import { SimulatedProvider } from '../assistant/provider'
import { Workspace } from '../ui/Workspace'
import type { Variant } from '../ui/assistant/ObservationList'

const VARIANTS: { id: Variant; name: string }[] = [
  { id: 'A', name: 'Kompakte Cue Cards' },
  { id: 'B', name: 'Samlet observationsliste (valgt)' },
  { id: 'C', name: 'Kompakt fold-ud-liste' },
]

function readHash(): { v: Variant; tk: string } {
  const q = new URLSearchParams(location.hash.replace(/^#\/?\??/, ''))
  const v = (q.get('v') ?? 'B').toUpperCase() as Variant
  const tk = q.get('tk') ?? 'TK-07'
  return { v: ['A', 'B', 'C'].includes(v) ? v : 'B', tk: CASES[tk] ? tk : 'TK-07' }
}

export function PrototypeApp() {
  const [{ v, tk }, setNav] = useState(readHash)
  const [reset, setReset] = useState(0)
  const provider = useMemo(() => new SimulatedProvider(INDEX), [])
  useEffect(() => {
    const on = () => setNav(readHash())
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  const go = (nv: Variant, ntk: string) => { location.hash = `/?v=${nv}&tk=${ntk}` }

  return (
    <>
      <div className="proto-bar" role="region" aria-label="Prototypevisning">
        <strong>Prototype</strong>
        <span className="proto-fict">Fiktive testkunder · sprogmodel: Claude Sonnet 5.5, forudberegnet · ikke godkendt af banken</span>
        <span className="proto-spacer" />
        <div className="proto-seg" role="radiogroup" aria-label="Variant">
          {VARIANTS.map((x) => (
            <button key={x.id} type="button" role="radio" aria-checked={v === x.id} onClick={() => go(x.id, tk)} data-testid={`variant-${x.id}`}>
              {x.id}. {x.name}
            </button>
          ))}
        </div>
        <label className="proto-case">
          <span className="sr-only">Testkunde</span>
          <select value={tk} onChange={(e) => go(v, e.target.value)} data-testid="case-select">
            {CASE_IDS.map((id) => {
              const i = INDEX.index.find((x) => x.id === id)
              return <option key={id} value={id}>{id} · {i?.subject}</option>
            })}
          </select>
        </label>
        <button type="button" className="proto-reset" onClick={() => setReset((n) => n + 1)}>Nulstil</button>
      </div>
      <Workspace key={tk} fx={CASES[tk]} variant={v} provider={provider} resetToken={reset} />
    </>
  )
}
