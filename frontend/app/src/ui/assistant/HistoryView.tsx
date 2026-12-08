// Mødehistorik (A-055): tidligere møder, emner og opgaver. Vises i højre panel i stedet for listen, som "Se hvorfor"
// (ingen tredje kolonne, UX P2). Ingen farver: historik er hverken lovkrav eller afgørende mangel (UX P6).

import type { CaseModel } from '../../domain/adapter'
import type { HistoryTask } from '../../domain/types'
import { sambaDate } from '../../domain/format'

function shortNum(iso: string): string {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  return `${d}/${m} ${y}`
}

function Task({ t, onShow, known }: { t: HistoryTask; onShow: (cardId: string) => void; known: boolean }) {
  const status = t.status === 'done' && t.closed_at ? `løst ${shortNum(t.closed_at)}` : t.status_da
  return (
    <li className={`ra-htask st-${t.status}`} data-testid={`htask-${t.task_id}`}>
      <span>{t.text}</span>
      <span className="ra-muted"> · {t.owner_da} · {status}</span>
      {t.note && <span className="ra-hnote">{t.note}</span>}
      {t.status !== 'done' && t.linked_card_id && known && (
        <button type="button" className="ra-why" onClick={() => onShow(t.linked_card_id!)}>Vis punktet</button>
      )}
    </li>
  )
}

export function HistoryView({ model, onBack, onShow }: { model: CaseModel; onBack: () => void; onShow: (cardId: string) => void }) {
  const h = model.history
  return (
    <div className="ra-whyview" data-testid="history-view">
      <button type="button" className="ra-back" onClick={onBack}>‹ Tilbage til opmærksomhedspunkter</button>
      <div className="ra-why-head">
        <h3>Mødehistorik</h3>
        <p className="ra-muted">
          Emner drøftet inden for {h?.window_months ?? 3} måneder nedtones, medmindre kunden selv har bedt om dem.
          Uløste og mangelfulde opgaver løftes. Foreløbig regel ({h?.assumption ?? 'A-055'}), fiktive møder.
        </p>
      </div>
      {!h || h.meetings.length === 0 ? (
        <p className="ra-muted">Ingen tidligere møder registreret.</p>
      ) : (
        h.meetings.map((m) => (
          <section key={m.meeting_id} className="ra-why-block" data-testid={`hmeeting-${m.meeting_id}`}>
            <h4>{sambaDate(m.date)}{m.kind ? ` · ${m.kind}` : ''}</h4>
            <p>
              {m.topics_da.join(', ')}
              <span className="ra-muted"> · {m.days_before} dage før mødet{m.within_window ? '' : ', uden for vinduet'}</span>
            </p>
            {m.summary && <p className="ra-muted">{m.summary.replace(/^\[OPFUNDET\]\s*/, '')}</p>}
            {m.tasks.length > 0 && (
              <ul className="ra-htasks">
                {m.tasks.map((t) => <Task key={t.task_id} t={t} onShow={onShow} known={!!model.cardIndex[t.linked_card_id ?? '']} />)}
              </ul>
            )}
          </section>
        ))
      )}
    </div>
  )
}
