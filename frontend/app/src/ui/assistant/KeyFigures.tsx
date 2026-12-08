// Nøgletal til mødet (A-059, DD-21): de mest væsentlige nøgletal fra Salgsoverblikket vist i selve
// mødeforberedelsen, så rådgiveren ikke skal skifte skærm. Alle nøgletal kan fremsøges og tages med.
// Ingen farver ud over den faglige: en manglende oplysning vises som mangel (UX P6).

import { useMemo, useState } from 'react'
import type { CaseModel } from '../../domain/adapter'
import { selectedFigures, type Action, type WorkState } from '../../domain/state'
import type { KeyFigure } from '../../domain/types'

function dmy(iso?: string | null): string | null {
  if (!iso) return null
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  return `${d}/${m} ${y}`
}

function Source({ f }: { f: KeyFigure }) {
  if (f.status !== 'known') return <span className="kf-src">{f.status === 'missing' ? 'Mangler i sagen' : 'Findes ikke i testdata'}</span>
  const d = dmy(f.as_of)
  return <span className="kf-src">{f.source_da}{d ? ` · ${d}` : ''}</span>
}

/** Rækken af nøgletal i mødeforberedelsen. */
export function KeyFigureStrip({ model, state, dispatch, onOpenAll }: { model: CaseModel; state: WorkState; dispatch: (a: Action) => void; onOpenAll: () => void }) {
  const kf = model.fixture.pipeline.key_figures
  if (!kf) return null
  const figs = selectedFigures(model, state)
  return (
    <section className="kf" aria-label="Nøgletal til mødet" data-testid="key-figures">
      <div className="kf-head">
        <h3 className="ra-label">Nøgletal til mødet</h3>
        <button type="button" className="ra-why" onClick={onOpenAll} data-testid="open-figures">Alle nøgletal ({kf.items.length})</button>
      </div>
      {figs.length === 0 ? <p className="ra-muted">Ingen nøgletal valgt. Find dem under "Alle nøgletal".</p> : (
        <ul className="kf-grid">
          {figs.map((f) => (
            <li key={f.id} className={`kf-tile${f.status !== 'known' ? ' is-missing' : ''}`} data-testid={`kf-${f.id}`} title={f.suggested_reason ?? 'Tilføjet af dig'}>
              <span className="kf-label">{f.label}</span>
              <span className="kf-val">{f.status === 'known' ? f.display : 'Mangler'}</span>
              {typeof f.share === 'number' && f.share >= 0 && f.share <= 1 && (
                <span className="kf-bar" aria-hidden="true"><span style={{ width: `${Math.round(f.share * 100)}%` }} /></span>
              )}
              <Source f={f} />
              <button type="button" className="kf-x" aria-label={`Fjern ${f.label} fra mødet`} onClick={() => dispatch({ type: 'figure', id: f.id, value: false })}>×</button>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

/** Alle nøgletal: søg og tag med i mødeforberedelse og mødemateriale. Vises i panelet i stedet for listen. */
export function FiguresView({ model, state, dispatch, onBack }: { model: CaseModel; state: WorkState; dispatch: (a: Action) => void; onBack: () => void }) {
  const kf = model.fixture.pipeline.key_figures
  const [q, setQ] = useState('')
  const groups = useMemo(() => {
    const t = q.trim().toLowerCase()
    const items = (kf?.items ?? []).filter((f) => !t || `${f.label} ${f.group_da} ${f.display}`.toLowerCase().includes(t))
    const g = new Map<string, KeyFigure[]>()
    for (const f of items) g.set(f.group_da, [...(g.get(f.group_da) ?? []), f])
    return [...g.entries()]
  }, [kf, q])
  if (!kf) return null
  return (
    <div className="ra-whyview" data-testid="figures-view">
      <button type="button" className="ra-back" onClick={onBack}>‹ Tilbage til opmærksomhedspunkter</button>
      <div className="ra-why-head">
        <h3>Alle nøgletal</h3>
        <p className="ra-muted">Foreslået ud fra mødeønsket og mødeplanen. Sæt flueben for at tage et nøgletal med i mødeforberedelsen og mødematerialet. KREN og HRG er opfundet til demo ({kf.assumption}).</p>
      </div>
      <label className="kf-search">
        <span className="ra-sr">Søg i nøgletal</span>
        <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Søg, fx depot, pension eller KREN" data-testid="figure-search" id="kf-search" />
      </label>
      {groups.length === 0 && <p className="ra-muted">Ingen nøgletal matcher "{q}".</p>}
      {groups.map(([g, fs]) => (
        <section key={g} className="ra-why-block">
          <h4>{g}</h4>
          <ul className="kf-rows">
            {fs.map((f) => (
              <li key={f.id} className={f.status !== 'known' ? 'is-missing' : ''}>
                <label>
                  <input type="checkbox" checked={!!state.figures?.[f.id]} disabled={f.status === 'not_in_dataset'}
                    onChange={(e) => dispatch({ type: 'figure', id: f.id, value: e.target.checked })} data-testid={`fig-${f.id}`} />
                  <span className="kf-row-label">{f.label}{kf.suggested.includes(f.id) && <span className="ra-muted"> · foreslået</span>}</span>
                </label>
                <span className="kf-row-val">{f.display}</span>
                <Source f={f} />
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  )
}
