import { chromium } from 'playwright';
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
const errs = []; p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
await p.goto('file://' + process.cwd() + '/dist-single/index.html#b-tk-06'); await p.waitForTimeout(600);
console.log(await p.locator('article.card').count(), await p.evaluate(() => document.fonts.check('14px "Inter Variable"')), errs);
await b.close();
