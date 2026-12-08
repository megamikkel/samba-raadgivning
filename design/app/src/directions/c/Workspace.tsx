import { useEffect, useMemo, useState } from 'react';
import { Link2 } from 'lucide-react';
import type { AdvisorCard as Card, AttentionKind, CaseFile, Domain, InfoRecord } from '../../data/types';
import { DOMAIN_LABEL, DOMAIN_ORDER, KIND_LABEL, KIND_ORDER } from '../../data/labels';
import { plural } from '../../data/format';
import { DOMAIN_ICON, KIND_ICON } from '../../design-system/icons';
import { EmptyState, InfoStatusMark, Segmented, cx } from '../../design-system/primitives';
import { SidePanel } from '../../design-system/SidePanel';
import { AdvisorCard } from '../../components/AdvisorCard';
import { Explanation, ExplanationSubtitle } from '../../components/Explanation';
import { AllocationGauge, BalanceBars, CashflowBars, DeadlineTimeline, StatusStrip } from '../../components/charts';
import { DataQualityPanel, MeetingRequest, MeetingWhen, TaskChecklist, taskSummary } from '../../components/CaseParts';
import { REFERENCE_DATE } from '../../data/repository';
import { sectionThenDisplayOrder } from '../../data/adapter';
import { useCaseChoices, useHotkeys } from '../../state/hooks';
import { MeetingAgenda } from '../../components/Choice';
import './c.css';

/** Oplysninger, der vises på et områdes flise, i prioriteret rækkefølge (visningsvalg). */
const TILE_CONCEPTS: Record<Domain, string[]> = {
  kunde: ['kyc.id_document', 'kyc.tax_residence', 'person.civil_status', 'household.children_at_home'],
  budget: [],
  bolig: ['housing.tenure', 'housing.property_type', 'housing.agreed_price', 'housing.mortgage.rate_type', 'housing.mortgage.rate', 'housing.mortgage.interest_only_end_date', 'housing.purchase_agreement.deposit', 'budget.housing_costs_new_monthly'],
  opsparing: ['savings.balance', 'savings.balance_own_bank', 'external.deposits', 'savings.customer_reserve', 'savings.child_savings_deposits_total'],
  investering: ['investment.profile.name', 'investment.custody_value_own_bank', 'external.custody_value', 'investment.ask.market_value', 'investment.suitability.last_updated'],
  pension: ['pension.total_value', 'pension.contribution_yearly', 'pension.employer_contribution_yearly', 'pension.planned_retirement_age', 'pension.agreement_count'],
  gaeld: [],
  skat: ['tax.personal_income_yearly', 'tax.net_capital_income', 'tax.share_income_ytd', 'tax.municipality_rate', 'gift.planned'],
};

type Mode = 'oekonomi' | 'datastatus';

/**
 * Retning C · Kundearbejdsflade. Kundens økonomi er arbejdsfladen: hvert område
 * er en flise med nøgletal, datastatus og de observationer, der hører til.
 * Vælg et område, og panelet til højre viser dets kort; forbindelser mellem
 * områder (kort, hvis belæg ligger i flere områder) fremhæves.
 */
export function Workspace({ caseFile }: { caseFile: CaseFile }) {
  const [domain, setDomain] = useState<Domain | 'alle'>('alle');
  const [mode, setMode] = useState<Mode>('oekonomi');
  const [why, setWhy] = useState<Card | null>(null);
  const [dqOpen, setDqOpen] = useState(false);
  const { choices, byProposal, choose, reset } = useCaseChoices(caseFile);
  const [hideExcluded, setHideExcluded] = useState(false);

  useEffect(() => setDomain('alle'), [caseFile.id]);

  const domains = DOMAIN_ORDER.filter(
    (d) => caseFile.cards.some((c) => c.domain === d) || caseFile.information.some((r) => r.domain === d && r.concept !== 'meeting.request_text') || d === 'budget',
  );
  const cardsFor = (d: Domain) => caseFile.cards.filter((c) => c.domain === d);
  const selectedCards = (domain === 'alle' ? caseFile.cards : caseFile.cards.filter((c) => c.domain === domain || c.linkedDomains.includes(domain))).slice().sort(sectionThenDisplayOrder);
  const shownCards = hideExcluded ? selectedCards.filter((c) => choices[c.id] !== 'fra') : selectedCards;
  const linked = useMemo(() => {
    if (domain === 'alle') return new Set<Domain>();
    const s = new Set<Domain>();
    for (const c of caseFile.cards) {
      if (c.domain === domain) c.linkedDomains.forEach((d) => s.add(d));
      if (c.linkedDomains.includes(domain)) s.add(c.domain);
    }
    s.delete(domain);
    return s;
  }, [caseFile, domain]);

  useHotkeys(
    {
      Escape: () => setDomain('alle'),
      ...Object.fromEntries(domains.map((d, i) => [String(i + 1), () => setDomain(d)])),
      '0': () => setDomain('alle'),
    },
    [domains.join()],
  );

  const ts = taskSummary(caseFile.tasks);
  const decisive = caseFile.gaps.filter((g) => g.decisive);
  const first = caseFile.cards.filter((c) => c.section === 'first');
  const conflicts = caseFile.information.filter((r) => r.status === 'conflicting').length;

  return (
    <div className="c">
      <header className="c__bar">
        <div className="c__req">
          <MeetingRequest caseFile={caseFile} size="sm" />
        </div>
        <div className="c__barcell">
          <span className="c__l">Møde</span>
          <MeetingWhen caseFile={caseFile} />
        </div>
        <div className={cx('c__barcell', first.length > 0 && 'c__barcell--first')}>
          <span className="c__l">Håndtér først</span>
          <span className="c__v">{first.length ? plural(first.length, 'forhold', 'forhold') : 'Ingen'}</span>
        </div>
        <div className={cx('c__barcell', decisive.length > 0 && 'c__barcell--warn')}>
          <span className="c__l">Datagrundlag</span>
          <button type="button" className="ds-linkbtn c__v" onClick={() => setDqOpen(true)}>
            {decisive.length ? `${plural(decisive.length, 'afgørende mangel', 'afgørende mangler')}` : `${ts.delivered}/${ts.relevant} opgaver leveret`}
          </button>
          {conflicts > 0 && <span className="c__conf">{plural(conflicts, 'modstridende oplysning', 'modstridende oplysninger')}</span>}
        </div>
        <Segmented<Mode>
          label="Fliseindhold"
          size="sm"
          value={mode}
          onChange={setMode}
          options={[
            { value: 'oekonomi', label: 'Økonomi' },
            { value: 'datastatus', label: 'Datastatus' },
          ]}
        />
      </header>

      <div className="c__body">
        <aside className="c__left" aria-label="Med på mødet, husstand og materiale" tabIndex={0}>
          <MeetingAgenda byProposal={byProposal} compact cards={caseFile.cards} choices={choices} onReset={reset} onSelect={(id) => { setDomain('alle'); setTimeout(() => document.querySelector(`.c__obs [data-card-id="${CSS.escape(id)}"]`)?.scrollIntoView({ block: 'center' }), 0); }} />
          <section className="c__box">
            <h2 className="c__h">Husstanden</h2>
            <ul className="c__people">
              {caseFile.persons.map((p) => (
                <li key={p.label}>
                  <span className="c__avatar" aria-hidden>
                    {p.label === 'Kunden' ? 'K' : p.label.slice(-1)}
                  </span>
                  <span>
                    <strong>{p.label}</strong>
                    <span className="c__pmeta">{[p.age && `${p.age} år`, p.civilStatus, p.employment].filter(Boolean).join(' · ')}</span>
                  </span>
                </li>
              ))}
            </ul>
            <p className="c__hh">
              {[caseFile.household.tenure, caseFile.household.children !== undefined && `${caseFile.household.children} ${caseFile.household.children === 1 ? 'barn' : 'børn'}`, caseFile.household.profile && `Profil ${caseFile.household.profile}`].filter(Boolean).join(' · ')}
            </p>
          </section>
          <section className="c__box">
            <h2 className="c__h">Frister</h2>
            <DeadlineTimeline caseFile={caseFile} referenceDate={REFERENCE_DATE} onSelect={(c) => setWhy(c)} />
          </section>
          <section className="c__box">
            <h2 className="c__h">
              Opgaver til kunden{' '}
              <span className="num c__muted">
                {ts.delivered}/{ts.relevant}
              </span>
            </h2>
            <TaskChecklist tasks={caseFile.tasks} compact />
          </section>
        </aside>

        <section className="c__map" aria-label="Kundens økonomi efter område">
          <div className="c__maphead">
            <h2 className="c__h2">Kundens økonomi</h2>
            <button type="button" className={cx('c__all', domain === 'alle' && 'is-on')} aria-pressed={domain === 'alle'} onClick={() => setDomain('alle')}>
              Alle områder · {caseFile.cards.length} punkter
            </button>
          </div>
          <div className="c__tiles">
            {domains.map((d, i) => (
              <Tile
                key={d}
                index={i + 1}
                domain={d}
                caseFile={caseFile}
                cards={cardsFor(d)}
                mode={mode}
                selected={domain === d}
                linked={linked.has(d)}
                onSelect={() => setDomain(domain === d ? 'alle' : d)}
              />
            ))}
          </div>
        </section>

        <section className="c__obs" aria-label="Observationer" aria-live="polite">
          <div className="c__obshead">
            <h2 className="c__h2">{domain === 'alle' ? 'Alle observationer' : DOMAIN_LABEL[domain]}</h2>
            <span className="c__muted">{plural(shownCards.length, 'punkt', 'punkter')}</span>
            <button type="button" className="c__hide" aria-pressed={hideExcluded} onClick={() => setHideExcluded((h) => !h)}>
              Skjul fravalgte
            </button>
          </div>
          {domain !== 'alle' && linked.size > 0 && (
            <p className="c__linked">
              <Link2 size={13} aria-hidden /> Hænger sammen med {[...linked].map((d) => DOMAIN_LABEL[d].toLowerCase()).join(', ')}
            </p>
          )}
          <div className="c__obslist">
            {shownCards.length === 0 ? (
              <EmptyState title="Ingen observationer på området">Agenterne har ikke fundet noget at gøre opmærksom på her. Det betyder ikke, at området er fuldt belyst; se datastatus.</EmptyState>
            ) : (
              shownCards.map((c) => (
                <div key={c.id} className="c__obsitem">
                  {domain !== 'alle' && c.domain !== domain && <p className="c__via">Fra {DOMAIN_LABEL[c.domain].toLowerCase()}, bygger på oplysninger herfra</p>}
                  <AdvisorCard card={c} variant="visual" onWhy={setWhy} choice={choices[c.id]} byProposal={byProposal.has(c.id)} onChoose={choose} emphasis={c.section === 'first'} allocation={caseFile.financials.allocation} />
                  {c.linkedDomains.length > 0 && (
                    <p className="c__links">
                      Påvirker også:{' '}
                      {c.linkedDomains.map((d) => (
                        <button key={d} type="button" className="ds-linkbtn" onClick={() => setDomain(d)}>
                          {DOMAIN_LABEL[d]}
                        </button>
                      ))}
                    </p>
                  )}
                </div>
              ))
            )}
          </div>
        </section>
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

function Tile({
  index,
  domain,
  caseFile,
  cards,
  mode,
  selected,
  linked,
  onSelect,
}: {
  index: number;
  domain: Domain;
  caseFile: CaseFile;
  cards: Card[];
  mode: Mode;
  selected: boolean;
  linked: boolean;
  onSelect: () => void;
}) {
  const Icon = DOMAIN_ICON[domain];
  const q = caseFile.quality.find((x) => x.domain === domain)!;
  const f = caseFile.financials;
  const counts = KIND_ORDER.map((k) => [k, cards.filter((c) => c.kind === k).length] as [AttentionKind, number]).filter(([, n]) => n > 0);
  const firstHere = cards.some((c) => c.section === 'first');
  const records: InfoRecord[] = TILE_CONCEPTS[domain]
    .flatMap((concept) => caseFile.information.filter((r) => r.concept === concept))
    .slice(0, 4);
  const gapsHere = [...q.decisiveGaps, ...q.otherGaps];

  return (
    <button
      type="button"
      className={cx('tile', `tile--${domain}`, selected && 'is-sel', linked && 'is-linked', firstHere && 'is-first')}
      aria-pressed={selected}
      onClick={onSelect}
      aria-keyshortcuts={String(index)}
    >
      <span className="tile__head">
        <Icon size={16} aria-hidden />
        <span className="tile__title">{DOMAIN_LABEL[domain]}</span>
        {linked && (
          <span className="tile__link">
            <Link2 size={12} aria-hidden /> forbundet
          </span>
        )}
        <span className="tile__counts">
          {counts.map(([k, n]) => {
            const KI = KIND_ICON[k];
            return (
              <span key={k} className={cx('tile__count', `is-${k}`)} title={`${n} ${KIND_LABEL[k].toLowerCase()}`}>
                <KI size={12} aria-hidden />
                <span className="num">{n}</span>
                <span className="sr-only"> {KIND_LABEL[k].toLowerCase()}</span>
              </span>
            );
          })}
        </span>
      </span>

      {mode === 'oekonomi' ? (
        <span className="tile__body">
          {domain === 'budget' && <CashflowBars net={f.netIncome} fixed={f.fixedCosts} disposable={f.disposable} />}
          {domain === 'gaeld' && (f.debts.length ? <BalanceBars assets={f.assets} debts={f.debts} unknownItems={[]} /> : <span className="tile__none">Ingen registreret gæld</span>)}
          {domain === 'investering' && f.allocation && <AllocationGauge allocation={f.allocation} compact />}
          {records.length > 0 && (
            <span className="tile__facts">
              {records.map((r) => (
                <span key={r.id} className="tile__fact">
                  <span className="tile__fl">
                    {r.label}
                    {r.subject.startsWith('person:') && r.subject !== 'person:kunde' && ` (${r.subjectLabel})`}
                    {r.subject.startsWith('property:') && ` (${r.subjectLabel.toLowerCase()})`}
                  </span>
                  <span className={cx('tile__fv num', r.status === 'missing' && 'is-missing', r.status === 'conflicting' && 'is-conflict')}>{r.display}</span>
                </span>
              ))}
            </span>
          )}
          {records.length === 0 && domain !== 'budget' && domain !== 'gaeld' && !(domain === 'investering' && f.allocation) && <span className="tile__none">Ingen nøgletal registreret</span>}
        </span>
      ) : (
        <span className="tile__body tile__body--dq">
          <StatusStrip label={DOMAIN_LABEL[domain]} documented={q.documented} stated={q.stated} missing={q.missing} conflicting={q.conflicting} other={q.other} />
          <span className="tile__dqline">
            <InfoStatusMark status="documented" withLabel={false} /> {q.documented} dok. · <InfoStatusMark status="customer_stated" withLabel={false} /> {q.stated} oplyst
            {q.missing > 0 && (
              <>
                {' '}· <InfoStatusMark status="missing" withLabel={false} /> {q.missing} mangler
              </>
            )}
            {q.conflicting > 0 && (
              <>
                {' '}· <InfoStatusMark status="conflicting" withLabel={false} /> {q.conflicting} modstrid
              </>
            )}
          </span>
          {gapsHere.slice(0, 3).map((g) => (
            <span key={g.field} className={cx('tile__gap', g.decisive && 'is-decisive')}>
              {g.decisive ? 'Afgørende: ' : ''}
              {g.description}
            </span>
          ))}
          {gapsHere.length > 3 && <span className="tile__none">+{gapsHere.length - 3} flere</span>}
        </span>
      )}

      {mode === 'oekonomi' && q.decisiveGaps.length > 0 && (
        <span className="tile__warn">
          {plural(q.decisiveGaps.length, 'afgørende mangel', 'afgørende mangler')}
        </span>
      )}
    </button>
  );
}

/* Til komponentoversigten */
export { Tile as WorkspaceTile };
