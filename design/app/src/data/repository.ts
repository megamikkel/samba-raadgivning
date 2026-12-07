/**
 * Fælles datalag for alle tre designretninger. UI'et taler kun med
 * CaseRepository. I dag læser det fiktive testkunder fra fixtures/; ved
 * integration (fase 7) erstattes FixtureRepository af en klient mod
 * orkestratoren uden ændringer i komponenterne.
 */
import demoJson from '../../fixtures/demo_data.json';
import assumptionsJson from '../../fixtures/pipeline/antagelser.json';
import { buildCase, type RawDemo, type RawDemoCustomer, type RawTestCustomer } from './adapter';
import { fromPipeline, type PipelineOutput } from './pipeline';
import type { CaseFile, CaseSummary, DatasetMeta } from './types';

export const REFERENCE_DATE = '2026-12-07';

const pipelineFiles = import.meta.glob<PipelineOutput>('../../fixtures/pipeline/TK-*.json', { eager: true, import: 'default' });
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
  private pipeline = new Map<string, PipelineOutput>(Object.values(pipelineFiles).map((p) => [p.case.customer_case_id, p]));
  private cache = new Map<string, CaseFile>();

  /** Agentkædens output når det findes; ellers PR #3's demo-datalag. */
  private raw(id: string): RawDemoCustomer | undefined {
    const demo = this.demo.kunder.find((k) => k.id === id);
    const out = this.pipeline.get(id);
    if (!out) return demo;
    // Samba-opgaver og husstandsfakta leverer agentkæden ikke; de hentes fra demo-datalaget.
    return fromPipeline(out, assumptionsJson as Record<string, { title: string; status: string }>, demo && { ...demo, invented: demo.meeting.invented });
  }

  meta(): DatasetMeta {
    const any = [...this.pipeline.values()][0];
    if (any) {
      return {
        builtAt: any.generated_at,
        motorCommit: any.versions.git_sha ?? '?',
        note: `Agentkædens output (${any.format} ${any.format_version}).`,
        referenceDate: REFERENCE_DATE,
        source: 'pipeline',
        prioritization: any.versions.prioritization,
      };
    }
    return {
      builtAt: this.demo.meta.built_at,
      motorCommit: this.demo.meta.motor_commit,
      note: this.demo.meta.note,
      referenceDate: REFERENCE_DATE,
      source: 'demo',
    };
  }

  getSync(id: string): CaseFile {
    const hit = this.cache.get(id);
    if (hit) return hit;
    const raw = this.raw(id);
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

/** Én sætning om, hvor sektioner og rækkefølge kommer fra. */
export const SOURCE_NOTE =
  repository.meta().source === 'pipeline'
    ? `Sektioner og rækkefølge fra agentkædens prioriteringsmotor (${repository.meta().prioritization ?? ''}). Vægtene (A-053) er foreløbige, så der vises ingen score; forretningsværdi er ukendt.`
    : 'Sektioner fra demo-reglen i datalaget. Ingen score og ingen forretningsværdi.';
