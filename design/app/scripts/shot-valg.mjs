// Skærmbillede af C med agentens forvalg, ét fravalgt kort og en åbnet tekst.
import { chromium } from 'playwright';
const out = process.argv[2] ?? '../screenshots';
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
await p.goto('http://localhost:4173/#c-tk-06');
await p.waitForSelector('.c__obs .card');
await p.evaluate(() => document.fonts.ready);
const cards = p.locator('.c__obs .card');
// Agentkæden har forvalgt nogle kort; rådgiveren fravælger ét og åbner teksten på et andet.
await cards.nth(2).getByRole('button', { name: /^Fravælg$/ }).click();
await cards.nth(3).getByRole('button', { name: 'Læs teksten' }).click();
await p.locator('.c__obslist').evaluate((e) => { const c = e.querySelectorAll('.card')[2]; e.scrollTop += c.getBoundingClientRect().top - e.getBoundingClientRect().top - 8; });
await p.evaluate(() => { window.scrollTo(0, 0); document.documentElement.scrollTop = 0; document.body.scrollTop = 0; });
await p.screenshot({ path: `${out}/c-tk-06_valg-og-infografik.png` });
await b.close();
