import { describe, expect, test } from 'vitest';
import { parseResult, parseSubtraction } from './CardVisual';
import { basisOf } from './Choice';
import { repository } from '../data/repository';

describe('infografik bruger kun kortets egne tal', () => {
  test('fratrækning genkendes og kontrolleres', () => {
    const s = parseSubtraction('212.500 − 180.000 = 32.500 kr.', [], 'demo: deponering − opsparing');
    expect(s?.terms.map((t) => [t.label, t.value])).toEqual([
      ['Deponering', 212500],
      ['Opsparing', 180000],
    ]);
    expect(s?.result).toBe(32500);
    expect(s?.unit).toBe('kr.');
  });
  test('regnestykke der ikke går op, vises ikke som bjælke', () => {
    expect(parseSubtraction('100 − 30 = 60')).toBeNull();
  });
  test('formler med gange/min/max vises ikke som bjælke', () => {
    expect(parseSubtraction('min(6.000 − 0; 72.000 − 0) = 6.000')).toBeNull();
  });
  test('datoer bliver ikke til store tal', () => {
    expect(parseResult('6 hverdage efter 2026-12-03 = 2026-12-11')).toBeNull();
    expect(parseResult('26.000 × 25,1 % + 26.000 × 8 % = 8.606 · Kilder: S-02')?.value).toBe('8.606');
  });
});

test('grundlag kommer fra agentkædens data_basis', async () => {
  const c = await repository.get('TK-06');
  const fr = c.cards.find((k) => k.id === 'TK-06/lov/L-001')!;
  expect(basisOf(fr)).toEqual({ calculated: 1, documented: 1, stated: 0, assumed: 0, missing: 0, conflicting: 0 });
});
