// Skærmbilleder af prototypen i almindelige desktopopløsninger. Kræver `npm run build && npm run preview` (port 4183).
// node scripts/shots.mjs [udmappe] [scale]
import { chromium } from 'playwright'
import fs from 'node:fs'

const out = process.argv[2] ?? '../screenshots'
const scale = Number(process.argv[3] ?? 1)
const base = 'http://localhost:4183/'
fs.mkdirSync(out, { recursive: true })
const browser = await chromium.launch()
const sizes = [[1920, 1080], [1440, 900], [1366, 768]]

async function page(w, h) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: scale, locale: 'da-DK' })
  const p = await ctx.newPage()
  await p.addInitScript(() => localStorage.clear())
  return p
}
async function shot(p, name) { await p.waitForTimeout(150); await p.screenshot({ path: `${out}/${name}.png` }) }

for (const [w, h] of sizes) for (const v of ['A', 'B', 'C']) {
  const p = await page(w, h)
  await p.goto(`${base}#/?v=${v}&tk=TK-07`)
  await p.waitForSelector('[data-testid="meeting-request"]')
  await shot(p, `${v}-TK-07-${w}x${h}`)
  await p.close()
}
// Interaktioner (variant B, 1440)
{
  const p = await page(1440, 900)
  await p.goto(`${base}#/?v=B&tk=TK-07`)
  await p.waitForSelector('[data-testid="meeting-request"]')
  await p.getByRole('button', { name: /^Se hvorfor: Koncentration/ }).click()
  await shot(p, 'B-se-hvorfor-1440')
  await p.getByRole('button', { name: /Tilbage til opmærksomhedspunkter/ }).click()
  await p.getByTestId('ask-input').fill('Hvad betyder et bilkøb om tre år for kundens investeringsmuligheder?')
  await p.keyboard.press('Enter')
  await p.waitForSelector('[data-testid="answer"]')
  await shot(p, 'B-assistent-nyt-punkt-1440')
  await p.getByTestId('add-proposal').click()
  await p.getByTestId('ask-input').fill('Er der noget skattemæssigt, jeg bør være opmærksom på?')
  await p.keyboard.press('Enter')
  await p.waitForSelector('[data-testid="answer"]')
  await shot(p, 'B-assistent-allerede-1440')
  await p.getByTestId('open-material').click()
  await p.waitForSelector('[data-testid="material-view"]')
  await shot(p, 'B-moedemateriale-1440')
  await p.close()
}
for (const tk of ['TK-01', 'TK-06']) {
  const p = await page(1440, 900)
  await p.goto(`${base}#/?v=B&tk=${tk}`)
  await p.waitForSelector('[data-testid="meeting-request"]')
  await shot(p, `B-${tk}-1440`)
  await p.close()
}
{
  const p = await page(1440, 900)
  await p.goto(`${base}#/?v=C&tk=TK-06`)
  await p.waitForSelector('[data-testid="meeting-request"]')
  await shot(p, `C-TK-06-1440`)
  await p.close()
}
await browser.close()
console.log('ok', out)
