import { useEffect, useState } from 'react';
import * as Tooltip from '@radix-ui/react-tooltip';
import { CaseShell } from './shell/CaseShell';
import { CommandCenter } from './directions/a/CommandCenter';
import { Briefing } from './directions/b/Briefing';
import { Workspace } from './directions/c/Workspace';
import { DevBar, Overview, type Direction } from './chooser/DesignChooser';
import { ComponentGallery } from './chooser/ComponentGallery';
import { ErrorState, Skeleton } from './design-system/primitives';
import { useCase, useCaseList } from './state/hooks';

/**
 * Rute i hash (kun bogstaver, tal og bindestreg, så den virker i artefaktviseren):
 * #oversigt · #komponenter · #a-tk-04 · #b-tk-06 · #c-tk-07
 */
type Route = { page: 'oversigt' } | { page: 'komponenter' } | { page: 'retning'; dir: Direction; caseId: string };

function parse(hash: string): Route {
  const h = hash.replace(/^#/, '').toLowerCase();
  const m = h.match(/^([abc])-(tk-\d{2})$/);
  if (m) return { page: 'retning', dir: m[1] as Direction, caseId: m[2].toUpperCase() };
  if (h === 'komponenter') return { page: 'komponenter' };
  return { page: 'oversigt' };
}

export function toHash(dir: Direction, caseId: string): string {
  return `#${dir}-${caseId.toLowerCase()}`;
}

export function App() {
  const [route, setRoute] = useState<Route>(() => parse(location.hash));
  useEffect(() => {
    const fn = () => setRoute(parse(location.hash));
    window.addEventListener('hashchange', fn);
    return () => window.removeEventListener('hashchange', fn);
  }, []);
  const cases = useCaseList();
  const nav = (hash: string) => {
    if (location.hash !== hash) location.hash = hash;
    else setRoute(parse(hash));
  };

  return (
    <Tooltip.Provider>
      <div className="app">
        <DevBar route={route.page === 'retning' ? { dir: route.dir, caseId: route.caseId } : null} page={route.page} cases={cases} onNavigate={nav} />
        <main className="app__main" id="indhold">
          {route.page === 'oversigt' && <Overview cases={cases} onNavigate={nav} />}
          {route.page === 'komponenter' && <ComponentGallery />}
          {route.page === 'retning' && <DirectionView dir={route.dir} caseId={route.caseId} cases={cases} onNavigate={nav} />}
        </main>
      </div>
    </Tooltip.Provider>
  );
}

function DirectionView({ dir, caseId, cases, onNavigate }: { dir: Direction; caseId: string; cases: ReturnType<typeof useCaseList>; onNavigate: (h: string) => void }) {
  const state = useCase(caseId);
  const [tab, setTab] = useState('moede');
  if (state.status === 'loading') return <Skeleton lines={6} />;
  if (state.status === 'error')
    return (
      <div style={{ padding: 24, maxWidth: 560 }}>
        <ErrorState title="Kundens materiale kunne ikke indlæses" detail={state.error} onRetry={state.retry} />
      </div>
    );
  const c = state.data;
  return (
    <CaseShell caseFile={c} tab={tab} onTab={setTab}>
      {dir === 'a' && <CommandCenter caseFile={c} cases={cases} onOpenCase={(id) => onNavigate(toHash('a', id))} />}
      {dir === 'b' && <Briefing caseFile={c} />}
      {dir === 'c' && <Workspace caseFile={c} />}
    </CaseShell>
  );
}
