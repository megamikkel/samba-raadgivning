import { describe, expect, it } from 'vitest'
import { CASES } from './data'
import { buildCase } from './adapter'
import { arrange, effectiveOutcome, initialState, reducer, selectedItems } from './state'

describe('adapter', () => {
  it('grupperer efter motorens udfald og bevarer dens rækkefølge (format 1.2)', () => {
    const m = buildCase(CASES['TK-08'])
    const p = CASES['TK-08'].pipeline
    expect(m.byOutcome).toBe(true)
    expect(m.sections.map((s) => s.key)).toEqual(p.outcome_order)
    const all = p.section_order.flatMap((k) => p.sections[k])
    for (const sec of m.sections) {
      const forventet = all.filter((i) => i.outcome === sec.key).sort((a, b) => a.outcome_rank! - b.outcome_rank!).map((i) => i.card.card_id)
      expect(sec.items.map((o) => o.id)).toEqual(forventet)
    }
    expect(m.sections[0].items[0].id).toBe('TK-08/pension/PEN-VILKAAR')
    expect(m.byId['TK-08/pension/PEN-UDBET'].condition).toMatch(/^Når dette er afklaret/)
  })
  it('placerer oplysningspligter på de investeringskort, hvor de gælder (MiFID II art. 24-25)', () => {
    const m = buildCase(CASES['TK-07'])
    expect(m.byId['TK-07/inv/INV-SALG'].duties).toEqual(['L-006', 'L-007'])
    expect(m.byId['TK-07/inv/INV-SAMLET'].duties).toEqual(['L-006'])
    // L-004 har ingen pligt selv; INV-EGNET (lagt sammen med L-004, DD-22) bærer art. 24, stk. 4
    expect(m.byId['TK-07/lov/L-004'].duties).toEqual(['L-006'])
    expect(m.byId['TK-07/lov/L-004'].items[0].card.legal).toEqual(['TK-07/legal/L-004'])
    const tk04 = buildCase(CASES['TK-04'])
    expect(Object.values(tk04.byId).every((o) => o.duties.length === 0)).toBe(true)
  })
  it('markerer lovkrav og afgørende mangler', () => {
    const m = buildCase(CASES['TK-07'])
    const egnet = m.byId['TK-07/lov/L-004']
    expect(egnet.marker?.kind).toBe('lovkrav')
    expect(egnet.decisiveMissing.length).toBeGreaterThan(0)
  })
  it('samler produktforslag til samme behov i én linje', () => {
    const m = buildCase(CASES['TK-01'])
    const groups = Object.values(m.byId).filter((o) => o.id.startsWith('gruppe:'))
    expect(groups).toHaveLength(1)
    expect(groups[0].items).toHaveLength(4)
  })
  it('skattefrist ved årsskiftet er ikke et lovkrav', () => {
    const m = buildCase(CASES['TK-07'])
    const o = m.byId['TK-07/skat/OPT-02']
    expect(o.marker).toBeNull()
    expect(o.timing).toMatch(/^Inden/)
  })
  it('ingen numerisk score i visningsmodellen', () => {
    const m = buildCase(CASES['TK-04'])
    const keys = Object.values(m.byId).flatMap((o) => Object.keys(o))
    expect(keys).not.toContain('score')
  })
})

describe('arbejdstilstand: afkrydsning, faglig vurdering og færdigbehandling er adskilte', () => {
  const m = buildCase(CASES['TK-07'])
  it('forvalg følger default_selected', () => {
    const s = initialState(m)
    expect(selectedItems(m, s).map((o) => o.id)).toContain('TK-07/lov/L-004')
  })
  it('vurdering og færdigbehandling ændrer ikke afkrydsningen og omvendt', () => {
    let s = initialState(m)
    s = reducer(s, { type: 'approve', id: 'TK-07/lov/L-004', value: true })
    s = reducer(s, { type: 'done', id: 'TK-07/lov/L-004', value: true })
    expect(s.selection['TK-07/lov/L-004'].selected).toBe(true)
    s = reducer(s, { type: 'toggle', id: 'TK-07/lov/L-004' })
    expect(s.selection['TK-07/lov/L-004']).toEqual({ selected: false, by: 'rådgiver' })
    expect(s.approved['TK-07/lov/L-004']).toBe(true)
    expect(s.done['TK-07/lov/L-004']).toBe(true)
  })
  it('et nyt punkt fra assistenten tilføjes listen, men vælges ikke automatisk', () => {
    const a = CASES['TK-07'].assistant.answers['bilkoeb:h=3']
    let s = initialState(m)
    s = reducer(s, { type: 'add', item: a.proposed_item! })
    const m2 = buildCase(CASES['TK-07'], s.added)
    const o = m2.byId[a.proposed_item!.card.card_id]
    expect(o.origin).toBe('assistant')
    expect(o.section).toBe(a.proposed_item!.section)
    expect(s.selection[o.id].selected).toBe(false)
    expect(reducer(s, { type: 'add', item: a.proposed_item! }).added).toHaveLength(1)
  })
})

describe('mødehistorik (A-055)', () => {
  it('nedtonede punkter får en neutral historiklinje og er ikke forvalgt', () => {
    const m = buildCase(CASES['TK-04'])
    const o = m.byId['TK-04/inv/INV-ANDEL']
    expect(o.historyNote).toBe('Drøftet 8/10 2026: tag kun op, hvis kunden spørger')
    expect(o.defaultSelected).toBe(false)
    expect(o.marker).toBeNull()
    expect(o.outcome).toBe('include_if')
    expect(o.condition).toMatch(/kunden selv spørger/)
  })
  it('opfølgningskort gentager ikke historikken under titlen', () => {
    const m = buildCase(CASES['TK-05'])
    const o = m.byId['TK-05/historik/OPF-H1-T2']
    expect(o.title).toMatch(/^Uløst opgave fra mødet 18\/6 2026/)
    expect(o.historyNote).toBeNull()
    expect(m.byId['TK-05/pension/PEN-STOP'].historyNote).toBe('Opgave fra 18/6 2026 mangelfuld')
  })
  it('påmindelsen om seneste møde kommer fra backend', () => {
    const m = buildCase(CASES['TK-06'])
    expect(m.history?.reminder_da).toBe('Seneste møde 14/4 2026 (239 dage siden): bolig, privatøkonomi og kredit.')
    expect(m.history?.meetings).toHaveLength(1)
  })
})

describe('hybrid intelligens: rådgiveren ændrer og godkender mødeplanen', () => {
  const m = buildCase(CASES['TK-08'])
  const at = '2026-12-09T08:00:00+01:00'
  it('skift af udfald flytter punktet, vælger det og logges', () => {
    let s = initialState(m)
    const o = m.byId['TK-08/pension/PEN-UDBET']
    s = reducer(s, { type: 'setOutcome', id: o.id, title: o.title, from: o.outcome, to: 'prioritize', at })
    expect(effectiveOutcome(s, o)).toBe('prioritize')
    expect(arrange(m, s)[0].items.map((x) => x.id)).toContain(o.id)
    expect(s.selection[o.id]).toEqual({ selected: true, by: 'rådgiver' })
    expect(s.log).toHaveLength(1)
    expect(s.log[0]).toMatchObject({ kind: 'udfald', from: 'Medtag, hvis …', to: 'Prioritér til mødet' })
  })
  it('flyt ændrer rækkefølgen og nulstiller en godkendelse', () => {
    let s = initialState(m)
    s = reducer(s, { type: 'approvePlan', at })
    expect(s.planApproved).toEqual({ at, changes: 0 })
    const ids = arrange(m, s)[0].items.map((x) => x.id)
    const ny = [ids[1], ids[0], ...ids.slice(2)]
    s = reducer(s, { type: 'reorder', group: 'prioritize', ids: ny, id: ids[1], title: 'x', from: 2, to: 1, at })
    expect(arrange(m, s)[0].items.map((x) => x.id)).toEqual(ny)
    expect(s.planApproved).toBeNull()
    s = reducer(s, { type: 'approvePlan', at })
    expect(s.planApproved?.changes).toBe(1)
  })
  it('udelad fjerner punktet fra mødematerialet', () => {
    let s = initialState(m)
    const o = m.byId['TK-08/pension/PEN-VILKAAR']
    expect(selectedItems(m, s).map((x) => x.id)).toContain(o.id)
    s = reducer(s, { type: 'setOutcome', id: o.id, title: o.title, from: 'prioritize', to: 'omit', at })
    expect(selectedItems(m, s).map((x) => x.id)).not.toContain(o.id)
  })
})

import { buildOverview, filterIds } from './overview'
import { mergePlan } from './adapter'
import { loadPinned, savePinned, selectedFigures } from './state'

describe('sammenlægning af relaterede observationer (DD-22)', () => {
  it('TK-07: egnethed fra 2023 og ændret mål lægges ind under lovkravet; begge kort bevares', () => {
    const m = buildCase(CASES['TK-07'])
    const o = m.byId['TK-07/lov/L-004']
    expect(o.merged).toEqual(['TK-07/inv/INV-EGNET'])
    expect(o.items.map((i) => i.card.card_id)).toEqual(['TK-07/lov/L-004', 'TK-07/inv/INV-EGNET'])
    expect(m.byId['TK-07/inv/INV-EGNET']).toBeUndefined()
    expect(m.cardIndex['TK-07/inv/INV-EGNET']).toBe(o)                        // sporbarhed: kortet findes stadig
    expect(o.firstQuestion).toBe('Skal vi opdatere din investeringsprofil på mødet?')
  })
  it('kun eksplicitte koblinger til datamangel, modstrid eller lovkrav i samme område', () => {
    const plans = Object.fromEntries(Object.keys(CASES).map((id) => [id, mergePlan(CASES[id].pipeline.section_order.flatMap((k) => CASES[id].pipeline.sections[k]))]))
    expect(plans['TK-07']).toEqual({ 'TK-07/inv/INV-EGNET': 'TK-07/lov/L-004' })
    expect(plans['TK-03']).toEqual({ 'TK-03/skat/DQ-01': 'TK-03/skat/OPT-02' })
    expect(plans['TK-01']).toEqual({ 'TK-01/budget/BUD-DOK': 'TK-01/budget/BUD-KREDIT' })
    expect(plans['TK-06']).toEqual({})                                          // provenuberegning er input, ikke en dublet
    for (const id of ['TK-02', 'TK-04', 'TK-05', 'TK-08']) expect(plans[id]).toEqual({})
  })
  it('ingen punkter forsvinder: alle kort findes præcis én gang', () => {
    for (const id of Object.keys(CASES)) {
      const m = buildCase(CASES[id])
      const p = CASES[id].pipeline
      const cards = p.section_order.flatMap((k) => p.sections[k]).map((i) => i.card.card_id).sort()
      const shown = m.sections.flatMap((s) => s.items.flatMap((o) => o.items.map((i) => i.card.card_id))).sort()
      expect(shown).toEqual(cards)
    }
  })
})

describe('mødets faglige overblik (DD-23)', () => {
  it('TK-07: investering og pension primært, skat afledt, privatøkonomi muligt', () => {
    const ov = buildOverview(buildCase(CASES['TK-07']))
    expect(ov.areas.map((a) => [a.key, a.role])).toEqual([['investment', 'primary'], ['pension', 'primary'], ['tax', 'derived'], ['budget', 'possible']])
    expect(ov.total).toBe(11)
  })
  it('TK-03: skat er relateret, fordi motoren prioriterer et skattepunkt', () => {
    const ov = buildOverview(buildCase(CASES['TK-03']))
    expect(ov.areas.find((a) => a.key === 'tax')?.role).toBe('related')
  })
  it('tværgående punkt tæller under flere områder, men "Alle" tæller det én gang', () => {
    const m = buildCase(CASES['TK-07'])
    const ov = buildOverview(m)
    const inv = ov.areas.find((a) => a.key === 'investment')!, tax = ov.areas.find((a) => a.key === 'tax')!
    expect(inv.ids).toContain('TK-07/inv/INV-SALG')
    expect(tax.ids).toContain('TK-07/inv/INV-SALG')
    expect(ov.total).toBeLessThan(ov.areas.reduce((n, a) => n + a.count, 0))
  })
  it('filter beholder obligatoriske forudsætninger og ændrer ikke arbejdstilstanden', () => {
    const m = buildCase(CASES['TK-07'])
    const ov = buildOverview(m)
    const ids = filterIds(m, ov, 'tax')!
    expect(ids.has('TK-07/lov/L-004')).toBe(true)                               // lovkrav vises under alle filtre
    expect(ids.has('TK-07/inv/INV-KONC-XF-MEDICO')).toBe(false)
    expect(filterIds(m, ov, null)).toBeNull()                                    // standard: samlet overblik
  })
  it('kun relevante områder vises (TK-08: pension og skat)', () => {
    const ov = buildOverview(buildCase(CASES['TK-08']))
    expect(ov.areas.map((a) => a.key)).toEqual(['pension', 'tax'])
  })
})

describe('nøgletal: fastgørelse og adskillelse (DD-24)', () => {
  it('fastgjort nøgletal kommer oven i forslaget og kan fjernes fra én sag', () => {
    const m = buildCase(CASES['TK-04'])
    let s = initialState(m)
    const sug = selectedFigures(m, s).map((f) => f.id)
    const withPin = selectedFigures(m, s, ['pen.ordninger']).map((f) => f.id)
    expect(withPin).toEqual([...sug, 'pen.ordninger'])
    s = reducer(s, { type: 'figure', id: 'pen.ordninger', value: false })
    expect(selectedFigures(m, s, ['pen.ordninger']).map((f) => f.id)).toEqual(sug)
  })
  it('fastgørelse gemmes på tværs af sager', () => {
    const mem: Record<string, string> = {}
    ;(globalThis as { localStorage?: unknown }).localStorage ??= { getItem: (k: string) => mem[k] ?? null, setItem: (k: string, v: string) => { mem[k] = v } }
    savePinned(['eng.pension'])
    expect(loadPinned()).toEqual(['eng.pension'])
    savePinned([])
  })
  it('aktieandel har ramme fra motorens antagelse; boligsagen foreslår ikke investeringstal', () => {
    const f7 = CASES['TK-07'].pipeline.key_figures!.items.find((f) => f.id === 'inv.aktieandel')!
    expect(f7.compare?.parameter).toBe('A-040')
    expect(CASES['TK-04'].pipeline.key_figures!.suggested.some((id) => id.startsWith('inv.'))).toBe(false)
  })
})
