// Integrationslag for rådgivningsassistenten (LLM_ORCHESTRATION.md §4–5).
//
// Frontenden kender kun grænsefladen `AssistantProvider`. I prototypen bruges `SimulatedProvider`, der slår
// forudberegnede svar op. Svarene er dannet af backendens orkestrator (samba_assistent) med de rigtige fagagenter,
// beregningsmotorer, kvalitetsport og prioriteringsmotor. Kun fortolkningen af spørgsmålet (ordlister) og
// sammenfatningen (skabeloner) er simuleret. `HttpProvider` er klar til en senere, godkendt backend.

import type { AssistantAnswer, CaseFixture, SharedIndex } from '../domain/types'

export interface AssistantProvider {
  readonly simulated: boolean
  readonly label: string
  ask(fixture: CaseFixture, question: string): Promise<AssistantAnswer>
}

const NUM_WORDS: Record<string, number> = { et: 1, en: 1, 'ét': 1, to: 2, tre: 3, fire: 4, fem: 5, seks: 6, syv: 7, otte: 8, ni: 9, ti: 10 }

export interface Interpretation { intent: string; parameters: { horizon_years?: number; amount_dkk?: number }; topic?: string }

/** Samme regler som samba_assistent/sprogmodel.py (SimuleretSprogmodel.fortolk). Kataloget er den samme fil. */
export function interpret(idx: SharedIndex, question: string): Interpretation {
  const t = question.toLowerCase().trim()
  const parameters: Interpretation['parameters'] = {}
  const h = t.match(new RegExp(`om (?:ca\\.? |cirka |omkring )?(\\d+|${Object.keys(NUM_WORDS).join('|')}) år`))
  if (h) parameters.horizon_years = /^\d+$/.test(h[1]) ? Number(h[1]) : NUM_WORDS[h[1]]
  const a = t.match(/(\d{1,3}(?:[.\s]\d{3})+|\d+)\s*(?:kr\b|kroner|,-)/)
  if (a) parameters.amount_dkk = Number(a[1].replace(/[.\s]/g, ''))
  for (const it of idx.intents.intents) {
    if (it.patterns.some((p) => new RegExp(p).test(t))) return { intent: it.id, parameters }
  }
  for (const [topic, pats] of Object.entries(idx.topic_patterns)) {
    if (pats.some((p) => new RegExp(p).test(t))) return { intent: 'emne', parameters, topic }
  }
  return { intent: 'emne', parameters }
}

const norm = (q: string) => q.toLowerCase().replace(/[^a-zæøå0-9 ]/g, ' ').replace(/\s+/g, ' ').trim()
const words = (q: string) => new Set(norm(q).split(' ').filter((w) => w.length > 2))

/** Claudes forudberegnede fortolkning, hvis spørgsmålet ligner en af de forberedte formuleringer (ens ord ≥ 75 %).
 *  Ellers null, og ordlisterne (interpret) afgør hensigten. */
export function claudeInterpretation(idx: SharedIndex, question: string): Interpretation | null {
  const list = idx.claude_interpretations ?? []
  const q = norm(question)
  const qw = words(question)
  let best: { s: number; c: (typeof list)[number] } | null = null
  for (const c of list) {
    if (norm(c.question) === q) { best = { s: 1, c }; break }
    const cw = words(c.question)
    const common = [...qw].filter((w) => cw.has(w)).length
    const s = qw.size + cw.size ? (2 * common) / (qw.size + cw.size) : 0
    if (!best || s > best.s) best = { s, c }
  }
  if (!best || best.s < 0.75) return null
  const own = interpret(idx, question)   // tal i spørgsmålet (horisont, beløb) læses af det, rådgiveren skrev
  return { intent: best.c.intent, parameters: { ...best.c.parameters, ...own.parameters }, topic: best.c.topic ?? own.topic }
}

export function answerKey(i: Interpretation): string {
  if (i.intent === 'bilkoeb') {
    const h = i.parameters.horizon_years
    return h && h >= 1 && h <= 10 ? `bilkoeb:h=${h}` : 'bilkoeb'
  }
  if (i.intent === 'emne') return i.topic ? `emne:${i.topic}` : 'uden_for_emne'
  return i.intent
}

export class SimulatedProvider implements AssistantProvider {
  readonly simulated = true
  readonly label = 'Simuleret sprogmodel'
  constructor(private idx: SharedIndex, private delayMs = 450) {}

  async ask(fx: CaseFixture, question: string): Promise<AssistantAnswer> {
    const ci = claudeInterpretation(this.idx, question)
    const i = ci ?? interpret(this.idx, question)
    const key = answerKey(i)
    const base = fx.assistant.answers[key] ?? fx.assistant.answers['uden_for_emne']
    const ans: AssistantAnswer = structuredClone(base)
    ans.question = question
    const notes: string[] = []
    if (i.parameters.amount_dkk !== undefined) {
      notes.push('Beløbet i spørgsmålet er ikke regnet med i simuleringen. Backenden (python -m samba_assistent) kan beregne det.')
    }
    if (!ci && (this.idx.claude_interpretations?.length ?? 0) > 0) {
      notes.push('Spørgsmålet ligner ikke de formuleringer, Claude har fortolket på forhånd; hensigten er fundet med ordlister.')
    }
    ans.simulation_note = notes.join(' ') || undefined
    await new Promise((r) => setTimeout(r, this.delayMs))
    return ans
  }
}

/** Til senere tilslutning: samme svarformat (samba.assistent.svar), dannet af backendens orkestrator. Ikke aktiv. */
export class HttpProvider implements AssistantProvider {
  readonly simulated = false
  readonly label = 'Godkendt sprogmodel via Samba-backend'
  constructor(private endpoint: string) {}

  async ask(fx: CaseFixture, question: string): Promise<AssistantAnswer> {
    const res = await fetch(this.endpoint, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ case_id: fx.samba.case_id, question }),
    })
    if (!res.ok) throw new Error(`Assistenten svarede ${res.status}`)
    const a = (await res.json()) as AssistantAnswer
    if (a.format !== 'samba.assistent.svar') throw new Error('Ukendt svarformat')
    return a
  }
}
