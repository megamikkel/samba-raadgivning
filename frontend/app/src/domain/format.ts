const MONTHS = ['januar', 'februar', 'marts', 'april', 'maj', 'juni', 'juli', 'august', 'september', 'oktober', 'november', 'december']
const DAYS = ['Søndag', 'Mandag', 'Tirsdag', 'Onsdag', 'Torsdag', 'Fredag', 'Lørdag']

export function parseDate(iso: string): Date {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  return new Date(y, m - 1, d)
}

/** "Onsdag d. 30. september 2026" (Samba-format) */
export function sambaDate(iso: string): string {
  const d = parseDate(iso)
  return `${DAYS[d.getDay()]} d. ${d.getDate()}. ${MONTHS[d.getMonth()]} ${d.getFullYear()}`
}

/** "10. dec." */
export function shortDate(iso: string): string {
  const d = parseDate(iso)
  return `${d.getDate()}. ${MONTHS[d.getMonth()].slice(0, 3)}.`
}

export function kr(v: number): string {
  return v.toLocaleString('da-DK', { maximumFractionDigits: 0 })
}

export function formatValue(value: unknown, unit?: string): string {
  if (value === null || value === undefined) return 'ukendt'
  if (typeof value === 'boolean') return value ? 'Ja' : 'Nej'
  if (typeof value === 'number') {
    switch (unit) {
      case 'DKK': return `${kr(value)} kr.`
      case 'DKK/month': return `${kr(value)} kr. pr. md.`
      case 'DKK/year': return `${kr(value)} kr. pr. år`
      case 'percent': return `${value.toLocaleString('da-DK')} %`
      case 'share': return `${(value * 100).toLocaleString('da-DK', { maximumFractionDigits: 1 })} %`
      case 'years': return `${value} år`
      default: return value.toLocaleString('da-DK')
    }
  }
  if (typeof value === 'string') return /^\d{4}-\d{2}-\d{2}/.test(value) ? sambaDate(value) : value
  if (typeof value === 'object') {
    const o = value as Record<string, unknown>
    // Pensionsordning/-vilkår (TK-08): ordning, type, oprettelse og evt. aldersgrænse på dokumentet
    if ('agreement_id' in o) {
      const dele = [`Ordning ${o.agreement_id}`, o.type, o.provider, o.created ? `oprettet ${sambaDate(String(o.created))}` : null,
        typeof o.earliest_payout_age === 'number' ? `udbetaling fra ${o.earliest_payout_age} år ifølge dokumentet` : null,
        typeof o.value === 'number' ? `${kr(o.value)} kr.` : null]
      return dele.filter(Boolean).join(', ')
    }
    if ('amount' in o && typeof o.amount === 'number') return `${kr(o.amount)} kr.`
    if ('value' in o && typeof o.value === 'number') return `${kr(o.value)} kr.`
    if ('market_value' in o && typeof o.market_value === 'number') return `${o.name ?? ''} ${kr(o.market_value)} kr.`.trim()
    if ('type' in o) return String(o.type)
  }
  return '–'
}

export function stripInvented(s: string): string {
  return s.replace(/^\[OPFUNDET\]\s*/, '')
}
