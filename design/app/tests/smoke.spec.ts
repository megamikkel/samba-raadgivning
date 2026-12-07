import { expect, test } from '@playwright/test';
import { readFileSync } from 'node:fs';
const demo = JSON.parse(readFileSync(new URL('../fixtures/demo_data.json', import.meta.url), 'utf8')) as { kunder: { id: string; meeting: { request_text: string }; cards: unknown[] }[] };
import { CASES, DIRS, open } from './helpers';

for (const dir of DIRS) {
  for (const id of CASES) {
    test(`${dir.toUpperCase()} viser ${id} uden fejl og med alle kort`, async ({ page }) => {
      const errors: string[] = [];
      page.on('pageerror', (e) => errors.push(e.message));
      page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
      await open(page, `${dir}-${id.toLowerCase()}`);
      const raw = demo.kunder.find((k) => k.id === id)!;
      await expect(page.locator('.mr__quote').first()).toContainText(raw.meeting.request_text.slice(0, 30));
      if (dir === 'a') await expect(page.locator('.a__row')).toHaveCount(raw.cards.length);
      else await expect(page.locator('article.card')).toHaveCount(raw.cards.length);
      expect(errors).toEqual([]);
    });
  }
}

test('ukendt kunde giver en forståelig fejltilstand', async ({ page }) => {
  await open(page, 'a-tk-99');
  await expect(page.getByRole('alert')).toContainText('kunne ikke indlæses');
});

test('oversigt og komponentbibliotek indlæses', async ({ page }) => {
  await open(page, 'oversigt');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('tre designretninger');
  await open(page, 'komponenter');
  await expect(page.locator('article.card').first()).toBeVisible();
});
