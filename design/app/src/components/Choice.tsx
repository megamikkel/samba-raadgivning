import { useState } from 'react';
import { Calculator, Check, CircleDashed, ClipboardCopy, FileCheck2, Minus, MessageCircle, Split, Lightbulb, RotateCcw } from 'lucide-react';
import type { AdvisorCard, Basis } from '../data/types';
import type { Choice } from '../state/hooks';
import { cx, KindTag } from '../design-system/primitives';
import './choice.css';

/* ------------------------------------------------------------------ */
/* Grundlag: hvad bygger kortet på?                                    */
/* ------------------------------------------------------------------ */

export type { Basis } from '../data/types';

/**
 * Tæller kortets grundlag direkte fra kontraktfelterne. Ingen vægtning,
 * ingen score: beregninger = motorberegninger + beregnede oplysninger,
 * dokumenteret/kundeoplyst/modstrid = oplysningernes status, antaget =
 * antagelser + antagne oplysninger, mangler = kortets manglende oplysninger.
 */
export function basisOf(card: AdvisorCard): Basis {
  // Agentkæden leverer selv grundlaget (data_basis); modstrid ses stadig på oplysningerne.
  if (card.basis) return { ...card.basis, conflicting: card.evidence.filter((e) => e.status === 'conflicting').length };
  const n = (s: string) => card.evidence.filter((e) => e.status === s).length;
  return {
    calculated: card.calcs.length + n('calculated'),
    documented: n('documented'),
    stated: n('customer_stated'),
    assumed: card.assumptions.length + n('assumed'),
    missing: card.missing.length + n('missing'),
    conflicting: n('conflicting'),
  };
}

const BASIS_ITEMS = [
  { key: 'calculated', label: 'beregnet', one: 'beregning', many: 'beregninger', Icon: Calculator, help: 'Tal udregnet af en motor eller agent (kan efterregnes under Se hvorfor).' },
  { key: 'documented', label: 'dokumenteret', one: 'dokumenteret', many: 'dokumenteret', Icon: FileCheck2, help: 'Oplysninger med dokumentation (fx årsopgørelse, lønseddel).' },
  { key: 'stated', label: 'kundeoplyst', one: 'kundeoplyst', many: 'kundeoplyst', Icon: MessageCircle, help: 'Oplysninger kunden selv har givet, uden dokumentation.' },
  { key: 'assumed', label: 'antaget', one: 'antagelse', many: 'antagelser', Icon: Lightbulb, help: 'Navngivne antagelser (A-nnn) eller antagne værdier.' },
  { key: 'conflicting', label: 'modstrid', one: 'modstrid', many: 'modstrid', Icon: Split, help: 'Oplysninger der modsiger hinanden.' },
  { key: 'missing', label: 'mangler', one: 'mangler', many: 'mangler', Icon: CircleDashed, help: 'Oplysninger kortet mangler for at kunne konkludere.' },
] as const;

/**
 * Grundlagslinje: viser i én linje, hvad kortet er beregnet ud fra, hvad
 * kunden selv har oplyst, og hvad der mangler – så rådgiveren kan vælge kortet
 * til eller fra på et ordentligt grundlag. Ikon + tal + ord (aldrig farve alene).
 */
export function BasisLine({ card, compact = false }: { card: AdvisorCard; compact?: boolean }) {
  const b = basisOf(card);
  const items = BASIS_ITEMS.filter((i) => b[i.key] > 0);
  return (
    <p className={cx('basis', compact && 'basis--compact')}>
      <span className="basis__label">Grundlag</span>
      {items.length === 0 ? (
        <span className="basis__none">
          {card.provenance === 'forhaandsskrevet' ? 'Forhåndsskrevet udkast – intet registreret grundlag' : 'Intet registreret grundlag'}
        </span>
      ) : (
        items.map(({ key, one, many, Icon, help }) => (
          <span key={key} className={cx('basis__item', `basis__item--${key}`)} title={help}>
            <Icon size={13} aria-hidden />
            <span className="num">{b[key]}</span> {b[key] === 1 ? one : many}
          </span>
        ))
      )}
    </p>
  );
}

/* ------------------------------------------------------------------ */
/* Til- og fravalg                                                     */
/* ------------------------------------------------------------------ */

/**
 * Rådgiverens valg. To knapper med aria-pressed; samme knap igen fortryder.
 * `iconOnly` bruges i tætte lister (retning A) og har så aria-labels.
 */
export function ChoiceToggle({
  choice,
  onChoose,
  title,
  iconOnly = false,
}: {
  choice?: Choice;
  onChoose: (c: Choice) => void;
  title: string;
  iconOnly?: boolean;
}) {
  return (
    <span className={cx('choice', iconOnly && 'choice--icon')} role="group" aria-label={`Til mødet: ${title}`}>
      <button
        type="button"
        className={cx('choice__btn choice__btn--med', choice === 'med' && 'is-on')}
        aria-pressed={choice === 'med'}
        aria-label={iconOnly ? 'Tag med på mødet' : undefined}
        title={iconOnly ? 'Tag med på mødet (m)' : undefined}
        tabIndex={iconOnly ? -1 : undefined}
        onClick={(e) => {
          e.stopPropagation();
          onChoose('med');
        }}
      >
        <Check size={iconOnly ? 12 : 14} strokeWidth={2.6} aria-hidden />
        {!iconOnly && (choice === 'med' ? 'Med på mødet' : 'Tag med')}
      </button>
      <button
        type="button"
        className={cx('choice__btn choice__btn--fra', choice === 'fra' && 'is-on')}
        aria-pressed={choice === 'fra'}
        aria-label={iconOnly ? 'Fravælg' : undefined}
        title={iconOnly ? 'Fravælg (f)' : undefined}
        tabIndex={iconOnly ? -1 : undefined}
        onClick={(e) => {
          e.stopPropagation();
          onChoose('fra');
        }}
      >
        <Minus size={iconOnly ? 12 : 14} strokeWidth={2.6} aria-hidden />
        {!iconOnly && (choice === 'fra' ? 'Fravalgt' : 'Fravælg')}
      </button>
    </span>
  );
}

 /** Markerer at «med» er agentkædens forvalg, ikke rådgiverens eget valg. */
export function ProposalNote() {
  return (
    <span className="choice__proposal" title="Agentkæden har foreslået kortet til mødet (default_selected). Du bekræfter eller fravælger.">
      Foreslået af agenten
    </span>
  );
}

/* ------------------------------------------------------------------ */
/* Med på mødet                                                        */
/* ------------------------------------------------------------------ */

/**
 * Rådgiverens mødeagenda: de kort, rådgiveren har taget med, i den
 * rækkefølge de står i sagen. Kan kopieres som tekst til mødenoter.
 */
export function MeetingAgenda({
  cards,
  choices,
  byProposal = new Set(),
  onReset,
  onSelect,
  compact = false,
}: {
  cards: AdvisorCard[];
  choices: Record<string, Choice>;
  byProposal?: ReadonlySet<string>;
  onReset?: () => void;
  onSelect?: (id: string) => void;
  compact?: boolean;
}) {
  const [copied, setCopied] = useState(false);
  const med = cards.filter((c) => choices[c.id] === 'med');
  const fra = cards.filter((c) => choices[c.id] === 'fra').length;
  const proposedOnly = med.filter((c) => byProposal.has(c.id)).length;
  const open = cards.length - med.length - fra + proposedOnly;
  const title = (c: AdvisorCard) => c.product?.name ?? c.headline;
  const copy = async () => {
    const text = ['Med på mødet', ...med.map((c, i) => `${i + 1}. ${title(c)}${c.firstQuestion ? `\n   Spørg: ${c.firstQuestion}` : ''}`)].join('\n');
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };
  return (
    <section className={cx('agenda', compact && 'agenda--compact')} aria-labelledby="agenda-h">
      <div className="agenda__head">
        <h3 id="agenda-h" className="agenda__h">
          Med på mødet <span className="num agenda__n">{med.length}</span>
        </h3>
        <span className="agenda__status" aria-live="polite">
          {open > 0 ? `${open} venter på dit valg` : 'Alle kort taget stilling til'}
          {proposedOnly > 0 && ` (heraf ${proposedOnly} foreslået af agenten)`}
          {fra > 0 && ` · ${fra} fravalgt`}
        </span>
      </div>
      {med.length === 0 ? (
        <p className="agenda__empty">
          Agenterne har fundet {cards.length} kort. Du vælger: <strong>Tag med</strong> eller <strong>Fravælg</strong>.
        </p>
      ) : (
        <ol className="agenda__list">
          {med.map((c) => (
            <li key={c.id}>
              <KindTag kind={c.kind} compact />
              {onSelect ? (
                <button type="button" className="agenda__link" onClick={() => onSelect(c.id)}>
                  {title(c)}
                </button>
              ) : (
                <span>{title(c)}</span>
              )}
              {byProposal.has(c.id) && <span className="agenda__prop">forslag</span>}
            </li>
          ))}
        </ol>
      )}
      {(med.length > 0 || fra > 0) && (
        <div className="agenda__actions">
          {med.length > 0 && (
            <button type="button" className="ds-btn ds-btn--ghost ds-btn--sm" onClick={copy}>
              <ClipboardCopy size={14} aria-hidden /> {copied ? 'Kopieret' : 'Kopiér som tekst'}
            </button>
          )}
          {onReset && (
            <button type="button" className="ds-btn ds-btn--ghost ds-btn--sm" onClick={onReset}>
              <RotateCcw size={14} aria-hidden /> Nulstil valg
            </button>
          )}
        </div>
      )}
    </section>
  );
}
