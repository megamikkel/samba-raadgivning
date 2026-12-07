import { expect, test } from '@playwright/test';
import { open } from './helpers';

test.describe('A · Command Center', () => {
  test('filtrering, tastatur og til-/fravalg', async ({ page }) => {
    await open(page, 'a-tk-04');
    const rows = page.locator('.a__row');
    const n = await rows.count();
    expect(n).toBeGreaterThan(5);
    const risk = page.getByRole('button', { name: /Økonomisk risiko/ });
    const nRisk = Number(await risk.locator('.num').innerText());
    await risk.click();
    await expect(rows).toHaveCount(nRisk);
    await risk.click();
    await rows.first().click();
    await page.keyboard.press('j');
    await expect(rows.nth(1)).toHaveAttribute('aria-selected', 'true');
    await page.keyboard.press('f');
    await expect(page.locator('.a__cell').filter({ hasText: 'Med på mødet' })).toContainText(`1/${n} taget stilling til`);
    await expect(page.locator('.a__row.is-fra')).toHaveCount(1);
    await page.getByRole('button', { name: 'Skjul fravalgte' }).click();
    await expect(rows).toHaveCount(n - 1);
    await page.getByRole('button', { name: 'Skjul fravalgte' }).click();
    const nMed = await page.locator('.a__row.is-med').count();
    await page.keyboard.press('5');
    await expect(page.locator('.agenda__list li')).toHaveCount(nMed);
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
    await expect(page.getByRole('dialog')).toContainText('Hvorfor vises det');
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
    await expect(page.locator('.b__tocbtn').first()).toContainText(/1\/\d+/);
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

test('rådgiverens valg deles mellem retninger og kan fortrydes', async ({ page }) => {
  await open(page, 'a-tk-05');
  await page.locator('.a__row').first().click();
  await page.keyboard.press('f');
  await open(page, 'b-tk-05');
  await expect(page.getByRole('button', { name: 'Fravalgt', exact: true })).toHaveCount(1);
  // Agentkædens forvalg står som «med» og er markeret som forslag
  const nProp = await page.locator('.b__doc .choice__proposal').count();
  await expect(page.locator('.agenda__prop')).toHaveCount(nProp);
  // Fravælg et andet kort i C: det foldes sammen men bliver stående
  await open(page, 'c-tk-05');
  const second = page.locator('.c__obs .card').nth(1);
  await second.getByRole('button', { name: /^Fravælg$/ }).click();
  await expect(second).toHaveClass(/card--fra/);
  await expect(second.getByText('Fravalgt af dig')).toBeVisible();
  await second.getByRole('button', { name: 'Fravalgt' }).click();
  await expect(second).not.toHaveClass(/card--fra/);
});

test('et forvalg fra agenten kan fjernes uden at fravælge', async ({ page }) => {
  await open(page, 'c-tk-06');
  const first = page.locator('.c__obs .card').first();
  await expect(first.getByText('Foreslået af agenten')).toBeVisible();
  await first.getByRole('button', { name: 'Med på mødet' }).click();
  await expect(first.getByRole('button', { name: 'Tag med' })).toHaveAttribute('aria-pressed', 'false');
  await expect(first).not.toHaveClass(/card--fra/);
  await expect(first.getByText('Foreslået af agenten')).toHaveCount(0);
});

test('C viser infografik først og teksten bag «Læs teksten»', async ({ page }) => {
  await open(page, 'c-tk-06');
  await expect(page.locator('.c__obs .cv').first()).toBeVisible();
  const card = page.locator('.c__obs article.card').filter({ has: page.locator('.card__more') }).first();
  await expect(card.locator('.card__finding')).toHaveCount(0);
  await card.getByRole('button', { name: 'Læs teksten' }).click();
  await expect(card.locator('.card__finding')).toBeVisible();
  // Datoberegning vises ikke som et stort tal
  await expect(page.locator('.c__obs .cv__big').filter({ hasText: /^20\d\d$/ })).toHaveCount(0);
  await expect(page.locator('.c__obs .basis').first()).toContainText('Grundlag');
});
