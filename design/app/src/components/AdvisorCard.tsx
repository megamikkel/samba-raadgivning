import { Check, MessageSquareText, ArrowRight } from 'lucide-react';
import type { AdvisorCard as Card, Allocation } from '../data/types';
import { DOMAIN_LABEL } from '../data/labels';
import { dateDayMonth, kr, relDays, weekday } from '../data/format';
import { Button, ConfidenceMark, KindTag, ProvenanceTag, cx } from '../design-system/primitives';
import { AllocationGauge } from './charts';
import './card.css';

export interface CardProps {
  card: Card;
  onWhy: (card: Card) => void;
  reviewed?: boolean;
  onToggleReviewed?: (id: string) => void;
  density?: 'full' | 'compact';
  /** Kun kort i "Håndtér først" får visuel fremhævning. */
  emphasis?: boolean;
  allocation?: Allocation;
  headingLevel?: 3 | 4;
}

/**
 * Rådgiverkort. Ét fælles skelet (type · titel · fund · spørgsmål · belæg ·
 * handlinger) med varianter, når funktionen kræver det: frist får en datoblok,
 * mangler får en leverandørliste, produktforslag får betingelser og separat
 * forretningsværdi, profilafvigelse får en lille måler.
 */
export function AdvisorCard({ card, onWhy, reviewed = false, onToggleReviewed, density = 'full', emphasis = false, allocation, headingLevel = 3 }: CardProps) {
  const H = `h${headingLevel}` as 'h3' | 'h4';
  const showGauge = allocation && allocation.cardId === card.id;
  return (
    <article
      className={cx('card', `card--${card.kind}`, emphasis && 'card--emph', reviewed && 'card--reviewed', density === 'compact' && 'card--compact')}
      aria-labelledby={`h-${card.id}`}
      data-card-id={card.id}
    >
      {card.kind === 'deadline' || card.kind === 'critical' ? <DateBlock card={card} /> : null}
      <div className="card__main">
        <header className="card__head">
          <KindTag kind={card.kind} emphasis={emphasis} />
          <span className="card__domain">{DOMAIN_LABEL[card.domain]}</span>
          {card.relatesToRequest && <span className="card__req">Vedrører mødeønsket</span>}
          <span className="card__spacer" />
          <ProvenanceTag provenance={card.provenance} agentLabel={card.agentLabel} />
        </header>

        <H id={`h-${card.id}`} className="card__title">
          {card.product ? card.product.name : card.headline}
        </H>

        {density === 'full' && card.finding && !card.product && <p className="card__finding">{card.finding}</p>}

        {card.product && (
          <div className="card__product">
            <p className="card__finding">Behov: {card.product.needDescription}</p>
            <dl className="card__pdl">
              <div>
                <dt>Status</dt>
                <dd>{card.product.recommendationStatus === 'insufficient_data' ? 'Utilstrækkelige data' : 'Betinget'}</dd>
              </div>
              <div>
                <dt>Volumen</dt>
                <dd className="num">{card.product.volume ? kr(card.product.volume) : 'Ukendt'}</dd>
              </div>
              <div>
                <dt>Forretningsværdi</dt>
                <dd>Ukendt</dd>
              </div>
            </dl>
          </div>
        )}

        {showGauge && <AllocationGauge allocation={allocation} compact />}

        {density === 'full' && card.kind === 'missing' && card.missing.length > 0 && (
          <ul className="card__missing">
            {card.missing.map((m, i) => (
              <li key={i}>
                <span className="card__who">{m.who}</span>
                {m.description}
              </li>
            ))}
          </ul>
        )}

        {density === 'full' && card.firstQuestion && (
          <p className="card__q">
            <MessageSquareText size={14} aria-hidden />
            <span>
              <span className="sr-only">Spørg kunden: </span>
              {card.firstQuestion}
            </span>
          </p>
        )}

        {density === 'full' && card.nextStep && !card.firstQuestion && (
          <p className="card__next">
            <ArrowRight size={14} aria-hidden />
            {card.nextStep}
          </p>
        )}

        <footer className="card__foot">
          <ConfidenceMark confidence={card.confidence} />
          {card.confidence === 'sufficient' && card.evidence.some((e) => e.status === 'customer_stated') && (
            <span className="card__gapnote" title="Revisionsfund F-012: belægget bør ikke kaldes tilstrækkeligt, når det bygger på kundeoplyste tal.">
              Bygger på kundeoplyste tal
            </span>
          )}
          {card.missing.some((m) => m.decisive) && card.kind !== 'missing' && (
            <span className="card__gapnote">{card.missing.filter((m) => m.decisive).length} afgørende mangel</span>
          )}
          <span className="card__spacer" />
          {onToggleReviewed && (
            <Button
              variant="ghost"
              size="sm"
              aria-pressed={reviewed}
              onClick={() => onToggleReviewed(card.id)}
              icon={<Check size={14} aria-hidden />}
            >
              {reviewed ? 'Gennemgået' : 'Markér gennemgået'}
            </Button>
          )}
          <Button variant="secondary" size="sm" onClick={() => onWhy(card)} aria-label={`Se hvorfor: ${card.headline}`}>
            Se hvorfor
          </Button>
        </footer>
      </div>
    </article>
  );
}

function DateBlock({ card }: { card: Card }) {
  const d = card.deadline;
  if (!d?.lastTime) {
    return (
      <div className="card__date card__date--unknown" aria-label="Frist uden dokumenteret slutdato">
        <span className="card__dateq">?</span>
        <span className="card__datesub">Startdato mangler</span>
      </div>
    );
  }
  return (
    <div className="card__date">
      <span className="card__dateday num">{dateDayMonth(d.lastTime)}</span>
      <span className="card__datesub">{weekday(d.lastTime)}</span>
      <span className="card__daterel">{relDays(d.daysFromReference ?? 0)}</span>
    </div>
  );
}
