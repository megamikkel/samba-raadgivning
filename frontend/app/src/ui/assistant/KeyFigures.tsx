// Nøgletal til mødet (A-059, DD-21; videreudviklet 8/12 efter UX-overdragelsen, DD-24).
//   - Mødeemnet styrer forslaget (backend); rådgiveren kan tilføje, fjerne og fastgøre (personligt, på tværs af sager).
//   - Relaterede tal samles: aktieandel og profil står på én skala med rammen, når rammen er kendt. Uden ramme: ingen konklusion.
//   - Kilde og dato står én gang, når de er ens; ellers ved tallet. Klik på et tal viser kilde, dato og beregning.
//   - Bankens tal (KREN, HRG) står adskilt fra kundens økonomi som et diskret, internt forretningsperspektiv.
// Ingen farver ud over den faglige: en manglende oplysning vises som mangel (UX P6). Ukendt vises aldrig som nul.

import { useMemo, useState } from 'react'
import type { CaseModel } from '../../domain/adapter'
import { arrange, selectedFigures, type Action, type WorkState } from '../../domain/state'
import type { KeyFigure } from '../../domain/types'

function dmy(iso?: string | null): string | null {
  if (!iso) return null
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  return `${d}/${m} ${y}`
}

function srcText(f: KeyFigure): string {
  if (f.status !== 'known') return f.status === 'missing' ? 'Mangler i sagen' : 'Findes ikke i testdata'
  const d = dmy(f.as_of)
  return `${f.source_da}${d ? ` · ${d}` : ''}`
}

function Source({ f }: { f: KeyFigure }) {
  return <span className="kf-src">{srcText(f)}</span>
}

export interface PinProps { pinned: string[]; onPin: (id: string, value: boolean) => void }

const isBank = (f: KeyFigure) => f.group === 'bank'

/** Hvorfor står tallet her: motorens forslag, rådgiverens fastgørelse eller eget tilvalg. */
function why(f: KeyFigure, pinned: string[]): string {
  if (f.suggested_reason) return `Foreslået: ${f.suggested_reason.replace(/^Relevant, fordi /, '').replace(/\.$/, '')}`
  if (pinned.includes(f.id)) return 'Fastgjort af dig (vises på alle sager)'
  return 'Tilføjet af dig'
}

/** Rækken af nøgletal i Samba-sagen, ved siden af "Opgaver til …". */
export function KeyFigureStrip({ model, state, dispatch, onOpenAll, pinned = [], oppFocus = false, onOppFocus }: { model: CaseModel; state: WorkState; dispatch: (a: Action) => void; onOpenAll: () => void; pinned?: string[]; oppFocus?: boolean; onOppFocus?: (v: boolean) => void }) {
  const kf = model.fixture.pipeline.key_figures
  const [open, setOpen] = useState<string | null>(null)
  if (!kf) return null
  const figs = selectedFigures(model, state, pinned)
  const customer = figs.filter((f) => !isBank(f))
  const bank = figs.filter(isBank)
  // Aktieandel og profil på én skala, når rammen er kendt; profilen står da i sammenligningen og ikke som egen flise
  const cmp = customer.find((f) => f.id === 'inv.aktieandel' && f.status === 'known' && f.compare)
  const tiles = customer.filter((f) => !(cmp && f.id === 'inv.profil'))
  // Fælles kilde og dato kun for de tal, hvor de faktisk er ens; afvigende står ved tallet
  const known = tiles.filter((f) => f.status === 'known' && f !== cmp)
  const counts = new Map<string, number>()
  for (const f of known) counts.set(srcText(f), (counts.get(srcText(f)) ?? 0) + 1)
  const common = [...counts.entries()].sort((a, b) => b[1] - a[1])[0]
  const commonSrc = common && common[1] >= 2 ? common[0] : null
  const remove = (f: KeyFigure) => dispatch({ type: 'figure', id: f.id, value: false })
  // DD-27: ny forretning i mødet (A-058). Antal, ikke beløb: indtjeningssatser kræver banken [LSB leverer]
  const opps = arrange(model, state).flatMap((s) => s.items).filter((o) => o.opportunity)
  const nOpp = opps.length
  // A-060: samlet skøn (fiktive satser) for de muligheder, hvor volumen er kendt
  const krenHigh = opps.reduce((n, o) => n + (o.kren?.annual_high ?? 0), 0)
  return (
    <section className="kf" aria-label="Nøgletal til mødet" data-testid="key-figures">
      <div className="kf-head">
        <h3 className="ra-label">Nøgletal til mødet</h3>
        <button type="button" className="ra-why" onClick={onOpenAll} data-testid="open-figures">Alle nøgletal ({kf.items.length})</button>
      </div>
      {customer.length === 0 && bank.length === 0 ? <p className="ra-muted">Ingen nøgletal valgt. Find dem under "Alle nøgletal".</p> : (
        <ul className="kf-grid">
          {cmp && <CompareTile f={cmp} profile={customer.find((f) => f.id === 'inv.profil')} open={open === cmp.id} onOpen={(v) => setOpen(v ? cmp.id : null)} onRemove={() => remove(cmp)} pinned={pinned} />}
          {tiles.filter((f) => f !== cmp).map((f) => {
            const isOpen = open === f.id
            const own = f.status !== 'known' || srcText(f) !== commonSrc
            return (
              <li key={f.id} className={`kf-tile${f.status !== 'known' ? ' is-missing' : ''}${isOpen ? ' is-open' : ''}`} data-testid={`kf-${f.id}`}>
                <button type="button" className="kf-tile-btn" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : f.id)} data-testid={`kf-open-${f.id}`}>
                  <span className="kf-label">{f.label}</span>
                  <span className="kf-val">{f.status === 'known' ? f.display : 'Mangler'}</span>
                </button>
                {typeof f.share === 'number' && f.share >= 0 && f.share <= 1 && (
                  <span className="kf-bar" aria-hidden="true"><span style={{ width: `${Math.round(f.share * 100)}%` }} /></span>
                )}
                {(own || isOpen) && <Source f={f} />}
                {pinned.includes(f.id) && !f.suggested_reason && <span className="kf-src">Fastgjort</span>}
                {isOpen && <FigureDetail f={f} pinned={pinned} />}
                <button type="button" className="kf-x" aria-label={`Fjern ${f.label} fra mødet`} onClick={() => remove(f)}>×</button>
              </li>
            )
          })}
        </ul>
      )}
      {commonSrc && <p className="kf-common" data-testid="kf-common">Kilde, medmindre andet står ved tallet: {commonSrc}</p>}
      {bank.length > 0 && (
        <div className="kf-bank" data-testid="kf-bank" title="Bankens egne tal. Vises ikke for kunden og ændrer ikke mødeplanens rækkefølge. Opfundet til demo (A-059).">
          <span className="kf-bank-h">Internt forretningsperspektiv:</span>
          {bank.map((f) => (
            <span key={f.id} className="kf-bank-item" data-testid={`kf-${f.id}`}>
              {f.label.replace(', bankens indtjening pr. år', '').replace(' (1-10, 10 er bedst)', '')} <b>{f.status === 'known' ? f.display : 'Mangler'}</b>{' '}
              <Source f={f} />
              <button type="button" className="kf-x kf-x-inline" aria-label={`Fjern ${f.label} fra mødet`} onClick={() => remove(f)}>×</button>
            </span>
          ))}
          {nOpp > 0 && (
            <button type="button" className={`kf-opp${oppFocus ? ' is-on' : ''}`} aria-pressed={oppFocus} onClick={() => onOppFocus?.(!oppFocus)} data-testid="kf-opp"
              title="Punkter i mødeplanen med mulighed for ny forretning, der kan øge KREN. Skønnet er bankens regnemåde (volumen × årlig sats) med fiktive satser (A-060). Rækkefølgen ændres ikke.">
              {oppFocus ? 'Vis alle punkter igen' : `↑ ${nOpp} ${nOpp === 1 ? 'mulighed' : 'muligheder'} for ny forretning i mødet${krenHigh > 0 ? ` · op til ca. ${krenHigh.toLocaleString('da-DK')} kr./år` : ''}`}
            </button>
          )}
          <span className="kf-bank-note">Vises ikke for kunden.</span>
        </div>
      )}
    </section>
  )
}

function FigureDetail({ f, pinned }: { f: KeyFigure; pinned: string[] }) {
  return (
    <span className="kf-detail" data-testid={`kf-detail-${f.id}`}>
      {f.expression && <span>Beregning: {f.expression}</span>}
      <span>{why(f, pinned)}</span>
    </span>
  )
}

/** Aktieandel mod profilens ramme: ramme, faktisk andel og afvigelse på én vandret skala (0–100 %). */
function CompareTile({ f, profile, open, onOpen, onRemove, pinned }: { f: KeyFigure; profile?: KeyFigure; open: boolean; onOpen: (v: boolean) => void; onRemove: () => void; pinned: string[] }) {
  const c = f.compare!
  const clamp = (v: number) => Math.max(0, Math.min(100, v))
  const label = `Aktieandel ${f.display} mod profil ${c.range_da}: ${c.gap_da}. Rammen er en antagelse (${c.parameter}).`
  return (
    <li className={`kf-tile kf-cmp${open ? ' is-open' : ''}`} data-testid="kf-compare">
      <button type="button" className="kf-tile-btn" aria-expanded={open} onClick={() => onOpen(!open)}>
        <span className="kf-label">Aktieandel i depotet mod profil {c.profile}</span>
        <span className="kf-val">{f.display} <span className="kf-cmp-gap">{c.gap_da}</span></span>
      </button>
      <span className="kf-scale" role="img" aria-label={label} data-testid="kf-scale">
        <span className="kf-scale-band" style={{ left: `${clamp(c.low)}%`, width: `${clamp(c.high) - clamp(c.low)}%` }} />
        <span className="kf-scale-mark" style={{ left: `${clamp(c.actual)}%` }} />
      </span>
      <span className="kf-scale-axis" aria-hidden="true"><span>0 %</span><span>Ramme {c.low}–{c.high} %</span><span>100 %</span></span>
      <span className="kf-src">Ramme antaget ({c.parameter}){profile ? ` · profil: ${srcText(profile)}` : ''}</span>
      {open && (
        <span className="kf-detail" data-testid="kf-detail-compare">
          <span>Rammen {c.range_da} er en antagelse ({c.parameter}, {c.parameter_status}), ikke en verificeret bankregel.</span>
          <span>Beregning: {f.expression}</span>
          <span>Afvigelse: {c.expression}</span>
          <span>{why(f, pinned)}</span>
        </span>
      )}
      <button type="button" className="kf-x" aria-label={`Fjern ${f.label} fra mødet`} onClick={onRemove}>×</button>
    </li>
  )
}

/** Alle nøgletal: søg, tag med i mødet og fastgør. Vises i panelet i stedet for listen. */
export function FiguresView({ model, state, dispatch, onBack, pinned = [], onPin }: { model: CaseModel; state: WorkState; dispatch: (a: Action) => void; onBack: () => void } & Partial<PinProps>) {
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
  const on = (id: string) => state.figures?.[id] ?? pinned.includes(id)
  return (
    <div className="ra-whyview" data-testid="figures-view">
      <button type="button" className="ra-back" onClick={onBack}>‹ Tilbage til opmærksomhedspunkter</button>
      <div className="ra-why-head">
        <h3>Alle nøgletal</h3>
        <p className="ra-muted">Foreslået ud fra mødeønsket og mødeplanen. Sæt flueben for at tage et nøgletal med på denne sag. "Fastgør" viser det på alle sager oven i mødets forslag, uden at skjule dem. KREN og HRG er opfundet til demo ({kf.assumption}).</p>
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
                  <input type="checkbox" checked={on(f.id)} disabled={f.status === 'not_in_dataset'}
                    onChange={(e) => dispatch({ type: 'figure', id: f.id, value: e.target.checked })} data-testid={`fig-${f.id}`} />
                  <span className="kf-row-label">{f.label}{kf.suggested.includes(f.id) && <span className="ra-muted"> · foreslået</span>}</span>
                </label>
                <span className="kf-row-val">{f.display}</span>
                <Source f={f} />
                {onPin && f.status !== 'not_in_dataset' && (
                  <button type="button" className="kf-pin" aria-pressed={pinned.includes(f.id)} onClick={() => onPin(f.id, !pinned.includes(f.id))} data-testid={`pin-${f.id}`}
                    aria-label={`${pinned.includes(f.id) ? 'Fjern fastgørelse af' : 'Fastgør'} ${f.label}`}>
                    {pinned.includes(f.id) ? 'Fastgjort' : 'Fastgør'}
                  </button>
                )}
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  )
}
