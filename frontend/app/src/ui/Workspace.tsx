// Arbejdsfladen. Standard (8/12): mødeforberedelsen står i Sambas indholdsfelt ved siden af sagen ('samlet').
// 'kolonne' er den tidligere opstilling med assistenten som egen kolonne til højre (til sammenligning).

import { useEffect, useMemo, useReducer, useState } from 'react'
import { buildCase } from '../domain/adapter'
import { initialState, load, loadPinned, reducer, save, savePinned } from '../domain/state'
import type { CaseFixture } from '../domain/types'
import type { AssistantProvider } from '../assistant/provider'
import type { Variant } from './assistant/ObservationList'
import { SambaCase } from './samba/SambaCase'
import { AssistantPanel } from './assistant/AssistantPanel'
import { MaterialView } from './material/MaterialView'
import { KeyFigureStrip } from './assistant/KeyFigures'

export type Layout = 'samlet' | 'kolonne'

export function Workspace({ fx, variant, provider, resetToken, layout = 'samlet' }: { fx: CaseFixture; variant: Variant; provider: AssistantProvider; resetToken: number; layout?: Layout }) {
  const base = useMemo(() => buildCase(fx), [fx])
  const [state, dispatch] = useReducer(reducer, undefined, () => load(fx.samba.case_id, initialState(base)))
  const model = useMemo(() => buildCase(fx, state.added), [fx, state.added])
  const [view, setView] = useState<'sag' | 'materiale'>('sag')
  const [tab, setTab] = useState<'beskeder' | 'opgaver'>('opgaver')
  const [figsOpen, setFigsOpen] = useState(false)
  const [oppFocus, setOppFocus] = useState(false)   // DD-27: fremhæv punkter med ny forretning (KREN)   // 'Alle nøgletal' åbnes i mødeforberedelsen
  const [pinned, setPinned] = useState<string[]>(loadPinned)   // personlige, fastgjorte nøgletal (alle sager)
  const onPin = (id: string, value: boolean) => {
    const next = value ? [...pinned.filter((x) => x !== id), id] : pinned.filter((x) => x !== id)
    setPinned(next)
    savePinned(next)
    // Fastgør = også med på denne sag; fjern fastgørelse rører ikke sagens eget valg
    if (value) dispatch({ type: 'figure', id, value: true })
  }

  useEffect(() => { dispatch({ type: 'reset', state: load(fx.samba.case_id, initialState(base)) }); setView('sag'); setOppFocus(false) }, [fx, base])
  useEffect(() => { if (resetToken) dispatch({ type: 'reset', state: initialState(base) }) }, [resetToken, base])
  useEffect(() => { save(fx.samba.case_id, state) }, [fx, state])

  if (view === 'materiale') {
    return <div className="ws ws-material"><MaterialView model={model} state={state} dispatch={dispatch} onBack={() => setView('sag')} pinned={pinned} /></div>
  }
  const panel = (embedded: boolean) => (
    <AssistantPanel model={model} state={state} dispatch={dispatch} variant={variant} provider={provider} onOpenMaterial={() => setView('materiale')} embedded={embedded} figsOpen={figsOpen} onFigsOpen={setFigsOpen} pinned={pinned} onPin={onPin} oppFocus={oppFocus} onOppFocus={setOppFocus} />
  )
  // Brugerens ønske 8/12: nøgletallene står i Samba-sagen (venstre side) ved siden af sagens opgaver (DD-21)
  const figures = <KeyFigureStrip model={model} state={state} dispatch={dispatch} onOpenAll={() => setFigsOpen(true)} pinned={pinned} oppFocus={oppFocus} onOppFocus={setOppFocus} />
  if (layout === 'samlet') {
    // Brugerens ønske 8/12: mødeforberedelsen i Sambas indholdsfelt ved siden af sagen, ikke som adskilt kolonne
    return <div className="ws-int"><SambaCase fx={fx} tab={tab} onTab={setTab} side={panel(true)} figures={figures} /></div>
  }
  return (
    <div className="ws">
      <div className="ws-left"><SambaCase fx={fx} tab={tab} onTab={setTab} figures={figures} /></div>
      {panel(false)}
    </div>
  )
}
