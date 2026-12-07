/**
 * Frontendens datamodel. Alt her udledes af fase 1-kontrakterne (oplysning v2,
 * kort v2) og af demo-datalaget fra PR #3. UI-komponenter læser kun disse typer;
 * de kender ikke rå JSON, agenter eller motorer.
 */

export type Provenance = 'agent' | 'motor' | 'forhaandsskrevet';

/**
 * Opmærksomhedsklasse: en visningsklassifikation udledt af kortets
 * kontraktfelter (card_type, observation_kind, critical_flag, kort-ID).
 * Det er IKKE en prioritet og ikke en score.
 */
export type AttentionKind =
  | 'critical'
  | 'deadline'
  | 'legal'
  | 'conflict'
  | 'missing'
  | 'risk'
  | 'opportunity'
  | 'info'
  | 'product';

export type Domain =
  | 'budget'
  | 'bolig'
  | 'opsparing'
  | 'investering'
  | 'pension'
  | 'gaeld'
  | 'skat'
  | 'kunde';

/** P-22's tre sektioner. Sat af demo-reglen i byg_demo.py, ikke af prioriteringsmotoren. */
export type Section = 'first' | 'ranked' | 'clarify';
export type Confidence = 'sufficient' | 'conditional' | 'unresolved';
export type InfoStatus = 'documented' | 'customer_stated' | 'missing' | 'conflicting' | 'assumed' | 'calculated';
export type VerificationStatus = 'verified' | 'verified_numbers_rule_secondary' | 'uncertain';

export interface Calc {
  engine: string;
  formulaRef?: string;
  status: string;
  expression: string;
  parameters: string[];
  missing: string[];
}

export interface Assumption {
  id: string;
  text: string;
  status: string;
}

export interface MissingItem {
  description: string;
  who: string;
  decisive: boolean;
}

export interface Verification {
  status: VerificationStatus;
  note: string;
  checked: string;
  facit?: string;
}

export interface InfoRecord {
  id: string;
  concept: string;
  label: string;
  domain: Domain;
  subject: string;
  subjectLabel: string;
  value: unknown;
  display: string;
  unit: string;
  status: InfoStatus;
  sourceType: string;
  sourceLabel: string;
  location?: string;
  receivedAt?: string;
  invented: boolean;
  conflictsWith: string[];
}

export interface Deadline {
  lastTime?: string;
  basis?: string;
  status: string;
  /** Dage fra referencedatoen; udeladt når datoen mangler. */
  daysFromReference?: number;
}

export interface ProductInfo {
  id: string;
  name: string;
  recommendationStatus: string;
  conditions: string[];
  volume?: number;
  volumeKind: string;
  needDescription: string;
  needPrewritten: boolean;
}

export interface AdvisorCard {
  id: string;
  kind: AttentionKind;
  domain: Domain;
  provenance: Provenance;
  sourceAgent: string;
  agentLabel?: string;
  cardType: 'observation' | 'product_proposal';
  observationKind?: string;
  headline: string;
  finding?: string;
  significance?: string;
  why?: string;
  confidence: Confidence;
  relatesToRequest: boolean;
  section: Section;
  sectionReason: string;
  reasons: string[];
  calcs: Calc[];
  evidence: InfoRecord[];
  unresolvedEvidence: string[];
  assumptions: Assumption[];
  missing: MissingItem[];
  nextStep?: string;
  firstQuestion?: string;
  deadline?: Deadline;
  legalBasis: string[];
  ruleVersions: string[];
  verification?: Verification;
  product?: ProductInfo;
  notes?: string;
  critical: boolean;
  /** Domæner, som kortets belæg rører ud over kortets eget (tværfaglige sammenhænge). */
  linkedDomains: Domain[];
  /** Placering i sektionen fra prioriteringsmotoren (agentkæden). Score vises ikke (A-053 foreløbig). */
  rank?: number;
  /** Agentkædens forslag til «Med på mødet». Rådgiveren vælger selv. */
  defaultSelected?: boolean;
  /** Kortets grundlag fra agentkæden (data_basis). Mangler for demo-data; så tælles fra felterne. */
  basis?: Basis;
  /** Kundeværdiklasse K1–K3 fra prioriteringsmotoren. */
  valueClass?: string;
  raw?: unknown;
}

export interface Basis {
  calculated: number;
  documented: number;
  stated: number;
  assumed: number;
  missing: number;
  conflicting: number;
}

export type TaskStatus = 'leveret' | 'mangler' | 'ikke_relevant';

export interface SambaTask {
  nr: number;
  title: string;
  status: TaskStatus;
}

export interface Gap {
  field: string;
  description: string;
  who: string;
  decisive: boolean;
  affects: string[];
  domain: Domain;
}

export interface DomainQuality {
  domain: Domain;
  documented: number;
  stated: number;
  missing: number;
  conflicting: number;
  other: number;
  oldestReceived?: string;
  newestReceived?: string;
  decisiveGaps: Gap[];
  otherGaps: Gap[];
}

export interface Figure {
  key: string;
  label: string;
  value: number | null;
  unit: 'kr' | 'kr/md' | 'kr/år' | 'pct';
  /** Hvor tallet kommer fra. 'sum' = sum af registrerede poster i frontend (visning, ikke motor). */
  origin: 'information' | 'motor' | 'sum';
  status: InfoStatus | 'partial';
  note?: string;
  recordIds: string[];
  cardId?: string;
}

export interface Allocation {
  equityPct: number;
  profileName: string;
  rangeLow: number;
  rangeHigh: number;
  cardId: string;
}

export interface Financials {
  netIncome: Figure;
  fixedCosts: Figure;
  disposable: Figure;
  assets: Figure[];
  debts: Figure[];
  /** Poster, vi ved findes, men hvis værdi ikke er registreret (fx ejerbolig uden vurdering). */
  unknownItems: string[];
  allocation?: Allocation;
  pensionTotal: Figure;
}

export interface Question {
  text: string;
  cardId: string;
  domain: Domain;
  kind: AttentionKind;
}

export interface Person {
  label: string;
  age?: number;
  civilStatus?: string;
  employment?: string;
}

export interface CaseFile {
  id: string;
  title: string;
  status: string;
  meeting: { date: string; requestText: string; invented: boolean; daysFromReference: number };
  persons: Person[];
  household: { children?: number; tenure?: string; profile?: string };
  purpose: string;
  tasks: SambaTask[];
  gaps: Gap[];
  cards: AdvisorCard[];
  information: InfoRecord[];
  quality: DomainQuality[];
  financials: Financials;
  questions: Question[];
  inventedCount: number;
}

export interface DatasetMeta {
  builtAt: string;
  motorCommit: string;
  note: string;
  /** 'pipeline' = agentkædens output (samba.cue_cards); 'demo' = PR #3's demo-datalag. */
  source: 'pipeline' | 'demo';
  /** Prioriteringsmotorens version, når kortene kommer fra agentkæden. */
  prioritization?: string;
  referenceDate: string;
}

export interface CaseSummary {
  id: string;
  title: string;
  meetingDate: string;
  requestText: string;
  firstCount: number;
  decisiveGapCount: number;
}
