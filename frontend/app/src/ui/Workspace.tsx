// Arbejdsfladen. Standard (8/12): mødeforberedelsen står i Sambas indholdsfelt ved siden af sagen ('samlet').
// 'kolonne' er den tidligere opstilling med assistenten som egen kolonne til højre (til sammenligning).

import { useEffect, useMemo, useReducer, useState } from 'react'
import { buildCase } from '../domain/adapter'
import { initialState, load, reducer, save } from '../domain/state'
import type { CaseFixture } from '../domain/types'
import type { AssistantProvider } from '../assistant/provider'
import type { Variant } from './assistant/ObservationList'
import { SambaCase } from './samba/SambaCase'
import { AssistantPanel } from './assistant/AssistantPanel'
import { MaterialView } from './material/MaterialView'

export type Layout = 'samlet' | 'kolonne'

export function Workspace({ fx, variant, provider, resetToken, layout = 'samlet' }: { fx: CaseFixture; variant: Variant; provider: AssistantProvider; resetToken: number; layout?: Layout }) {
  const base = useMemo(() => buildCase(fx), [fx])
  const [state, dispatch] = useReducer(reducer, undefined, () => load(fx.samba.case_id, initialState(base)))
  const model = useMemo(() => buildCase(fx, state.added), [fx, state.added])
  const [view, setView] = useState<'sag' | 'materiale'>('sag')
  const [tab, setTab] = useState<'beskeder' | 'opgaver'>('opgaver')

  useEffect(() => { dispatch({ type: 'reset', state: load(fx.samba.case_id, initialState(base)) }); setView('sag') }, [fx, base])
  useEffect(() => { if (resetToken) dispatch({ type: 'reset', state: initialState(base) }) }, [resetToken, base])
  useEffect(() => { save(fx.samba.case_id, state) }, [fx, state])

  if (view === 'materiale') {
    return <div className="ws ws-material"><MaterialView model={model} state={state} dispatch={dispatch} onBack={() => setView('sag')} /></div>
  }
  const panel = (embedded: boolean) => (
    <AssistantPanel model={model} state={state} dispatch={dispatch} variant={variant} provider={provider} onOpenMaterial={() => setView('materiale')} embedded={embedded} />
  )
  if (layout === 'samlet') {
    // Brugerens ønske 8/12: mødeforberedelsen i Sambas indholdsfelt ved siden af sagen, ikke som adskilt kolonne
    return <div className="ws-int"><SambaCase fx={fx} tab={tab} onTab={setTab} side={panel(true)} /></div>
  }
  return (
    <div className="ws">
      <div className="ws-left"><SambaCase fx={fx} tab={tab} onTab={setTab} /></div>
      {panel(false)}
    </div>
  )
}
