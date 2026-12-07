import type { AttentionKind, Confidence, Domain, InfoStatus, Provenance, Section, TaskStatus, VerificationStatus } from './types';

/** Dansk visning af kontraktværdier. Kontrakterne har engelske feltnavne (D-29). */

export const KIND_LABEL: Record<AttentionKind, string> = {
  critical: 'Kritisk',
  deadline: 'Frist',
  legal: 'Lovkrav',
  conflict: 'Modstrid',
  missing: 'Mangler',
  risk: 'Økonomisk risiko',
  opportunity: 'Mulighed',
  info: 'Observation',
  product: 'Produktforslag',
};

export const KIND_DESCRIPTION: Record<AttentionKind, string> = {
  critical: 'Kortet har et kritisk flag fra agenten. Skal håndteres før eller i mødet.',
  deadline: 'Der er en frist knyttet til forholdet.',
  legal: 'Et lovkrav, der skal opfyldes. Ikke nødvendigvis en fejl.',
  conflict: 'Oplysninger, der modsiger hinanden. Kræver afklaring før konklusion.',
  missing: 'Oplysninger eller dokumenter, der mangler for at kunne vurdere.',
  risk: 'Et forhold, der kan påvirke kundens økonomi negativt.',
  opportunity: 'En mulig forbedring for kunden. Ikke nødvendigvis høj prioritet.',
  info: 'En faglig observation eller et nøgletal.',
  product: 'Et produktforslag til et behov. Forretningsværdien vises separat.',
};

/** Visningsrækkefølge inden for en sektion. Visningsregel, ikke rådgivningsscore. */
export const KIND_ORDER: AttentionKind[] = ['critical', 'deadline', 'legal', 'conflict', 'missing', 'risk', 'opportunity', 'info', 'product'];

export const SECTION_LABEL: Record<Section, string> = {
  first: 'Håndtér først',
  ranked: 'Prioriterede forslag',
  clarify: 'Kræver afklaring',
};

export const SECTION_HINT: Record<Section, string> = {
  first: 'Tidskritiske eller obligatoriske forhold',
  ranked: 'Tilstrækkeligt eller betinget dokumenteret',
  clarify: 'Uafklaret, modstridende eller mangler data',
};

export const DOMAIN_LABEL: Record<Domain, string> = {
  budget: 'Indkomst og budget',
  bolig: 'Bolig',
  opsparing: 'Opsparing og likviditet',
  investering: 'Investering',
  pension: 'Pension',
  gaeld: 'Lån og kredit',
  skat: 'Skat',
  kunde: 'Kunde og lovkrav',
};

export const DOMAIN_ORDER: Domain[] = ['kunde', 'budget', 'bolig', 'opsparing', 'investering', 'pension', 'gaeld', 'skat'];

export const PROVENANCE_LABEL: Record<Provenance, string> = {
  agent: 'Agent-output',
  motor: 'Beregnet af motor',
  forhaandsskrevet: 'Facit-udkast',
};

export const PROVENANCE_DESCRIPTION: Record<Provenance, string> = {
  agent: 'Skrevet af agentkæden (fagagent, lovkontrol eller produktagent) og placeret af prioriteringsmotoren. Kæden ligger på en gren, der ikke er merget til main endnu.',
  motor: 'Tallene er beregnet af samba_motor. Teksten er en skabelon fra demo-datalaget.',
  forhaandsskrevet: 'Testkundens forventede observation (facit-udkast, blindt kontrolleret, ikke godkendt). Ingen beregning.',
};

export const CONFIDENCE_LABEL: Record<Confidence, string> = {
  sufficient: 'Tilstrækkeligt belæg',
  conditional: 'Betinget',
  unresolved: 'Uafklaret',
};

export const VERIFICATION_LABEL: Record<VerificationStatus, string> = {
  verified: 'Kontrolleret mod primærkilde',
  verified_numbers_rule_secondary: 'Tal kontrolleret, regel fra sekundærkilde',
  uncertain: 'Usikker',
};

export const INFO_STATUS_LABEL: Record<InfoStatus, string> = {
  documented: 'Dokumenteret',
  customer_stated: 'Kundeoplyst',
  missing: 'Mangler',
  conflicting: 'Modstridende',
  assumed: 'Antaget',
  calculated: 'Beregnet',
};

export const TASK_STATUS_LABEL: Record<TaskStatus, string> = {
  leveret: 'Leveret',
  mangler: 'Ikke leveret',
  ikke_relevant: 'Ikke relevant',
};

export const SOURCE_TYPE_LABEL: Record<string, string> = {
  customer_statement: 'Kundens oplysning',
  document: 'Dokument',
  bank_system: 'Bankens system',
  samba_meeting_request: 'Mødeønske i Samba',
  none: 'Ingen kilde',
  assumption: 'Antagelse',
  calculation: 'Beregning',
};

export const AGENT_DOMAIN: Record<string, Domain> = {
  budget: 'budget',
  tax: 'skat',
  housing: 'bolig',
  investment: 'investering',
  pension: 'pension',
  legal_check: 'kunde',
  'product.loans_credit': 'gaeld',
  'product.insurance': 'pension',
};

export const AGENT_LABEL: Record<string, string> = {
  budget: 'Budget',
  tax: 'Skat',
  housing: 'Bolig',
  investment: 'Investering',
  pension: 'Pension',
  legal_check: 'Lovkontrol',
  'product.loans_credit': 'Produkter: lån og kredit',
  'product.insurance': 'Produkter: forsikring',
};

/** Begrebsområde (concept-præfiks) → domæne. */
export function conceptDomain(concept: string): Domain {
  const [head, second] = concept.split('.');
  switch (head) {
    case 'income':
    case 'budget':
      return 'budget';
    case 'housing':
      return 'bolig';
    case 'savings':
      return 'opsparing';
    case 'investment':
      return 'investering';
    case 'pension':
      return 'pension';
    case 'debt':
    case 'credit':
      return 'gaeld';
    case 'tax':
    case 'gift':
      return 'skat';
    case 'assets':
      return 'opsparing';
    case 'external':
      if (second === 'custody_value') return 'investering';
      if (second === 'deposits') return 'opsparing';
      return 'kunde';
    default:
      return 'kunde';
  }
}

const CONCEPT_LABEL: Record<string, string> = {
  'person.birth_year': 'Fødselsår',
  'person.civil_status': 'Civilstand',
  'household.children_at_home': 'Hjemmeboende børn',
  'income.employment_type': 'Beskæftigelse',
  'income.hours_per_week': 'Arbejdstid pr. uge',
  'income.gross_monthly': 'Bruttoløn pr. md.',
  'income.net_monthly': 'Nettoindkomst pr. md.',
  'income.payslip_received': 'Lønseddel modtaget',
  'housing.tenure': 'Boligform',
  'housing.ownership_share': 'Ejerandel',
  'housing.property_type': 'Boligtype',
  'housing.asking_price': 'Udbudspris',
  'housing.agreed_price': 'Aftalt pris',
  'housing.mortgage.balance': 'Realkredit, restgæld',
  'housing.mortgage.balance_customer_share': 'Realkredit, kundens andel',
  'housing.mortgage.rate_type': 'Rentetype',
  'housing.mortgage.rate': 'Rente',
  'housing.mortgage.interest_only': 'Afdragsfrihed',
  'housing.mortgage.interest_only_end_date': 'Afdragsfrihed udløber',
  'housing.sale_agreement.condition': 'Forbehold i salgsaftale',
  'housing.sale_agreement.buyer_signature_date': 'Købers underskriftsdato',
  'housing.sale_agreement.takeover_date': 'Overtagelse (salg)',
  'housing.purchase_agreement.start_event': 'Fristens startbegivenhed',
  'housing.purchase_agreement.start_time': 'Fristens starttidspunkt',
  'housing.purchase_agreement.deposit': 'Deponering',
  'housing.purchase_agreement.takeover_date': 'Overtagelse (køb)',
  'housing.redemption_estimate': 'Indfrielsestilbud',
  'housing.sale_costs': 'Salgsomkostninger',
  'housing.financing.preliminary_mortgage': 'Foreløbig realkredit',
  'housing.financing.approval': 'Bevilling til nyt hus',
  'housing.document.condition_report': 'Tilstandsrapport',
  'housing.document.electrical_report': 'Elinstallationsrapport',
  'housing.document.ownership_insurance_offer': 'Tilbud på ejerskifteforsikring',
  'housing.document.land_register_extract': 'Tingbogsattest',
  'budget.fixed_costs_monthly': 'Faste udgifter pr. md.',
  'budget.housing_costs_monthly': 'Boligudgift pr. md.',
  'budget.housing_costs_new_monthly': 'Boligudgift, nyt hus pr. md.',
  'budget.rent_monthly': 'Husleje pr. md.',
  'savings.balance': 'Opsparing',
  'savings.balance_own_bank': 'Indestående i egen bank',
  'savings.savings_accounts_own_bank': 'Heraf opsparingskonti (egen bank)',
  'savings.savings_accounts_external': 'Heraf opsparingskonti (andre banker)',
  'savings.customer_reserve': 'Ønsket reserve',
  'savings.child_savings_deposits_total': 'Børneopsparing i alt',
  'savings.child_savings_deposits_ytd': 'Børneopsparing indskudt i år',
  'external.bank_count': 'Antal andre banker',
  'external.deposits': 'Indestående i andre banker',
  'external.custody_value': 'Depot i andre banker',
  'debt.external_other': 'Anden gæld i andre banker',
  'debt.su_loan.exists': 'SU-lån',
  'debt.su_loan.balance': 'SU-lån, restgæld',
  'debt.su_loan.payment_monthly': 'SU-lån, ydelse pr. md.',
  'debt.car_loan.balance_own_bank': 'Billån (egen bank)',
  'debt.car_loan.balance_external': 'Billån (anden bank)',
  'debt.car_loan.payment_monthly': 'Billån, ydelse pr. md.',
  'debt.car_loan.co_borrower': 'Medlåntager på billån',
  'debt.bank_loan.balance': 'Banklån',
  'credit.requested_limit': 'Ønsket kreditramme',
  'assets.car_value': 'Bilens værdi',
  'investment.custody_value_own_bank': 'Depot i egen bank',
  'investment.profile.name': 'Investeringsprofil',
  'investment.profile.equity_range': 'Profilens aktieramme',
  'investment.position.market_value': 'Depotlinje',
  'investment.position.value_start_of_year': 'Værdi 1/1',
  'investment.ask.market_value': 'Aktiesparekonto, værdi',
  'investment.ask.total_deposits': 'Aktiesparekonto, indskud i alt',
  'investment.ask.value_prev_year_end': 'Aktiesparekonto, værdi 31/12 sidste år',
  'investment.ask.net_deposits_ytd': 'Aktiesparekonto, nettoindskud i år',
  'investment.goal': 'Formål med investering',
  'investment.suitability.last_updated': 'Egnethedstest senest',
  'investment.sustainability_preferences': 'Bæredygtighedspræferencer',
  'pension.agreement_count': 'Antal pensionsordninger',
  'pension.total_value': 'Pension i alt',
  'pension.contribution_yearly': 'Pensionsindbetaling pr. år',
  'pension.employer_contribution_yearly': 'Arbejdsgiverbidrag pr. år',
  'pension.rate_contribution_yearly': 'Ratepension pr. år',
  'pension.aldersopsparing_contribution_ytd': 'Aldersopsparing indbetalt i år',
  'pension.within_7_years_of_state_pension_age': 'Under 7 år til folkepension',
  'pension.letpension.form_status': 'Letpension-skema',
  'pension.planned_retirement_age': 'Planlagt pensionsalder',
  'pension.state_pension_age': 'Folkepensionsalder',
  'pension.years_to_state_pension_age': 'År til folkepension',
  'tax.personal_income_yearly': 'Personlig indkomst pr. år',
  'tax.interest_expenses_yearly': 'Renteudgifter pr. år',
  'tax.municipality_rate': 'Kommuneskat',
  'tax.church_rate': 'Kirkeskat',
  'tax.church_member': 'Medlem af folkekirken',
  'tax.net_capital_income': 'Nettokapitalindkomst',
  'tax.share_income_ytd': 'Aktieindkomst i år',
  'tax.share_income_next_year': 'Forventet aktieindkomst næste år',
  'tax.planned_share_gain': 'Planlagt aktiegevinst',
  'tax.spouse_net_capital_income': 'Ægtefælles kapitalindkomst',
  'tax.spouse_share_income_ytd': 'Ægtefælles aktieindkomst i år',
  'gift.planned': 'Planlagt gave',
  'kyc.id_document': 'Legitimation',
  'kyc.tax_residence': 'Skattemæssigt hjemsted',
  'kyc.expected_deposits_count': 'Forventede indbetalinger pr. md.',
  'kyc.expected_cash_deposits': 'Forventede kontantindbetalinger',
  'kyc.expected_foreign_transfers_out': 'Forventede udlandsoverførsler',
  'consent.marketing': 'Samtykke til markedsføring',
  'meeting.request_text': 'Mødeønske',
};

export function conceptLabel(concept: string): string {
  return CONCEPT_LABEL[concept] ?? concept.split('.').slice(1).join(' ').replace(/_/g, ' ');
}

export function subjectLabel(subject: string): string {
  if (subject === 'person:kunde') return 'Kunden';
  if (subject === 'person:a') return 'Person A';
  if (subject === 'person:b') return 'Person B';
  if (subject === 'household') return 'Husstanden';
  if (subject.startsWith('property:')) return subject === 'property:nyt' ? 'Nyt hus' : 'Nuværende bolig';
  if (subject.startsWith('account:')) return 'Konto ' + subject.slice(8);
  if (subject.startsWith('agreement:')) return 'Aftale ' + subject.slice(10);
  return subject;
}

export const WHO_LABEL: Record<string, string> = {
  customer: 'Kunden',
  bank: 'Banken',
  third_party: 'Tredjepart',
};
