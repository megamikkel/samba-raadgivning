import { Check, Copy, Minus } from 'lucide-react';
import { useState } from 'react';
import type { CaseFile, Gap, SambaTask } from '../data/types';
import { DOMAIN_LABEL, TASK_STATUS_LABEL } from '../data/labels';
import { dateShort, plural, relDays, weekday } from '../data/format';
import { DOMAIN_ICON } from '../design-system/icons';
import { Button, InfoStatusMark, cx } from '../design-system/primitives';
import { StatusStrip, TotalsLine } from './charts';
import './parts.css';

/* ---------- Mødeønske ---------- */

export function MeetingRequest({ caseFile, size = 'md' }: { caseFile: CaseFile; size?: 'sm' | 'md' | 'lg' }) {
  return (
    <figure className={cx('mr', `mr--${size}`)}>
      <figcaption className="mr__cap">Kundens mødeønske</figcaption>
      <blockquote className="mr__quote">{caseFile.meeting.requestText}</blockquote>
      {caseFile.meeting.invented && <p className="mr__inv">Opfundet til testkunden</p>}
    </figure>
  );
}

export function MeetingWhen({ caseFile }: { caseFile: CaseFile }) {
  const d = caseFile.meeting;
  return (
    <span className="mw">
      <span className="mw__day">
        {weekday(d.date)} {dateShort(d.date)}
      </span>
      <span className="mw__rel">{relDays(d.daysFromReference)}</span>
    </span>
  );
}

/* ---------- Samba-opgaver (flueben = kunden har leveret) ---------- */

export function TaskChecklist({ tasks, compact = false }: { tasks: SambaTask[]; compact?: boolean }) {
  return (
    <ul className={cx('tasks', compact && 'tasks--compact')} aria-label="Opgaver til kunden i Samba">
      {tasks.map((t) => (
        <li key={t.nr} className={cx('tasks__item', `is-${t.status}`)}>
          <span className="tasks__box" aria-hidden>
            {t.status === 'leveret' ? <Check size={12} strokeWidth={3} /> : t.status === 'ikke_relevant' ? <Minus size={12} strokeWidth={3} /> : null}
          </span>
          <span className="tasks__title">{t.title}</span>
          <span className="tasks__status">{TASK_STATUS_LABEL[t.status]}</span>
        </li>
      ))}
    </ul>
  );
}

export function taskSummary(tasks: SambaTask[]): { delivered: number; relevant: number; missing: SambaTask[] } {
  const relevant = tasks.filter((t) => t.status !== 'ikke_relevant');
  return { delivered: relevant.filter((t) => t.status === 'leveret').length, relevant: relevant.length, missing: relevant.filter((t) => t.status === 'mangler') };
}

/* ---------- Mangler ---------- */

export function GapList({ gaps, showDomain = false }: { gaps: Gap[]; showDomain?: boolean }) {
  return (
    <ul className="gaps">
      {gaps.map((g) => (
        <li key={g.field} className={cx('gaps__item', g.decisive && 'is-decisive')}>
          <span className="gaps__mark" aria-hidden />
          <div>
            <p className="gaps__desc">
              {g.decisive && <strong className="gaps__dec">Afgørende </strong>}
              {g.description}
            </p>
            <p className="gaps__meta">
              Kan leveres af {g.who.toLowerCase()}
              {showDomain && ` · ${DOMAIN_LABEL[g.domain]}`}
              {g.affects.length > 0 && ` · Påvirker: ${g.affects.join(', ')}`}
            </p>
          </div>
        </li>
      ))}
    </ul>
  );
}

/* ---------- Datakvalitet ---------- */

/**
 * Datagrundlaget som selvstændigt koncept: ingen samlet procent. Afgørende
 * mangler og modstrid står øverst og kan ikke skjules af mange dokumenterede felter.
 */
export function DataQualityPanel({ caseFile, compact = false }: { caseFile: CaseFile; compact?: boolean }) {
  const decisive = caseFile.gaps.filter((g) => g.decisive);
  const others = caseFile.gaps.filter((g) => !g.decisive);
  const conflicts = caseFile.information.filter((r) => r.status === 'conflicting');
  const limited = caseFile.cards.flatMap((c) => c.calcs.filter((x) => x.status !== 'calculated').map((x) => ({ card: c, calc: x })));
  const rows = caseFile.quality.filter((q) => q.documented + q.stated + q.missing + q.conflicting + q.other > 0 || q.decisiveGaps.length);
  return (
    <div className={cx('dq', compact && 'dq--compact')}>
      {(decisive.length > 0 || conflicts.length > 0) && (
        <section className="dq__alert" aria-labelledby={`dq-dec-${caseFile.id}`}>
          <h3 id={`dq-dec-${caseFile.id}`}>
            {plural(decisive.length, 'afgørende mangel', 'afgørende mangler')}
            {conflicts.length > 0 && ` · ${plural(conflicts.length, 'modstrid', 'modstridende oplysninger')}`}
          </h3>
          {conflicts.map((c) => (
            <p key={c.id} className="dq__conflict">
              <InfoStatusMark status="conflicting" /> {c.label}: «{c.display}» ({c.sourceLabel}) modsiges af {c.conflictsWith.length} andre oplysninger.
            </p>
          ))}
          <GapList gaps={decisive} showDomain />
        </section>
      )}

      <section aria-labelledby={`dq-dom-${caseFile.id}`}>
        <h3 id={`dq-dom-${caseFile.id}`} className="dq__h">
          Oplysninger pr. område
        </h3>
        <table className="dq__table">
          <thead>
            <tr>
              <th scope="col">Område</th>
              <th scope="col" className="dq__stripcol">
                Status
              </th>
              <th scope="col" className="num">
                Dok.
              </th>
              <th scope="col" className="num">
                Oplyst
              </th>
              <th scope="col" className="num">
                Mangler
              </th>
              {!compact && <th scope="col">Ældste</th>}
            </tr>
          </thead>
          <tbody>
            {rows.map((q) => {
              const Icon = DOMAIN_ICON[q.domain];
              const miss = q.missing + q.decisiveGaps.length + q.otherGaps.length;
              return (
                <tr key={q.domain}>
                  <th scope="row">
                    <Icon size={14} aria-hidden />
                    {DOMAIN_LABEL[q.domain]}
                  </th>
                  <td className="dq__stripcol">
                    <StatusStrip label={DOMAIN_LABEL[q.domain]} documented={q.documented} stated={q.stated} missing={q.missing} conflicting={q.conflicting} other={q.other} />
                  </td>
                  <td className="num">{q.documented}</td>
                  <td className="num">{q.stated}</td>
                  <td className={cx('num', q.decisiveGaps.length > 0 && 'dq__hot')}>{miss || '–'}</td>
                  {!compact && <td className="dq__date">{q.oldestReceived ? dateShort(q.oldestReceived) : '–'}</td>}
                </tr>
              );
            })}
          </tbody>
        </table>
        <div className="dq__legend" aria-hidden>
          <InfoStatusMark status="documented" />
          <InfoStatusMark status="customer_stated" />
          <InfoStatusMark status="assumed" />
          <InfoStatusMark status="missing" />
          <InfoStatusMark status="conflicting" />
        </div>
        <TotalsLine caseFile={caseFile} />
        {caseFile.inventedCount > 0 && <p className="viz-note">{caseFile.inventedCount} af oplysningerne er opfundet til testkunden (markeret i «Se hvorfor»).</p>}
      </section>

      {limited.length > 0 && (
        <section>
          <h3 className="dq__h">Analyser, der kun kan laves delvist</h3>
          <ul className="dq__limited">
            {limited.map(({ card, calc }, i) => (
              <li key={i}>
                <strong>{card.headline}</strong>: kun spænd, fordi {calc.missing.join(', ') || 'input'} mangler.
              </li>
            ))}
          </ul>
        </section>
      )}

      {others.length > 0 && !compact && (
        <section>
          <h3 className="dq__h">Øvrige mangler</h3>
          <GapList gaps={others} showDomain />
        </section>
      )}
    </div>
  );
}

/* ---------- Spørgsmål ---------- */

export function QuestionList({ caseFile, onSelect }: { caseFile: CaseFile; onSelect?: (cardId: string) => void }) {
  const [copied, setCopied] = useState(false);
  const fromGaps = caseFile.gaps.filter((g) => g.who === 'Kunden');
  const text = [...caseFile.questions.map((q) => q.text), ...fromGaps.map((g) => `Bed om: ${g.description}`)].map((t, i) => `${i + 1}. ${t}`).join('\n');
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };
  return (
    <div className="ql">
      <ol className="ql__list">
        {caseFile.questions.map((q) => {
          const Icon = DOMAIN_ICON[q.domain];
          return (
            <li key={q.cardId}>
              <span className="ql__text">{q.text}</span>
              <span className="ql__meta">
                <Icon size={12} aria-hidden /> {DOMAIN_LABEL[q.domain]}
                {onSelect && (
                  <button type="button" className="ds-linkbtn" onClick={() => onSelect(q.cardId)}>
                    Vis kort
                  </button>
                )}
              </span>
            </li>
          );
        })}
        {fromGaps.map((g) => (
          <li key={g.field} className="ql__gap">
            <span className="ql__text">Bed om: {g.description}</span>
            <span className="ql__meta">Mangler fra kunden{g.decisive ? ' · afgørende' : ''}</span>
          </li>
        ))}
      </ol>
      <Button size="sm" variant="ghost" icon={copied ? <Check size={14} aria-hidden /> : <Copy size={14} aria-hidden />} onClick={copy}>
        {copied ? 'Kopieret' : 'Kopiér spørgsmål'}
      </Button>
    </div>
  );
}

