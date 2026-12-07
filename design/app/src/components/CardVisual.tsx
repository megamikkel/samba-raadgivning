import type { AdvisorCard, Allocation, InfoRecord } from '../data/types';
import { INFO_STATUS_LABEL } from '../data/labels';
import { tidyExpression } from '../data/format';
import { cx } from '../design-system/primitives';
import { AllocationGauge } from './charts';
import './cardvisual.css';

/**
 * Infografik på kortet. Viser KUN tal, som allerede står i kortets egne
 * beregninger (motor/agent) – intet udregnes eller opfindes i frontenden.
 * Rækkefølge: profilmåler → fratræknings-bjælke (A − B = C, kontrolleret) →
 * beregnet resultat. Kan intet vises ærligt, returneres null.
 */

const nfmt = new Intl.NumberFormat('da-DK', { maximumFractionDigits: 0 });

interface Term {
  label?: string;
  value: number;
  record?: InfoRecord;
}

function parseDk(s: string): number | null {
  if (!/^\d{1,3}(\.\d{3})*$|^\d+$/.test(s)) return null;
  return Number(s.replace(/\./g, ''));
}

function clean(expr: string): string {
  return expr.split(' · Kilder')[0].trim();
}

/** "Frit depot 2.700 − ASK 1.700 = 1.000 af afkast 10.000" → termer, kun hvis regnestykket går op. */
export function parseSubtraction(expr: string, evidence: InfoRecord[] = [], engine = '') {
  const e = clean(expr);
  const m = e.match(/^(.*?)=\s*(\d[\d.]*)(.*)$/);
  if (!m) return null;
  const left = m[1].trim();
  const result = parseDk(m[2]);
  if (result === null || /[×*/()%;]|min|max/i.test(left)) return null;
  const parts = left.split(' − ');
  if (parts.length < 2) return null;
  const terms: Term[] = [];
  for (const p of parts) {
    const tm = p.trim().match(/^([^\d]*?)\s*(\d[\d.]*)\s*$/);
    if (!tm) return null;
    const v = parseDk(tm[2]);
    if (v === null) return null;
    const record = evidence.find((r) => typeof r.value === 'number' && Math.round(r.value) === v);
    terms.push({ label: tm[1].trim() || record?.label, value: v, record });
  }
  // Motorens navn kan selv navngive leddene, fx "demo: deponering − opsparing".
  const names = engine.replace(/^[^:]*:\s*/, '').split(' − ');
  if (names.length === terms.length && names.every((n) => /^[a-zæøå ]+$/i.test(n.trim())))
    terms.forEach((t, i) => (t.label ||= names[i].trim().replace(/^./, (ch) => ch.toUpperCase())));
  const check = terms[0].value - terms.slice(1).reduce((a, t) => a + t.value, 0);
  if (check !== result || terms[0].value <= 0) return null;
  const tail = m[3].trim();
  const unit = /kr/.test(tail) ? 'kr.' : '';
  return { terms, result, unit, tail: tail.replace(/^kr\.?\s*/, '') };
}

/** Resultatet efter sidste "=", når det er et rent tal. */
export function parseResult(expr: string): { value: string; rest: string } | null {
  const e = clean(expr);
  const m = e.match(/=\s*(\d[\d.]*(?:,\d+)?)\s*([^=]*)$/);
  // Datoer (2026-12-11) og årstal er ikke beløb: vis dem ikke som et stort tal.
  if (!m || /^-\d/.test(m[2])) return null;
  return { value: tidyExpression(m[1]), rest: m[2].trim() };
}

export function CardVisual({ card, allocation }: { card: AdvisorCard; allocation?: Allocation }) {
  if (allocation && allocation.cardId === card.id) return <AllocationGauge allocation={allocation} compact />;
  const calcs = card.calcs.filter((c) => c.status === 'calculated');
  for (const c of calcs) {
    const sub = parseSubtraction(c.expression, card.evidence, c.engine);
    if (sub) return <SubtractionBar {...sub} />;
  }
  const first = calcs.find((c) => parseResult(c.expression));
  if (first) {
    const r = parseResult(first.expression)!;
    return (
      <figure className="cv cv--result">
        <span className="cv__eyebrow">Beregnet</span>
        <span className="cv__big num">{r.value}</span>
        <figcaption className="cv__expr">{tidyExpression(clean(first.expression))}</figcaption>
      </figure>
    );
  }
  return null;
}

function SubtractionBar({ terms, result, unit, tail }: { terms: Term[]; result: number; unit: string; tail: string }) {
  const total = terms[0].value;
  const pct = (v: number) => `${(v / total) * 100}%`;
  const fmt = (v: number) => `${nfmt.format(v)}${unit ? ' ' + unit : ''}`;
  const label = (t: Term, fallback: string) => t.label || fallback;
  const status = (t: Term) => (t.record ? INFO_STATUS_LABEL[t.record.status].toLowerCase() : undefined);
  return (
    <figure className="cv cv--sub" aria-label={`Beregning: ${terms.map((t) => fmt(t.value)).join(' minus ')} giver ${fmt(result)}`}>
      <div className="cv__bar" aria-hidden>
        {terms.slice(1).map((t, i) => (
          <span key={i} className={cx('cv__seg cv__seg--out', i % 2 === 1 && 'is-alt')} style={{ width: pct(t.value) }} />
        ))}
        <span className="cv__seg cv__seg--res" style={{ width: pct(result) }} />
      </div>
      <figcaption className="cv__legend">
        <span className="cv__li cv__li--from">
          <span className="cv__lv num">{fmt(terms[0].value)}</span>
          <span className="cv__ll">
            {label(terms[0], 'Udgangspunkt')}
            {status(terms[0]) && <span className="cv__ls"> · {status(terms[0])}</span>}
          </span>
        </span>
        {terms.slice(1).map((t, i) => (
          <span key={i} className={cx('cv__li cv__li--out', i % 2 === 1 && 'is-alt')}>
            <span className="cv__sw" aria-hidden />
            <span className="cv__lv num">− {fmt(t.value)}</span>
            <span className="cv__ll">
              {label(t, 'Fratrukket')}
              {status(t) && <span className="cv__ls"> · {status(t)}</span>}
            </span>
          </span>
        ))}
        <span className="cv__li cv__li--res">
          <span className="cv__sw" aria-hidden />
          <span className="cv__lv num">= {fmt(result)}</span>
          <span className="cv__ll">Forskel{tail && !tail.startsWith('(') ? ` ${tail}` : ''}</span>
          {tail.startsWith('(') && <span className="cv__ls cv__note">{tail}</span>}
        </span>
      </figcaption>
    </figure>
  );
}
