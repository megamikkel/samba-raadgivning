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
    expect(m.byId['TK-07/lov/L-004'].duties).toEqual([])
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
    expect(s.planReopened).toEqual({ at, why: 'ændret' })
    s = reducer(s, { type: 'approvePlan', at })
    expect(s.planApproved?.changes).toBe(1)
    expect(s.planReopened).toBeNull()
  })
  it('godkendelsen kan fortrydes uden at miste valg', () => {
    let s = initialState(m)
    const o = m.byId['TK-08/pension/PEN-UDBET']
    s = reducer(s, { type: 'setOutcome', id: o.id, title: o.title, from: o.outcome, to: 'prioritize', at })
    s = reducer(s, { type: 'approvePlan', at })
    s = reducer(s, { type: 'unapprovePlan', at })
    expect(s.planApproved).toBeNull()
    expect(s.planReopened).toEqual({ at, why: 'fortrudt' })
    expect(effectiveOutcome(s, o)).toBe('prioritize')
    expect(s.log).toHaveLength(1)
  })
  it('udelad fjerner punktet fra mødematerialet', () => {
    let s = initialState(m)
    const o = m.byId['TK-08/pension/PEN-VILKAAR']
    expect(selectedItems(m, s).map((x) => x.id)).toContain(o.id)
    s = reducer(s, { type: 'setOutcome', id: o.id, title: o.title, from: 'prioritize', to: 'omit', at })
    expect(selectedItems(m, s).map((x) => x.id)).not.toContain(o.id)
  })
})

import { loadPinned, savePinned, selectedFigures } from './state'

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

// Plancher til kunden (8/12): kundevendt indhold, til/fra og rækkefølge, PowerPoint
import { arrangeSlides, buildSlides } from './slides'
import { slidesToPptx } from './pptx'
import { suggestModules } from './moedekoncept'

describe('plancher til kunden', () => {
  const ids = Object.keys(CASES)
  it('følger Lån & Spars mødekoncept: faste slides i konceptets rækkefølge, moduler kun som henvisning', () => {
    for (const id of ids) {
      const m = buildCase(CASES[id])
      const all = buildSlides(m, initialState(m))
      const nos = all.filter((s) => s.concept).map((s) => s.concept!.no)
      expect(nos, id).toEqual([...nos].sort((a, b) => a - b))
      expect(nos[0], id).toBe(2)
      expect(nos.at(-1), id).toBe(9)
      expect(all.at(-1)!.title).toBe('Afslutning af mødet')
    }
    const m = buildCase(CASES['TK-07'])
    const ag = buildSlides(m, initialState(m)).find((s) => s.id === 'dagsorden')!
    expect(ag.bullets![0].items[0]).toBe('Hvad er forventningerne til mødet?')
    expect(ag.bullets![0].items).toContain('Risikoen i dit depot')
    const mods = suggestModules(selectedItems(m, initialState(m))).map((x) => x.ref.no)
    expect(mods).toEqual([41, 47, 49, 53])
  })
  it('indeholder aldrig interne tal, lovkrav, mangler eller antagelses-ID i brødtekst', () => {
    for (const id of ids) {
      const m = buildCase(CASES[id])
      const all = buildSlides(m, initialState(m))
      const text = JSON.stringify(all.map((s) => ({ ...s, id: '', footer: '', why: '', name: '' })))
      expect(text, id).not.toMatch(/KREN|HRG|bonitet|indtjening/i)
      expect(text, id).not.toMatch(/\bA-0\d\d\b|\bL-0\d\d\b|\bK\d\b/)
      for (const s of all.filter((x) => x.kind === 'point')) {
        const o = m.sections.flatMap((x) => x.items).find((x) => `punkt:${x.id}` === s.id)!
        expect(['legal_requirement', 'data_gap', 'conflict']).not.toContain(o.items[0].card.observation_kind)
      }
      expect(all.every((s) => /Udkast/.test(s.footer))).toBe(true)
    }
  })
  it('forvalg følger mødeplanen: valgte punkter er med, udeladte punkter findes ikke', () => {
    for (const id of ids) {
      const m = buildCase(CASES[id])
      const s = initialState(m)
      const all = buildSlides(m, s)
      for (const o of m.sections.flatMap((x) => x.items)) {
        const sl = all.find((x) => x.id === `punkt:${o.id}`)
        if (sl) expect(sl.defaultOn, `${id} ${o.id}`).toBe(!!s.selection[o.id]?.selected)
        if ((s.outcome[o.id] ?? o.outcome) === 'omit') expect(sl).toBeUndefined()
      }
    }
  })
  it('TK-07: aktieandel vises på skala mod profilrammen', () => {
    const m = buildCase(CASES['TK-07'])
    const sl = buildSlides(m, initialState(m)).find((x) => x.id.endsWith('INV-ANDEL') || x.title === 'Risikoen i dit depot')
    expect(sl?.scale).toBeTruthy()
    expect(sl!.scale!.actual).toBeGreaterThan(sl!.scale!.high)
  })
  it('rådgiveren kan slå fra, flytte og nulstille', () => {
    const m = buildCase(CASES['TK-04'])
    let s = initialState(m)
    const all = buildSlides(m, s)
    s = reducer(s, { type: 'slideOn', id: 'forside', value: false })
    s = reducer(s, { type: 'slideOrder', ids: [all[1].id, all[0].id] })
    const a = arrangeSlides(all, s)
    expect(a[0].slide.id).toBe(all[1].id)
    expect(a.find((x) => x.slide.id === 'forside')!.on).toBe(false)
    expect(a).toHaveLength(all.length)
    s = reducer(s, { type: 'slideReset' })
    expect(arrangeSlides(all, s).map((x) => x.slide.id)).toEqual(all.map((x) => x.id))
  })
  it('danner en PowerPoint med de valgte plancher', async () => {
    const m = buildCase(CASES['TK-07'])
    const all = buildSlides(m, initialState(m)).filter((x) => x.defaultOn)
    const blob = await slidesToPptx(all, 'test.pptx', false)
    expect(blob).toBeTruthy()
    const JSZip = (await import('jszip')).default
    const zip = await JSZip.loadAsync(await (blob as Blob).arrayBuffer())
    const n = Object.keys(zip.files).filter((f) => /^ppt\/slides\/slide\d+\.xml$/.test(f)).length
    expect(n).toBe(all.length)
    // metadata skal være gyldig XML (pptxgenjs escaper ikke '&' i firmanavn/titel)
    for (const f of ['docProps/app.xml', 'docProps/core.xml']) expect(await zip.file(f)!.async('string')).not.toMatch(/&(?![a-z]+;|#\d+;)/)
  })
})

describe('UX-iteration 2 (format 1.5, A-062)', () => {
  it('egnethedsobservationen hænger under lovkravet og er ikke en egen række eller et dobbelt valg', () => {
    const m = buildCase(CASES['TK-07'])
    const ids = m.sections.flatMap((s) => s.items.map((o) => o.id))
    expect(ids).not.toContain('TK-07/inv/INV-EGNET')
    expect(new Set(ids).size).toBe(ids.length)
    const l4 = m.byId['TK-07/lov/L-004']
    expect(l4.short).toBe('Afklar kundens investeringsmål')
    expect(l4.prereq?.title).toBe('Afklar før investeringsrådgivning')
    expect(l4.merged.map((x) => x.id)).toEqual(['TK-07/inv/INV-EGNET'])
    expect(m.byId['TK-07/inv/INV-EGNET'].title).toContain('2023')      // Se hvorfor virker for det samlede kort
    expect(m.cardIndex['TK-07/inv/INV-EGNET']).toBe(l4)
    expect(selectedItems(m, initialState(m)).map((o) => o.id)).not.toContain('TK-07/inv/INV-EGNET')
  })
  it('kort titel, undertekst og område på alle punkter; kortets overskrift bevares', () => {
    for (const fx of Object.values(CASES)) {
      const m = buildCase(fx)
      for (const o of m.sections.flatMap((s) => s.items)) {
        expect(o.short.length).toBeGreaterThan(0)
        expect(o.title.length).toBeGreaterThan(0)
        expect(o.area).not.toBeNull()
      }
    }
  })
})
