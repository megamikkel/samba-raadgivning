// Danske visningsnavne. Ren præsentationsviden; ingen faglige regler.

export const CONCEPT_DA: Record<string, string> = {
  'assets.car_value': 'Bilens værdi',
  'budget.fixed_costs_monthly': 'Faste udgifter pr. måned',
  'budget.housing_costs_monthly': 'Boligudgift pr. måned',
  'budget.housing_costs_new_monthly': 'Boligudgift i ny bolig pr. måned',
  'budget.rent_monthly': 'Husleje pr. måned',
  'budget.other_consumption_monthly': 'Øvrigt forbrug pr. måned',
  'credit.requested_limit': 'Ønsket kreditramme',
  'debt.bank_loan.balance': 'Banklån',
  'debt.car_loan.balance_external': 'Billån i anden bank',
  'debt.car_loan.balance_own_bank': 'Billån i Lån & Spar',
  'debt.car_loan.co_borrower': 'Medlåntager på billån',
  'debt.car_loan.payment_monthly': 'Ydelse på billån',
  'debt.external_other': 'Anden gæld i andre banker',
  'debt.su_loan.balance': 'SU-lån',
  'debt.su_loan.exists': 'Har SU-lån',
  'debt.su_loan.payment_monthly': 'Ydelse på SU-lån',
  'external.bank_count': 'Antal andre banker',
  'external.custody_value': 'Depot i andre banker',
  'external.deposits': 'Indestående i andre banker',
  'gift.planned': 'Planlagt gave',
  'household.children_at_home': 'Hjemmeboende børn',
  'housing.agreed_price': 'Aftalt købspris',
  'housing.asking_price': 'Udbudspris',
  'housing.mortgage.balance': 'Realkreditgæld',
  'housing.mortgage.balance_customer_share': 'Realkreditgæld (kundens andel)',
  'housing.mortgage.interest_only': 'Afdragsfrihed',
  'housing.mortgage.interest_only_end_date': 'Afdragsfrihed udløber',
  'housing.mortgage.rate': 'Rente på realkreditlån',
  'housing.mortgage.rate_type': 'Rentetype',
  'housing.ownership_share': 'Ejerandel',
  'housing.property_type': 'Boligtype',
  'housing.redemption_estimate': 'Indfrielse af nuværende lån',
  'housing.sale_costs': 'Salgsomkostninger',
  'housing.tenure': 'Boligform',
  'income.employment_type': 'Beskæftigelse',
  'income.gross_monthly': 'Bruttoløn pr. måned',
  'income.hours_per_week': 'Arbejdstid pr. uge',
  'income.net_monthly': 'Nettoindkomst pr. måned',
  'income.payslip_received': 'Lønseddel modtaget',
  'investment.ask.market_value': 'Aktiesparekonto, værdi',
  'investment.custody_value_own_bank': 'Depot i Lån & Spar',
  'investment.goal': 'Investeringsmål',
  'investment.position.market_value': 'Position i depot',
  'investment.profile.equity_range': 'Profilens aktieramme',
  'investment.profile.name': 'Investeringsprofil',
  'investment.suitability.last_updated': 'Egnethedstest opdateret',
  'investment.sustainability_preferences': 'Bæredygtighedspræferencer',
  'kyc.id_document': 'Legitimation',
  'kyc.tax_residence': 'Skattemæssigt hjemsted',
  'pension.agreement': 'Pensionsordning (PensionsInfo)',
  'pension.terms': 'Pensionsvilkår (dokument)',
  'pension.agreement_count': 'Antal pensionsordninger',
  'pension.contribution_yearly': 'Pensionsindbetaling pr. år',
  'pension.employer_contribution_yearly': 'Arbejdsgiverbidrag pr. år',
  'pension.planned_retirement_age': 'Planlagt pensionsalder',
  'pension.state_pension_age': 'Folkepensionsalder',
  'pension.total_value': 'Samlet pensionsformue',
  'person.birth_year': 'Fødselsår',
  'person.civil_status': 'Civilstand',
  'savings.balance': 'Opsparing',
  'savings.balance_own_bank': 'Opsparing i Lån & Spar',
  'savings.customer_reserve': 'Kundens ønskede reserve',
  'tax.interest_expenses_yearly': 'Renteudgifter pr. år',
  'tax.municipality_rate': 'Kommuneskat',
  'tax.church_rate': 'Kirkeskat',
  'tax.net_capital_income': 'Nettokapitalindkomst',
  'tax.personal_income_yearly': 'Personlig indkomst pr. år',
  'tax.planned_share_gain': 'Planlagt aktiegevinst',
  'tax.share_income_ytd': 'Aktieindkomst i år',
  'tax.share_income_next_year': 'Forventet aktieindkomst næste år',
}

export const STATUS_DA: Record<string, string> = {
  documented: 'Dokumenteret',
  customer_stated: 'Kundeoplyst',
  calculated: 'Beregnet',
  assumed: 'Antaget',
  forecast: 'Prognose',
  outdated: 'Forældet',
  missing: 'Mangler',
  conflicting: 'Modstridende',
}

export const CONFIDENCE_DA: Record<string, string> = {
  sufficient: 'Tilstrækkeligt belyst',
  conditional: 'Betinget: bygger delvis på kundeoplyste eller antagne tal',
  unresolved: 'Uafklaret: en afgørende oplysning mangler',
}

export const WHO_DA: Record<string, string> = {
  customer: 'Kunden',
  bank: 'Banken',
  third_party: 'Tredjepart',
  co_owner_or_partner: 'Partner eller medejer',
  adviser: 'Rådgiveren',
}

export const OUTCOME_DA: Record<string, string> = {
  prioritize: 'Prioritér til mødet',
  include_if: 'Medtag, hvis …',
  omit: 'Udeladt fra overblikket',
}

export const SECTION_DA: Record<string, string> = {
  handle_first: 'Håndtér først',
  prioritized: 'Vigtigste observationer',
  needs_clarification: 'Kræver afklaring',
}

export function conceptLabel(c: string): string {
  if (CONCEPT_DA[c]) return CONCEPT_DA[c]
  const last = c.split('.').slice(-1)[0].replace(/_/g, ' ')
  return last.charAt(0).toUpperCase() + last.slice(1)
}

/** Oplysningspligter i kortform (L-006/L-007, regelkatalog v0, læst i primærkilde, ikke godkendt af Compliance). */
export const DUTY_DA: Record<string, string> = {
  'L-006': 'Før rådgivning: oplys om rådgivningens karakter, risici og alle omkostninger (MiFID II art. 24, stk. 4)',
  'L-007': 'Før handel: erklæring om egnethed på varigt medium (MiFID II art. 25, stk. 6)',
}

/** Kort form til rækken; den fulde tekst står i mødematerialet. */
export const DUTY_SHORT_DA: Record<string, string> = {
  'L-006': 'før rådgivning (art. 24, stk. 4)',
  'L-007': 'erklæring om egnethed før handel (art. 25, stk. 6)',
}
