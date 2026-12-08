// Datakontrakter fra backend (samba.cue_cards v1.2 og samba.assistent.svar v0.1). Kun de felter, frontenden bruger.

export type SectionKey = 'handle_first' | 'prioritized' | 'needs_clarification'
/** Dispositionens tre udfald (format 1.2, A-057): prioritér · medtag, hvis · udelad fra overblikket. */
export type PlanOutcome = 'prioritize' | 'include_if' | 'omit'
export type Confidence = 'sufficient' | 'conditional' | 'unresolved'

export interface MissingField {
  field: string
  description: string
  who_can_supply: string
  affects?: string[]
  decisive: boolean
}

export interface Deadline {
  basis?: string
  last_time?: string | null
  status?: string
  start_event?: string
}

export interface Card {
  card_id: string
  card_type: 'observation' | 'product_proposal' | string
  source_agent: string
  domain?: string
  headline: string
  finding?: string
  significance?: string
  first_question?: string
  why: string
  customer_need?: string
  confidence: Confidence
  missing_fields: MissingField[]
  assumptions: string[]
  rule_versions: { rule_set: string; version: string }[]
  legal: string[]
  observation_kind?: string
  facets?: string[]
  amounts?: string[]
  evidence_refs: { ref_type: string; ref_id: string }[]
  deadline?: Deadline | null
  critical_flag?: { is_critical: boolean; basis: string | null }
  escalation?: string | null
  notes_for_adviser?: string
  meeting_request_link: { relation: 'direct' | 'indirect'; text: string }
  // produktforslag
  product_name?: string
  rationale?: string
  conditions?: string[]
}

export interface DataBasis {
  calculated: string[]
  documented: string[]
  customer_stated: string[]
  assumed: string[]
  missing: string[]
  decisive_missing: string[]
  summary_da: string
}

export interface Calculation {
  calc_id: string
  engine: string
  formula_ref?: string
  inputs: string[]
  result: { value: unknown; unit: string }
  result_status: string
  expression?: string
  missing?: string[]
}

export interface LegalInstance {
  legal_instance_id: string
  rule_id: string
  catalogue_version: string
  status: string
  action: string
  deadline?: Deadline | null
}

export interface PipelineItem {
  card_id: string
  section: SectionKey
  section_da: string
  customer_value_class: 'K1' | 'K2' | 'K3'
  deadline: string | null
  priority_reasons: string[]
  rank: number
  default_selected: boolean
  data_basis: DataBasis
  card: Card
  origin?: 'assistant'
  calculations?: Calculation[]
  /** Mødehistorikkens virkning på punktet (A-055). Mangler, når historikken ikke berører punktet. */
  history?: ItemHistory
  /** Fra v1.2 (A-057): udfald, betingelse og afhængigheder fra prioriteringsmotoren. */
  outcome?: PlanOutcome
  outcome_da?: string
  outcome_rank?: number
  condition_da?: string
  omit_reason_da?: string
  /** A-058 (foreløbig): konkret mulighed for ny forretning for banken. Mærke, ingen score; flytter ikke punktet op. */
  business_opportunity?: { category: string; category_da: string; label_da: string; basis: string; kren_estimate?: KrenEstimate }
  prepare_da?: string
  depends_on?: string[]
  prerequisite_for?: string[]
  /** Fra v1.5 (UX-iteration 2, A-062): kort arbejdsopgave oven på kortet. Kortets egne tekster er uændrede. */
  task?: TaskInfo
}

export type AreaKey = 'investment' | 'pension' | 'tax' | 'budget' | 'housing' | 'wealth'

export interface TaskInfo {
  task_id: string
  title_da: string
  subtitle_da: string | null
  area: AreaKey
  areas_related: AreaKey[]
  first_question_da: string | null
  merged_card_ids: string[]
  merged_into: string | null
  critical: boolean
  /** Lovkrav, der skal være på plads før en bestemt rådgivning (vises samlet øverst). */
  prerequisite_da?: { title: string; detail: string } | null
  basis: string | null
}

export interface TaskOverview {
  version: string
  basis: string
  total: number
  areas: { area: AreaKey; area_da: string; role: 'primary' | 'related' | 'derived' | 'possible'; role_da: string; count: number }[]
  merged: { card_id: string; merged_into: string }[]
}

export interface ItemHistory {
  effect: 'demoted' | 'lifted' | 'requested_again' | 'kept'
  reason: string
  note_da: string | null
  meeting_id: string
  date: string
  task_ids?: string[]
}

export type TaskStatus = 'done' | 'incomplete' | 'open'

export interface HistoryTask {
  task_id: string
  text: string
  owner: 'customer' | 'bank'
  owner_da: string
  topic: string
  status: TaskStatus
  status_da: string
  due: string | null
  closed_at: string | null
  note?: string
  linked_card_id: string | null
}

export interface HistoryMeeting {
  meeting_id: string
  date: string
  kind?: string
  topics: string[]
  topics_da: string[]
  summary?: string
  days_before: number
  within_window: boolean
  tasks: HistoryTask[]
}

export interface MeetingHistory {
  version: string
  assumption: string
  window_months: number
  window_start: string
  reminder_da: string
  last_meeting: { meeting_id: string; date: string; days_before: number; within_window: boolean } | null
  unresolved_tasks: { task_id: string; status: TaskStatus; linked_card_id: string | null }[]
  effects: { card_id: string; section: SectionKey; effect: ItemHistory['effect']; reason: string }[]
  meetings: HistoryMeeting[]
}

export interface Pipeline {
  format: 'samba.cue_cards'
  format_version: string
  status: string
  case: { customer_case_id: string; title: string }
  meeting: {
    meeting_id: string
    date: string
    request_text: string
    topics: { direct_topics: string[]; derived_topics: string[]; topics_da: string[] }
  }
  /** Fra v1.1 (A-055). Ældre output uden historik har ikke feltet. */
  meeting_history?: MeetingHistory
  section_order: SectionKey[]
  section_labels: Record<SectionKey, string>
  /** Fra v1.2. Ældre output har kun sektioner. */
  outcome_order?: PlanOutcome[]
  outcome_labels?: Record<PlanOutcome, string>
  outdated_information?: { info_id: string; concept: string; document_date: string; age_days: number; max_days: number; rule: string; document_type?: string }[]
  sections: Record<SectionKey, PipelineItem[]>
  document_checklist: { field: string; description: string; who_can_supply: string; card_ids: string[] }[]
  calculations: Calculation[]
  /** Fra v1.3 (A-059): nøgletal til mødet. */
  key_figures?: KeyFigures
  kren_estimates?: KrenSummary
  task_overview?: TaskOverview
  /** A-061 (valgfri): pensionens aldre som tidslinje. null når sagen ikke har pensionsalder. */
  pension_timeline?: PensionTimeline | null
  legal_instances: LegalInstance[]
  quality_log: { card_id: string; check: string; action: string; reason?: string }[]
}

export interface InfoRecord {
  concept: string
  subject?: string
  value: unknown
  unit?: string
  status: string
  received_at?: string
  source_type?: string
  document_type?: string
}

export type Outcome =
  | 'relevant'
  | 'potentielt_relevant'
  | 'allerede_identificeret'
  | 'begraenset_relevans'
  | 'utilstraekkeligt_datagrundlag'
  | 'uden_for_omraade'

export interface AssistantAnswer {
  format: 'samba.assistent.svar'
  simulated: boolean
  language_model: string
  case_id: string
  question: string
  intent: { id: string; label: string; matched_terms: string[]; parameters: Record<string, number> }
  meeting_relation: { relation: string; meeting_request: string; question_topics_da: string[] }
  agents_consulted: { agent: string; label: string }[]
  outcome: Outcome
  outcome_da: string
  summary: string
  points: string[]
  existing_card_ids: string[]
  proposed_item: PipelineItem | null
  missing: { field: string; description: string; who_can_supply: string; decisive: boolean }[]
  guardrails: { check: string; ok: boolean }[]
  trace: Record<string, unknown>[]
  simulation_note?: string
  /** Hvem skrev sammenfatningen: 'claude' (forudberegnet, vagt-kontrolleret) eller 'simuleret' (skabelon). */
  summary_source?: string
}

export interface SambaTask {
  nr: number
  titel: string
  status: 'leveret' | 'delvis' | 'mangler' | 'ikke_relevant'
}

export interface CaseFixture {
  format: 'samba.arbejdsflade.fixture'
  samba: {
    case_id: string
    customer_name: string
    customer_no: string
    subject: string
    adviser: string
    deadline: string
    children: string | null
    internal_comment: string
    advisor_status: string
    sag2_status: string
    tasks: SambaTask[]
  }
  pipeline: Pipeline
  information: Record<string, InfoRecord>
  assistant: { examples: string[]; answers: Record<string, AssistantAnswer> }
  /** Rigtig sprogmodel, forudberegnet på fiktive data (null: kun simulering). */
  language_model?: LanguageModelPart | null
}

export interface LanguageModelPart {
  model: string
  meeting_request: { source: string; topics: string[]; reading_da: string | null; differs_da?: string[] }
  plan_brief: { source: string; brief_da: string | null }
}

export interface SharedIndex {
  index: { id: string; customer_name: string; subject: string; meeting_date: string }[]
  intents: {
    intents: { id: string; label: string; patterns: string[]; agents: string[]; topics: string[] }[]
    fallback: { id: string }
    outcomes: Record<Outcome, string>
  }
  topic_patterns: Record<string, string[]>
  topic_labels: Record<string, string>
  /** Claudes forudberegnede fortolkning af sandsynlige formuleringer (8/12). Tom, når cachen ikke har dem. */
  claude_interpretations?: { question: string; intent: string; parameters: { horizon_years?: number; amount_dkk?: number }; topic: string | null }[]
}

/** A-059: et nøgletal som i Samba Salgsoverblik, med kilde. status 'missing' = ikke oplyst; 'not_in_dataset' = findes ikke i testdata. */
export interface KeyFigure {
  id: string
  group: string
  group_da: string
  label: string
  topics: string[]
  status: 'known' | 'missing' | 'not_in_dataset'
  display: string
  value?: number | string | null
  share?: number | null
  source_da?: string
  as_of?: string | null
  refs?: string[]
  expression?: string
  suggested_reason?: string
  /** v0.2: aktieandel mod profilens ramme på én skala. Rammen er en mærket antagelse (A-040/A-052). */
  compare?: FigureCompare
}

export interface FigureCompare {
  kind: 'range'
  profile: string
  low: number
  high: number
  actual: number
  gap_pp: number
  position: 'over' | 'under' | 'inden for'
  parameter: string
  parameter_status: string
  range_da: string
  gap_da: string
  refs: string[]
  expression?: string
}

export interface KeyFigures { version: string; assumption: string; note: string; items: KeyFigure[]; suggested: string[] }

/** A-060: KREN-skøn for en forretningsmulighed (bankens regnemåde, fiktive satser). Spænd over mulige produkter. */
export interface KrenEstimate {
  annual_low: number
  annual_high: number
  volume: number
  volume_da: string
  products: { product_da: string; annual: number; one_off: number; expression: string }[]
  display_da: string
  refs: string[]
  assumption: string
  rates: string
}

export interface KrenSummary { version: string; assumption: string; rates: string; count: number; annual_low: number; annual_high: number; note_da: string }

export interface PensionTimeline {
  version: string
  assumption: string
  basis: string
  age_now: number | null
  planned_stop: number | null
  state_pension_age: number | null
  years_without_state_pension: number | null
  earliest_payout: { status: 'known' | 'range' | 'unknown'; low: number | null; high: number | null; display: string; condition_da: string; basis: string; refs: string[] }
  markers: { id: 'now' | 'stop' | 'state'; age: number; label: string; source_da: string }[]
  attention_da: string | null
  refs: string[]
}
