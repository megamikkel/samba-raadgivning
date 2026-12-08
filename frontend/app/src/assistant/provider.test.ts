import { describe, expect, it } from 'vitest'
import { INDEX, CASES, CASE_IDS } from '../domain/data'
import { SimulatedProvider, answerKey, interpret } from './provider'

type Parity = { question: string; intent: string; parameters: Record<string, number>; topic: string | null }
const parity = (INDEX as unknown as { parity: Parity[] }).parity

describe('simuleret fortolkning = Python-modellens fortolkning (samme hensigtskatalog)', () => {
  it.each(parity.map((p) => [p.question, p] as const))('%s', (_q, p) => {
    const i = interpret(INDEX, p.question)
    expect(i.intent).toBe(p.intent)
    expect(i.parameters).toEqual(p.parameters)
    if (p.intent === 'emne') expect(i.topic ?? null).toBe(p.topic)
  })
})

describe('forudberegnede svar findes for alle eksempler og alle kunder', () => {
  it('har et svar pr. nøgle', () => {
    for (const id of CASE_IDS) {
      for (const p of parity) {
        const key = answerKey(interpret(INDEX, p.question))
        expect(CASES[id].assistant.answers[key], `${id} ${key}`).toBeDefined()
      }
    }
  })
  it('svaret bærer spørgsmålet og kildeangivelsen (forudberegnet af Claude)', async () => {
    const prov = new SimulatedProvider(INDEX, 0)
    const a = await prov.ask(CASES['TK-07'], 'Bilkøb til 250.000 kr. om 3 år')
    expect(a.question).toBe('Bilkøb til 250.000 kr. om 3 år')
    expect(a.summary_source).toBe('claude')
    expect(a.simulated).toBe(false)
    expect(a.language_model).toMatch(/Claude Sonnet 5\.5/)
    expect(a.simulation_note).toMatch(/ikke regnet med/)
    expect(a.proposed_item?.card.headline).toMatch(/3 år/)
    expect(JSON.stringify(a)).not.toMatch(/"score"\s*:\s*\d/)
  })
})
