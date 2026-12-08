// Fagområdets mærke (DD-25, brugerens ønske 8/12): fast symbol + dæmpet farve + tekst, så området aflæses hurtigt.
// Symbolet bærer betydningen sammen med teksten; farven er aldrig eneste kendetegn (WCAG 1.4.1). Farverne er valgt,
// så de ikke kan forveksles med de faglige farver (rød = lovkrav/frist, brun = afgørende mangel, teal = handling).

const LABEL: Record<string, string> = {
  investment: 'Investering', pension: 'Pension', tax: 'Skat', housing: 'Bolig', budget: 'Privatøkonomi', products: 'Bankprodukter',
}

export function AreaMark({ area, label = true }: { area: string; label?: boolean }) {
  return (
    <span className={`ra-mark ra-mark-${area}`} data-area={area}>
      <span className="ra-mark-sym" aria-hidden="true" />
      {label ? <span className="ra-mark-txt">{LABEL[area] ?? area}</span> : <span className="sr-only">{LABEL[area] ?? area}</span>}
    </span>
  )
}

export function AreaMarks({ areas }: { areas: string[] }) {
  if (!areas.length) return null
  return (
    <span className="ra-marks" aria-label={`Fagområde: ${areas.map((a) => LABEL[a] ?? a).join(', ')}`}>
      {areas.map((a) => <AreaMark key={a} area={a} />)}
    </span>
  )
}
