import { expect, test } from '@playwright/test';
import { open } from './helpers';

test.describe('A · Command Center', () => {
  test('filtrering, tastatur og gennemgået', async ({ page }) => {
    await open(page, 'a-tk-04');
    await expect(page.locator('.a__row')).toHaveCount(11);
    await page.getByRole('button', { name: /Økonomisk risiko/ }).click();
    await expect(page.locator('.a__row')).toHaveCount(3);
    await page.getByRole('button', { name: /Økonomisk risiko/ }).click();
    await page.locator('.a__row').first().click();
    await page.keyboard.press('j');
    await expect(page.locator('.a__row').nth(1)).toHaveAttribute('aria-selected', 'true');
    await page.keyboard.press('x');
    await expect(page.locator('.a__cell').filter({ hasText: 'Forberedelse' })).toContainText('1/11');
    await page.keyboard.press('2');
    await expect(page.getByText('Månedligt cashflow')).toBeVisible();
    await page.keyboard.press('3');
    await expect(page.getByText('Oplysninger pr. område')).toBeVisible();
  });

  test('søgning og skift af møde', async ({ page }) => {
    await open(page, 'a-tk-04');
    await page.getByRole('searchbox').fill('aktiesparekonto');
    await expect(page.locator('.a__row')).toHaveCount(1);
    await page.getByRole('button', { name: /Køb før salg/ }).click();
    await expect(page).toHaveURL(/#a-tk-06$/);
    await expect(page.locator('.shell__subject')).toContainText('Køb før salg');
  });

  test('Enter åbner forklaring som dialog, Esc lukker', async ({ page }) => {
    await open(page, 'a-tk-07');
    const row = page.locator('.a__row').first();
    await row.focus();
    await page.keyboard.press('Enter');
    await expect(page.getByRole('dialog')).toBeVisible();
    await expect(page.getByRole('dialog')).toContainText('Beregning');
    await page.keyboard.press('Escape');
    await expect(page.getByRole('dialog')).toHaveCount(0);
    await expect(row).toBeFocused();
  });
});

test.describe('B · Mødebriefing', () => {
  test('fortegnelse, Se hvorfor og afkrydsning', async ({ page }) => {
    await open(page, 'b-tk-06');
    await page.getByRole('button', { name: /^Spørgsmål/ }).click();
    await expect(page.locator('#b-sp-h')).toBeInViewport();
    const card = page.locator('article.card').first();
    await card.scrollIntoViewIfNeeded();
    await card.getByRole('button', { name: /Se hvorfor/ }).click();
    await expect(page.getByRole('dialog')).toContainText('Hvorfor vises det');
    await page.keyboard.press('Escape');
    const box = page.locator('.b__gapitem input').first();
    await box.check();
    await expect(page.locator('.b__tocbtn').first()).toContainText('1/7');
  });
});

test.describe('C · Kundearbejdsflade', () => {
  test('vælg område, forbundne områder og datastatus', async ({ page }) => {
    await open(page, 'c-tk-07');
    await page.locator('.tile--investering').click();
    await expect(page.locator('.c__obshead h2')).toHaveText('Investering');
    await expect(page.locator('.tile.is-linked').first()).toBeVisible();
    await page.getByRole('radio', { name: 'Datastatus' }).click();
    await expect(page.locator('.tile .viz-strip').first()).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(page.locator('.c__obshead h2')).toHaveText('Alle observationer');
  });
});

test('forberedelsesstatus deles mellem retninger', async ({ page }) => {
  await open(page, 'a-tk-05');
  await page.locator('.a__row').first().click();
  await page.keyboard.press('x');
  await open(page, 'b-tk-05');
  await expect(page.getByRole('button', { name: 'Gennemgået', exact: true })).toHaveCount(1);
});
