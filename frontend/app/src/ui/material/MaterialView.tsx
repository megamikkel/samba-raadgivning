// Mødemateriale: rådgiverens arbejdspapir til selve mødet (INTERACTION_SPEC §5, omlagt 8/12 efter brugerens ønske).
// Siden svarer på tre spørgsmål i rækkefølge: Før mødet (hvad skal indhentes) · I mødet (dagsorden: hvad tager jeg op,
// hvad spørger jeg om, hvilke pligter) · Efter mødet (vurderet / færdigbehandlet pr. punkt). Nøgletal står til højre.
// Tre adskilte tilstande pr. punkt bevares: valgt (på dagsordenen) · fagligt vurderet · færdigbehandlet.
// Intet her vises for kunden. Siden kan printes på A4.

import { useState } from 'react'
import type { CaseModel } from '../../domain/adapter'
import { selectedFigures, selectedItems, type Action, type WorkState } from '../../domain/state'
import { DUTY_DA, DUTY_SHORT_DA, WHO_DA } from '../../domain/labels'
import { sambaDate } from '../../domain/format'
import { MarkerText } from '../assistant/parts'
import { PlanLog } from '../assistant/AssistantPanel'
import { SlidesView } from './SlidesView'

export function MaterialView({ model, state, dispatch, onBack, pinned = [] }: { model: CaseModel; state: WorkState; dispatch: (a: Action) => void; onBack: () => void; pinned?: string[] }) {
  const [showLog, setShowLog] = useState(false)
  const [tab, setTab] = useState<'sheet' | 'slides'>('sheet')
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
  const customerFigs = figs.filter((f) => f.group !== 'bank')
  const bankFigs = figs.filter((f) => f.group === 'bank')
  const s = model.fixture.samba
  const nLog = state.log.length
  return (
    <main className="mm" aria-label="Mødemateriale" data-testid="material-view">
      <button type="button" className="samba-crumb mm-noprint" onClick={onBack}>Tilbage til sagen</button>
      <h1 className="samba-title">Mødemateriale</h1>
      <div className="samba-customer"><b>Kunde:</b> {s.customer_name} ({s.customer_no}) · Møde {sambaDate(model.meeting.date)}</div>

      <div className="mm-tabs mm-noprint" role="tablist" aria-label="Mødemateriale">
        <button type="button" role="tab" aria-selected={tab === 'sheet'} onClick={() => setTab('sheet')} data-testid="tab-sheet">Mit mødeark</button>
        <button type="button" role="tab" aria-selected={tab === 'slides'} onClick={() => setTab('slides')} data-testid="tab-slides">Plancher til kunden</button>
      </div>

      {tab === 'slides' ? <SlidesView model={model} state={state} dispatch={dispatch} pinned={pinned} /> : <>
      <div className="mm-sheet">
        <div className="mm-main">
          <section className="mm-sec mm-request">
            <h2 className="ra-label">Kundens mødeønske</h2>
            <p className="mm-request-text">"{model.meeting.request}"</p>
            {model.byOutcome && (
              <p className={`mm-plan${state.planApproved ? ' is-approved' : ''}`} data-testid="material-plan">
                {state.planApproved
                  ? `Mødeplanen er godkendt af rådgiveren (${state.planApproved.changes} ${state.planApproved.changes === 1 ? 'ændring' : 'ændringer'} af motorens forslag).`
                  : 'Mødeplanen er ikke godkendt endnu. Godkend den i mødeforberedelsen, før den bruges.'}
                {nLog > 0 && <> <button type="button" className="ra-why mm-noprint" onClick={() => setShowLog(!showLog)} data-testid="material-log-toggle">{showLog ? 'Skjul ændringer' : `Vis ændringer (${nLog})`}</button></>}
              </p>
            )}
            {showLog && nLog > 0 && <PlanLog state={state} />}
          </section>

          <section className="mm-sec" aria-label="Før mødet" data-testid="material-before">
            <h2 className="mm-h">Før mødet</h2>
            {docs.size === 0 ? <p className="ra-muted mm-small">Intet afgørende skal indhentes til de valgte punkter.</p> : (
              <ul className="mm-docs">
                {[...docs.entries()].map(([f, d]) => (
                  <li key={f}><span className="mm-box" aria-hidden="true" />{d.description.replace(/\.$/, '')} <span className="ra-muted">({d.who.toLowerCase()})</span></li>
                ))}
              </ul>
            )}
          </section>

          <section className="mm-sec mm-list" aria-label="Dagsorden">
            <div className="mm-h-row">
              <h2 className="mm-h">Dagsorden</h2>
              <p className="mm-status" data-testid="material-status">{items.length} valgt · {approved} fagligt vurderet · {done} færdigbehandlet</p>
            </div>
            {items.length === 0 && <p className="ra-muted">Ingen punkter er valgt. Kryds punkter af i mødeforberedelsen.</p>}
            <ol>
              {items.map((o, i) => {
                const c = o.items[0].card
                return (
                  <li key={o.id} className={`mm-item${state.done[o.id] ? ' is-done' : ''}`} data-testid={`mm-${o.id}`}>
                    <span className="mm-n" aria-hidden="true">{i + 1}</span>
                    <div className="mm-body">
                      <h3><MarkerText item={o} />{o.title}</h3>
                      <p>{o.observation}</p>
                      {c.first_question && <p className="mm-q"><b>Spørg kunden:</b> {c.first_question}</p>}
                      {o.duties.length > 0 && <p className="mm-duty"><b>Oplysningspligt:</b> {o.duties.map((d) => DUTY_SHORT_DA[d]).join(' · ')}</p>}
                    </div>
                    <div className="mm-controls">
                      <label><input type="checkbox" checked={!!state.approved[o.id]} onChange={(e) => dispatch({ type: 'approve', id: o.id, value: e.target.checked })} data-testid={`approve-${o.id}`} /> Fagligt vurderet</label>
                      <label><input type="checkbox" checked={!!state.done[o.id]} onChange={(e) => dispatch({ type: 'done', id: o.id, value: e.target.checked })} data-testid={`done-${o.id}`} /> Færdigbehandlet</label>
                      <button type="button" className="ra-btn-text mm-noprint" onClick={() => dispatch({ type: 'toggle', id: o.id })} aria-label={`Fjern fra mødemateriale: ${o.title}`}>Fjern</button>
                    </div>
                  </li>
                )
              })}
            </ol>
            {duties.size > 0 && (
              <div className="mm-duties" data-testid="material-duties">
                <b>Oplysningspligter i mødet:</b>
                <ul>{[...duties.entries()].map(([d, t]) => <li key={d}>{DUTY_DA[d]} <span className="ra-muted">({t.length} {t.length === 1 ? 'punkt' : 'punkter'})</span></li>)}</ul>
              </div>
            )}
          </section>
        </div>

        <aside className="mm-side" aria-label="Nøgletal">
          {figs.length > 0 && (
            <>
              <h2 className="ra-label">Nøgletal</h2>
              <div data-testid="material-figures">
              <dl className="mm-figs">
                {customerFigs.map((f) => (
                  <div key={f.id}>
                    <dt>{f.compare ? `Aktieandel mod profil ${f.compare.profile}` : f.label}</dt>
                    <dd>{f.status === 'known' ? f.display : 'Mangler'}</dd>
                    {f.compare && <small className="mm-fig-note">{f.compare.gap_da} · ramme {f.compare.low}–{f.compare.high} % antaget ({f.compare.parameter})</small>}
                  </div>
                ))}
              </dl>
              {bankFigs.length > 0 && (
                <>
                  <h3 className="mm-figs-sub">Internt (vises ikke for kunden)</h3>
                  <dl className="mm-figs">
                    {bankFigs.map((f) => (
                      <div key={f.id}><dt>{f.label.replace(', bankens indtjening pr. år', '').replace(' (1-10, 10 er bedst)', '')}</dt><dd>{f.status === 'known' ? f.display : 'Mangler'}</dd></div>
                    ))}
                  </dl>
                </>
              )}
              </div>
            </>
          )}
          <p className="mm-note">Rådgiverens arbejdsmateriale. Afkrydsning er ikke en faglig godkendelse, og interne vurderinger vises ikke for kunden.</p>
        </aside>
      </div>
      <div className="samba-footer mm-noprint">
        <button className="samba-btn-ghost" type="button" onClick={onBack}>Tilbage</button>
        <button className="samba-btn-red" type="button" onClick={() => window.print()}>Udskriv</button>
      </div>
      </>}
    </main>
  )
}
