// Før/efter-skærmbilleder til UX-overdragelsen 8/12 (DD-22–DD-24). Kræver to servere:
//   efter: npm run build && npm run preview           (port 4183)
//   før:   bygget fra main før ændringen, fx vite preview --outDir <før-dist> --port 4184
// node scripts/shots-ux.mjs <udmappe> [scale]
import { chromium } from 'playwright'
import fs from 'node:fs'

const out = process.argv[2] ?? '../screenshots/ux-overdragelse'
const scale = Number(process.argv[3] ?? 1)
fs.mkdirSync(out, { recursive: true })
const browser = await chromium.launch()
async function open(base, tk, w = 1440, h = 900) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: scale, locale: 'da-DK' })
  const p = await ctx.newPage()
  await p.addInitScript(() => localStorage.clear())
  await p.goto(`${base}#/?v=B&tk=${tk}`)
  await p.waitForSelector('[data-testid="meeting-request"]')
  await p.waitForTimeout(200)
  return p
}
const shot = (p, n) => p.screenshot({ path: `${out}/${n}.png` })

for (const tk of ['TK-07', 'TK-04', 'TK-03', 'TK-06']) {
  for (const [name, base] of [['foer', 'http://localhost:4184/'], ['efter', 'http://localhost:4183/']]) {
    const p = await open(base, tk)
    await shot(p, `${tk}-${name}`)
    await p.close()
  }
}
// Interaktioner (efter)
{
  const p = await open('http://localhost:4183/', 'TK-07')
  await p.getByTestId('fold-TK-07/lov/L-004').click()
  await shot(p, 'TK-07-efter-samlet-handling')
  await p.getByTestId('area-tax').click()
  await shot(p, 'TK-07-efter-filter-skat')
  await p.getByTestId('area-alle').click()
  await p.getByTestId('kf-compare').locator('.kf-tile-btn').click()
  await p.getByTestId('key-figures').scrollIntoViewIfNeeded()
  await shot(p, 'TK-07-efter-noegletal-detalje')
  await p.getByTestId('open-figures').click()
  await p.getByTestId('pin-pen.tilbagetraek').click()
  await shot(p, 'TK-07-efter-fastgoer')
  await p.close()
}
{
  const p = await open('http://localhost:4183/', 'TK-03')
  await p.getByTestId('fold-TK-03/skat/OPT-02').click()
  await shot(p, 'TK-03-efter-samlet-handling')
  await p.close()
}
await browser.close()
console.log('skærmbilleder →', out)
