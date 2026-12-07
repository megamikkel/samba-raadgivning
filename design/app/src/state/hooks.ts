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

/* Forberedelsesstatus: hvilke kort rådgiveren har gennemgået. Fælles for alle retninger. */

const KEY = 'samba.gennemgaaet.v1';
function readAll(): Record<string, string[]> {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? '{}');
  } catch {
    return {};
  }
}
const listeners = new Set<() => void>();

export function useReviewed(caseId: string) {
  const [all, setAll] = useState<Record<string, string[]>>(readAll);
  useEffect(() => {
    const fn = () => setAll(readAll());
    listeners.add(fn);
    return () => {
      listeners.delete(fn);
    };
  }, []);
  const reviewed = new Set(all[caseId] ?? []);
  const toggle = useCallback(
    (cardId: string) => {
      const cur = readAll();
      const s = new Set(cur[caseId] ?? []);
      if (s.has(cardId)) s.delete(cardId);
      else s.add(cardId);
      cur[caseId] = [...s];
      try {
        localStorage.setItem(KEY, JSON.stringify(cur));
      } catch {
        /* uden lager virker det stadig i sessionen */
      }
      setAll({ ...cur });
      listeners.forEach((l) => l());
    },
    [caseId],
  );
  const reset = useCallback(() => {
    const cur = readAll();
    delete cur[caseId];
    try {
      localStorage.setItem(KEY, JSON.stringify(cur));
    } catch {
      /* ignorer */
    }
    setAll({ ...cur });
    listeners.forEach((l) => l());
  }, [caseId]);
  return { reviewed, toggle, reset };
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
