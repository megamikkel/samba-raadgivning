// Mødets faglige overblik (DD-23): kompakte tekstknapper under kundens mødeønske. Klik filtrerer listen; afkrydsning,
// udfald og rækkefølge ændres ikke. Standard er det samlede overblik. Rollen står med tekst (ingen farvekode).

import type { Overview } from '../../domain/overview'
import { ROLE_DA, ROLE_LONG_DA } from '../../domain/overview'
import { AreaMark } from './AreaMark'

export function AreaOverview({ overview, area, onArea }: { overview: Overview; area: string | null; onArea: (a: string | null) => void }) {
  const cur = overview.areas.find((a) => a.key === area)
  return (
    <div className="ra-areas" data-testid="area-overview">
      <h3 className="ra-label" id="ra-areas-h">Mødets faglige overblik</h3>
      <div className="ra-area-row" role="group" aria-labelledby="ra-areas-h">
        <button type="button" className="ra-area" aria-pressed={!area} onClick={() => onArea(null)} data-testid="area-alle">
          Alle <span className="ra-area-n">{overview.total}</span>
        </button>
        {overview.areas.map((a) => (
          <button key={a.key} type="button" className={`ra-area ra-area-${a.role}`} aria-pressed={area === a.key} title={ROLE_LONG_DA[a.role]}
            onClick={() => onArea(area === a.key ? null : a.key)} data-testid={`area-${a.key}`}
            aria-label={`${a.label}, ${ROLE_DA[a.role]}, ${a.count} ${a.count === 1 ? 'punkt' : 'punkter'}`}>
            <AreaMark area={a.key} label={false} />{a.label} <span className="ra-area-role">{ROLE_DA[a.role]}</span> <span className="ra-area-n">{a.count}</span>
          </button>
        ))}
      </div>
      <p className="ra-area-note" aria-live="polite" data-testid="area-note">
        {cur
          ? <>{ROLE_LONG_DA[cur.role]}. Viser områdets punkter og obligatoriske forudsætninger; dine afkrydsninger ændres ikke. <button type="button" className="ra-why" onClick={() => onArea(null)}>Vis alle</button></>
          : <>Samlet overblik{overview.crossCutting > 0 ? `: ${overview.crossCutting} tværgående ${overview.crossCutting === 1 ? 'punkt tæller' : 'punkter tæller'} under flere områder, "Alle" tæller hvert punkt én gang` : ''}.</>}
      </p>
    </div>
  )
}
