// Skærmbillede af C med rådgiverens valg (to kort med, ét fravalgt) og en åbnet tekst.
import { chromium } from 'playwright';
const out = process.argv[2] ?? '../screenshots';
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
await p.goto('http://localhost:4173/#c-tk-06');
await p.waitForSelector('.c__obs .card');
await p.evaluate(() => document.fonts.ready);
const cards = p.locator('.c__obs .card');
await cards.nth(0).getByRole('button', { name: 'Tag med' }).click();
await cards.nth(1).getByRole('button', { name: 'Tag med' }).click();
await cards.nth(2).getByRole('button', { name: 'Fravælg' }).click();
await cards.nth(1).getByRole('button', { name: 'Læs teksten' }).click();
await p.locator('.c__obslist').evaluate((e) => (e.scrollTop = 300));
await p.screenshot({ path: `${out}/c-tk-06_valg-og-infografik.png` });
await b.close();
