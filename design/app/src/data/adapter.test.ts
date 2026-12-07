import { describe, expect, it } from 'vitest';
import { repository } from './repository';
import demo from '../../fixtures/demo_data.json';

const ids = ['TK-01', 'TK-02', 'TK-03', 'TK-04', 'TK-05', 'TK-06', 'TK-07'];

describe('datalag', () => {
  it('bygger alle syv testkunder', async () => {
    const list = await repository.list();
    expect(list.map((l) => l.id)).toEqual(ids);
  });

  it('bevarer alle kort, sektioner og mærker fra demo-datalaget', async () => {
    for (const k of demo.kunder) {
      const c = await repository.get(k.id);
      expect(c.cards.length).toBe(k.cards.length);
      for (const raw of k.cards) {
        const card = c.cards.find((x) => x.id === raw.card_id)!;
        expect(card.section).toBe(raw.section);
        expect(card.provenance).toBe(raw.provenance);
        expect(card.headline).toBe(raw.headline);
      }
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
