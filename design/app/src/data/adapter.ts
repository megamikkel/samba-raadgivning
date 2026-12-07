/**
 * Adapter: rå demo-data (PR #3, byg_demo.py) + testkundefiler (oplysningskontrakt v2)
 * → frontendens CaseFile. Al afledning her er visningslogik. Adapteren regner
 * ikke nye fagtal: nøgletal hentes fra oplysninger eller fra motorkort, og
 * summer af registrerede poster markeres som 'sum' (ikke motorberegnet).
 */
import {
  AGENT_DOMAIN,
  DOMAIN_ORDER,
  KIND_ORDER,
  SOURCE_TYPE_LABEL,
  WHO_LABEL,
  conceptDomain,
  conceptLabel,
  subjectLabel,
} from './labels';
import { dateShort, daysBetween, kr, pct } from './format';
import type {
  Basis,
  AdvisorCard,
  Allocation,
  AttentionKind,
  CaseFile,
  Domain,
  DomainQuality,
  Figure,
  Financials,
  Gap,
  InfoRecord,
  InfoStatus,
  Person,
  Question,
  SambaTask,
} from './types';

/* ---------- Rå former (kun de felter, vi læser) ---------- */

export interface RawCard {
  card_id: string;
  provenance: 'agent' | 'motor' | 'forhaandsskrevet';
  source_agent: string;
  agent_label?: string;
  card_type: 'observation' | 'product_proposal';
  observation_kind: string | null;
  headline: string;
  finding?: string | null;
  significance?: string | null;
  why?: string | null;
  confidence: 'sufficient' | 'conditional' | 'unresolved';
  calcs: { engine: string; formula_ref?: string; status: string; expression: string; parameters?: string[]; missing?: string[] }[];
  evidence: string[];
  assumptions: { id: string; text: string; status: string }[];
  missing: { description: string; who: string; decisive: boolean }[];
  next_step?: string | null;
  first_question?: string | null;
  relation: 'direct' | 'indirect';
  section: 'first' | 'ranked' | 'clarify';
  section_reason: string;
  reasons: string[];
  deadline?: { last_time?: string | null; basis?: string; status: string } | null;
  legal?: unknown[];
  basis?: string[];
  rule_versions?: { rule_set: string; version: string }[];
  verification?: { status: string; note: string; checked: string; facit?: string };
  product_name?: string;
  product_id?: string;
  recommendation_status?: string;
  conditions?: string[];
  volume?: number | null;
  volume_kind?: string;
  need_description?: string;
  need_prewritten?: boolean;
  notes?: string | null;
  critical?: boolean;
  raw?: unknown;
  /** Felter fra agentkædens output (samba.cue_cards), se pipeline.ts. */
  domain_hint?: Domain;
  rank?: number;
  default_selected?: boolean;
  basis_counts?: Basis;
  value_class?: string;
}

export interface RawDemoCustomer {
  id: string;
  title: string;
  status: string;
  meeting: { date: string; request_text: string; invented: boolean };
  facts: Record<string, string | number | null>;
  purpose: string;
  tasks: { nr: number; titel: string; status: 'leveret' | 'mangler' | 'ikke_relevant' }[];
  gaps: { field: string; description: string; who: string; decisive: boolean }[];
  cards: RawCard[];
}

export interface RawDemo {
  meta: { built_at: string; motor_commit: string; note: string };
  kunder: RawDemoCustomer[];
}

export interface RawInfo {
  info_id: string;
  concept: string;
  subject: string;
  value: unknown;
  unit: string;
  status: InfoStatus;
  source: { source_type: string; document_type?: string; location?: string };
  received_at?: string;
  conflicts_with?: string[];
}

export interface RawTestCustomer {
  testkunde_id: string;
  invented_fields: { info_id: string }[];
  information: RawInfo[];
  known_gaps: { field: string; description: string; who_can_supply?: string; affects?: string[]; decisive: boolean }[];
}

/* ---------- Oplysninger ---------- */

function displayValue(value: unknown, unit: string, status: InfoStatus): string {
  if (status === 'missing' || value === null || value === undefined) return 'Mangler';
  if (typeof value === 'boolean') return value ? 'Ja' : 'Nej';
  if (typeof value === 'number') {
    if (unit === 'DKK') return kr(value);
    if (unit === 'DKK/month') return kr(value, 'kr./md.');
    if (unit === 'DKK/year') return kr(value, 'kr./år');
    if (unit === 'percent') return value < 1 ? pct(value * 100, 2) : pct(value, 2);
    if (unit === 'share') return pct(value * 100, 0);
    if (unit === 'year') return String(value);
    return new Intl.NumberFormat('da-DK').format(value);
  }
  if (typeof value === 'string') return /^\d{4}-\d{2}-\d{2}/.test(value) ? dateShort(value) + (value.length > 10 && value[10] === 'T' ? ` kl. ${value.slice(11, 16)}` : '') : value;
  if (typeof value === 'object') {
    const v = value as Record<string, unknown>;
    if (typeof v.market_value === 'number' && typeof v.name === 'string') return `${v.name}: ${kr(v.market_value)}`;
    if (typeof v.amount === 'number' && typeof v.due_date === 'string') return `${kr(v.amount)} senest ${dateShort(v.due_date)}`;
    if (typeof v.type === 'string' && typeof v.expires === 'string') return `${v.type}, udløber ${dateShort(v.expires)}`;
    if (typeof v.low === 'number' && typeof v.high === 'number') return `${pct(v.low * 100, 0)}–${pct(v.high * 100, 0)} aktier`;
    if (typeof v.employer === 'number' && typeof v.private === 'number') return `Arbejdsgiver ${kr(v.employer)}, privat ${kr(v.private)}`;
    return Object.entries(v)
      .map(([k, x]) => `${k}: ${typeof x === 'object' ? JSON.stringify(x) : String(x)}`)
      .join(', ');
  }
  return String(value);
}

function toInfo(raw: RawInfo, invented: Set<string>): InfoRecord {
  const doc = raw.source.document_type?.replace(/^\[OPFUNDET\]\s*/, '');
  return {
    id: raw.info_id,
    concept: raw.concept,
    label: conceptLabel(raw.concept),
    domain: conceptDomain(raw.concept),
    subject: raw.subject,
    subjectLabel: subjectLabel(raw.subject),
    value: raw.value,
    display: displayValue(raw.value, raw.unit, raw.status),
    unit: raw.unit,
    status: raw.status,
    sourceType: raw.source.source_type,
    sourceLabel: doc || SOURCE_TYPE_LABEL[raw.source.source_type] || raw.source.source_type,
    location: raw.source.location,
    receivedAt: raw.received_at?.slice(0, 10),
    invented: invented.has(raw.info_id) || raw.info_id.includes('/OPF/') || Boolean(raw.source.document_type?.includes('[OPFUNDET]')),
    conflictsWith: raw.conflicts_with ?? [],
  };
}

/* ---------- Kort ---------- */

export function classify(c: RawCard): AttentionKind {
  if (c.critical) return 'critical';
  if (c.card_type === 'product_proposal') return 'product';
  switch (c.observation_kind) {
    case 'deadline':
      return 'deadline';
    case 'legal_requirement':
      return 'legal';
    case 'conflict':
      return 'conflict';
    case 'data_gap':
      return 'missing';
    case 'risk_flag':
      return 'risk';
    default:
      // Skatteagentens optimeringskort har kort-ID OPT-xx.
      return /\/OPT-\d+/.test(c.card_id) ? 'opportunity' : 'info';
  }
}

function toCard(c: RawCard, infoById: Map<string, InfoRecord>, referenceDate: string): AdvisorCard {
  const domain = c.domain_hint ?? AGENT_DOMAIN[c.source_agent] ?? 'kunde';
  const evidence: InfoRecord[] = [];
  const unresolved: string[] = [];
  for (const id of c.evidence ?? []) {
    const rec = infoById.get(id);
    if (rec) evidence.push(rec);
    else unresolved.push(id);
  }
  const linked = new Set<Domain>();
  for (const e of evidence) if (e.domain !== domain && e.domain !== 'kunde') linked.add(e.domain);

  const legalBasis = [
    ...(c.basis ?? []),
    ...((c.legal ?? []) as { reference?: string; citation?: string; rule_id?: string }[]).map(
      (l) => l.reference ?? l.citation ?? l.rule_id ?? JSON.stringify(l),
    ),
  ];
  const last = c.deadline?.last_time ?? undefined;
  return {
    id: c.card_id,
    kind: classify(c),
    domain,
    provenance: c.provenance,
    sourceAgent: c.source_agent,
    agentLabel: c.agent_label,
    cardType: c.card_type,
    observationKind: c.observation_kind ?? undefined,
    headline: c.headline,
    finding: c.finding ?? undefined,
    significance: c.significance ?? undefined,
    why: c.why ?? undefined,
    confidence: c.confidence,
    relatesToRequest: c.relation === 'direct',
    section: c.section,
    sectionReason: c.section_reason,
    reasons: c.reasons ?? [],
    calcs: (c.calcs ?? []).map((x) => ({
      engine: x.engine,
      formulaRef: x.formula_ref,
      status: x.status,
      expression: x.expression,
      parameters: x.parameters ?? [],
      missing: x.missing ?? [],
    })),
    evidence,
    unresolvedEvidence: unresolved,
    assumptions: c.assumptions ?? [],
    missing: (c.missing ?? []).map((m) => ({ ...m, who: WHO_LABEL[m.who] ?? m.who })),
    nextStep: c.next_step ?? undefined,
    firstQuestion: c.first_question ?? undefined,
    deadline: c.deadline
      ? {
          lastTime: last,
          basis: c.deadline.basis,
          status: c.deadline.status,
          daysFromReference: last ? daysBetween(referenceDate, last) : undefined,
        }
      : undefined,
    legalBasis,
    ruleVersions: (c.rule_versions ?? []).map((r) => `${r.rule_set} ${r.version}`),
    verification: c.verification as AdvisorCard['verification'],
    product: c.product_id
      ? {
          id: c.product_id,
          name: c.product_name ?? c.product_id,
          recommendationStatus: c.recommendation_status ?? 'ukendt',
          conditions: c.conditions ?? [],
          volume: c.volume ?? undefined,
          volumeKind: c.volume_kind ?? 'unknown',
          needDescription: c.need_description ?? '',
          needPrewritten: Boolean(c.need_prewritten),
        }
      : undefined,
    notes: c.notes ?? undefined,
    critical: Boolean(c.critical),
    linkedDomains: [...linked],
    rank: c.rank,
    defaultSelected: c.default_selected,
    basis: c.basis_counts,
    valueClass: c.value_class,
    raw: c.raw,
  };
}

/**
 * Rækkefølge inden for en sektion. Kommer kortene fra agentkæden, bruges
 * prioriteringsmotorens placering (rank) – scoren vises ikke. For demo-data:
 * korttype, derefter tilknytning til mødeønsket, derefter frist.
 */
export function displayOrder(a: AdvisorCard, b: AdvisorCard): number {
  if (a.rank !== undefined && b.rank !== undefined) return a.rank - b.rank;
  const k = KIND_ORDER.indexOf(a.kind) - KIND_ORDER.indexOf(b.kind);
  if (k !== 0) return k;
  if (a.relatesToRequest !== b.relatesToRequest) return a.relatesToRequest ? -1 : 1;
  const da = a.deadline?.daysFromReference ?? Infinity;
  const db = b.deadline?.daysFromReference ?? Infinity;
  return da - db;
}

const SECTION_ORDER = { first: 0, ranked: 1, clarify: 2 } as const;
export function sectionThenDisplayOrder(a: AdvisorCard, b: AdvisorCard): number {
  return SECTION_ORDER[a.section] - SECTION_ORDER[b.section] || displayOrder(a, b);
}

/* ---------- Økonomi ---------- */

function figureFrom(records: InfoRecord[], concepts: string[], key: string, label: string, unit: Figure['unit']): Figure {
  const hits = records.filter((r) => concepts.includes(r.concept));
  if (hits.length === 0) return { key, label, value: null, unit, origin: 'information', status: 'missing', note: 'Ikke registreret', recordIds: [] };
  const missing = hits.filter((h) => typeof h.value !== 'number');
  const sum = hits.reduce((s, h) => s + (typeof h.value === 'number' ? h.value : 0), 0);
  const statuses = new Set(hits.map((h) => h.status));
  const status: Figure['status'] =
    missing.length === hits.length ? 'missing' : missing.length > 0 ? 'partial' : statuses.size === 1 ? hits[0].status : 'partial';
  const subjects = [...new Set(hits.map((h) => h.subjectLabel))];
  return {
    key,
    label,
    value: missing.length === hits.length ? null : sum,
    unit,
    origin: hits.length > 1 ? 'sum' : 'information',
    status,
    note:
      missing.length > 0 && missing.length < hits.length
        ? `Ufuldstændig: ${missing.map((m) => m.label.toLowerCase()).join(', ')} mangler`
        : subjects.length === 1 && subjects[0] === 'Husstanden'
          ? 'Husstandens tal'
          : hits.length > 1
            ? `Sum af ${subjects.join(' og ')}`
            : undefined,
    recordIds: hits.map((h) => h.id),
  };
}

function positionsFigure(records: InfoRecord[]): Figure | null {
  const pos = records.filter((r) => r.concept === 'investment.position.market_value' || r.concept === 'investment.ask.market_value');
  if (pos.length === 0) return null;
  const val = (r: InfoRecord) =>
    typeof r.value === 'number' ? r.value : typeof (r.value as { market_value?: number })?.market_value === 'number' ? (r.value as { market_value: number }).market_value : 0;
  return {
    key: 'investering',
    label: 'Depoter og aktiesparekonto',
    value: pos.reduce((s, r) => s + val(r), 0),
    unit: 'kr',
    origin: 'sum',
    status: 'documented',
    note: `Sum af ${pos.length} registrerede linjer`,
    recordIds: pos.map((p) => p.id),
  };
}

function parseKr(text: string): number | null {
  const m = text.match(/(-?[\d.]+)\s*kr/);
  return m ? Number(m[1].replace(/\./g, '')) : null;
}

function allocationFromCards(cards: AdvisorCard[]): Allocation | undefined {
  // Investeringskortet. Demo: "Aktieandel 85 % mod profil Middel (30–70 %)" i overskriften.
  // Agentkæden (INV-ANDEL): "Aktieandel 85,0 % i det frie depot (…) mod profil Middel (30–70 %, …)" i fundet.
  const c = cards.find((x) => x.id.endsWith('/motor/inv-profil') || x.id.endsWith('/inv/INV-ANDEL'));
  if (!c) return undefined;
  const re = /Aktieandel\s+([\d,]+)\s*%.*?mod profil\s+(\S+)\s+\((\d+)[–-](\d+)\s*%/;
  const m = c.headline.match(re) ?? c.finding?.match(re);
  if (!m) return undefined;
  const precise = c.finding?.match(/Look-through-aktieandelen er ([\d,]+) %/);
  return {
    equityPct: Number((precise?.[1] ?? m[1]).replace(',', '.')),
    profileName: m[2],
    rangeLow: Number(m[3]),
    rangeHigh: Number(m[4]),
    cardId: c.id,
  };
}

function financials(info: InfoRecord[], cards: AdvisorCard[], tenure?: string): Financials {
  const netIncome = figureFrom(info, ['income.net_monthly'], 'netto', 'Nettoindkomst', 'kr/md');
  const fixedCosts = figureFrom(info, ['budget.fixed_costs_monthly'], 'faste', 'Faste udgifter', 'kr/md');
  // Budgetkortet med motorens faktiske rådighedsbeløb (demo: motor/budget-raadighed; agentkæden: budget/BUD-RAAD).
  const budgetCard = cards.find((c) => c.id.endsWith('/motor/budget-raadighed') || c.id.endsWith('/budget/BUD-RAAD'));
  const disposableValue = budgetCard ? parseKr(budgetCard.headline) : null;
  const disposable: Figure = {
    key: 'raadighed',
    label: 'Faktisk rådighedsbeløb',
    value: disposableValue,
    unit: 'kr/md',
    origin: 'motor',
    status: disposableValue === null ? 'missing' : 'calculated',
    note: budgetCard ? 'Budgetmotoren' : 'Ikke beregnet',
    recordIds: [],
    cardId: budgetCard?.id,
  };

  const assets: Figure[] = [];
  const push = (f: Figure | null) => {
    if (f && (f.value !== null || f.status === 'missing')) assets.push(f);
  };
  const liquid = figureFrom(info, ['savings.balance_own_bank', 'external.deposits', 'savings.balance'], 'likvid', 'Indestående', 'kr');
  if (liquid.recordIds.length) push(liquid);
  const custody = figureFrom(info, ['investment.custody_value_own_bank', 'external.custody_value'], 'depot', 'Depoter', 'kr');
  if (custody.recordIds.length) push(custody);
  else push(positionsFigure(info));
  const pensionTotal = figureFrom(info, ['pension.total_value'], 'pension', 'Pension', 'kr');
  if (pensionTotal.recordIds.length) push(pensionTotal);
  const home = figureFrom(info, ['housing.agreed_price'], 'bolig', 'Bolig (aftalte priser)', 'kr');
  if (home.recordIds.length) push(home);
  const car = figureFrom(info, ['assets.car_value'], 'bil', 'Bil', 'kr');
  if (car.recordIds.length) push(car);

  const debts: Figure[] = [];
  const pushD = (concepts: string[], key: string, label: string) => {
    const f = figureFrom(info, concepts, key, label, 'kr');
    if (f.recordIds.length && (f.value === null || f.value > 0)) debts.push(f);
  };
  pushD(['housing.mortgage.balance', 'housing.mortgage.balance_customer_share'], 'realkredit', 'Realkredit');
  pushD(['debt.bank_loan.balance'], 'banklaan', 'Banklån');
  pushD(['debt.car_loan.balance_own_bank', 'debt.car_loan.balance_external'], 'billaan', 'Billån');
  pushD(['debt.su_loan.balance'], 'su', 'SU-lån');
  pushD(['debt.external_other'], 'anden', 'Anden gæld');

  const unknownItems: string[] = [];
  if (tenure === 'Ejerbolig' && !home.recordIds.length) unknownItems.push('Boligens værdi er ikke registreret');
  const ownershipShare = info.find((r) => r.concept === 'housing.mortgage.balance_customer_share');
  if (ownershipShare) unknownItems.push('Realkredit er kundens andel, ikke hele lånet');

  return { netIncome, fixedCosts, disposable, assets, debts, unknownItems, allocation: allocationFromCards(cards), pensionTotal };
}

/* ---------- Datakvalitet ---------- */

function gapDomain(field: string): Domain {
  return conceptDomain(field);
}

function quality(info: InfoRecord[], gaps: Gap[]): DomainQuality[] {
  return DOMAIN_ORDER.map((domain) => {
    const recs = info.filter((r) => r.domain === domain && r.concept !== 'meeting.request_text');
    const dates = recs.map((r) => r.receivedAt).filter(Boolean).sort() as string[];
    const g = gaps.filter((x) => x.domain === domain);
    return {
      domain,
      documented: recs.filter((r) => r.status === 'documented').length,
      stated: recs.filter((r) => r.status === 'customer_stated').length,
      missing: recs.filter((r) => r.status === 'missing').length,
      conflicting: recs.filter((r) => r.status === 'conflicting').length,
      other: recs.filter((r) => r.status === 'assumed' || r.status === 'calculated').length,
      oldestReceived: dates[0],
      newestReceived: dates[dates.length - 1],
      decisiveGaps: g.filter((x) => x.decisive),
      otherGaps: g.filter((x) => !x.decisive),
    };
  });
}

/* ---------- Samlet ---------- */

function persons(info: InfoRecord[], facts: Record<string, string | number | null>, referenceYear: number): Person[] {
  const subjects = [...new Set(info.filter((r) => r.concept === 'person.birth_year').map((r) => r.subject))];
  if (subjects.length === 0) subjects.push('person:kunde');
  return subjects.map((s) => {
    const by = info.find((r) => r.subject === s && r.concept === 'person.birth_year')?.value;
    const cs = info.find((r) => r.subject === s && r.concept === 'person.civil_status')?.value;
    const emp = info.find((r) => r.subject === s && r.concept === 'income.employment_type')?.value;
    return {
      label: subjectLabel(s),
      age: typeof by === 'number' ? referenceYear - by : typeof facts.alder === 'number' ? facts.alder : undefined,
      civilStatus: typeof cs === 'string' ? cs : (facts.civilstand as string) ?? undefined,
      employment: typeof emp === 'string' ? emp : (facts.beskaeftigelse as string) ?? undefined,
    };
  });
}

export function buildCase(demo: RawDemoCustomer, test: RawTestCustomer | undefined, referenceDate: string): CaseFile {
  const invented = new Set((test?.invented_fields ?? []).map((f) => f.info_id));
  const information = (test?.information ?? []).map((r) => toInfo(r, invented));
  const infoById = new Map(information.map((r) => [r.id, r]));
  const cards = demo.cards.map((c) => toCard(c, infoById, referenceDate)).sort(sectionThenDisplayOrder);

  const affectsByField = new Map((test?.known_gaps ?? []).map((g) => [g.field, g.affects ?? []]));
  const gaps: Gap[] = demo.gaps.map((g) => ({
    field: g.field,
    description: g.description,
    who: WHO_LABEL[g.who] ?? g.who,
    decisive: g.decisive,
    affects: affectsByField.get(g.field) ?? [],
    domain: gapDomain(g.field),
  }));

  const questions: Question[] = [];
  const seen = new Set<string>();
  for (const c of cards) {
    if (c.firstQuestion && !seen.has(c.firstQuestion)) {
      seen.add(c.firstQuestion);
      questions.push({ text: c.firstQuestion, cardId: c.id, domain: c.domain, kind: c.kind });
    }
  }

  const tasks: SambaTask[] = demo.tasks.map((t) => ({ nr: t.nr, title: t.titel, status: t.status }));
  const facts = demo.facts;
  const tenure = (facts.bolig as string) ?? (information.find((r) => r.concept === 'housing.tenure')?.value as string | undefined);

  return {
    id: demo.id,
    title: demo.title,
    status: demo.status,
    meeting: {
      date: demo.meeting.date,
      requestText: demo.meeting.request_text,
      invented: demo.meeting.invented,
      daysFromReference: daysBetween(referenceDate, demo.meeting.date),
    },
    persons: persons(information, facts, Number(referenceDate.slice(0, 4))),
    household: {
      children: typeof facts.boern === 'number' ? facts.boern : undefined,
      tenure: tenure ?? undefined,
      profile: (facts.profil as string) ?? undefined,
    },
    purpose: demo.purpose,
    tasks,
    gaps,
    cards,
    information,
    quality: quality(information, gaps),
    financials: financials(information, cards, tenure),
    questions,
    inventedCount: information.filter((r) => r.invented).length,
  };
}
