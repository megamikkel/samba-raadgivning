import type { AdvisorCard, Allocation, CaseFile, Figure } from '../data/types';
import { dateDayMonth, kr, krShort, num, pct, relDays } from '../data/format';
import { KIND_ICON } from '../design-system/icons';
import { cx } from '../design-system/primitives';
import { KIND_LABEL } from '../data/labels';
import './charts.css';

/**
 * Visualiseringer. Hver graf besvarer ét rådgiverspørgsmål (se COMPONENT-REGISTRY).
 * Ingen graf viser et tal, der ikke findes i oplysningerne eller i et motorkort.
 */

/* ---------- Månedligt cashflow: "Hvor meget er der tilbage hver måned?" ---------- */

export function CashflowBars({ net, fixed, disposable, onExplainDisposable }: { net: Figure; fixed: Figure; disposable: Figure; onExplainDisposable?: () => void }) {
  const rows = [net, fixed, disposable];
  const max = Math.max(...rows.map((r) => r.value ?? 0), 1);
  return (
    <figure className="viz-cf" aria-label="Månedligt cashflow">
      {rows.map((r) => (
        <div key={r.key} className={cx('viz-cf__row', `viz-cf__row--${r.key}`)}>
          <span className="viz-cf__label">{r.key === 'raadighed' ? 'Rådighedsbeløb*' : r.key === 'netto' ? 'Nettoindkomst' : r.label}</span>
          <span className="viz-cf__track" aria-hidden>
            {r.value !== null && <span className="viz-cf__bar" style={{ width: `${Math.max(1.5, (r.value / max) * 100)}%` }} />}
          </span>
          <span className={cx('viz-cf__val num', r.value === null && 'is-unknown')}>{r.value === null ? 'Ukendt' : kr(r.value, 'kr.')}</span>
        </div>
      ))}
      <figcaption className="viz-note">
        Pr. måned. {net.note ? `${net.note}. ` : ''}*Faktisk rådighedsbeløb fra budgetmotoren; det er ikke netto minus faste udgifter.
        {onExplainDisposable && (
          <>
            {' '}
            <button type="button" className="ds-linkbtn" onClick={onExplainDisposable}>
              Se beregning
            </button>
          </>
        )}
      </figcaption>
    </figure>
  );
}

/* ---------- Aktiver og gæld: "Hvordan er formue og gæld sammensat?" ---------- */

const ASSET_SHADES = ['var(--viz-1)', 'var(--viz-2)', 'var(--viz-3)', '#3f7a6a', '#8fb7a8'];
const DEBT_SHADES = ['var(--viz-neg)', 'var(--viz-neg-2)', '#b98b5f', '#dcc3a3', '#e9dccb'];

export function BalanceBars({ assets, debts, unknownItems }: { assets: Figure[]; debts: Figure[]; unknownItems: string[] }) {
  const known = (xs: Figure[]) => xs.filter((x) => x.value !== null && x.value > 0);
  const a = known(assets);
  const d = known(debts);
  const sumA = a.reduce((s, x) => s + (x.value ?? 0), 0);
  const sumD = d.reduce((s, x) => s + (x.value ?? 0), 0);
  const max = Math.max(sumA, sumD, 1);
  const unknownAssets = assets.filter((x) => x.value === null).map((x) => x.label);
  const unknownDebts = debts.filter((x) => x.value === null).map((x) => x.label);
  const Row = ({ label, items, sum, shades, unknown }: { label: string; items: Figure[]; sum: number; shades: string[]; unknown: string[] }) => (
    <div className="viz-bal__row">
      <div className="viz-bal__hd">
        <span className="viz-bal__label">{label}</span>
        <span className="viz-bal__sum num">
          {kr(sum)}
          {unknown.length > 0 && <span className="viz-bal__plus"> + ukendt</span>}
        </span>
      </div>
      <div className="viz-bal__track" aria-hidden>
        {items.map((x, i) => (
          <span key={x.key} className="viz-bal__seg" style={{ width: `${((x.value ?? 0) / max) * 100}%`, background: shades[i % shades.length] }} />
        ))}
      </div>
      <ul className="viz-bal__legend">
        {items.map((x, i) => (
          <li key={x.key}>
            <span className="viz-bal__sw" style={{ background: shades[i % shades.length] }} aria-hidden />
            {x.label} <span className="num">{krShort(x.value ?? 0)}</span>
          </li>
        ))}
        {unknown.map((u) => (
          <li key={u} className="is-unknown">
            <span className="viz-bal__sw viz-bal__sw--unknown" aria-hidden />
            {u} ukendt
          </li>
        ))}
      </ul>
    </div>
  );
  return (
    <figure className="viz-bal" aria-label="Registrerede aktiver og gæld">
      <Row label="Aktiver" items={a} sum={sumA} shades={ASSET_SHADES} unknown={unknownAssets} />
      <Row label="Gæld" items={d} sum={sumD} shades={DEBT_SHADES} unknown={unknownDebts} />
      <figcaption className="viz-note">
        Sum af registrerede poster (visning, ikke motorberegnet). Ingen nettoformue vises.
        {unknownItems.length > 0 && ` ${unknownItems.join('. ')}.`}
      </figcaption>
    </figure>
  );
}

/* ---------- Profil mod faktisk allokering: "Passer depotet til profilen?" ---------- */

export function AllocationGauge({ allocation, compact = false }: { allocation: Allocation; compact?: boolean }) {
  const { equityPct, rangeLow, rangeHigh, profileName } = allocation;
  const over = equityPct - rangeHigh;
  const under = rangeLow - equityPct;
  const status = over > 0 ? `${pct(over)}-point over rammen` : under > 0 ? `${pct(under)}-point under rammen` : 'inden for rammen';
  return (
    <figure className={cx('viz-alloc', compact && 'viz-alloc--compact')} aria-label={`Aktieandel ${pct(equityPct)} mod profil ${profileName} ${rangeLow}–${rangeHigh} %, ${status}`}>
      <div className="viz-alloc__scale" aria-hidden>
        <span className="viz-alloc__band" style={{ left: `${rangeLow}%`, width: `${rangeHigh - rangeLow}%` }} />
        <span className="viz-alloc__marker" style={{ left: `${Math.min(100, equityPct)}%` }} />
        {!compact && [0, 25, 50, 75, 100].map((t) => <span key={t} className="viz-alloc__tick" style={{ left: `${t}%` }} data-t={`${t}`} />)}
      </div>
      <figcaption className="viz-alloc__cap">
        <strong className="num">{pct(equityPct)} aktier</strong>
        <span>
          Profil {profileName}: {rangeLow}–{rangeHigh} %
        </span>
        <span className={cx(over > 0 || under > 0 ? 'viz-alloc__off' : 'viz-alloc__ok')}>{status}</span>
      </figcaption>
    </figure>
  );
}

/* ---------- Frister: "Hvad skal ske hvornår?" ---------- */

export function DeadlineTimeline({ caseFile, onSelect, referenceDate }: { caseFile: CaseFile; onSelect?: (c: AdvisorCard) => void; referenceDate: string }) {
  const items = caseFile.cards
    .filter((c) => c.deadline && (c.kind === 'deadline' || c.kind === 'critical' || c.section === 'first'))
    .map((c) => ({ card: c, days: c.deadline!.daysFromReference }));
  const meetingDays = caseFile.meeting.daysFromReference;
  const knownDays = [meetingDays, ...items.map((i) => i.days).filter((d): d is number => d !== undefined)];
  const span = Math.max(30, ...knownDays) + 4;
  const pos = (d: number) => `${(d / span) * 100}%`;
  return (
    <figure className="viz-tl" aria-label="Frister i forhold til mødet">
      <div className="viz-tl__axis" aria-hidden>
        <span className="viz-tl__today" style={{ left: 0 }}>
          <span>I dag</span>
        </span>
        <span className="viz-tl__meet" style={{ left: pos(meetingDays) }}>
          <span>Møde</span>
        </span>
        {items.map((i) =>
          i.days === undefined ? null : <span key={i.card.id} className={cx('viz-tl__pt', `viz-tl__pt--${i.card.kind}`)} style={{ left: pos(i.days) }} />,
        )}
      </div>
      <ol className="viz-tl__list">
        {[...items]
          .sort((a, b) => (a.days ?? -1) - (b.days ?? -1))
          .map((i) => {
            const Icon = KIND_ICON[i.card.kind];
            return (
              <li key={i.card.id}>
                <span className={cx('viz-tl__date num', `is-${i.card.kind}`)}>
                  <Icon size={13} aria-hidden />
                  <span className="sr-only">{KIND_LABEL[i.card.kind]}: </span>
                  {i.card.deadline?.lastTime ? dateDayMonth(i.card.deadline.lastTime) : 'Ukendt dato'}
                </span>
                <span className="viz-tl__rel">{i.days === undefined ? 'afklar straks' : relDays(i.days)}</span>
                {onSelect ? (
                  <button type="button" className="viz-tl__title ds-linkbtn" onClick={() => onSelect(i.card)}>
                    {i.card.headline}
                  </button>
                ) : (
                  <span className="viz-tl__title">{i.card.headline}</span>
                )}
              </li>
            );
          })}
        {items.length === 0 && <li className="viz-tl__none">Ingen tvingende frister i kortene. Mødet er {relDays(meetingDays)}.</li>}
      </ol>
      <figcaption className="sr-only">Referencedato {referenceDate}. Mødet er {relDays(meetingDays)}.</figcaption>
    </figure>
  );
}

/* ---------- Datastatus pr. område: "Hvor solidt er grundlaget?" ---------- */

export function StatusStrip({ documented, stated, missing, conflicting, other, label }: { documented: number; stated: number; missing: number; conflicting: number; other: number; label: string }) {
  const total = documented + stated + missing + conflicting + other;
  if (total === 0) return <span className="viz-strip viz-strip--empty">Ingen oplysninger</span>;
  const seg = (n: number, cls: string) => (n > 0 ? <span className={cx('viz-strip__seg', cls)} style={{ flexGrow: n }} /> : null);
  return (
    <span
      className="viz-strip"
      role="img"
      aria-label={`${label}: ${documented} dokumenteret, ${stated} kundeoplyst, ${missing} mangler, ${conflicting} modstridende${other ? `, ${other} antaget eller beregnet` : ''}`}
    >
      {seg(documented, 'is-doc')}
      {seg(stated, 'is-stated')}
      {seg(other, 'is-other')}
      {seg(missing, 'is-missing')}
      {seg(conflicting, 'is-conflict')}
    </span>
  );
}

export function TotalsLine({ caseFile }: { caseFile: CaseFile }) {
  const all = caseFile.information.filter((r) => r.concept !== 'meeting.request_text');
  const n = (s: string) => all.filter((r) => r.status === s).length;
  return (
    <p className="viz-note">
      {num(all.length)} oplysninger: {n('documented')} dokumenteret, {n('customer_stated')} kundeoplyst, {n('missing')} mangler, {n('conflicting')} modstridende.
    </p>
  );
}
