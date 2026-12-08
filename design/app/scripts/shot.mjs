// Brug: node scripts/shot.mjs <ud-mappe> <bredde>x<højde> <hash> [<hash> ...]
import { chromium } from 'playwright';
const [out, size, ...hashes] = process.argv.slice(2);
const [w, h] = size.split('x').map(Number);
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
for (const hash of hashes) {
  await page.goto(`http://localhost:4173/#${hash}`);
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${out}/${hash}_${w}x${h}.png` });
}
if (errors.length) console.log('FEJL:', errors.join('\n'));
await browser.close();
