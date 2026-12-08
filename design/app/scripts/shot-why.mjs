// Screenshots af "Se hvorfor" i alle tre retninger (TK-07, profilafvigelsen).
import { chromium } from 'playwright';
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
await p.goto('http://localhost:4173/#a-tk-07'); await p.waitForTimeout(300);
await p.locator('.a__row', { hasText: 'Aktieandel' }).click(); await p.locator('.a__detail').evaluate((e) => e.scrollTo(0, 420));
await p.waitForTimeout(200); await p.screenshot({ path: '../screenshots/se-hvorfor_a-tk-07_1440x900.png' });
for (const d of ['b', 'c']) {
  await p.goto(`http://localhost:4173/#${d}-tk-07`); await p.waitForTimeout(300);
  await p.locator('article.card', { hasText: 'Aktieandel' }).first().getByRole('button', { name: /Se hvorfor/ }).click();
  await p.waitForTimeout(300); await p.screenshot({ path: `../screenshots/se-hvorfor_${d}-tk-07_1440x900.png` });
}
await p.keyboard.press('Escape'); await p.waitForTimeout(200);
await p.locator('.tile--investering').click(); await p.waitForTimeout(200);
await p.screenshot({ path: '../screenshots/c-tk-07_omraade-valgt_1440x900.png' });
await p.getByRole('radio', { name: 'Datastatus' }).click(); await p.waitForTimeout(200);
await p.screenshot({ path: '../screenshots/c-tk-07_datastatus_1440x900.png' });
await b.close();
