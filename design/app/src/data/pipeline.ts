/**
 * Agentkædens output (format "samba.cue_cards" v1.0, PIPELINE.md i PR 6) →
 * de rå former, som adapteren allerede kender. Her oversættes kun felter;
 * intet fagligt regnes om. Scorer (advisory_priority_score) læses ikke ind i
 * visningen, fordi vægtene A-053 er foreløbige; kun placeringen (rank) bruges.
 */
import type { RawCard, RawDemoCustomer } from './adapter';
import type { Basis, Domain } from './types';

type Ref = { ref_type: string; ref_id: string; source_label?: string };

interface PipeCard {
  card_id: string;
  card_type: 'observation' | 'product_proposal';
  source_agent: string;
  domain?: string;
  observation_kind?: string | null;
  headline: string;
  finding?: string | null;
  significance?: string | null;
  why?: string | null;
  customer_need?: string | null;
  confidence: 'sufficient' | 'conditional' | 'unresolved';
  evidence_refs?: Ref[];
  missing_fields?: { field: string; description: string; who_can_supply?: string; decisive?: boolean }[];
  assumptions?: (string | { id: string; text?: string; status?: string })[];
  rule_versions?: { rule_set: string; version: string }[];
  legal?: string[];
  first_question?: string | null;
  consequence_of_delay?: string | null;
  meeting_request_link?: { relation?: string; text?: string };
  deadline?: { last_time?: string | null; basis?: string; status?: string } | null;
  deadline_date?: string | null;
  critical_flag?: { is_critical?: boolean; basis?: string | null };
  notes_for_adviser?: string | null;
  product_id?: string;
  product_name?: string;
  recommendation_status?: string;
  conditions?: string[];
  volume?: number | null;
  volume_kind?: string;
  need_description?: string;
}

interface PipeItem {
  card_id: string;
  section: 'handle_first' | 'prioritized' | 'needs_clarification';
  section_da: string;
  customer_value_class?: string;
  priority_reasons?: string[];
  rank?: number;
  default_selected?: boolean;
  data_basis?: {
    calculated?: string[];
    documented?: string[];
    customer_stated?: string[];
    assumed?: string[];
    other?: string[];
    missing?: string[];
    decisive_missing?: string[];
    summary_da?: string;
  };
  card: PipeCard;
}

interface PipeCalc {
  calc_id: string;
  engine: string;
  formula_ref?: string;
  parameters?: string[];
  result_status: string;
  expression: string;
  inputs?: string[];
}

interface PipeLegal {
  legal_instance_id: string;
  rule_id: string;
  rule_version?: string;
  catalogue_version?: string;
  deadline?: { basis?: string } | null;
  basis?: string;
  action?: string;
}

export interface PipelineOutput {
  format: string;
  format_version: string;
  fictional: boolean;
  generated_at: string;
  versions: Record<string, string>;
  case: { customer_case_id: string; title: string; testkunde_id: string };
  meeting: { date: string; request_text: string };
  sections: Record<PipeItem['section'], PipeItem[]>;
  document_checklist: { field: string; description: string; who_can_supply?: string; card_ids?: string[] }[];
  calculations: PipeCalc[];
  legal_instances: PipeLegal[];
}

const SECTION: Record<PipeItem['section'], RawCard['section']> = {
  handle_first: 'first',
  prioritized: 'ranked',
  needs_clarification: 'clarify',
};

const DOMAIN: Record<string, Domain> = {
  budget: 'budget',
  housing: 'bolig',
  investment: 'investering',
  pension: 'pension',
  tax: 'skat',
  savings: 'opsparing',
  debt: 'gaeld',
  loans_credit: 'gaeld',
  customer: 'kunde',
};

function domainOf(c: PipeCard): Domain {
  if (c.domain && DOMAIN[c.domain]) return DOMAIN[c.domain];
  if (c.source_agent.startsWith('product.loans')) return 'gaeld';
  if (c.source_agent.startsWith('product.insurance')) return 'pension';
  return 'kunde';
}

function basisOf(d: PipeItem['data_basis']): Basis {
  return {
    calculated: d?.calculated?.length ?? 0,
    documented: d?.documented?.length ?? 0,
    stated: d?.customer_stated?.length ?? 0,
    assumed: d?.assumed?.length ?? 0,
    missing: d?.missing?.length ?? 0,
    // samba.cue_cards v1.0 har ingen egen modstridsliste; modstrid ses på oplysningerne og i kortets type.
    conflicting: 0,
  };
}

export function fromPipeline(
  out: PipelineOutput,
  assumptions: Record<string, { title: string; status: string }>,
  extra?: Pick<RawDemoCustomer, 'tasks' | 'facts' | 'purpose' | 'status'> & { invented?: boolean },
): RawDemoCustomer {
  const calcs = new Map(out.calculations.map((c) => [c.calc_id, c]));
  const legal = new Map(out.legal_instances.map((l) => [l.legal_instance_id, l]));
  const decisive = new Set<string>();
  const cards: RawCard[] = [];

  for (const key of ['handle_first', 'prioritized', 'needs_clarification'] as const) {
    for (const item of out.sections[key] ?? []) {
      const c = item.card;
      const refs = c.evidence_refs ?? [];
      (item.data_basis?.decisive_missing ?? []).forEach((f) => decisive.add(f));
      const itemDecisive = new Set(item.data_basis?.decisive_missing ?? []);
      const last = c.deadline?.last_time ?? c.deadline_date ?? undefined;
      cards.push({
        card_id: c.card_id,
        provenance: 'agent',
        source_agent: c.source_agent,
        card_type: c.card_type,
        observation_kind: c.observation_kind ?? null,
        headline: c.headline,
        finding: c.finding,
        significance: c.significance ?? c.consequence_of_delay,
        why: c.why,
        confidence: c.confidence,
        calcs: refs
          .filter((r) => r.ref_type === 'calculation')
          .map((r) => calcs.get(r.ref_id))
          .filter((x): x is PipeCalc => Boolean(x))
          .map((x) => ({ engine: x.engine, formula_ref: x.formula_ref, status: x.result_status, expression: x.expression, parameters: x.parameters ?? [] })),
        // Oplysninger kortet henviser til, plus beregningernes input (så tallene i en beregning kan navngives).
        evidence: [
          ...new Set([
            ...refs.filter((r) => r.ref_type === 'information').map((r) => r.ref_id),
            ...refs.flatMap((r) => (r.ref_type === 'calculation' ? (calcs.get(r.ref_id)?.inputs ?? []) : [])),
          ]),
        ],
        assumptions: (c.assumptions ?? []).map((a) => {
          const id = typeof a === 'string' ? a : a.id;
          const known = assumptions[id];
          return { id, text: (typeof a === 'string' ? undefined : a.text) ?? known?.title ?? id, status: (typeof a === 'string' ? undefined : a.status) ?? known?.status ?? '' };
        }),
        missing: (c.missing_fields ?? []).map((m) => ({
          description: m.description,
          who: m.who_can_supply ?? 'bank',
          decisive: Boolean(m.decisive) || itemDecisive.has(m.field),
        })),
        first_question: c.first_question,
        next_step: undefined,
        relation: c.meeting_request_link?.relation === 'direct' ? 'direct' : 'indirect',
        section: SECTION[key],
        section_reason: `${item.section_da}: ${(item.priority_reasons ?? [])[0] ?? 'placeret af prioriteringsmotoren'} (prioriteringsmotor, foreløbige vægte A-053).`,
        reasons: item.priority_reasons ?? [],
        deadline: last || c.deadline ? { last_time: last, basis: c.deadline?.basis, status: c.deadline?.status ?? (last ? 'known' : 'unknown') } : null,
        basis: (c.legal ?? []).map((id) => {
          const l = legal.get(id);
          if (!l) return id;
          const what = l.deadline?.basis ?? l.basis ?? l.action;
          return `${l.rule_id}${what ? `: ${what}` : ''} (regelkatalog ${l.catalogue_version ?? '?'})`;
        }),
        rule_versions: c.rule_versions,
        product_id: c.product_id,
        product_name: c.product_name,
        recommendation_status: c.recommendation_status,
        conditions: c.conditions,
        volume: c.volume,
        volume_kind: c.volume_kind,
        need_description: c.need_description ?? c.customer_need ?? undefined,
        notes: c.notes_for_adviser,
        critical: Boolean(c.critical_flag?.is_critical),
        raw: c,
        domain_hint: domainOf(c),
        rank: item.rank,
        default_selected: item.default_selected,
        basis_counts: basisOf(item.data_basis),
        value_class: item.customer_value_class,
      });
    }
  }

  return {
    id: out.case.customer_case_id,
    title: out.case.title,
    status: extra?.status ?? 'fiktiv',
    meeting: { date: out.meeting.date, request_text: out.meeting.request_text, invented: extra?.invented ?? true },
    facts: extra?.facts ?? {},
    purpose: extra?.purpose ?? '',
    tasks: extra?.tasks ?? [],
    gaps: out.document_checklist.map((d) => ({
      field: d.field,
      description: d.description,
      who: d.who_can_supply ?? 'bank',
      decisive: decisive.has(d.field),
    })),
    cards,
  };
}
