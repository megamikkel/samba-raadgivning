import { useState } from 'react';
import { MessageSquareText, ArrowRight, ChevronDown } from 'lucide-react';
import type { AdvisorCard as Card, Allocation } from '../data/types';
import { DOMAIN_LABEL } from '../data/labels';
import { dateDayMonth, kr, relDays, weekday } from '../data/format';
import { Button, ConfidenceMark, KindTag, ProvenanceTag, cx } from '../design-system/primitives';
import { AllocationGauge } from './charts';
import { BasisLine, ChoiceToggle, ProposalNote } from './Choice';
import { CardVisual } from './CardVisual';
import type { Choice } from '../state/hooks';
import './card.css';

export interface CardProps {
  card: Card;
  onWhy: (card: Card) => void;
  /** Rådgiverens valg: med på mødet, fravalgt eller (undefined) ikke taget stilling til. */
  choice?: Choice;
  /** Står som «med» alene fordi agentkæden foreslog det. */
  byProposal?: boolean;
  onChoose?: (id: string, c: Choice) => void;
  density?: 'full' | 'compact';
  /** Kun kort i "Håndtér først" får visuel fremhævning. */
  emphasis?: boolean;
  allocation?: Allocation;
  headingLevel?: 3 | 4;
  /** 'visual': infografik først (tal fra kortets egne beregninger), brødteksten bag «Læs teksten». */
  variant?: 'text' | 'visual';
}

/**
 * Rådgiverkort. Ét fælles skelet (type · titel · fund · spørgsmål · belæg ·
 * handlinger) med varianter, når funktionen kræver det: frist får en datoblok,
 * mangler får en leverandørliste, produktforslag får betingelser og separat
 * forretningsværdi, profilafvigelse får en lille måler.
 */
export function AdvisorCard({ card, onWhy, choice, byProposal = false, onChoose, density: requested = 'full', emphasis = false, allocation, headingLevel = 3, variant = 'text' }: CardProps) {
  const [textOpen, setTextOpen] = useState(false);
  const visual = variant === 'visual';
  const H = `h${headingLevel}` as 'h3' | 'h4';
  // Et fravalgt kort foldes sammen, men bliver stående, så valget kan fortrydes.
  const density = choice === 'fra' ? 'compact' : requested;
  const showGauge = allocation && allocation.cardId === card.id;
  return (
    <article
      className={cx('card', `card--${card.kind}`, emphasis && 'card--emph', choice === 'fra' && 'card--fra', choice === 'med' && 'card--med', density === 'compact' && 'card--compact')}
      aria-labelledby={`h-${card.id}`}
      data-card-id={card.id}
    >
      {card.kind === 'deadline' || card.kind === 'critical' || (visual && card.deadline?.lastTime && choice !== 'fra') ? <DateBlock card={card} /> : null}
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

        {density === 'full' && card.finding && !card.product && (!visual || textOpen) && <p className="card__finding" id={`t-${card.id}`}>{card.finding}</p>}

        {card.product && (
          <div className="card__product">
            {(!visual || textOpen) && <p className="card__finding" id={`t-${card.id}`}>Behov: {card.product.needDescription}</p>}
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

        {visual && density === 'full' && choice !== 'fra' ? <CardVisual card={card} allocation={allocation} /> : showGauge && choice !== 'fra' && <AllocationGauge allocation={allocation} compact />}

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

        {density === 'full' && card.nextStep && !card.firstQuestion && (!visual || textOpen) && (
          <p className="card__next">
            <ArrowRight size={14} aria-hidden />
            {card.nextStep}
          </p>
        )}

        {visual && density === 'full' && (card.finding || card.product?.needDescription || (card.nextStep && !card.firstQuestion)) && (
          <button type="button" className="card__more" aria-expanded={textOpen} aria-controls={`t-${card.id}`} onClick={() => setTextOpen((o) => !o)}>
            <ChevronDown size={14} aria-hidden className={cx('card__morei', textOpen && 'is-open')} />
            {textOpen ? 'Skjul teksten' : 'Læs teksten'}
          </button>
        )}

        {choice !== 'fra' && <BasisLine card={card} compact={density === 'compact'} />}

        <footer className="card__foot">
          {choice === 'fra' ? <span className="card__franote">Fravalgt af dig – kommer ikke med på mødet</span> : <ConfidenceMark confidence={card.confidence} />}
          {choice !== 'fra' && card.confidence === 'sufficient' && card.evidence.some((e) => e.status === 'customer_stated') && (
            <span className="card__gapnote" title="Revisionsfund F-012: belægget bør ikke kaldes tilstrækkeligt, når det bygger på kundeoplyste tal.">
              Bygger på kundeoplyste tal
            </span>
          )}
          {choice !== 'fra' && card.missing.some((m) => m.decisive) && card.kind !== 'missing' && (
            <span className="card__gapnote">{card.missing.filter((m) => m.decisive).length} afgørende mangel</span>
          )}
          <span className="card__spacer" />
          {onChoose && byProposal && <ProposalNote />}
          {onChoose && <ChoiceToggle choice={choice} title={card.product?.name ?? card.headline} onChoose={(c) => onChoose(card.id, c)} />}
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
