// Plancher til kunden: vælg til/fra, ret rækkefølgen, se planchen og hent alle valgte som PowerPoint.
// Funktion før udtryk (brugerens ønske 8/12): enkel liste til venstre, forhåndsvisning af den markerede til højre.

import { useMemo, useRef, useState } from 'react'
import type { CaseModel } from '../../domain/adapter'
import type { Action, WorkState } from '../../domain/state'
import { arrangeSlides, buildSlides, type Slide } from '../../domain/slides'
import { slidesToPptx } from '../../domain/pptx'
import { STANDARD, suggestModules } from '../../domain/moedekoncept'
import { selectedItems } from '../../domain/state'

export function SlidesView({ model, state, dispatch, pinned }: { model: CaseModel; state: WorkState; dispatch: (a: Action) => void; pinned: string[] }) {
  const all = useMemo(() => buildSlides(model, state, pinned), [model, state, pinned])
  const list = arrangeSlides(all, state)
  const [cur, setCur] = useState<string>(list[0]?.slide.id ?? '')
  const [busy, setBusy] = useState(false)
  const chosen = list.filter((x) => x.on).map((x) => x.slide)
  const current = list.find((x) => x.slide.id === cur)?.slide ?? list[0]?.slide
  const modules = useMemo(() => suggestModules(selectedItems(model, state)), [model, state])
  const [drag, setDrag] = useState<string | null>(null)
  const listRef = useRef<HTMLOListElement>(null)
  // Træk og slip (brugerens ønske 8/12) i stedet for pile; pil op/ned på grebet virker stadig for tastaturet.
  const move = (id: string, to: number, focus = false) => {
    const ids = list.map((x) => x.slide.id)
    const from = ids.indexOf(id)
    if (from < 0 || to < 0 || to >= ids.length || to === from) return
    ids.splice(from, 1)
    ids.splice(to, 0, id)
    dispatch({ type: 'slideOrder', ids })
    if (focus) requestAnimationFrame(() => listRef.current?.querySelector<HTMLElement>(`[data-grip="${CSS.escape(id)}"]`)?.focus())
  }
  const download = async () => {
    setBusy(true)
    try {
      const n = model.fixture.samba.customer_name.replace(/\s+/g, '_')
      await slidesToPptx(chosen, `Plancher_${n}_${model.meeting.date.slice(0, 10)}.pptx`)
    } finally { setBusy(false) }
  }
  return (
    <div className="sl" data-testid="slides-view">
      <div className="sl-pick">
        <p className="ra-label">Plancher, foreslået ud fra mødeplanen</p>
        <p className="mm-hint" data-testid="slides-hint">Træk en planche op eller ned for at ændre rækkefølgen.</p>
        <ol className="sl-list" ref={listRef}>
          {list.map(({ slide, on }, i) => (
            <li key={slide.id} className={`${on ? '' : 'is-off'}${current?.id === slide.id ? ' is-cur' : ''}${drag === slide.id ? ' is-drag' : ''}`} data-testid={`slide-${slide.id}`}
              draggable
              onDragStart={(e) => { setDrag(slide.id); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', slide.id) }}
              onDragEnd={() => setDrag(null)}
              onDragOver={(e) => { if (drag) e.preventDefault() }}
              onDrop={(e) => { e.preventDefault(); if (drag) move(drag, i); setDrag(null) }}>
              <span className="sl-grip" tabIndex={0} role="button" data-grip={slide.id} data-testid={`slide-grip-${slide.id}`}
                aria-label={`Flyt ${slide.name}: træk, eller brug pil op og ned`}
                onKeyDown={(e) => { if (e.key === 'ArrowUp') { e.preventDefault(); move(slide.id, i - 1, true) } if (e.key === 'ArrowDown') { e.preventDefault(); move(slide.id, i + 1, true) } }}>⠿</span>
              <input type="checkbox" checked={on} onChange={(e) => dispatch({ type: 'slideOn', id: slide.id, value: e.target.checked })} aria-label={`Med i præsentationen: ${slide.name}`} data-testid={`slide-on-${slide.id}`} />
              <button type="button" className="sl-name" onClick={() => setCur(slide.id)} aria-current={current?.id === slide.id}>
                {slide.name}<small>{slide.why}{slide.concept && <span className="sl-concept" data-testid={`concept-${slide.id}`}> · mødekoncept {slide.concept.no}</span>}</small>
              </button>
            </li>
          ))}
        </ol>
        <div className="sl-actions">
          <button type="button" className="ra-btn-primary" onClick={download} disabled={!chosen.length || busy} data-testid="download-pptx">
            {busy ? 'Danner …' : `Hent som PowerPoint (${chosen.length})`}
          </button>
          {state.slides && <button type="button" className="ra-why" onClick={() => dispatch({ type: 'slideReset' })} data-testid="slides-reset">Gendan forslag</button>}
        </div>
        <p className="sl-note">Plancherne er til kunden. Interne tal (KREN, HRG), lovkrav som intern kontrol, mangler og vurderinger kommer ikke med. Tekst fra faste skabeloner med motorens tal. Udkast, ikke godkendt af banken. Filen dannes på din computer.</p>
      </div>
      <div className="sl-preview">
        <p className="ra-label">Forhåndsvisning{current ? ` · ${list.findIndex((x) => x.slide.id === current.id) + 1} af ${list.length}` : ''}</p>
        {current && <SlidePreview s={current} />}
        <div className="sl-modules" data-testid="concept-modules">
          <p className="ra-label">Fra Lån & Spars mødekoncept</p>
          <p className="mm-hint">Indsæt selv fra bankens deck. Samba henviser kun til slidenummer og overskrift.</p>
          <ul>
            {STANDARD.map((r) => <li key={r.no}><b>{r.no}</b> {r.name} <small>fast</small></li>)}
            {modules.map(({ ref, because }) => <li key={ref.no} data-testid={`module-${ref.no}`} title={`Foreslået ud fra: ${because.join(', ')}`}><b>{ref.no}</b> {ref.name} <small>{because.join(' · ')}</small></li>)}
          </ul>
        </div>
      </div>
    </div>
  )
}

export function SlidePreview({ s }: { s: Slide }) {
  return (
    <div className={`sl-slide sl-${s.kind}`} data-testid="slide-preview">
      <div className="sl-kicker">{s.kicker}</div>
      <h2>{s.title}</h2>
      {s.kind === 'cover' && <><p className="sl-lead">{s.lead}</p><p className="sl-muted">{s.note}</p></>}
      {s.kind === 'request' && <p className="sl-quote">{s.lead}</p>}
      {s.tiles && <div className="sl-tiles">{s.tiles.map((t) => <div key={t.label}><span>{t.label}</span><b>{t.value}</b></div>)}</div>}
      {s.bullets && <div className="sl-cols">{s.bullets.map((g) => <div key={g.head}>{g.head && <h3>{g.head}</h3>}{g.head ? <ul>{g.items.map((x) => <li key={x}>{x}</li>)}</ul> : <ol>{g.items.map((x) => <li key={x}>{x}</li>)}</ol>}</div>)}</div>}
      {s.kind === 'point' && (
        <>
          {s.big ? (
            <div className="sl-bigrow"><div><div className="sl-big">{s.big}</div><p>{s.lead}</p></div>{s.note && <p>{s.note}</p>}</div>
          ) : s.lead ? <><p className="sl-lead">{s.lead}</p>{s.note && <p className="sl-muted">{s.note}</p>}</> : null}
          {s.scale && (
            <div className="sl-scale-wrap">
              <div className="sl-scale"><span className="b" style={{ left: `${s.scale.low}%`, width: `${s.scale.high - s.scale.low}%` }} /><span className="m" style={{ left: `${Math.min(100, s.scale.actual)}%` }} /></div>
              <div className="sl-axis"><span>0 %</span><span>{s.scale.label}</span><span>100 %</span></div>
            </div>
          )}
          {s.question && <div className="sl-q">Til drøftelse: {s.question}</div>}
        </>
      )}
      <div className="sl-foot">{s.footer}</div>
    </div>
  )
}
