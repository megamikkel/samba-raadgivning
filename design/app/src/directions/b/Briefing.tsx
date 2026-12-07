import { useEffect, useMemo, useRef, useState } from 'react';
import { Check } from 'lucide-react';
import type { AdvisorCard as Card, CaseFile, Domain, Gap } from '../../data/types';
import { DOMAIN_LABEL, DOMAIN_ORDER } from '../../data/labels';
import { dateShort, plural, relDays, weekday } from '../../data/format';
import { DOMAIN_ICON } from '../../design-system/icons';
import { Button, KeyFigure, cx } from '../../design-system/primitives';
import { SidePanel } from '../../design-system/SidePanel';
import { AdvisorCard } from '../../components/AdvisorCard';
import { Explanation, ExplanationSubtitle } from '../../components/Explanation';
import { AllocationGauge, DeadlineTimeline } from '../../components/charts';
import { DataQualityPanel, MeetingRequest, QuestionList, TaskChecklist, taskSummary } from '../../components/CaseParts';
import { REFERENCE_DATE, SOURCE_NOTE } from '../../data/repository';
import { useCaseChoices, useHotkeys } from '../../state/hooks';
import { MeetingAgenda } from '../../components/Choice';
import './b.css';

/**
 * Retning B · Mødebriefing. Et kurateret dokument i den rækkefølge, rådgiveren
 * har brug for det: hvad skal ske før mødet, hvad kunden vil tale om, hvilke
 * andre emner er relevante, hvad skal spørges om, og hvad mangler afklaring.
 * Én læseretning, ingen faner. Højre spalte holder kundens nøgletal synlige.
 */
export function Briefing({ caseFile }: { caseFile: CaseFile }) {
  const { choices, decided: reviewed, byProposal, choose, reset } = useCaseChoices(caseFile);
  const [why, setWhy] = useState<Card | null>(null);
  const [dqOpen, setDqOpen] = useState(false);
  const [doneGaps, setDoneGaps] = useState<Set<string>>(new Set());
  const scroller = useRef<HTMLDivElement>(null);
  const [active, setActive] = useState('b-foer');

  useEffect(() => {
    scroller.current?.scrollTo({ top: 0 });
    setDoneGaps(new Set());
  }, [caseFile.id]);

  const first = caseFile.cards.filter((c) => c.section === 'first');
  const request = caseFile.cards.filter((c) => c.section !== 'first' && c.relatesToRequest && c.kind !== 'product');
  const other = caseFile.cards.filter((c) => c.section === 'ranked' && !c.relatesToRequest && c.kind !== 'product');
  const clarify = caseFile.cards.filter((c) => c.section === 'clarify' && !c.relatesToRequest && c.kind !== 'product');
  const products = caseFile.cards.filter((c) => c.kind === 'product');
  const decisive = caseFile.gaps.filter((g) => g.decisive);

  const byDomain = useMemo(() => {
    const m = new Map<Domain, Card[]>();
    for (const c of other) m.set(c.domain, [...(m.get(c.domain) ?? []), c]);
    return DOMAIN_ORDER.filter((d) => m.has(d)).map((d) => [d, m.get(d)!] as const);
  }, [other]);

  const sections = [
    { id: 'b-foer', label: 'Før mødet', total: first.length + decisive.length, done: first.filter((c) => reviewed.has(c.id)).length + decisive.filter((g) => doneGaps.has(g.field)).length },
    { id: 'b-oenske', label: 'Kundens ønske', total: request.length, done: request.filter((c) => reviewed.has(c.id)).length },
    { id: 'b-emner', label: 'Øvrige emner', total: other.length, done: other.filter((c) => reviewed.has(c.id)).length },
    { id: 'b-sp', label: 'Spørgsmål', total: caseFile.questions.length },
    { id: 'b-afklar', label: 'Kræver afklaring', total: clarify.length, done: clarify.filter((c) => reviewed.has(c.id)).length },
    { id: 'b-prod', label: 'Produktforslag', total: products.length, done: products.filter((c) => reviewed.has(c.id)).length },
  ].filter((s) => s.total > 0 || s.id === 'b-foer');

  useEffect(() => {
    const root = scroller.current;
    if (!root) return;
    const obs = new IntersectionObserver(
      (entries) => {
        const vis = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (vis[0]) setActive(vis[0].target.id);
      },
      { root, rootMargin: '0px 0px -70% 0px' },
    );
    sections.forEach((s) => {
      const el = document.getElementById(s.id);
      if (el) obs.observe(el);
    });
    return () => obs.disconnect();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [caseFile.id, sections.length]);

  const go = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
  const step = (d: number) => {
    const i = sections.findIndex((s) => s.id === active);
    const next = sections[Math.min(sections.length - 1, Math.max(0, i + d))];
    if (next) go(next.id);
  };
  useHotkeys({ n: () => step(1), p: () => step(-1) }, [active, sections.length]);

  const cardProps = (c: Card, emphasis = false) => ({
    card: c,
    onWhy: setWhy,
    choice: choices[c.id],
    byProposal: byProposal.has(c.id),
    onChoose: choose,
    emphasis,
    allocation: caseFile.financials.allocation,
  });

  const ts = taskSummary(caseFile.tasks);
  const f = caseFile.financials;
  const conflicts = caseFile.information.filter((r) => r.status === 'conflicting');
  const summary = [
    first.length ? `${plural(first.length, 'forhold skal', 'forhold skal')} håndteres før mødet` : 'Intet skal håndteres før mødet',
    decisive.length ? `${plural(decisive.length, 'afgørende oplysning mangler', 'afgørende oplysninger mangler')}` : 'ingen afgørende oplysninger mangler',
    ...(conflicts.length ? [`${plural(conflicts.length, 'oplysning er', 'oplysninger er')} modstridende (${conflicts.map((c) => c.label.toLowerCase()).join(', ')})`] : []),
    `${plural(request.length + first.filter((c) => c.relatesToRequest).length, 'punkt', 'punkter')} vedrører mødeønsket`,
  ];

  return (
    <div className="b" ref={scroller}>
      <div className="b__wrap">
        <nav className="b__toc" aria-label="Briefingens afsnit">
          <ol>
            {sections.map((s) => (
              <li key={s.id}>
                <button type="button" className={cx('b__tocbtn', active === s.id && 'is-active')} aria-current={active === s.id ? 'location' : undefined} onClick={() => go(s.id)}>
                  <span>{s.label}</span>
                  {s.done !== undefined ? (
                    <span className={cx('b__tocn num', s.done === s.total && s.total > 0 && 'is-done')}>
                      {s.done === s.total && s.total > 0 ? <Check size={12} aria-label="Taget stilling til" /> : `${s.done}/${s.total}`}
                    </span>
                  ) : (
                    <span className="b__tocn num">{s.total}</span>
                  )}
                </button>
              </li>
            ))}
          </ol>
          <p className="b__tochint">
            <kbd className="ds-kbd">n</kbd> <kbd className="ds-kbd">p</kbd> næste/forrige afsnit
          </p>
        </nav>

        <article className="b__doc">
          <header className="b__head">
            <p className="b__eyebrow">
              Mødebrief · {weekday(caseFile.meeting.date)} {dateShort(caseFile.meeting.date)} · {relDays(caseFile.meeting.daysFromReference)}
            </p>
            <MeetingRequest caseFile={caseFile} size="lg" />
            <p className="b__summary">{summary.join('. ')}.</p>
          </header>

          <section id="b-foer" className="b__sec" aria-labelledby="b-foer-h">
            <h2 id="b-foer-h" className="b__h2">
              Før mødet
            </h2>
            {first.length === 0 && decisive.length === 0 && <p className="b__calm">Ingen frister, lovkrav eller afgørende mangler kræver handling før mødet.</p>}
            <div className="b__stack">
              {first.map((c) => (
                <AdvisorCard key={c.id} {...cardProps(c, true)} />
              ))}
            </div>
            {decisive.length > 0 && (
              <div className="b__gaps">
                <h3 className="b__h3">Afgørende oplysninger, der mangler</h3>
                <GapChecklist gaps={decisive} done={doneGaps} onToggle={(f) => setDoneGaps((s) => { const n = new Set(s); if (n.has(f)) n.delete(f); else n.add(f); return n; })} />
              </div>
            )}
          </section>

          {request.length > 0 && (
            <section id="b-oenske" className="b__sec" aria-labelledby="b-oenske-h">
              <h2 id="b-oenske-h" className="b__h2">
                Kundens ønske
              </h2>
              <p className="b__lede">Observationer, der knytter sig direkte til det, kunden har bedt om at tale om.</p>
              <div className="b__stack">
                {request.map((c) => (
                  <AdvisorCard key={c.id} {...cardProps(c)} />
                ))}
              </div>
            </section>
          )}

          {other.length > 0 && (
            <section id="b-emner" className="b__sec" aria-labelledby="b-emner-h">
              <h2 id="b-emner-h" className="b__h2">
                Øvrige emner
              </h2>
              <p className="b__lede">Forhold, kunden ikke har nævnt, men som rådgiveren bør kende. Vist kort; fund og spørgsmål ligger under «Se hvorfor» og i spørgsmålslisten.</p>
              {byDomain.map(([d, cards]) => {
                const Icon = DOMAIN_ICON[d];
                return (
                  <div key={d} className="b__domain">
                    <h3 className="b__h3">
                      <Icon size={15} aria-hidden /> {DOMAIN_LABEL[d]}
                    </h3>
                    <div className="b__stack">
                      {cards.map((c) => (
                        <AdvisorCard key={c.id} {...cardProps(c)} headingLevel={4} density="compact" />
                      ))}
                    </div>
                  </div>
                );
              })}
            </section>
          )}

          <section id="b-sp" className="b__sec" aria-labelledby="b-sp-h">
            <h2 id="b-sp-h" className="b__h2">
              Spørgsmål til kunden
            </h2>
            <QuestionList caseFile={caseFile} onSelect={(id) => document.querySelector(`[data-card-id="${CSS.escape(id)}"]`)?.scrollIntoView({ block: 'center' })} />
          </section>

          {clarify.length > 0 && (
            <section id="b-afklar" className="b__sec" aria-labelledby="b-afklar-h">
              <h2 id="b-afklar-h" className="b__h2">
                Kræver afklaring
              </h2>
              <p className="b__lede">Uafklarede, modstridende eller utilstrækkeligt dokumenterede forhold. De er ikke mindre vigtige, men kan ikke konkluderes endnu.</p>
              <div className="b__stack">
                {clarify.map((c) => (
                  <AdvisorCard key={c.id} {...cardProps(c)} />
                ))}
              </div>
            </section>
          )}

          {products.length > 0 && (
            <section id="b-prod" className="b__sec" aria-labelledby="b-prod-h">
              <h2 id="b-prod-h" className="b__h2">
                Produktforslag
              </h2>
              <p className="b__lede">Bankproduktagentens forslag til kundens behov. Forretningsværdien er ukendt, indtil banken leverer økonomidata, og indgår ikke i rækkefølgen.</p>
              <div className="b__grid2">
                {products.map((c) => (
                  <AdvisorCard key={c.id} {...cardProps(c)} density="compact" />
                ))}
              </div>
            </section>
          )}

          <p className="b__end">Slut på briefingen. {SOURCE_NOTE}</p>
        </article>

        <aside className="b__aside" aria-label="Kunden kort">
          <div className="b__asidein">
            <MeetingAgenda byProposal={byProposal} compact cards={caseFile.cards} choices={choices} onReset={reset} onSelect={(id) => document.querySelector(`[data-card-id="${CSS.escape(id)}"]`)?.scrollIntoView({ block: 'center' })} />
            <section className="b__box">
              <h2 className="b__boxh">Kunden</h2>
              <ul className="b__people">
                {caseFile.persons.map((p) => (
                  <li key={p.label}>
                    <strong>{p.label}</strong>
                    {[p.age && `${p.age} år`, p.civilStatus, p.employment].filter(Boolean).join(' · ')}
                  </li>
                ))}
              </ul>
              <p className="b__hh">
                {[caseFile.household.tenure, caseFile.household.children !== undefined && `${caseFile.household.children} ${caseFile.household.children === 1 ? 'barn' : 'børn'} hjemme`, caseFile.household.profile && `Profil ${caseFile.household.profile}`]
                  .filter(Boolean)
                  .join(' · ')}
              </p>
            </section>
            <section className="b__box b__figs">
              <KeyFigure figure={f.netIncome} size="sm" />
              <KeyFigure figure={f.disposable} size="sm" onExplain={f.disposable.cardId ? () => setWhy(caseFile.cards.find((c) => c.id === f.disposable.cardId) ?? null) : undefined} />
              {f.pensionTotal.value !== null && <KeyFigure figure={f.pensionTotal} size="sm" />}
              {f.allocation && <AllocationGauge allocation={f.allocation} compact />}
            </section>
            <section className="b__box">
              <h2 className="b__boxh">Frister</h2>
              <DeadlineTimeline caseFile={caseFile} referenceDate={REFERENCE_DATE} onSelect={(c) => document.querySelector(`[data-card-id="${CSS.escape(c.id)}"]`)?.scrollIntoView({ block: 'center' })} />
            </section>
            <section className="b__box">
              <h2 className="b__boxh">
                Materiale fra kunden{' '}
                <span className="num b__muted">
                  {ts.delivered}/{ts.relevant}
                </span>
              </h2>
              <TaskChecklist tasks={caseFile.tasks} compact />
              <Button size="sm" variant="ghost" onClick={() => setDqOpen(true)}>
                Se datagrundlag
              </Button>
            </section>
          </div>
        </aside>
      </div>

      <SidePanel open={!!why} onOpenChange={(o) => !o && setWhy(null)} title={why?.headline ?? ''} subtitle={why && <ExplanationSubtitle card={why} />}>
        {why && <Explanation card={why} />}
      </SidePanel>
      <SidePanel open={dqOpen} onOpenChange={setDqOpen} title="Datagrundlag" width={640}>
        <DataQualityPanel caseFile={caseFile} />
      </SidePanel>
    </div>
  );
}

function GapChecklist({ gaps, done, onToggle }: { gaps: Gap[]; done: Set<string>; onToggle: (field: string) => void }) {
  const byWho = gaps.reduce<Record<string, Gap[]>>((a, g) => ((a[g.who] ??= []).push(g), a), {});
  const verb: Record<string, string> = { Kunden: 'Bed kunden om', Banken: 'Indhent internt', Tredjepart: 'Indhent fra tredjepart' };
  return (
    <div className="b__gapgroups">
      {Object.entries(byWho).map(([who, list]) => (
        <div key={who}>
          <p className="b__who">{verb[who] ?? who}</p>
          <ul className="b__gaplist">
            {list.map((g) => (
              <li key={g.field}>
                <label className={cx('b__gapitem', done.has(g.field) && 'is-done')}>
                  <input type="checkbox" checked={done.has(g.field)} onChange={() => onToggle(g.field)} />
                  <span>
                    {g.description}
                    {g.affects.length > 0 && <span className="b__affects"> Påvirker: {g.affects.join(', ')}.</span>}
                  </span>
                </label>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}
