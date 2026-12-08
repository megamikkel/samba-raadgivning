import { useEffect, useMemo, useRef, useState } from 'react';
import { Search } from 'lucide-react';
import type { AdvisorCard, AttentionKind, CaseFile, CaseSummary, Section } from '../../data/types';
import { DOMAIN_LABEL, KIND_LABEL, KIND_ORDER, SECTION_HINT, SECTION_LABEL } from '../../data/labels';
import { dateDayMonth, relDays, weekday } from '../../data/format';
import { REFERENCE_DATE, SOURCE_NOTE } from '../../data/repository';
import { KIND_ICON } from '../../design-system/icons';
import { ConfidenceMark, EmptyState, Kbd, KindTag, ProvenanceTag, Segmented, cx } from '../../design-system/primitives';
import { SidePanel } from '../../design-system/SidePanel';
import { Explanation, ExplanationSubtitle } from '../../components/Explanation';
import { AllocationGauge, BalanceBars, CashflowBars, DeadlineTimeline } from '../../components/charts';
import { DataQualityPanel, MeetingRequest, QuestionList, TaskChecklist, taskSummary } from '../../components/CaseParts';
import { useCaseChoices, useHotkeys } from '../../state/hooks';
import { BasisLine, ChoiceToggle, MeetingAgenda, ProposalNote } from '../../components/Choice';
import type { Choice } from '../../state/hooks';
import './a.css';

type View = 'opm' | 'oko' | 'data' | 'sp' | 'med';
const SECTIONS: Section[] = ['first', 'ranked', 'clarify'];

/**
 * Retning A · Advisor Command Center. Tæt tre-kolonne-arbejdsflade:
 * dagens møder til venstre, alle opmærksomhedspunkter som scanbar liste i
 * midten, og den valgte post med fuld forklaring til højre. Tastaturet er
 * førsteklasses: j/k flytter, 1–5 skifter visning, m tager med, f fravælger.
 */
export function CommandCenter({ caseFile, cases, onOpenCase }: { caseFile: CaseFile; cases: CaseSummary[]; onOpenCase: (id: string) => void }) {
  const [view, setView] = useState<View>('opm');
  const [kinds, setKinds] = useState<Set<AttentionKind>>(new Set());
  const [onlyRequest, setOnlyRequest] = useState(false);
  const [hideExcluded, setHideExcluded] = useState(false);
  const [query, setQuery] = useState('');
  const { choices, decided, byProposal, choose, reset } = useCaseChoices(caseFile);
  const [selectedId, setSelectedId] = useState<string>(caseFile.cards[0]?.id ?? '');
  const [sheetCard, setSheetCard] = useState<AdvisorCard | null>(null);
  const listRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setSelectedId(caseFile.cards[0]?.id ?? '');
    setKinds(new Set());
    setQuery('');
  }, [caseFile.id]);

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    return caseFile.cards.filter(
      (c) =>
        (kinds.size === 0 || kinds.has(c.kind)) &&
        (!onlyRequest || c.relatesToRequest) &&
        (!hideExcluded || choices[c.id] !== 'fra') &&
        (!q || `${c.headline} ${c.finding ?? ''} ${DOMAIN_LABEL[c.domain]}`.toLowerCase().includes(q)),
    );
  }, [caseFile, kinds, onlyRequest, hideExcluded, choices, query]);

  const selected = caseFile.cards.find((c) => c.id === selectedId) ?? visible[0];
  const kindCounts = KIND_ORDER.map((k) => ({ k, n: caseFile.cards.filter((c) => c.kind === k).length })).filter((x) => x.n > 0);

  const move = (d: number) => {
    if (!visible.length) return;
    const i = Math.max(0, visible.findIndex((c) => c.id === selected?.id));
    const next = visible[Math.min(visible.length - 1, Math.max(0, i + d))];
    setSelectedId(next.id);
    listRef.current?.querySelector<HTMLElement>(`[data-row="${CSS.escape(next.id)}"]`)?.focus();
  };

  useHotkeys(
    {
      j: () => move(1),
      k: () => move(-1),
      ArrowDown: (e) => {
        if (view === 'opm') {
          e.preventDefault();
          move(1);
        }
      },
      ArrowUp: (e) => {
        if (view === 'opm') {
          e.preventDefault();
          move(-1);
        }
      },
      m: () => selected && choose(selected.id, 'med'),
      f: () => selected && choose(selected.id, 'fra'),
      '1': () => setView('opm'),
      '2': () => setView('oko'),
      '3': () => setView('data'),
      '4': () => setView('sp'),
      '5': () => setView('med'),
      '/': (e) => {
        e.preventDefault();
        document.getElementById('a-search')?.focus();
      },
    },
    [visible, selected, view, choose],
  );

  const toggleKind = (k: AttentionKind) => {
    const s = new Set(kinds);
    if (s.has(k)) s.delete(k);
    else s.add(k);
    setKinds(s);
  };

  const ts = taskSummary(caseFile.tasks);
  const decisive = caseFile.gaps.filter((g) => g.decisive);
  const conflicts = caseFile.information.filter((r) => r.status === 'conflicting').length;
  const first = caseFile.cards.filter((c) => c.section === 'first');
  const nDecided = caseFile.cards.filter((c) => decided.has(c.id)).length;
  const nMed = caseFile.cards.filter((c) => choices[c.id] === 'med').length;

  return (
    <div className="a">
      <nav className="a__rail" aria-label="Dagens og ugens møder">
        <h2 className="a__railh">Kommende møder</h2>
        <MeetingList cases={cases} activeId={caseFile.id} onOpen={onOpenCase} />
        <div className="a__keys" aria-label="Tastaturgenveje">
          <p>
            <Kbd>j</Kbd>
            <Kbd>k</Kbd> næste/forrige
          </p>
          <p>
            <Kbd>m</Kbd> tag med · <Kbd>f</Kbd> fravælg
          </p>
          <p>
            <Kbd>1</Kbd>–<Kbd>5</Kbd> visning · <Kbd>/</Kbd> søg
          </p>
        </div>
      </nav>

      <section className="a__main" aria-label="Mødeforberedelse">
        <div className="a__status">
          <div className="a__cell a__cell--req">
            <MeetingRequest caseFile={caseFile} size="sm" />
          </div>
          <div className="a__cell">
            <span className="a__cl">Møde</span>
            <span className="a__cv">
              {weekday(caseFile.meeting.date).slice(0, 3)}. {dateDayMonth(caseFile.meeting.date)}
            </span>
            <span className="a__cs">{relDays(caseFile.meeting.daysFromReference)}</span>
          </div>
          <div className="a__cell">
            <span className="a__cl">Med på mødet</span>
            <span className="a__cv num">{nMed}</span>
            <span className="a__cs num">
              {nDecided}/{caseFile.cards.length} taget stilling til
            </span>
            <span className="a__meter" aria-hidden>
              <span style={{ width: `${(nDecided / Math.max(1, caseFile.cards.length)) * 100}%` }} />
            </span>
          </div>
          <div className={cx('a__cell', decisive.length > 0 && 'a__cell--warn')}>
            <span className="a__cl">Datagrundlag</span>
            <span className="a__cv num">
              {ts.delivered}/{ts.relevant} leveret
            </span>
            <span className="a__cs">
              {decisive.length ? `${decisive.length} afgørende mangler` : 'Ingen afgørende mangler'}
              {conflicts > 0 && <span className="a__conf"> · {conflicts} modstrid</span>}
            </span>
          </div>
          <div className={cx('a__cell', first.length > 0 && 'a__cell--first')}>
            <span className="a__cl">Håndtér først</span>
            <span className="a__cv num">{first.length}</span>
            <span className="a__cs">{first.map((c) => KIND_LABEL[c.kind].toLowerCase()).filter((v, i, a) => a.indexOf(v) === i).join(', ') || 'ingen'}</span>
          </div>
        </div>

        <div className="a__toolbar">
          <Segmented<View>
            label="Visning"
            value={view}
            onChange={setView}
            options={[
              { value: 'opm', label: 'Opmærksomhed', count: caseFile.cards.length },
              { value: 'oko', label: 'Økonomi' },
              { value: 'data', label: 'Datagrundlag', count: caseFile.gaps.length },
              { value: 'sp', label: 'Spørgsmål', count: caseFile.questions.length },
              { value: 'med', label: 'Med på mødet', count: nMed },
            ]}
          />
          {view === 'opm' && (
            <label className="a__search">
              <Search size={14} aria-hidden />
              <span className="sr-only">Søg i kort</span>
              <input id="a-search" type="search" placeholder="Søg" value={query} onChange={(e) => setQuery(e.target.value)} />
            </label>
          )}
        </div>

        {view === 'opm' && (
          <div className="a__filters" role="group" aria-label="Filtrér efter type">
            {kindCounts.map(({ k, n }) => {
              const Icon = KIND_ICON[k];
              return (
                <button key={k} type="button" className={cx('a__chip', `a__chip--${k}`)} aria-pressed={kinds.has(k)} onClick={() => toggleKind(k)}>
                  <Icon size={13} aria-hidden />
                  {KIND_LABEL[k]}
                  <span className="num">{n}</span>
                </button>
              );
            })}
            <span className="a__sep" aria-hidden />
            <button type="button" className="a__chip" aria-pressed={onlyRequest} onClick={() => setOnlyRequest(!onlyRequest)}>
              Vedrører mødeønsket
            </button>
            <button type="button" className="a__chip" aria-pressed={hideExcluded} onClick={() => setHideExcluded(!hideExcluded)}>
              Skjul fravalgte
            </button>
          </div>
        )}

        <div className="a__content" ref={listRef}>
          {view === 'opm' && (
            <AttentionTable
              cards={visible}
              selectedId={selected?.id}
              choices={choices}
              onSelect={setSelectedId}
              onChoose={choose}
              onOpen={(c) => setSheetCard(c)}
            />
          )}
          {view === 'oko' && <EconomyView caseFile={caseFile} onCard={(id) => { setSelectedId(id); setView('opm'); }} />}
          {view === 'data' && (
            <div className="a__pad a__cols">
              <div>
                <DataQualityPanel caseFile={caseFile} />
              </div>
              <div>
                <h3 className="a__h3">Opgaver til kunden i Samba</h3>
                <TaskChecklist tasks={caseFile.tasks} />
              </div>
            </div>
          )}
          {view === 'med' && (
            <div className="a__pad a__narrow">
              <MeetingAgenda byProposal={byProposal} cards={caseFile.cards} choices={choices} onReset={reset} onSelect={(id) => { setSelectedId(id); setView('opm'); }} />
            </div>
          )}
          {view === 'sp' && (
            <div className="a__pad a__narrow">
              <QuestionList caseFile={caseFile} onSelect={(id) => { setSelectedId(id); setView('opm'); }} />
            </div>
          )}
        </div>
      </section>

      <aside className="a__detail" aria-label="Valgt punkt">
        {selected ? (
          <DetailPane card={selected} byProposal={byProposal.has(selected.id)} choice={choices[selected.id]} onChoose={(c) => choose(selected.id, c)} allocation={caseFile.financials.allocation} />
        ) : (
          <EmptyState title="Intet valgt">Vælg et punkt i listen.</EmptyState>
        )}
      </aside>

      <SidePanel open={!!sheetCard} onOpenChange={(o) => !o && setSheetCard(null)} title={sheetCard?.headline ?? ''} subtitle={sheetCard && <ExplanationSubtitle card={sheetCard} />}>
        {sheetCard && <Explanation card={sheetCard} />}
      </SidePanel>
    </div>
  );
}

function MeetingList({ cases, activeId, onOpen }: { cases: CaseSummary[]; activeId: string; onOpen: (id: string) => void }) {
  const byDate = [...cases].sort((a, b) => a.meetingDate.localeCompare(b.meetingDate) || a.id.localeCompare(b.id));
  const groups = byDate.reduce<Record<string, CaseSummary[]>>((acc, c) => ((acc[c.meetingDate] ??= []).push(c), acc), {});
  return (
    <div className="a__meetings">
      {Object.entries(groups).map(([date, list]) => (
        <div key={date}>
          <p className="a__mdate">
            {weekday(date)} {dateDayMonth(date)}
          </p>
          <ul>
            {list.map((c) => (
              <li key={c.id}>
                <button type="button" className={cx('a__meet', c.id === activeId && 'is-active')} aria-current={c.id === activeId ? 'true' : undefined} onClick={() => onOpen(c.id)}>
                  <span className="a__mtitle">{c.title}</span>
                  <span className="a__mmeta">
                    {c.id}
                    {c.firstCount > 0 && <span className="a__mbadge a__mbadge--first">{c.firstCount} først</span>}
                    {c.decisiveGapCount > 0 && <span className="a__mbadge">{c.decisiveGapCount} mangler</span>}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}

function AttentionTable({
  cards,
  selectedId,
  choices,
  onSelect,
  onChoose,
  onOpen,
}: {
  cards: AdvisorCard[];
  selectedId?: string;
  choices: Record<string, Choice>;
  onSelect: (id: string) => void;
  onChoose: (id: string, c: Choice) => void;
  onOpen: (c: AdvisorCard) => void;
}) {
  if (cards.length === 0) return <EmptyState title="Ingen punkter matcher filtrene">Fjern et filter for at se flere.</EmptyState>;
  return (
    <div className="a__table" role="grid" aria-label="Opmærksomhedspunkter" aria-rowcount={cards.length}>
      {SECTIONS.map((s) => {
        const rows = cards.filter((c) => c.section === s);
        if (!rows.length) return null;
        return (
          <div key={s} role="rowgroup" className={cx('a__group', `a__group--${s}`)}>
            <div className="a__grouphead" role="row">
              <span role="columnheader" className="a__gtitle">
                {SECTION_LABEL[s]} <span className="num">{rows.length}</span>
              </span>
              <span className="a__ghint">{SECTION_HINT[s]}</span>
            </div>
            {rows.map((c) => (
              <div
                key={c.id}
                role="row"
                tabIndex={c.id === selectedId ? 0 : -1}
                data-row={c.id}
                aria-selected={c.id === selectedId}
                className={cx('a__row', c.id === selectedId && 'is-sel', choices[c.id] === 'fra' && 'is-fra', choices[c.id] === 'med' && 'is-med')}
                onClick={() => onSelect(c.id)}
                onFocus={() => onSelect(c.id)}
                onDoubleClick={() => onOpen(c)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    // Forhindr at Enter også aktiverer luk-knappen i dialogen, der får fokus.
                    e.preventDefault();
                    onOpen(c);
                  }
                }}
              >
                <span role="gridcell" className="a__c-chk">
                  <ChoiceToggle iconOnly choice={choices[c.id]} title={c.product?.name ?? c.headline} onChoose={(v) => onChoose(c.id, v)} />
                </span>
                <span role="gridcell" className="a__c-kind">
                  <KindTag kind={c.kind} emphasis={s === 'first'} compact />
                </span>
                <span role="gridcell" className="a__c-title">
                  <span className="a__rt">{c.product?.name ?? c.headline}</span>
                  <span className="a__rd">
                    {DOMAIN_LABEL[c.domain]}
                    {c.relatesToRequest && <span className="a__req"> · mødeønske</span>}
                  </span>
                </span>
                <span role="gridcell" className={cx('a__c-due num', (c.kind === 'deadline' || c.kind === 'critical') && 'is-hard')}>
                  {c.deadline ? (c.deadline.lastTime ? dateDayMonth(c.deadline.lastTime) : 'Ukendt') : ''}
                </span>
                <span role="gridcell" className="a__c-conf">
                  <ConfidenceMark confidence={c.confidence} />
                </span>
              </div>
            ))}
          </div>
        );
      })}
      <p className="a__foot">
        {SOURCE_NOTE}
      </p>
    </div>
  );
}

function DetailPane({ card, choice, byProposal, onChoose, allocation }: { card: AdvisorCard; choice?: Choice; byProposal?: boolean; onChoose: (c: Choice) => void; allocation: CaseFile['financials']['allocation'] }) {
  return (
    <div className="a__dp" key={card.id}>
      <div className="a__dphead">
        <KindTag kind={card.kind} emphasis />
        <span className="a__dpdom">{DOMAIN_LABEL[card.domain]}</span>
        <span className="a__spacer" />
        <ProvenanceTag provenance={card.provenance} agentLabel={card.agentLabel} />
      </div>
      <h2 className="a__dptitle">{card.product?.name ?? card.headline}</h2>
      {card.finding && <p className="a__dptext">{card.finding}</p>}
      {allocation && allocation.cardId === card.id && <AllocationGauge allocation={allocation} />}
      {card.firstQuestion && (
        <div className="a__dpq">
          <span className="a__cl">Første spørgsmål</span>
          <p>{card.firstQuestion}</p>
        </div>
      )}
      {card.nextStep && (
        <p className="a__dpnext">
          <span className="a__cl">Næste skridt</span> {card.nextStep}
        </p>
      )}
      <BasisLine card={card} />
      <div className="a__dpactions">
        <ChoiceToggle choice={choice} title={card.product?.name ?? card.headline} onChoose={onChoose} />
        {byProposal && <ProposalNote />}
      </div>
      <div className="a__dpwhy">
        <h3 className="a__h3">Se hvorfor</h3>
        <Explanation card={card} />
      </div>
    </div>
  );
}

function EconomyView({ caseFile, onCard }: { caseFile: CaseFile; onCard: (id: string) => void }) {
  const f = caseFile.financials;
  const grouped = useMemo(() => {
    const m = new Map<string, typeof caseFile.information>();
    for (const r of caseFile.information) {
      if (r.concept === 'meeting.request_text') continue;
      const k = DOMAIN_LABEL[r.domain];
      m.set(k, [...(m.get(k) ?? []), r]);
    }
    return [...m.entries()];
  }, [caseFile]);
  return (
    <div className="a__pad a__eco">
      <section className="a__panel">
        <h3 className="a__h3">Månedligt cashflow</h3>
        <CashflowBars net={f.netIncome} fixed={f.fixedCosts} disposable={f.disposable} onExplainDisposable={f.disposable.cardId ? () => onCard(f.disposable.cardId!) : undefined} />
      </section>
      <section className="a__panel">
        <h3 className="a__h3">Registrerede aktiver og gæld</h3>
        <BalanceBars assets={f.assets} debts={f.debts} unknownItems={f.unknownItems} />
      </section>
      {f.allocation && (
        <section className="a__panel">
          <h3 className="a__h3">Aktieandel mod investeringsprofil</h3>
          <AllocationGauge allocation={f.allocation} />
        </section>
      )}
      <section className="a__panel">
        <h3 className="a__h3">Frister</h3>
        <DeadlineTimeline caseFile={caseFile} referenceDate={REFERENCE_DATE} onSelect={(c) => onCard(c.id)} />
      </section>
      <section className="a__panel a__panel--wide">
        <h3 className="a__h3">Alle oplysninger</h3>
        <div className="a__facts">
          {grouped.map(([label, recs]) => (
            <div key={label} className="a__factgroup">
              <h4>{label}</h4>
              <dl>
                {recs.map((r) => (
                  <div key={r.id} className={cx('a__fact', r.status === 'missing' && 'is-missing', r.status === 'conflicting' && 'is-conflict')}>
                    <dt>
                      {r.label}
                      {r.subject !== 'person:kunde' && r.subject !== 'household' && <span className="a__subj"> · {r.subjectLabel}</span>}
                    </dt>
                    <dd className="num">{r.display}</dd>
                  </div>
                ))}
              </dl>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
