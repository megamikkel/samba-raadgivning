/**
 * Simulerede opgavetests (automatiserede, IKKE brugertests med mennesker).
 * For hver opgave og retning måles: klik, navigationer, om svaret er synligt
 * uden at rulle ved 1366×768, og hvor langt der skal rulles. Resultatet skrives
 * til reports/opgavetest.json og opsummeres i design/UX-TEST-REPORT.md.
 */
import { test, expect, type Locator, type Page } from '@playwright/test';
import { mkdirSync, writeFileSync } from 'node:fs';
import { open } from './helpers';

type Dir = 'a' | 'b' | 'c';
type Result = { opgave: string; kunde: string; retning: Dir; klik: number; navigationer: number; synligUdenRul: boolean; rulPx: number; note?: string };
const results: Result[] = [];

async function measure(loc: Locator) {
  await loc.first().waitFor({ state: 'attached' });
  return loc.first().evaluate((el) => {
    const r = el.getBoundingClientRect();
    let top = 0;
    let bottom = window.innerHeight;
    let p = el.parentElement;
    while (p) {
      const s = getComputedStyle(p);
      if (/(auto|scroll|hidden)/.test(s.overflowY)) {
        const pr = p.getBoundingClientRect();
        top = Math.max(top, pr.top);
        bottom = Math.min(bottom, pr.bottom);
      }
      p = p.parentElement;
    }
    const need = r.top + Math.min(r.height, 40);
    const visible = r.top >= top - 1 && need <= bottom + 1 && r.width > 0;
    return { visible, scrollPx: visible ? 0 : Math.max(0, Math.round(need - bottom)) };
  });
}

async function countVisible(page: Page, sel: string) {
  return page.evaluate((s) => {
    const els = [...document.querySelectorAll(s)];
    const vis = els.filter((el) => {
      const r = el.getBoundingClientRect();
      let bottom = window.innerHeight;
      let p = el.parentElement;
      while (p) {
        if (/(auto|scroll|hidden)/.test(getComputedStyle(p).overflowY)) bottom = Math.min(bottom, p.getBoundingClientRect().bottom);
        p = p.parentElement;
      }
      return r.width > 0 && r.top + 20 <= bottom;
    });
    return { visible: vis.length, total: els.length };
  }, sel);
}

const itemSel: Record<Dir, string> = { a: '.a__row', b: 'article.card', c: '.c__obslist article.card' };
const item = (page: Page, d: Dir, text: string) => page.locator(itemSel[d]).filter({ hasText: text });

test.use({ viewport: { width: 1366, height: 768 } });

for (const d of ['a', 'b', 'c'] as Dir[]) {
  test.describe(`retning ${d.toUpperCase()}`, () => {
    test('1 · 30 sekunder: kundens ønske og første prioritet (TK-04)', async ({ page }) => {
      await open(page, `${d}-tk-04`);
      const req = await measure(page.locator('.mr__quote'));
      const first = await measure(page.locator(d === 'a' ? '.a__group--first .a__row' : d === 'b' ? '#b-foer article.card' : '.c__obslist article.card'));
      results.push({ opgave: '1 Vigtigste behov på 30 s', kunde: 'TK-04', retning: d, klik: 0, navigationer: 0, synligUdenRul: req.visible && first.visible, rulPx: Math.max(req.scrollPx, first.scrollPx) });
      expect(req.visible).toBe(true);
    });

    test('2 · utilstrækkelig likviditet (TK-06 deponering)', async ({ page }) => {
      await open(page, `${d}-tk-06`);
      const m = await measure(item(page, d, 'Deponering'));
      results.push({ opgave: '2 Likviditet slår ikke til', kunde: 'TK-06', retning: d, klik: 0, navigationer: 0, synligUdenRul: m.visible, rulPx: m.scrollPx, note: 'Ingen testkunde ønsker investering uden likviditet; deponeringsmanko bruges som nærmeste.' });
    });

    test('3 · allokering afviger fra profil (TK-07)', async ({ page }) => {
      await open(page, `${d}-tk-07`);
      let klik = 0;
      if (d === 'a') {
        await item(page, d, 'Aktieandel').click();
        klik = 1;
      }
      const m = await measure(page.locator(d === 'a' ? '.a__dp .viz-alloc' : d === 'b' ? '.b__aside .viz-alloc' : '.tile--investering .viz-alloc'));
      results.push({ opgave: '3 Allokering mod profil', kunde: 'TK-07', retning: d, klik, navigationer: 0, synligUdenRul: m.visible, rulPx: m.scrollPx });
    });

    test('4 · afgørende dokumentation mangler (TK-02)', async ({ page }) => {
      await open(page, `${d}-tk-02`);
      const m = await measure(item(page, d, 'Legitimation mangler'));
      results.push({ opgave: '4 Afgørende dokument mangler', kunde: 'TK-02', retning: d, klik: 0, navigationer: 0, synligUdenRul: m.visible, rulPx: m.scrollPx });
    });

    test('5 · flere samtidige muligheder (TK-07)', async ({ page }) => {
      await open(page, `${d}-tk-07`);
      const c = await countVisible(page, `${itemSel[d]} .ds-kind--opportunity`);
      results.push({ opgave: '5 Flere muligheder', kunde: 'TK-07', retning: d, klik: 0, navigationer: 0, synligUdenRul: c.visible === c.total, rulPx: 0, note: `${c.visible} af ${c.total} muligheder synlige uden rul` });
    });

    test('6 · kompleks økonomi med mange punkter (TK-04)', async ({ page }) => {
      await open(page, `${d}-tk-04`);
      const c = await countVisible(page, itemSel[d]);
      results.push({ opgave: '6 Mange observationer', kunde: 'TK-04', retning: d, klik: 0, navigationer: 0, synligUdenRul: c.visible === c.total, rulPx: 0, note: `${c.visible} af ${c.total} punkter synlige uden rul` });
    });

    test('7 · lovkrav og økonomi konkurrerer (TK-06)', async ({ page }) => {
      await open(page, `${d}-tk-06`);
      const m = await measure(page.locator(`${itemSel[d]}`).filter({ has: page.locator('.ds-kind--critical') }));
      const firstIsCritical = await page.locator(itemSel[d]).first().locator('.ds-kind--critical').count();
      results.push({ opgave: '7 Kritisk frist øverst', kunde: 'TK-06', retning: d, klik: 0, navigationer: 0, synligUdenRul: m.visible, rulPx: m.scrollPx, note: firstIsCritical ? 'Kritisk punkt står først' : 'Kritisk punkt står ikke først' });
    });

    test('8 · modstridende oplysninger (TK-03)', async ({ page }) => {
      await open(page, `${d}-tk-03`);
      const m = await measure(page.locator(itemSel[d]).filter({ has: page.locator('.ds-kind--conflict') }));
      const sig = await measure(page.locator(d === 'a' ? '.a__conf' : d === 'b' ? '.b__summary' : '.c__conf'));
      results.push({ opgave: '8 Modstrid synlig', kunde: 'TK-03', retning: d, klik: 0, navigationer: 0, synligUdenRul: sig.visible, rulPx: m.scrollPx, note: `Signal i overblikket: ${sig.visible ? 'synligt' : 'ikke synligt'}; selve kortet kræver ${m.scrollPx} px rul` });
    });

    test('10 · forstå grundlaget for en observation (TK-07)', async ({ page }) => {
      await open(page, `${d}-tk-07`);
      let klik = 1;
      if (d === 'a') {
        await item(page, d, 'Aktieandel').click();
      } else {
        const card = item(page, d, 'Aktieandel').first();
        await card.getByRole('button', { name: /Se hvorfor/ }).click();
      }
      const calc = page.locator(d === 'a' ? '.a__dp .xp__calc' : '[role=dialog] .xp__calc');
      const m = await measure(calc);
      results.push({ opgave: '10 Grundlag for observation', kunde: 'TK-07', retning: d, klik, navigationer: 0, synligUdenRul: m.visible, rulPx: m.scrollPx, note: 'Mål: beregningen synlig' });
    });
  });
}

test.afterAll(() => {
  mkdirSync('reports', { recursive: true });
  const file = `reports/opgavetest-${process.pid}.json`;
  writeFileSync(file, JSON.stringify(results, null, 1));
});
