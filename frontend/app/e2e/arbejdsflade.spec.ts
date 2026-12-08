// Funktionelle tests og målbare stedfortrædere for UX-acceptkriterierne (FRONTEND_ACCEPTANCE.md).
import { expect, test, type Page } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'

async function open(page: Page, v = 'B', tk = 'TK-07') {
  // Ryd kun ved første indlæsning, så en genindlæsning kan teste den eksisterende lagring
  await page.addInitScript(() => { if (!sessionStorage.getItem('e2e-ryddet')) { localStorage.clear(); sessionStorage.setItem('e2e-ryddet', '1') } })
  await page.goto(`/#/?v=${v}&tk=${tk}`)
  await expect(page.getByTestId('meeting-request')).toBeVisible()
}

/** Variant B viser overskrifter; fold et punkt ud, før indholdet testes. */
async function unfold(page: Page, id: string) {
  const b = page.getByTestId(`fold-${id}`)
  if (!(await b.count())) await showOther(page)
  if (await b.count() && (await b.getAttribute('aria-expanded')) === 'false') await b.click()
}

const TID = { med: 'prioritize', maaske: 'include_if', ikke: 'omit' } as const
type St = keyof typeof TID

/** Variant B (DD-35): kategorierne er foldet ind; fold alle kategorier og "Ikke relevant" ud. */
async function showOther(page: Page) {
  const closed = page.locator('[data-testid^="grp-"][aria-expanded="false"]')
  while (await closed.count()) await closed.first().click()
  const o = page.getByTestId('omit-toggle')
  if (await o.count() && (await o.getAttribute('aria-expanded')) === 'false') await o.click()
}
const isB = async (page: Page, id: string) => (await page.getByTestId(`item-${id}`).getAttribute('data-outcome')) !== null

/** Status pr. punkt: variant B har ét flueben og Med på mødet · Måske · Ikke relevant i detaljen; A og C knapperne. */
async function setStatus(page: Page, id: string, to: St) {
  await showOther(page)
  if (await isB(page, id)) {
    await unfold(page, id)
    await page.getByTestId(`status-${id}-${TID[to]}`).click()
  } else await page.getByTestId(`choice-${to}-${id}`).click()
}
async function expectStatus(page: Page, id: string, to: St, on = true) {
  await showOther(page)
  const it = page.getByTestId(`item-${id}`)
  if (await isB(page, id)) {
    if (on) await expect(it).toHaveAttribute('data-outcome', TID[to])
    else await expect(it).not.toHaveAttribute('data-outcome', TID[to])
  } else if (on) await expect(page.getByTestId(`choice-${to}-${id}`)).toBeChecked()
  else await expect(page.getByTestId(`choice-${to}-${id}`)).not.toBeChecked()
}

for (const v of ['A', 'B', 'C']) {
  test.describe(`variant ${v}`, () => {
    test('mødeønske, lovkrav og afgørende mangel er synlige uden handling', async ({ page }) => {
      await open(page, v)
      const req = page.getByTestId('meeting-request')
      const top = (await page.getByRole('complementary', { name: 'Rådgivningsassistent' }).boundingBox())!.y
      expect((await req.boundingBox())!.y - top).toBeLessThan(120)              // AK-01: øverst i panelet
      const lov = page.getByTestId('item-TK-07/lov/L-004')
      await expect(lov).toContainText('Lovkrav')
      await expect(lov).toContainText('Afgørende mangel')                       // AK-07: ikke skjult
      expect((await lov.boundingBox())!.y).toBeLessThan(900)
    })

    test('afkrydsning opdaterer mødematerialet', async ({ page }) => {
      await open(page, v)
      const n = Number(await page.getByTestId('material-count').innerText())
      await showOther(page)
      await setStatus(page, 'TK-07/skat/OPT-02', 'med')
      await expect(page.getByTestId('material-count')).toHaveText(String(n + 1))
    })

    test('Se hvorfor viser baggrunden og vender tilbage', async ({ page }) => {
      await open(page, v)
      if (v === 'C') await page.getByTestId('item-TK-07/inv/INV-ANDEL').getByRole('button', { expanded: false }).click()
      await unfold(page, 'TK-07/inv/INV-ANDEL')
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
  await expect(page.getByTestId('llm-note')).toContainText('Claude Sonnet 5.5')
  await expect(page.getByTestId('llm-reading')).toHaveCount(0)               // UX-iteration 2: AI-tekst ligger i grundlaget
  await page.getByTestId('plan-basis-toggle').click()
  await expect(page.getByTestId('llm-reading')).toBeVisible()
  await expect(page.getByTestId('plan-brief')).toBeVisible()
  const n = await page.getByTestId('material-count').innerText()
  await page.getByTestId('ask-input').fill('Hvad betyder et bilkøb om tre år for kundens investeringsmuligheder?')
  await page.keyboard.press('Enter')
  await expect(page.getByTestId('outcome')).toHaveText('Potentielt relevant')
  await expect(page.getByTestId('answer-llm')).toBeVisible()
  await page.getByTestId('add-proposal').click()
  await showOther(page)
  const item = page.getByTestId('item-TK-07/assistent/MAAL-BIL')
  await expect(item).toContainText('Tilføjet fra assistenten')
  await expectStatus(page, 'TK-07/assistent/MAAL-BIL', 'med', false)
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
  // 5 valgt: egnethedsobservationen er lagt ind under lovkravet (A-062), ikke valgt to gange
  await expect(status).toHaveText('5 valgt · 0 fagligt vurderet · 0 færdigbehandlet')
  await page.getByTestId('approve-TK-07/lov/L-004').check()
  await expect(status).toHaveText('5 valgt · 1 fagligt vurderet · 0 færdigbehandlet')
  await page.getByTestId('done-TK-07/inv/INV-ANDEL').check()
  await expect(status).toHaveText('5 valgt · 1 fagligt vurderet · 1 færdigbehandlet')
  await expect(page.getByText('Afkrydsning er ikke en faglig godkendelse', { exact: false })).toBeVisible()
  await page.getByRole('button', { name: 'Tilbage til sagen' }).click()
  await expect(page.getByTestId('material-view')).toHaveCount(0)                // AK-05: ingen permanent gentagelse
})

test('mødehistorik: påmindelse, nedtonet punkt og historikvisning', async ({ page }) => {
  await open(page, 'B', 'TK-04')
  await expect(page.getByTestId('history-reminder')).toContainText('Seneste møde')
  await expect(page.getByTestId('history-reminder')).toHaveAttribute('title', /Seneste møde 8\/10 2026/)
  await showOther(page)
  await expect(page.getByTestId('item-TK-04/inv/INV-ANDEL')).toContainText('Drøftet for nylig')   // synlig foldet
  await unfold(page, 'TK-04/inv/INV-ANDEL')
  await expect(page.getByTestId('history-TK-04/inv/INV-ANDEL')).toHaveText(/Drøftet 8\/10 2026/)
  await expect(page.getByTestId('cond-TK-04/inv/INV-ANDEL')).toContainText('kunden selv spørger')   // nedtonet: Medtag, hvis
  await expectStatus(page, 'TK-04/inv/INV-ANDEL', 'med', false)
  await page.getByTestId('open-history').click()
  const hv = page.getByTestId('history-view')
  await expect(hv.getByTestId('hmeeting-TK-04/H2')).toContainText('Investering')
  await expect(hv.getByTestId('htask-TK-04/H2/T2')).toContainText('ikke løst')
  const r = await new AxeBuilder({ page }).include('.ra-panel').analyze()
  expect(r.violations.filter((x) => x.impact === 'serious' || x.impact === 'critical').map((x) => x.id)).toEqual([])
  await hv.getByRole('button', { name: 'Vis punktet' }).click()
  await expect(page.getByTestId('item-TK-04/budget/BUD-SELVST')).toBeVisible()
})

test('assistenten svarer på kundens historik ud fra mødehistorikken (TK-04)', async ({ page }) => {
  await open(page, 'B', 'TK-04')
  await page.getByTestId('ask-input').fill('Hvad talte vi om sidst?')
  await page.keyboard.press('Enter')
  const a = page.getByTestId('answer')
  await expect(page.getByTestId('outcome')).toHaveText('Allerede identificeret')
  await expect(a).toContainText('Seneste møde 8/10 2026')
  await expect(a).toContainText('årsrapport 2025')
})

test('potentiel indtjening: mærket og under Medtag, hvis – ikke udeladt (TK-02, A-058)', async ({ page }) => {
  await open(page, 'B', 'TK-02')
  await showOther(page)
  await expect(page.getByTestId('opp-TK-02/inv/INV-SAMLET')).toHaveText('Potentiel indtjening')
  await expect(page.getByTestId('opp-count')).toContainText('med potentiel indtjening')
  await expectStatus(page, 'TK-02/inv/INV-SAMLET', 'maaske')
  await unfold(page, 'TK-02/inv/INV-SAMLET')
  await expect(page.getByTestId('oppline-TK-02/inv/INV-SAMLET')).toContainText('Kundens behov går først')
})

test('pensionens aldre: tidligste udbetaling 60 eller 65 år mod ønsket stop (TK-08, A-061)', async ({ page }) => {
  await open(page, 'B', 'TK-08')
  await showOther(page)
  await expect(page.getByTestId('pt-tag')).toHaveCount(1)
  await expect(page.getByTestId('pt-tag')).toHaveText('Tidligste udbetaling: 60 eller 65 år')
  await unfold(page, 'TK-08/pension/PEN-UDBET')
  await expect(page.getByTestId('pension-timeline')).toBeVisible()
  await expect(page.getByTestId('pt-band')).toHaveCount(2)
  await expect(page.getByTestId('pt-attention')).toContainText('3 år dækkes på anden måde')
  await expect(page.getByTestId('pt-earliest')).toContainText('PBL § 42 A, stk. 2')
})

test('nøgletal til mødet: forslag, søgning og med i mødematerialet (TK-04, A-059)', async ({ page }) => {
  await open(page, 'B', 'TK-04')
  const kf = page.getByTestId('key-figures')
  await expect(kf.getByTestId('kf-bol.afdragsfrihed')).toContainText('1/10 2027')
  await expect(kf.getByTestId('kf-bank.kren')).toContainText('14.500 kr. pr. år')
  await page.getByTestId('open-figures').click()
  await page.getByTestId('figure-search').fill('hrg')
  await page.getByTestId('fig-bank.hrg').check()
  await page.getByRole('button', { name: '‹ Tilbage til opmærksomhedspunkter' }).click()
  await expect(kf.getByTestId('kf-bank.hrg')).toContainText('6 af 10')
  await page.getByTestId('open-material').click()
  await expect(page.getByTestId('material-figures')).toContainText('HRG')
})

test('disposition sag 3 (TK-08): fælden fanges, rådgiveren retter og godkender mødeplanen', async ({ page }) => {
  await open(page, 'B', 'TK-08')
  await showOther(page)
  await expect(page.getByTestId('cat-pension').locator('.ra-item').first()).toHaveAttribute('data-testid', 'item-TK-08/pension/PEN-VILKAAR')         // indhent først
  await unfold(page, 'TK-08/pension/PEN-VILKAAR')
  await unfold(page, 'TK-08/pension/PEN-UDBET')
  await expect(page.getByTestId('prep-TK-08/pension/PEN-VILKAAR')).toContainText('indhent før mødet')
  await expect(page.getByTestId('cond-TK-08/pension/PEN-UDBET')).toContainText('når dette er afklaret')
  // Se hvorfor: mødeønske, kilder og begrundelse for placeringen
  await page.getByRole('button', { name: /^Se hvorfor: Tidligste udbetaling/ }).click()
  const why = page.getByTestId('why-placement')
  await expect(why).toContainText('Medtag, hvis')
  await expect(why).toContainText('Kundens mødeønske')
  await expect(why).toContainText('Afhænger af: Pensionsbrevet fra 2016')
  await page.getByRole('button', { name: /Tilbage til opmærksomhedspunkter/ }).click()
  await page.getByRole('button', { name: /^Se hvorfor: Pensionsbrevet fra 2016/ }).click()
  await expect(page.getByTestId('why-docs')).toContainText('Forældet')
  await expect(page.getByTestId('why-placement')).toContainText('Skal afklares før')
  await page.getByRole('button', { name: /Tilbage til opmærksomhedspunkter/ }).click()
  // Rådgiveren ændrer udfald og rækkefølge
  await expect(page.getByTestId('plan-status')).toContainText('Motorens forslag')
  await setStatus(page, 'TK-08/pension/PEN-UDBET', 'med')
  await expect(page.getByTestId('changed-TK-08/pension/PEN-UDBET')).toBeVisible()
  await expectStatus(page, 'TK-08/pension/PEN-UDBET', 'med')
  await expect(page.getByTestId('plan-status')).toContainText('1 ændring af dig')
  // Rækkefølgen rettes på dagsordenen i Mit mødeark (DD-31)
  await page.getByTestId('open-material').click()
  const before = await page.locator('.mm-item').evaluateAll((els) => els.map((e) => e.getAttribute('data-testid')))
  const pos = before.indexOf('mm-TK-08/pension/PEN-UDBET')
  expect(pos).toBeGreaterThan(0)
  await page.getByTestId('handle-TK-08/pension/PEN-UDBET').focus()
  await page.keyboard.press('ArrowUp')
  await expect(page.locator('.mm-item').nth(pos - 1)).toHaveAttribute('data-testid', 'mm-TK-08/pension/PEN-UDBET')
  await expect(page.getByTestId('handle-TK-08/pension/PEN-UDBET')).toBeFocused()
  await page.getByRole('button', { name: 'Tilbage til sagen' }).click()
  await expect(page.getByTestId('plan-status')).toContainText('2 ændringer af dig')
  await page.getByTestId('approve-plan').click()
  await expect(page.getByTestId('plan-status')).toContainText('Mødeplan godkendt')
  await expect(page.getByTestId('plan-status')).toContainText('med 2 ændringer')
  await page.getByTestId('plan-basis-toggle').click()
  await expect(page.getByTestId('plan-log')).toContainText('udfald Medtag, hvis → Prioritér til mødet')
  await page.getByTestId('open-material').click()
  await expect(page.getByTestId('material-plan')).toContainText('godkendt af rådgiveren (2 ændringer')
  await expect(page.getByTestId('mm-TK-08/pension/PEN-UDBET')).toBeVisible()
  const r = await new AxeBuilder({ page }).analyze()
  expect(r.violations.filter((x) => x.impact === 'serious' || x.impact === 'critical').map((x) => x.id)).toEqual([])
  // Godkendelsen kan fortrydes, og en ændring bagefter ophæver den synligt
  await page.getByRole('button', { name: 'Tilbage til sagen' }).click()
  await page.getByTestId('unapprove-plan').click()
  await expect(page.getByTestId('plan-reopened')).toContainText('Godkendelsen er fortrudt')
  await expectStatus(page, 'TK-08/pension/PEN-UDBET', 'med')
  await page.getByTestId('approve-plan').click()
  await expect(page.getByTestId('unapprove-plan')).toBeVisible()
  await setStatus(page, 'TK-08/pension/PEN-UDBET', 'maaske')
  await expect(page.getByTestId('plan-reopened')).toContainText('ophævet, fordi du ændrede planen')
  await expect(page.getByTestId('approve-plan')).toHaveText('Godkend mødeplan igen')
})

test('oplysningspligter står på kortet og samles i mødematerialet (TK-07)', async ({ page }) => {
  await open(page, 'B', 'TK-07')
  await showOther(page)
  await expect(page.getByTestId('item-TK-07/inv/INV-SALG')).toContainText('Beregn skat ved salg')   // kort opgavetitel
  await unfold(page, 'TK-07/inv/INV-SALG')                                                         // pligten står i detaljen
  await unfold(page, 'TK-07/lov/L-004')
  await expect(page.getByTestId('duties-TK-07/inv/INV-SALG')).toContainText('art. 25, stk. 6')
  await expect(page.getByTestId('duties-TK-07/inv/INV-SALG')).toContainText('art. 24, stk. 4')
  await expect(page.getByTestId('duties-TK-07/lov/L-004')).toHaveCount(0)
  await showOther(page)
  await expect(page.getByTestId('item-TK-07/inv/INV-SAMLET')).toContainText('Se formuen samlet')
  await page.getByTestId('open-material').click()
  await expect(page.getByTestId('material-duties')).toContainText('Før rådgivning')
  await expect(page.getByTestId('material-duties')).toContainText('Før handel')
})

test('samlet opstilling: mødeforberedelsen står i sagens indholdsfelt, ingen vandret rulning i 1366×768', async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 768 })
  await open(page)
  const panel = page.locator('.samba-body-side').getByRole('complementary', { name: 'Rådgivningsassistent' })
  await expect(panel).toBeVisible()
  const pb = (await panel.boundingBox())!
  const boxes = (await page.locator('.samba-boxes').boundingBox())!
  expect(Math.abs(pb.y - boxes.y)).toBeLessThan(4)                                  // på linje med Advisor/Sag II
  expect(pb.width).toBeGreaterThanOrEqual(460)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  // Kategorierne er foldet ind fra start og foldes ud på klik (DD-35)
  await expect(page.getByTestId('grp-tax')).toHaveAttribute('aria-expanded', 'false')
  await expect(page.getByTestId('item-TK-07/inv/INV-SALG')).toHaveCount(0)
  await page.getByTestId('toggle-all').click()
  await expect(page.getByTestId('grp-tax')).toHaveAttribute('aria-expanded', 'true')
  await expect(page.getByTestId('fold-TK-07/inv/INV-SALG')).toHaveAttribute('aria-expanded', 'false')
})

test('egen kolonne (til sammenligning): to områder og ingen vandret rulning i 1366×768', async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 768 })
  await page.addInitScript(() => localStorage.clear())
  await page.goto('/#/?v=B&tk=TK-07&l=kolonne')
  const panel = await page.getByRole('complementary', { name: 'Rådgivningsassistent' }).boundingBox()
  expect(panel!.width).toBeLessThanOrEqual(460)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  expect(await page.locator('.ws > *').count()).toBe(2)
})

test('alle testkunder kan åbnes i alle varianter', async ({ page }) => {
  for (const tk of ['TK-01', 'TK-02', 'TK-03', 'TK-04', 'TK-05', 'TK-06', 'TK-07', 'TK-08']) for (const v of ['A', 'B', 'C']) {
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


// --- UX-overdragelse 8/12 (DD-24): nøgletal --------------------------------------------------------------

test('UX: aktieandel mod profil på én skala; rammen er mærket som antagelse; KREN står adskilt', async ({ page }) => {
  await open(page, 'B', 'TK-07')
  const kf = page.getByTestId('key-figures')
  await expect(kf.getByTestId('kf-compare')).toContainText('18,4 procentpoint over rammen')
  await expect(kf.getByTestId('kf-compare')).toContainText('Ramme antaget (A-040)')
  await expect(kf.getByTestId('kf-scale')).toHaveAttribute('aria-label', /antagelse \(A-040\)/)
  await expect(kf.getByTestId('kf-inv.profil')).toHaveCount(0)                            // profilen står i sammenligningen
  await expect(kf.getByTestId('kf-bank').getByTestId('kf-bank.kren')).toContainText('21.000 kr. pr. år')
  await expect(kf.locator('.kf-grid').getByTestId('kf-bank.kren')).toHaveCount(0)
  await kf.getByTestId('kf-open-eng.depot').click()
  await expect(kf.getByTestId('kf-detail-eng.depot')).toContainText('Foreslået')
})

test('UX: fastgjort nøgletal følger med til boligcasen uden at skjule dens bolignøgletal', async ({ page }) => {
  await open(page, 'B', 'TK-07')
  await page.getByTestId('open-figures').click()
  await page.getByTestId('pin-pen.tilbagetraek').click()
  await expect(page.getByTestId('pin-pen.tilbagetraek')).toHaveAttribute('aria-pressed', 'true')
  await page.getByTestId('case-select').selectOption('TK-04')
  const kf = page.getByTestId('key-figures')
  await expect(kf.getByTestId('kf-bol.afdragsfrihed')).toContainText('1/10 2027')       // boligcase: bolignøgletal
  await expect(kf.getByTestId('kf-compare')).toHaveCount(0)                               // ingen investeringsskala
  await expect(kf.getByTestId('kf-pen.tilbagetraek')).toBeVisible()                       // fastgjort, oven i forslaget
})

test('mødemateriale: før mødet, dagsorden og nøgletal; ændringsloggen er skjult', async ({ page }) => {
  await open(page, 'B', 'TK-07')
  await page.getByTestId('open-material').click()
  await expect(page.getByTestId('material-before')).toContainText('Opdateret egnethedsvurdering')
  await expect(page.getByTestId('mm-TK-07/lov/L-004')).toContainText('Spørg kunden')
  await expect(page.getByTestId('material-figures')).toContainText('18,4 procentpoint over rammen')
  await expect(page.getByTestId('plan-log')).toHaveCount(0)
})

test('plancher til kunden: slå fra, flyt og hent som PowerPoint (TK-07)', async ({ page }) => {
  await open(page, 'B', 'TK-07')
  await page.getByTestId('open-material').click()
  await page.getByTestId('tab-slides').click()
  const view = page.getByTestId('slides-view')
  await expect(view).toBeVisible()
  await expect(view.locator('.sl-list')).not.toContainText('KREN')
  // Lån & Spars mødekoncept: faste slides i konceptets rækkefølge, moduler som henvisning (nummer + overskrift)
  const order = await view.locator('.sl-list li').evaluateAll((els) => els.map((e) => e.getAttribute('data-testid')))
  expect(order.slice(0, 4)).toEqual(['slide-forside', 'slide-dagsorden', 'slide-oensket', 'slide-fremtid'])
  expect(order.at(-2)).toBe('slide-anbefaling')
  expect(order.at(-1)).toBe('slide-naeste')
  await expect(page.getByTestId('concept-dagsorden')).toContainText('mødekoncept 3')
  await expect(page.getByTestId('module-49')).toContainText('Risikoprofil')
  await expect(page.getByTestId('concept-modules')).not.toContainText('%')        // ingen satser fra bankens deck
  const btn = page.getByTestId('download-pptx')
  const n0 = Number(/\((\d+)\)/.exec((await btn.textContent()) ?? '')![1])
  expect(n0).toBeGreaterThan(3)
  // slå forsiden fra og flyt mødeønsket øverst
  await page.getByTestId('slide-on-forside').uncheck()
  await expect(btn).toContainText(`(${n0 - 1})`)
  await expect(page.getByTestId('slides-hint')).toBeVisible()
  await page.getByTestId('slide-oensket').dragTo(page.locator('.sl-list li').first())
  await expect(page.locator('[data-testid^="slide-"][data-testid$="oensket"]').first()).toBeVisible()
  const first = page.locator('.sl-list li').first()
  await expect(first).toHaveAttribute('data-testid', 'slide-oensket')
  // tastatur: pil ned på grebet flytter ét trin og beholder fokus
  await page.getByTestId('slide-grip-oensket').focus()
  await page.keyboard.press('ArrowDown')
  await expect(page.locator('.sl-list li').nth(1)).toHaveAttribute('data-testid', 'slide-oensket')
  await expect(page.getByTestId('slide-grip-oensket')).toBeFocused()
  await page.keyboard.press('ArrowUp')
  await expect(first).toHaveAttribute('data-testid', 'slide-oensket')
  // forhåndsvisning af aktieandelen viser skalaen
  await view.locator('.sl-name', { hasText: 'Risikoen i dit depot' }).click()
  await expect(page.getByTestId('slide-preview').locator('.sl-scale')).toBeVisible()
  // valget huskes, når rådgiveren går tilbage til sagen og ind igen
  await page.getByRole('button', { name: 'Tilbage til sagen' }).click()
  await page.getByTestId('open-material').click()
  await page.getByTestId('tab-slides').click()
  expect(await page.evaluate(() => Object.keys(localStorage).some((k) => (localStorage.getItem(k) ?? '').includes('"slides"')))).toBe(true)
  await expect(page.getByTestId('slide-on-forside')).not.toBeChecked()
  // hent filen og tæl plancher
  const [dl] = await Promise.all([page.waitForEvent('download'), page.getByTestId('download-pptx').click()])
  expect(dl.suggestedFilename()).toMatch(/\.pptx$/)
  const path = await dl.path()
  const JSZip = (await import('jszip')).default
  const fs = await import('node:fs/promises')
  const zip = await JSZip.loadAsync(await fs.readFile(path!))
  const slides = Object.keys(zip.files).filter((f) => /^ppt\/slides\/slide\d+\.xml$/.test(f))
  expect(slides).toHaveLength(n0 - 1)
  const s1 = await zip.file('ppt/slides/slide1.xml')!.async('string')
  expect(s1).toContain('Forventninger til mødet')
  const all = (await Promise.all(slides.map((f) => zip.file(f)!.async('string')))).join('')
  expect(all).not.toMatch(/KREN|HRG/)
})

test('ny forretning: KREN-linjen fremhæver punkterne uden at flytte dem (TK-02, DD-27)', async ({ page }) => {
  await open(page, 'B', 'TK-02')
  const before = await page.locator('.ra-item').evaluateAll((els) => els.map((e) => e.getAttribute('data-testid')))
  const btn = page.getByTestId('kf-opp')
  await expect(btn).toContainText('4 muligheder for ny forretning')
  await expect(btn).toContainText('op til ca. 14.200 kr./år')   // A-060: fiktive satser i bankens regnemåde
  await btn.click()
  await expect(page.locator('.ra-list.is-oppfocus')).toHaveCount(1)
  await expect(page.locator('.ra-item.is-opp')).toHaveCount(4)
  await expect(page.locator('.ra-item.is-opp').first()).toBeInViewport()
  const after = await page.locator('.ra-item').evaluateAll((els) => els.map((e) => e.getAttribute('data-testid')))
  expect(after.filter((x) => before.includes(x))).toEqual(before)   // rækkefølgen er uændret
  await expect(btn).toHaveText('Vis alle punkter igen')
  await page.getByTestId('opp-count').click()
  await expect(page.locator('.ra-list.is-oppfocus')).toHaveCount(0)
})

test('KREN-skøn: spænd pr. mulighed, fiktive satser, intet skøn uden kendt beløb (A-060)', async ({ page }) => {
  await open(page, 'B', 'TK-08')
  await expect(page.getByTestId('kf-opp')).toContainText('op til ca. 18.500 kr./år')
  await showOther(page)
  await expect(page.getByTestId('item-TK-08/pension/PEN-OVERF')).toContainText('Potentiel indtjening op til ca. 18.500 kr./år')
  await open(page, 'B', 'TK-06')
  await expect(page.getByTestId('kf-opp')).not.toContainText('kr.')
})

test('ét flueben pr. punkt: afkrydset = med på mødet; Måske og Ikke relevant i detaljen (TK-07, DD-35)', async ({ page }) => {
  await open(page, 'B', 'TK-07')
  const id = 'TK-07/skat/OPT-02'
  await showOther(page)
  await expectStatus(page, id, 'maaske')                                          // motorens forslag er forvalgt
  await expect(page.getByTestId(`incl-${id}`)).not.toBeChecked()
  await expect(page.locator('.ra-items select')).toHaveCount(0)                    // ingen rullemenu
  await expect(page.locator('.ra-items .ra-move')).toHaveCount(0)                  // ingen pile i listen
  const n = Number(await page.getByTestId('material-count').innerText())
  await page.getByTestId(`incl-${id}`).check()
  await expectStatus(page, id, 'med')
  await expect(page.getByTestId('material-count')).toHaveText(String(n + 1))
  await page.getByTestId(`incl-${id}`).uncheck()                                   // fjern flueben = Måske
  await expectStatus(page, id, 'maaske')
  await expect(page.getByTestId('material-count')).toHaveText(String(n))
  await setStatus(page, id, 'ikke')
  await expect(page.getByTestId('cat-tax').getByTestId(`item-${id}`)).toHaveCount(0)
  await expect(page.locator('.ra-omit').getByTestId(`item-${id}`)).toBeVisible()  // ikke relevante kan genfindes
  // Lovkrav står i boksen over kategorierne og kan ikke sættes til Ikke relevant her
  await expect(page.getByTestId('legal-box').getByTestId('item-TK-07/lov/L-004')).toBeVisible()
  await unfold(page, 'TK-07/lov/L-004')
  await expect(page.getByTestId('status-TK-07/lov/L-004-omit')).toBeDisabled()
  // status bevares ved genindlæsning (eksisterende lagring)
  await page.reload()
  await expectStatus(page, id, 'ikke')
})

test('dagsordenen rykkes ved træk i Mit mødeark og logges (TK-04, DD-31)', async ({ page }) => {
  await open(page, 'B', 'TK-04')
  await page.getByTestId('open-material').click()
  const ids = await page.locator('.mm-item').evaluateAll((els) => els.map((e) => e.getAttribute('data-testid')!.slice(3)))
  const af = ids.find((x) => x.endsWith('BOL-AFDRAG'))!
  expect(ids.indexOf(af)).toBeGreaterThan(0)
  await page.getByTestId(`handle-${af}`).dragTo(page.getByTestId(`mm-${ids[0]}`))
  await expect(page.locator('.mm-item').first()).toHaveAttribute('data-testid', `mm-${af}`)
  await page.getByTestId('material-log-toggle').click()
  await expect(page.getByTestId('plan-log')).toContainText(`nr. ${ids.indexOf(af) + 1} → nr. 1`)
})

// Mødets faglige indhold (DD-35): kategorier foldet ind, mærker i overskriften, lovkrav over kategorierne
test('kategorier: foldet ind fra start; mødeønske, lovkrav og mærker ses uden udfoldning; AI-tekst gentages ikke (TK-07)', async ({ page }) => {
  await open(page, 'B', 'TK-07')
  await expect(page.getByTestId('meeting-request')).toBeInViewport()
  const names = await page.locator('[data-testid^="grp-"]').evaluateAll((els) => els.map((e) => e.querySelector('.ra-cat-name')!.textContent))
  expect(names).toEqual(['Investering', 'Pension', 'Skat', 'Formue'])             // mødeønskets område først
  for (const g of await page.locator('[data-testid^="grp-"]').all()) await expect(g).toHaveAttribute('aria-expanded', 'false')
  await expect(page.getByTestId('cat-opp-tax')).toContainText('Potentiel indtjening · 3')
  await expect(page.getByTestId('cat-gap-pension')).toHaveText('Afgørende mangel')
  await expect(page.getByTestId('cat-n-investment')).toContainText('2 punkter')
  await expect(page.getByTestId('legal-box')).toBeInViewport()
  await expect(page.getByTestId('item-TK-07/lov/L-004')).toContainText('Afklar før investeringsrådgivning')
  await expect(page.getByTestId('llm-reading')).toHaveCount(0)
  await expect(page.getByTestId('plan-brief')).toHaveCount(0)
  await expect(page.getByTestId('history-reminder')).toContainText('1 uafsluttet opgave')
  // fold ud og ind igen ændrer hverken status eller valg
  const n = await page.getByTestId('material-count').innerText()
  await page.getByTestId('grp-tax').click()
  await expect(page.getByTestId('item-TK-07/inv/INV-SALG')).toBeVisible()
  await page.getByTestId('grp-tax').click()
  await expect(page.getByTestId('item-TK-07/inv/INV-SALG')).toHaveCount(0)
  await expect(page.getByTestId('material-count')).toHaveText(n)
})

test('overlappende egnethedsobservationer er én opgave med begge observationer i detaljen; ingen dubletter (TK-07)', async ({ page }) => {
  await open(page, 'B', 'TK-07')
  await showOther(page)
  const ids = await page.locator('.ra-item').evaluateAll((els) => els.map((e) => e.getAttribute('data-testid')))
  expect(new Set(ids).size).toBe(ids.length)
  await expect(page.getByTestId('item-TK-07/inv/INV-EGNET')).toHaveCount(0)
  const t = page.getByTestId('item-TK-07/lov/L-004')
  await expect(t).toContainText('Afklar kundens investeringsmål')
  await unfold(page, 'TK-07/lov/L-004')
  await expect(page.getByTestId('body-TK-07/lov/L-004')).toContainText('Kundens investeringsmål og egnethedsoplysninger')
  await expect(page.getByTestId('body-TK-07/lov/L-004')).toContainText('Egnethedsvurderingen skal opdateres før investeringsrådgivning')
  await expect(page.getByTestId('merged-item-TK-07/inv/INV-EGNET')).toContainText('Egnethedsvurderingen er fra 2023')
  await expect(page.getByTestId('q-TK-07/lov/L-004')).toContainText('Hvad er dit mål med pengene nu')
  await page.getByRole('button', { name: /^Se hvorfor: Egnethedsvurderingen er fra 2023/ }).click()
  await expect(page.getByTestId('why-view')).toBeVisible()
})

test('kategorierne følger sagen – boligcasen viser bolig, ikke investering (TK-06); fælden i TK-08 ses i overskriften', async ({ page }) => {
  await open(page, 'B', 'TK-06')
  await expect(page.locator('[data-testid^="grp-"]').first()).toHaveAttribute('data-testid', 'grp-housing')
  await expect(page.getByTestId('grp-investment')).toHaveCount(0)
  await expect(page.getByTestId('grp-housing')).toContainText('Frist')               // fristen ses i overskriften
  await open(page, 'B', 'TK-08')
  await expect(page.locator('[data-testid^="grp-"]').first()).toHaveAttribute('data-testid', 'grp-pension')
  await expect(page.getByTestId('cat-gap-pension')).toBeVisible()                 // afgørende mangel uden udfoldning
  await page.getByTestId('grp-pension').click()
  await expect(page.getByTestId('item-TK-08/pension/PEN-UDBET')).toContainText('Afgørende mangel')
})

test('tastatur: kategori, flueben og status kan bruges uden mus (TK-07)', async ({ page }) => {
  await open(page, 'B', 'TK-07')
  await page.getByTestId('grp-pension').focus()
  await page.keyboard.press('Enter')
  await expect(page.getByTestId('grp-pension')).toHaveAttribute('aria-expanded', 'true')
  const cb = page.getByTestId('incl-TK-07/pension/PEN-STOP')
  await cb.focus()
  await expect(cb).toBeChecked()
  await page.keyboard.press('Space')
  await expect(cb).not.toBeChecked()
  await expect(page.getByTestId('item-TK-07/pension/PEN-STOP')).toHaveAttribute('data-outcome', 'include_if')
  await page.getByTestId('fold-TK-07/pension/PEN-STOP').focus()
  await page.keyboard.press('Enter')
  await page.getByTestId('status-TK-07/pension/PEN-STOP-prioritize').focus()
  await page.keyboard.press('Enter')
  await expect(cb).toBeChecked()
  const r = await new AxeBuilder({ page }).include('.ra-panel').analyze()
  expect(r.violations.filter((x) => x.impact === 'serious' || x.impact === 'critical').map((x) => x.id)).toEqual([])
})
