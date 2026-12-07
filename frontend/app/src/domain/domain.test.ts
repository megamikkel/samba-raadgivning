import { describe, expect, it } from 'vitest'
import { CASES } from './data'
import { buildCase } from './adapter'
import { initialState, reducer, selectedItems } from './state'

describe('adapter', () => {
  it('bevarer prioriteringsmotorens rækkefølge og sektioner', () => {
    const m = buildCase(CASES['TK-07'])
    const p = CASES['TK-07'].pipeline
    expect(m.sections.map((s) => s.key)).toEqual(p.section_order)
    expect(m.sections[1].items.map((o) => o.id)).toEqual(p.sections.prioritized.map((i) => i.card.card_id))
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
    const pri = m.sections.find((s) => s.key === 'prioritized')!.items.map((x) => x.id)
    expect(pri.slice(-3)).toEqual(['TK-04/inv/INV-KONC-DK0062498333', 'TK-04/inv/INV-ANDEL', 'TK-04/skat/OPT-02'])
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
