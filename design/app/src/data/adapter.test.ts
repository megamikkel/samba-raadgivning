import { describe, expect, it } from 'vitest';
import { repository } from './repository';
import type { PipelineOutput } from './pipeline';

const pipeline = Object.values(
  import.meta.glob<PipelineOutput>('../../fixtures/pipeline/TK-*.json', { eager: true, import: 'default' }),
);
const SECTION = { handle_first: 'first', prioritized: 'ranked', needs_clarification: 'clarify' } as const;

const ids = ['TK-01', 'TK-02', 'TK-03', 'TK-04', 'TK-05', 'TK-06', 'TK-07'];

describe('datalag', () => {
  it('bygger alle syv testkunder', async () => {
    const list = await repository.list();
    expect(list.map((l) => l.id)).toEqual(ids);
  });

  it('bevarer alle kort, sektioner og rækkefølge fra agentkæden', async () => {
    expect(pipeline).toHaveLength(7);
    for (const out of pipeline) {
      expect(out.format).toBe('samba.cue_cards');
      expect(out.fictional).toBe(true);
      const c = await repository.get(out.case.customer_case_id);
      const items = Object.entries(out.sections).flatMap(([k, v]) => v.map((it) => ({ ...it, s: SECTION[k as keyof typeof SECTION] })));
      expect(c.cards.length).toBe(items.length);
      for (const it of items) {
        const card = c.cards.find((x) => x.id === it.card_id)!;
        expect(card.section).toBe(it.s);
        expect(card.headline).toBe(it.card.headline);
        expect(card.rank).toBe(it.rank);
        expect(card.defaultSelected).toBe(it.default_selected);
        expect(card.basis?.missing).toBe(it.data_basis?.missing?.length ?? 0);
      }
      // Rækkefølgen inden for hver sektion er motorens.
      for (const s of ['first', 'ranked', 'clarify'] as const) {
        const ranks = c.cards.filter((x) => x.section === s).map((x) => x.rank!);
        expect(ranks).toEqual([...ranks].sort((a, b) => a - b));
      }
    }
  });

  it('viser ingen score fra prioriteringsmotoren (A-053 foreløbig)', async () => {
    for (const id of ids) {
      const c = await repository.get(id);
      expect(JSON.stringify(c.cards)).not.toContain('partial_weighted_sum');
    }
  });

  it('viser aldrig en manglende oplysning som 0 (R-D03)', async () => {
    for (const id of ids) {
      const c = await repository.get(id);
      for (const r of c.information.filter((x) => x.status === 'missing')) expect(r.display).toBe('Mangler');
      const f = c.financials;
      for (const fig of [f.netIncome, f.fixedCosts, f.disposable, ...f.assets, ...f.debts]) {
        if (fig.status === 'missing') expect(fig.value).toBeNull();
      }
    }
  });

  it('henter rådighedsbeløb fra budgetmotorens kort, ikke egen beregning', async () => {
    const c = await repository.get('TK-04');
    expect(c.financials.disposable.origin).toBe('motor');
    expect(c.financials.disposable.value).toBe(39375);
  });

  it('læser profilafvigelse fra motorkortet', async () => {
    const c = await repository.get('TK-07');
    expect(c.financials.allocation).toMatchObject({ profileName: 'Moderat', rangeLow: 40, rangeHigh: 60 });
    expect(c.financials.allocation!.equityPct).toBeCloseTo(78.4, 1);
  });

  it('kritisk flag og modstrid klassificeres', async () => {
    const tk6 = await repository.get('TK-06');
    expect(tk6.cards.some((c) => c.kind === 'critical')).toBe(true);
    const tk3 = await repository.get('TK-03');
    expect(tk3.cards.some((c) => c.kind === 'conflict')).toBe(true);
    expect(tk3.information.some((r) => r.status === 'conflicting')).toBe(true);
  });

  it('afgørende mangler forsvinder ikke i datakvaliteten', async () => {
    for (const id of ids) {
      const c = await repository.get(id);
      const decisive = c.gaps.filter((g) => g.decisive).length;
      const inQuality = c.quality.reduce((s, q) => s + q.decisiveGaps.length, 0);
      expect(inQuality).toBe(decisive);
    }
  });

  it('ukendt sag giver fejl', async () => {
    await expect(repository.get('TK-99')).rejects.toThrow();
  });
});
