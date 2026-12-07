import { useCallback, useEffect, useState } from 'react';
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
const KEY = 'samba.valg.v1';
type Store = Record<string, Record<string, Choice>>;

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

export function useChoices(caseId: string) {
  const [all, setAll] = useState<Store>(readAll);
  useEffect(() => {
    const fn = () => setAll(readAll());
    listeners.add(fn);
    return () => {
      listeners.delete(fn);
    };
  }, []);
  const choices: Record<string, Choice> = all[caseId] ?? {};
  /** Sæt et valg. Samme valg igen (eller undefined) fjerner det. */
  const choose = useCallback(
    (cardId: string, value?: Choice) => {
      const cur = readAll();
      const c = { ...(cur[caseId] ?? {}) };
      if (!value || c[cardId] === value) delete c[cardId];
      else c[cardId] = value;
      cur[caseId] = c;
      writeAll(cur);
      setAll({ ...cur });
      listeners.forEach((l) => l());
    },
    [caseId],
  );
  const reset = useCallback(() => {
    const cur = readAll();
    delete cur[caseId];
    writeAll(cur);
    setAll({ ...cur });
    listeners.forEach((l) => l());
  }, [caseId]);
  /** Kort rådgiveren har taget stilling til (med eller fra). */
  const decided = new Set(Object.keys(choices));
  return { choices, decided, choose, reset };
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
