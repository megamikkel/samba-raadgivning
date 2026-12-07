// Funktionelle tests og målbare stedfortrædere for UX-acceptkriterierne (FRONTEND_ACCEPTANCE.md).
import { expect, test, type Page } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'

async function open(page: Page, v = 'B', tk = 'TK-07') {
  await page.addInitScript(() => localStorage.clear())
  await page.goto(`/#/?v=${v}&tk=${tk}`)
  await expect(page.getByTestId('meeting-request')).toBeVisible()
}

for (const v of ['A', 'B', 'C']) {
  test.describe(`variant ${v}`, () => {
    test('mødeønske, lovkrav og afgørende mangel er synlige uden handling', async ({ page }) => {
      await open(page, v)
      const req = page.getByTestId('meeting-request')
      expect((await req.boundingBox())!.y).toBeLessThan(200)                    // AK-01: øverst i panelet
      const lov = page.getByTestId('item-TK-07/lov/L-004')
      await expect(lov).toContainText('Lovkrav')
      await expect(lov).toContainText('Afgørende mangel')                       // AK-07: ikke skjult
      expect((await lov.boundingBox())!.y).toBeLessThan(900)
    })

    test('afkrydsning opdaterer mødematerialet', async ({ page }) => {
      await open(page, v)
      const n = Number(await page.getByTestId('material-count').innerText())
      await page.getByTestId('check-TK-07/skat/OPT-02').check()
      await expect(page.getByTestId('material-count')).toHaveText(String(n + 1))
    })

    test('Se hvorfor viser baggrunden og vender tilbage', async ({ page }) => {
      await open(page, v)
      if (v === 'C') await page.getByTestId('item-TK-07/inv/INV-ANDEL').getByRole('button', { expanded: false }).click()
      await page.getByRole('button', { name: /^Se hvorfor: Aktieandel/ }).click()
      const why = page.getByTestId('why-view')
      for (const id of ['why-reason', 'why-docs', 'why-calcs', 'why-quality', 'why-sources', 'why-questions']) await expect(why.getByTestId(id)).toBeVisible()
      await page.getByRole('button', { name: /Tilbage til opmærksomhedspunkter/ }).click()
      await expect(page.getByTestId('meeting-request')).toBeVisible()
    })
  })
}

test('assistenten: nyt punkt kan godkendes til listen uden at blive valgt', async ({ page }) => {
  await open(page)
  await expect(page.getByText(/Simuleret sprogmodel/).first()).toBeVisible()
  const n = await page.getByTestId('material-count').innerText()
  await page.getByTestId('ask-input').fill('Hvad betyder et bilkøb om tre år for kundens investeringsmuligheder?')
  await page.keyboard.press('Enter')
  await expect(page.getByTestId('outcome')).toHaveText('Potentielt relevant')
  await page.getByTestId('add-proposal').click()
  const item = page.getByTestId('item-TK-07/assistent/MAAL-BIL')
  await expect(item).toContainText('Tilføjet fra assistenten')
  await expect(page.getByTestId('check-TK-07/assistent/MAAL-BIL')).not.toBeChecked()
  await expect(page.getByTestId('material-count')).toHaveText(n)
  await page.getByRole('button', { name: 'Luk svaret' }).click()
  await expect(page.getByTestId('answer')).toHaveCount(0)
})

test('assistenten: allerede identificeret og uden for fagligt område', async ({ page }) => {
  await open(page)
  await page.getByTestId('ask-input').fill('Kunne en aktiesparekonto være relevant?')
  await page.keyboard.press('Enter')
  await expect(page.getByTestId('outcome')).toHaveText('Allerede identificeret')
  await page.getByTestId('ask-input').fill('Hvilken aktie skal kunden købe?')
  await page.keyboard.press('Enter')
  await expect(page.getByTestId('outcome')).toHaveText('Uden for fagligt område')
  await page.getByRole('button', { name: 'Sådan er svaret dannet' }).click()
  await expect(page.getByTestId('how')).toContainText('ikke af sprogmodellen')
})

test('mødemateriale: valgt, fagligt vurderet og færdigbehandlet er adskilte tilstande', async ({ page }) => {
  await open(page)
  await page.getByTestId('open-material').click()
  const status = page.getByTestId('material-status')
  await expect(status).toHaveText('4 valgt · 0 fagligt vurderet · 0 færdigbehandlet')
  await page.getByTestId('approve-TK-07/lov/L-004').check()
  await expect(status).toHaveText('4 valgt · 1 fagligt vurderet · 0 færdigbehandlet')
  await page.getByTestId('done-TK-07/inv/INV-ANDEL').check()
  await expect(status).toHaveText('4 valgt · 1 fagligt vurderet · 1 færdigbehandlet')
  await expect(page.getByText('Afkrydsning er ikke en faglig godkendelse', { exact: false })).toBeVisible()
  await page.getByRole('button', { name: 'Tilbage til sagen' }).click()
  await expect(page.getByTestId('material-view')).toHaveCount(0)                // AK-05: ingen permanent gentagelse
})

test('mødehistorik: påmindelse, nedtonet punkt og historikvisning', async ({ page }) => {
  await open(page, 'B', 'TK-04')
  await expect(page.getByTestId('history-reminder')).toContainText('Seneste møde 8/10 2026')
  await expect(page.getByTestId('item-TK-04/inv/INV-ANDEL')).toHaveCount(0)        // nedtonet: bag "Vis n mere"
  await page.locator('.ra-section-prioritized').getByRole('button', { name: /^Vis \d+ mere$/ }).click()
  await expect(page.getByTestId('history-TK-04/inv/INV-ANDEL')).toHaveText(/Drøftet 8\/10 2026/)
  await expect(page.getByTestId('check-TK-04/inv/INV-ANDEL')).not.toBeChecked()
  await page.getByTestId('open-history').click()
  const hv = page.getByTestId('history-view')
  await expect(hv.getByTestId('hmeeting-TK-04/H2')).toContainText('Investering')
  await expect(hv.getByTestId('htask-TK-04/H2/T2')).toContainText('ikke løst')
  const r = await new AxeBuilder({ page }).include('.ra-panel').analyze()
  expect(r.violations.filter((x) => x.impact === 'serious' || x.impact === 'critical').map((x) => x.id)).toEqual([])
  await hv.getByRole('button', { name: 'Vis punktet' }).click()
  await expect(page.getByTestId('item-TK-04/budget/BUD-SELVST')).toBeVisible()
})

test('to områder og ingen vandret rulning i 1366×768', async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 768 })
  await open(page)
  const panel = await page.getByRole('complementary', { name: 'Rådgivningsassistent' }).boundingBox()
  expect(panel!.width).toBeLessThanOrEqual(460)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  expect(await page.locator('.ws > *').count()).toBe(2)
})

test('alle testkunder kan åbnes i alle varianter', async ({ page }) => {
  for (const tk of ['TK-01', 'TK-02', 'TK-03', 'TK-04', 'TK-05', 'TK-06', 'TK-07']) for (const v of ['A', 'B', 'C']) {
    await page.goto(`/#/?v=${v}&tk=${tk}`)
    await expect(page.getByTestId('meeting-request')).toBeVisible()
  }
})

test('tilgængelighed (axe): ingen alvorlige fejl', async ({ page }) => {
  for (const v of ['A', 'B', 'C']) {
    await open(page, v)
    const r = await new AxeBuilder({ page }).include('.ra-panel').analyze()
    const bad = r.violations.filter((x) => x.impact === 'serious' || x.impact === 'critical')
    expect(bad.map((x) => `${x.id}: ${x.nodes.length}`)).toEqual([])
  }
})
