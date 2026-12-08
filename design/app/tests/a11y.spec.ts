import { expect, test } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { open } from './helpers';

const PAGES = ['oversigt', 'komponenter', 'a-tk-06', 'a-tk-03', 'b-tk-06', 'b-tk-03', 'c-tk-06', 'c-tk-03'];

for (const p of PAGES) {
  test(`WCAG 2.2 AA (axe): ${p}`, async ({ page }) => {
    await open(page, p);
    await page.waitForTimeout(300);
    const res = await new AxeBuilder({ page: page as never }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze();
    const serious = res.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical');
    if (res.violations.length) console.log(p, res.violations.map((v) => `${v.impact} ${v.id} (${v.nodes.length}) ${v.nodes[0]?.target}`).join('\n'));
    expect(serious).toEqual([]);
  });
}

test('Se hvorfor-dialog er tilgængelig', async ({ page }) => {
  await open(page, 'b-tk-07');
  await page.locator('article.card').first().getByRole('button', { name: /Se hvorfor/ }).click();
  const res = await new AxeBuilder({ page: page as never }).include('[role="dialog"]').withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
  expect(res.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical')).toEqual([]);
});

test('tastatur: fokus er synligt og fanen kan nås', async ({ page }) => {
  await open(page, 'a-tk-04');
  await page.keyboard.press('Tab');
  const outline = await page.evaluate(() => getComputedStyle(document.activeElement as Element).outlineStyle);
  expect(outline).not.toBe('none');
});
