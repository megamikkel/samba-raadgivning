// Plancher til kunden (8/12, brugerens ønske): rådgiveren vælger plancher ud fra mødeplanen og henter dem som
// PowerPoint. Plancherne er KUNDEVENDTE: interne tal (KREN, HRG), lovkrav som intern kontrol, mangler, agentens
// vurderinger, antagelses-ID'er i brødtekst og produktforslag kommer ikke med. Teksten kommer fra faste skabeloner
// med motorens og nøgletallenes tal; kortenes egen tekst (skrevet til rådgiveren) bruges kun som titel i fallback.
// Ingen sprogmodel. Alt mærkes som udkast.

import type { CaseModel, ObsItem } from './adapter'
import { selectedFigures, selectedItems, type WorkState } from './state'
import { FIXED, type ConceptRef } from './moedekoncept'
import type { PipelineItem } from './types'
import { sambaDate } from './format'

export type SlideKind = 'cover' | 'agenda' | 'request' | 'areas' | 'economy' | 'point' | 'recommend' | 'next'

export interface Slide {
  id: string
  kind: SlideKind
  /** Kort navn i vælgeren. */
  name: string
  /** Hvorfor planchen er foreslået (kun i vælgeren, ikke på planchen). */
  why: string
  kicker: string
  title: string
  big?: string
  lead?: string
  note?: string
  tiles?: { label: string; value: string }[]
  scale?: { low: number; high: number; actual: number; label: string }
  bullets?: { head: string; items: string[] }[]
  question?: string
  footer: string
  defaultOn: boolean
  /** Den slide i Lån & Spars mødekoncept, planchen svarer til (kun i vælgeren). */
  concept?: ConceptRef
}

const KICKER: Record<string, string> = {
  investment: 'Din investering', pension: 'Din pension', tax: 'Skat', housing: 'Din bolig', budget: 'Din økonomi',
}
/** Kortarter, der ikke bliver egne plancher: de er bankens interne kontrol eller mangler (går til "Næste skridt"). */
const INTERNAL_KINDS = ['legal_requirement', 'data_gap', 'conflict']
const DRAFT = 'Udkast, ikke godkendt af banken'
/** Kundevendte emner for interne kort, der hører med på dagsordenen. */
const AGENDA_TOPIC: Record<string, string> = { 'L-004': 'Dine mål med investeringerne', 'L-005': 'Afdragsfrihed på dit lån', 'PEN-VILKAAR': 'Dine pensionsvilkår', 'L-001': 'Fortrydelsesretten ved boligkøb' }
/** Fagområder i kundens sprog (mødekonceptets ord, fx "Daglig økonomi"). */
const AREA_CUSTOMER: Record<string, string> = { investment: 'Investering', pension: 'Pension', tax: 'Skat', housing: 'Bolig', budget: 'Daglig økonomi', wealth: 'Opsparing og formue' }

function base(it: PipelineItem): string {
  return it.card.card_id.split('/').pop() ?? ''
}

function eligible(o: ObsItem): boolean {
  const c = o.items[0].card
  return c.card_type === 'observation' && !INTERNAL_KINDS.includes(c.observation_kind ?? '')
}

/** Skabeloner for kendte korttyper. Tal hentes fra motorens egne felter; uden tal falder planchen tilbage til titel + spørgsmål. */
function pointSlide(m: CaseModel, o: ObsItem): Partial<Slide> {
  const it = o.items[0]
  const c = it.card
  const b = base(it)
  const kf = m.fixture.pipeline.key_figures?.items ?? []
  if (b === 'INV-ANDEL') {
    const f = kf.find((x) => x.id === 'inv.aktieandel' && x.compare)
    if (f?.compare) {
      const k = f.compare
      return {
        title: 'Risikoen i dit depot', big: f.display, lead: 'af dit frie depot er investeret i aktier.',
        note: `Din profil ${k.profile} svarer til ${k.low}–${k.high} % aktier. Du ligger ${k.gap_da.replace(' rammen', ' din profil')}.`,
        scale: { low: k.low, high: k.high, actual: k.actual, label: `${k.profile} ${k.low}–${k.high} %` },
        footer: `${DRAFT}. Profilrammen er en fiktiv testværdi (${k.parameter}).`,
      }
    }
  }
  if (b.startsWith('INV-KONC')) {
    const r = /^Koncentration: (.+?) er ([\d.,]+ %) af depotet/.exec(c.headline)
    if (r) return { title: 'En stor del i én aktie', big: r[2], lead: `af dit depot er placeret i ${r[1].replace(/\s*\(enkeltaktie\)/, '')}.` }
  }
  if (b === 'INV-SALG') {
    const calc = m.calcs[`${m.id}/calc/inv-salg`]
    const tax = calc?.expression && /aktieskat af gevinsten ([\d.]+ kr\.)/.exec(calc.expression)
    const gain = calc?.expression && /gevinst ([\d.]+ kr\.)/.exec(calc.expression)
    if (tax) return { title: 'Skat, hvis du sælger', big: tax[1], lead: `i aktieskat, hvis aktierne i depotet sælges i år${gain ? ` (gevinst ${gain[1]})` : ''}.`, note: 'Skatten kan ændre sig, hvis salget fordeles over flere år. Det ser vi på sammen.' }
  }
  if (b === 'BUD-RAAD') {
    const r = /([\d.]+ kr\.) pr\. måned/.exec(c.headline)
    if (r) return { title: 'Dit rådighedsbeløb', big: r[1], lead: 'om måneden, når de faste udgifter er betalt.' }
  }
  if (b === 'BOL-AFDRAG') {
    const r = /udløber ([\d/]+ \d{4})/.exec(c.headline)
    if (r) return { title: 'Når afdragsfriheden udløber', big: r[1], lead: 'udløber afdragsfriheden, og ydelsen stiger. Vi ser på, hvad det betyder for jeres budget.' }
  }
  if (b === 'PEN-STOP') {
    const r = /som (\d+)-årig/.exec(c.headline)
    if (r) return { title: `Pension som ${r[1]}-årig`, lead: 'Om dine ordninger kan udbetales fra den alder, og hvor meget de giver, afhænger af vilkårene.', note: 'Vi henter dine oplysninger fra PensionsInfo og gennemgår dem med dig.' }
  }
  // Fallback: kortets overskrift som titel; ingen brødtekst fra kortet (den er skrevet til rådgiveren)
  return { title: c.headline.replace(/\s*\([^()]*\)\s*$/, '') }
}

function customerDoc(s: string): string {
  return s.replace(/^Kundens /, 'Dine ').replace(/\.$/, '')
}

export function buildSlides(m: CaseModel, s: WorkState, pinned: string[] = []): Slide[] {
  const fx = m.fixture
  const name = fx.samba.customer_name
  const date = sambaDate(m.meeting.date)
  const foot = DRAFT
  const slides: Slide[] = []
  const items = m.sections.flatMap((sec) => sec.items)
  const chosen = selectedItems(m, s)
  // Dagsorden og anbefaling: punkterne med på mødet i kundens sprog. Interne kontroller (lovkrav, mangler) står med et
  // kundevendt emne, når et sådant findes; ellers udelades de.
  const shown = chosen.filter((o) => eligible(o) || AGENDA_TOPIC[base(o.items[0])] || pointSlide(m, o).lead)
  const topic = (o: ObsItem) => (eligible(o) || pointSlide(m, o).lead ? pointSlide(m, o).title ?? o.short : AGENDA_TOPIC[base(o.items[0])])
  // Mødekonceptets faste forløb (slide 2–9): Velkommen, Dagsorden, Forventninger, Ønsker for fremtiden, … Anbefaling, Afslutning
  slides.push({ id: 'forside', kind: 'cover', name: 'Velkommen', why: 'Kundens navn og mødedato', kicker: 'Lån & Spar', title: `Velkommen til ${name}`, lead: fx.samba.subject, note: date, footer: foot, defaultOn: true, concept: FIXED.velkommen })
  slides.push({
    id: 'dagsorden', kind: 'agenda', name: 'Dagsorden', why: 'Punkterne med på mødet, i mødeplanens rækkefølge', kicker: 'Mødet i dag', title: 'Dagsorden',
    bullets: [{ head: '', items: ['Hvad er forventningerne til mødet?', ...shown.map(topic), 'Eventuelt', 'Opsamling på mødet'] }],
    footer: foot, defaultOn: true, concept: FIXED.dagsorden,
  })
  slides.push({ id: 'oensket', kind: 'request', name: 'Forventninger til mødet', why: 'Kundens eget mødeønske', kicker: 'Dit ønske til mødet', title: 'Forventninger til mødet', lead: `"${m.meeting.request}"`, footer: foot, defaultOn: true, concept: FIXED.forventninger })
  const ov = fx.pipeline.task_overview?.areas ?? []
  if (ov.length) {
    slides.push({
      id: 'fremtid', kind: 'areas', name: 'Ønsker for fremtiden', why: 'Fagområderne i mødeforberedelsen', kicker: 'Dine ønsker', title: 'Ønsker for fremtiden',
      tiles: ov.slice(0, 6).map((a) => ({ label: a.role === 'primary' ? 'Det vil du tale om' : 'Det ser vi også på', value: AREA_CUSTOMER[a.area] ?? a.area_da })),
      footer: foot, defaultOn: true, concept: FIXED.fremtid,
    })
  }

  const figs = selectedFigures(m, s, pinned).filter((f) => f.group !== 'bank' && f.status === 'known' && f.id !== 'inv.profil')
  if (figs.length) {
    const srcs = [...new Set(figs.map((f) => f.source_da).filter(Boolean))]
    slides.push({
      id: 'oekonomi', kind: 'economy', name: 'Din økonomi i dag', why: `${figs.length} nøgletal fra mødeforberedelsen`, kicker: 'Overblik', title: 'Din økonomi i dag',
      tiles: figs.slice(0, 6).map((f) => ({ label: f.label.replace(', husstand', '').replace(' i banken', ' i banken'), value: f.display })),
      footer: `${foot}. Kilde: ${srcs.join(', ')}.`, defaultOn: true,
    })
  }

  for (const o of items) {
    const outcome = s.outcome[o.id] ?? o.outcome
    if (outcome === 'omit' || !eligible(o)) continue
    const p = pointSlide(m, o)
    const selected = s.selection[o.id]?.selected ?? false
    slides.push({
      id: `punkt:${o.id}`, kind: 'point', name: p.title ?? o.title,
      why: selected ? 'Valgt til mødet' : 'Medtag, hvis kunden spørger',
      kicker: KICKER[o.items[0].card.domain ?? ''] ?? 'Til drøftelse', title: p.title ?? o.title,
      question: o.items[0].card.first_question, footer: p.footer ?? foot, defaultOn: selected, ...p,
    } as Slide)
  }

  if (shown.length) {
    slides.push({
      id: 'anbefaling', kind: 'recommend', name: 'Min personlige anbefaling', why: 'Punkterne med på mødet', kicker: 'Optimering af økonomien', title: 'Min personlige anbefaling til dig',
      bullets: [{ head: '', items: shown.map((o) => { const p = pointSlide(m, o); return p.big ? `${topic(o)}: ${p.big}` : topic(o) }) }],
      footer: `${foot}. Anbefalingen gennemgås og tilpasses af rådgiveren på mødet.`, defaultOn: true, concept: FIXED.anbefaling,
    })
  }

  // Afslutning: afgørende mangler på de valgte punkter, delt i det kunden sender og det banken gør
  const mine = new Set<string>(), ours = new Set<string>()
  for (const o of chosen) for (const it of o.items) for (const f of it.card.missing_fields) {
    if (!f.decisive || f.field === 'need.confidence' || f.field === 'adviser.review') continue
    ;(f.who_can_supply === 'customer' ? mine : ours).add(customerDoc(f.description))
  }
  slides.push({
    id: 'naeste', kind: 'next', name: 'Afslutning af mødet', why: mine.size || ours.size ? 'Næste skridt: det kunden sender · det banken gør' : 'Hvad har vi aftalt? Udfyldes på mødet', kicker: 'Næste skridt', title: 'Afslutning af mødet',
    bullets: mine.size || ours.size
      ? [...(mine.size ? [{ head: 'Det sender du til os', items: [...mine] }] : []), ...(ours.size ? [{ head: 'Det gør vi', items: [...ours].map((x) => x.replace(/^Dine /, 'Henter dine ')) }] : [])]
      : [{ head: 'Hvad har vi aftalt?', items: ['Udfyldes på mødet'] }],
    footer: foot, defaultOn: true, concept: FIXED.afslutning,
  })
  return slides
}

/** Rækkefølge og til/fra fra arbejdstilstanden lagt oven på forslaget. */
export function arrangeSlides(all: Slide[], s: WorkState): { slide: Slide; on: boolean }[] {
  const ord = s.slides?.order
  const list = [...all]
  if (ord?.length) {
    const idx = (id: string) => { const i = ord.indexOf(id); return i < 0 ? 1000 + all.findIndex((x) => x.id === id) : i }
    list.sort((a, b) => idx(a.id) - idx(b.id))
  }
  return list.map((slide) => ({ slide, on: s.slides?.on[slide.id] ?? slide.defaultOn }))
}
