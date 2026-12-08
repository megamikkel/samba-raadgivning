import { useCallback, useEffect, useMemo, useState } from 'react';
import { repository } from '../data/repository';
import type { CaseFile, CaseSummary } from '../data/types';

type Load<T> = { status: 'loading' } | { status: 'ready'; data: T } | { status: 'error'; error: string };

export function useCase(id: string): Load<CaseFile> & { retry: () => void } {
  const [state, setState] = useState<Load<CaseFile>>({ status: 'loading' });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let live = true;
    setState({ status: 'loading' });
    repository
      .get(id)
      .then((data) => live && setState({ status: 'ready', data }))
      .catch((e: Error) => live && setState({ status: 'error', error: e.message }));
    return () => {
      live = false;
    };
  }, [id, attempt]);
  return { ...state, retry: () => setAttempt((a) => a + 1) } as Load<CaseFile> & { retry: () => void };
}

export function useCaseList(): CaseSummary[] {
  const [list, setList] = useState<CaseSummary[]>([]);
  useEffect(() => {
    repository.list().then(setList);
  }, []);
  return list;
}

/*
 * Rådgiverens valg: Cue Cards er "AI first" – agenterne foreslår, og
 * rådgiveren beslutter, hvad der kommer med på mødet. Valget er den
 * menneskelige kontrol. Fælles for alle retninger (samme lager).
 * Et kort uden valg er "ikke taget stilling til".
 */

export type Choice = 'med' | 'fra';
/** Lagret valg. 'ingen' = rådgiveren har fjernet agentens forvalg uden at fravælge. */
type Stored = Choice | 'ingen';
const KEY = 'samba.valg.v1';
type Store = Record<string, Record<string, Stored>>;

function readAll(): Store {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? '{}');
  } catch {
    return {};
  }
}
function writeAll(s: Store) {
  try {
    localStorage.setItem(KEY, JSON.stringify(s));
  } catch {
    /* uden lager virker det stadig i sessionen */
  }
}
const listeners = new Set<() => void>();

export function useChoices(caseId: string, proposed: ReadonlySet<string> = new Set()) {
  const [all, setAll] = useState<Store>(readAll);
  useEffect(() => {
    const fn = () => setAll(readAll());
    listeners.add(fn);
    return () => {
      listeners.delete(fn);
    };
  }, []);
  const stored: Record<string, Stored> = all[caseId] ?? {};
  /** Det gældende valg: rådgiverens eget, ellers agentkædens forvalg (default_selected). */
  const effective = (id: string): Choice | undefined => {
    const s = stored[id];
    if (s === 'ingen') return undefined;
    return s ?? (proposed.has(id) ? 'med' : undefined);
  };
  const choices: Record<string, Choice> = {};
  for (const id of new Set([...Object.keys(stored), ...proposed])) {
    const e = effective(id);
    if (e) choices[id] = e;
  }
  /** Sæt et valg. Samme valg igen fortryder (også et forvalg). */
  const choose = useCallback(
    (cardId: string, value?: Choice) => {
      const cur = readAll();
      const c = { ...(cur[caseId] ?? {}) };
      const s = c[cardId];
      const eff = s === 'ingen' ? undefined : (s ?? (proposed.has(cardId) ? 'med' : undefined));
      if (!value || eff === value) {
        if (proposed.has(cardId) && eff === 'med') c[cardId] = 'ingen';
        else delete c[cardId];
      } else c[cardId] = value;
      cur[caseId] = c;
      writeAll(cur);
      setAll({ ...cur });
      listeners.forEach((l) => l());
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [caseId, [...proposed].join()],
  );
  const reset = useCallback(() => {
    const cur = readAll();
    delete cur[caseId];
    writeAll(cur);
    setAll({ ...cur });
    listeners.forEach((l) => l());
  }, [caseId]);
  /** Kort rådgiveren selv har taget stilling til. Et uberørt forvalg tæller ikke. */
  const decided = new Set(Object.keys(stored));
  /** Kort der står som «med» alene fordi agentkæden foreslog det. */
  const byProposal = new Set([...proposed].filter((id) => stored[id] === undefined));
  return { choices, decided, byProposal, choose, reset };
}

/** useChoices med agentkædens forvalg (default_selected) for sagen. */
export function useCaseChoices(caseFile: CaseFile) {
  const proposed = useMemo(() => new Set(caseFile.cards.filter((c) => c.defaultSelected).map((c) => c.id)), [caseFile]);
  return useChoices(caseFile.id, proposed);
}

export function useHotkeys(map: Record<string, (e: KeyboardEvent) => void>, deps: unknown[] = []) {
  useEffect(() => {
    const fn = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable)) return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (document.querySelector('[role="dialog"]')) return;
      const h = map[e.key];
      if (h) h(e);
    };
    window.addEventListener('keydown', fn);
    return () => window.removeEventListener('keydown', fn);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
}
