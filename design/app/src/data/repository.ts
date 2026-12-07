/**
 * Fælles datalag for alle tre designretninger. UI'et taler kun med
 * CaseRepository. I dag læser det fiktive testkunder fra fixtures/; ved
 * integration (fase 7) erstattes FixtureRepository af en klient mod
 * orkestratoren uden ændringer i komponenterne.
 */
import demoJson from '../../fixtures/demo_data.json';
import { buildCase, type RawDemo, type RawTestCustomer } from './adapter';
import type { CaseFile, CaseSummary, DatasetMeta } from './types';

export const REFERENCE_DATE = '2026-12-07';

const testFiles = import.meta.glob<RawTestCustomer>('../../fixtures/testkunder/TK-*.json', { eager: true, import: 'default' });

export interface CaseRepository {
  meta(): DatasetMeta;
  list(): Promise<CaseSummary[]>;
  get(id: string): Promise<CaseFile>;
}

export class CaseNotFoundError extends Error {
  constructor(id: string) {
    super(`Sagen ${id} findes ikke i datasættet.`);
  }
}

class FixtureRepository implements CaseRepository {
  private demo = demoJson as unknown as RawDemo;
  private tests = new Map<string, RawTestCustomer>(Object.values(testFiles).map((t) => [t.testkunde_id, t]));
  private cache = new Map<string, CaseFile>();

  meta(): DatasetMeta {
    return {
      builtAt: this.demo.meta.built_at,
      motorCommit: this.demo.meta.motor_commit,
      note: this.demo.meta.note,
      referenceDate: REFERENCE_DATE,
    };
  }

  getSync(id: string): CaseFile {
    const hit = this.cache.get(id);
    if (hit) return hit;
    const raw = this.demo.kunder.find((k) => k.id === id);
    if (!raw) throw new CaseNotFoundError(id);
    const built = buildCase(raw, this.tests.get(id), REFERENCE_DATE);
    this.cache.set(id, built);
    return built;
  }

  async list(): Promise<CaseSummary[]> {
    return this.demo.kunder.map((k) => {
      const c = this.getSync(k.id);
      return {
        id: c.id,
        title: c.title,
        meetingDate: c.meeting.date,
        requestText: c.meeting.requestText,
        firstCount: c.cards.filter((x) => x.section === 'first').length,
        decisiveGapCount: c.gaps.filter((g) => g.decisive).length,
      };
    });
  }

  async get(id: string): Promise<CaseFile> {
    return this.getSync(id);
  }
}

export const repository = new FixtureRepository();
