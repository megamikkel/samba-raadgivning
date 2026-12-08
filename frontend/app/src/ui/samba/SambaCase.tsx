// Venstre side: det eksisterende Samba-sagsbillede, genskabt så tæt på skærmbilledet som muligt.
// Indhold er fiktivt (testkunder). Knapperne er attrapper uden funktion i prototypen.

import type { ReactNode } from 'react'
import type { CaseFixture } from '../../domain/types'
import { sambaDate, shortDate } from '../../domain/format'

const Edit = ({ red }: { red?: boolean }) => (
  <svg className={`samba-edit${red ? ' red' : ''}`} viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.3">
    <path d="M2 4h6M2 4v10h10V8" /><path d="M7 9l1.2-2.6L13 1.6l1.4 1.4-4.8 4.8L7 9z" />
  </svg>
)
const Tick = () => (
  <svg className="tick" viewBox="0 0 12 12" aria-label="leveret" fill="none" stroke="currentColor" strokeWidth="1.2"><path d="M2 6.5l2.6 2.6L10 3.6" /></svg>
)
const ChatIcon = () => (
  <svg viewBox="0 0 12 12" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.1"><circle cx="6" cy="6" r="4.6" /><path d="M4 5.5h4M4 7h2.5" /></svg>
)
const ListIcon = () => (
  <svg viewBox="0 0 12 12" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.3"><path d="M1 3l1 1 1.6-2M5 3h6M1 7l1 1 1.6-2M5 7h6M5 10.5h6" /></svg>
)
const Star = () => (
  <svg viewBox="0 0 12 12" width="11" height="11" aria-hidden="true" fill="#6f6f6f"><path d="M6 1l1.5 3.2 3.4.4-2.5 2.3.7 3.4L6 8.6 2.9 10.3l.7-3.4L1.1 4.6l3.4-.4z" /></svg>
)

export function SambaCase({ fx, tab, onTab, side, figures }: { fx: CaseFixture; tab: 'beskeder' | 'opgaver'; onTab: (t: 'beskeder' | 'opgaver') => void; side?: ReactNode; figures?: ReactNode }) {
  const s = fx.samba
  const kunde = `${s.customer_name} (${s.customer_no})`
  return (
    <main className="samba-case" aria-label="Samba-sag">
      <button className="samba-crumb" type="button">Salgsoverblik</button>
      <h1 className="samba-title">{s.subject} <Edit /></h1>
      <div className="samba-customer"><b>Kunde:</b> {kunde} <Star /> <Edit red /></div>

      <div className={side ? 'samba-body' : undefined}>
      <div className={side ? 'samba-body-main' : undefined}>
      <div className="samba-boxes">
        <section className="samba-box" aria-label="Advisor">
          <div className="samba-box-head"><b>Advisor</b><span>{s.advisor_status}</span></div>
          <div className="samba-box-bar"><button type="button">Åbn sag</button></div>
        </section>
        <section className="samba-box" aria-label="Sag II">
          <div className="samba-box-head"><b>Sag II</b><span>{s.sag2_status}</span></div>
          <div className="samba-box-bar">
            <button type="button">Åbn sag</button><button type="button">Skift tilknyttet sag</button>
            <button type="button">Fjern tilknytning</button><button type="button">Overfør filer</button>
          </div>
        </section>
      </div>

      <div className="samba-activity-row">
        <button className="samba-btn-teal" type="button">Tilføj aktivitet <span aria-hidden="true">⌄</span></button>
      </div>

      <div className="samba-tabs" role="tablist" aria-label="Sagens faner">
        <button className="samba-tab" role="tab" aria-selected={tab === 'beskeder'} onClick={() => onTab('beskeder')} type="button">
          <ChatIcon /><span className="samba-tab-label">Beskeder</span>
        </button>
        <button className="samba-tab" role="tab" aria-selected={tab === 'opgaver'} onClick={() => onTab('opgaver')} type="button">
          <ListIcon /><span><span className="samba-tab-label">Opgaver</span><small>Tidsfrist: {shortDate(s.deadline)}</small></span>
        </button>
      </div>

      <div className="samba-sheet" role="tabpanel">
        {tab === 'beskeder' ? (
          <p className="samba-messages">Ingen beskeder i sagen (prototype).</p>
        ) : (
          <>
            <div className="samba-created">Oprettet af {s.adviser}</div>
            <dl className="samba-fields">
              <div className="samba-field"><dt>Tidsfrist <Edit /></dt><dd>{sambaDate(s.deadline)}</dd></div>
              <div className="samba-field"><dt>Emne <Edit /></dt><dd>{s.subject}</dd></div>
              <div className="samba-field"><dt>Rådgiver <Edit /></dt><dd>{s.adviser}</dd></div>
              <div className="samba-field"><dt>Kunde <Edit /></dt><dd>{kunde}</dd></div>
              <div className="samba-field"><dt>Børn <Edit /></dt><dd>{s.children ?? ''}</dd></div>
              <div className="samba-field"><dt>Intern kommentar <Edit /></dt><dd>{s.internal_comment}</dd></div>
            </dl>
            <div className="samba-afbryd"><button className="samba-pill" type="button">Afbryd</button></div>
            <div className={figures ? 'samba-tasks-row' : undefined}>
            <div>
            <h2 className="samba-h2">Opgaver til {s.customer_name} <button className="samba-pill" type="button">+ Tilføj</button></h2>
            <ul className="samba-tasks">
              {s.tasks.filter((t) => t.status !== 'ikke_relevant').map((t) => (
                <li key={t.nr}>
                  <span>{t.titel}</span>
                  {t.status === 'leveret' ? <Tick /> : <span className="pending">{t.status === 'delvis' ? 'Delvist leveret' : 'Afventer kunden'}</span>}
                </li>
              ))}
            </ul>
            </div>
            {figures && <div className="samba-figures">{figures}</div>}
            </div>
          </>
        )}
      </div>
      <div className="samba-footer">
        <button className="samba-btn-ghost" type="button">Annullér</button>
        <button className="samba-btn-red" type="button">Gem sag og luk</button>
      </div>
      </div>
      {side && <div className="samba-body-side">{side}</div>}
      </div>
    </main>
  )
}
