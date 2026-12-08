// Mødemateriale: separat arbejdsvisning med de afkrydsede observationer (INTERACTION_SPEC §5).
// Tre adskilte tilstande pr. punkt: valgt (afkrydset) · fagligt vurderet · færdigbehandlet.
// Intet her vises for kunden; visningen er rådgiverens arbejdsmateriale.

import type { CaseModel } from '../../domain/adapter'
import { selectedFigures, selectedItems, type Action, type WorkState } from '../../domain/state'
import { DUTY_DA, WHO_DA } from '../../domain/labels'
import { sambaDate } from '../../domain/format'
import { MarkerText } from '../assistant/parts'
import { PlanLog } from '../assistant/AssistantPanel'

export function MaterialView({ model, state, dispatch, onBack, pinned = [] }: { model: CaseModel; state: WorkState; dispatch: (a: Action) => void; onBack: () => void; pinned?: string[] }) {
  const items = selectedItems(model, state)
  const approved = items.filter((o) => state.approved[o.id]).length
  const done = items.filter((o) => state.done[o.id]).length
  const docs = new Map<string, { description: string; who: string; titles: string[] }>()
  for (const o of items) for (const it of o.items) for (const m of it.card.missing_fields) {
    if (!m.decisive || m.field === 'need.confidence') continue
    const d = docs.get(m.field) ?? { description: m.description, who: WHO_DA[m.who_can_supply] ?? m.who_can_supply, titles: [] }
    if (!d.titles.includes(o.title)) d.titles.push(o.title)
    docs.set(m.field, d)
  }
  // Oplysningspligter for de valgte punkter, samlet én gang til mødet (MiFID II art. 24-25)
  const duties = new Map<string, string[]>()
  for (const o of items) for (const d of o.duties) duties.set(d, [...(duties.get(d) ?? []), o.title])
  const figs = selectedFigures(model, state, pinned)
  const s = model.fixture.samba
  return (
    <main className="mm" aria-label="Mødemateriale" data-testid="material-view">
      <button type="button" className="samba-crumb" onClick={onBack}>Tilbage til sagen</button>
      <h1 className="samba-title">Mødemateriale</h1>
      <div className="samba-customer"><b>Kunde:</b> {s.customer_name} ({s.customer_no}) · Møde {sambaDate(model.meeting.date)}</div>

      <div className="mm-note">
        Rådgiverens arbejdsmateriale. Afkrydsning er ikke en faglig godkendelse, og interne vurderinger vises ikke for kunden.
      </div>
      {model.byOutcome && (
        <div className={`mm-plan${state.planApproved ? ' is-approved' : ''}`} data-testid="material-plan">
          {state.planApproved
            ? `Mødeplanen er godkendt af rådgiveren (${state.planApproved.changes} ${state.planApproved.changes === 1 ? 'ændring' : 'ændringer'} af motorens forslag).`
            : 'Mødeplanen er ikke godkendt endnu. Godkend den i rådgivningsassistenten, før den bruges.'}
          {state.log.length > 0 && <PlanLog state={state} />}
        </div>
      )}

      <div className="mm-grid">
        <section className="mm-list">
          <p className="mm-status" data-testid="material-status">{items.length} valgt · {approved} fagligt vurderet · {done} færdigbehandlet</p>
          {items.length === 0 && <p className="ra-muted">Ingen punkter er valgt. Kryds punkter af i rådgivningsassistenten.</p>}
          <ol>
            {items.map((o) => {
              const c = o.items[0].card
              const by = state.selection[o.id]?.by
              return (
                <li key={o.id} className={`mm-item${state.done[o.id] ? ' is-done' : ''}`} data-testid={`mm-${o.id}`}>
                  <h3><MarkerText item={o} />{o.title}</h3>
                  <p>{o.observation}</p>
                  {o.merged.length > 0 && (
                    <ul className="mm-merged" data-testid={`mm-merged-${o.id}`}>
                      {o.items.slice(1).map((it) => <li key={it.card.card_id}>Samlet med: {it.card.headline}</li>)}
                    </ul>
                  )}
                  {c.significance && o.items.length === 1 && <p className="ra-muted">{c.significance}</p>}
                  {c.first_question && <p className="mm-q">Spørg kunden: {c.first_question}</p>}
                  <div className="mm-controls">
                    <label><input type="checkbox" checked={!!state.approved[o.id]} onChange={(e) => dispatch({ type: 'approve', id: o.id, value: e.target.checked })} data-testid={`approve-${o.id}`} /> Fagligt vurderet</label>
                    <label><input type="checkbox" checked={!!state.done[o.id]} onChange={(e) => dispatch({ type: 'done', id: o.id, value: e.target.checked })} data-testid={`done-${o.id}`} /> Færdigbehandlet</label>
                    <button type="button" className="ra-btn-text" onClick={() => dispatch({ type: 'toggle', id: o.id })}>Fjern fra mødemateriale</button>
                    <span className="ra-muted mm-by">{by === 'forvalg' ? 'Forvalgt af assistenten' : 'Valgt af dig'}</span>
                  </div>
                </li>
              )
            })}
          </ol>
        </section>
        <aside className="mm-side">
          {figs.length > 0 && (
            <>
              <h2 className="ra-label">Nøgletal</h2>
              <table className="mm-figs" data-testid="material-figures">
                <tbody>
                  {figs.filter((f) => f.group !== 'bank').map((f) => (
                    <tr key={f.id}><th scope="row">{f.label}</th><td>{f.status === 'known' ? f.display : 'Mangler'}{f.compare ? ` (${f.compare.gap_da}, ramme ${f.compare.range_da} antaget)` : ''}</td></tr>
                  ))}
                  {figs.some((f) => f.group === 'bank') && <tr><th colSpan={2} className="mm-figs-sub">Internt forretningsperspektiv (vises ikke for kunden)</th></tr>}
                  {figs.filter((f) => f.group === 'bank').map((f) => (
                    <tr key={f.id}><th scope="row">{f.label}</th><td>{f.status === 'known' ? f.display : 'Mangler'}</td></tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
          {duties.size > 0 && (
            <>
              <h2 className="ra-label">Oplysningspligter i mødet</h2>
              <ul className="ra-missing" data-testid="material-duties">
                {[...duties.entries()].map(([d, t]) => (
                  <li key={d}>{DUTY_DA[d]} <span className="ra-muted">({t.length} {t.length === 1 ? 'punkt' : 'punkter'})</span></li>
                ))}
              </ul>
            </>
          )}
          <h2 className="ra-label">Skal indhentes før mødet</h2>
          {docs.size === 0 ? <p className="ra-muted">Ingen afgørende mangler i de valgte punkter.</p> : (
            <ul className="ra-missing">
              {[...docs.entries()].map(([f, d]) => (
                <li key={f} className="decisive">{d.description} <span className="ra-muted">({d.who})</span></li>
              ))}
            </ul>
          )}
        </aside>
      </div>
      <div className="samba-footer">
        <button className="samba-btn-ghost" type="button" onClick={onBack}>Tilbage</button>
        <button className="samba-btn-red" type="button" onClick={() => window.print()}>Udskriv</button>
      </div>
    </main>
  )
}
