import { useEffect, useState } from 'react';
import type { AdvisorCard as Card, AttentionKind, CaseFile } from '../data/types';
import { KIND_DESCRIPTION, KIND_ORDER } from '../data/labels';
import { repository, REFERENCE_DATE } from '../data/repository';
import { AdvisorCard } from '../components/AdvisorCard';
import { Explanation, ExplanationSubtitle } from '../components/Explanation';
import { AllocationGauge, BalanceBars, CashflowBars, DeadlineTimeline, StatusStrip } from '../components/charts';
import { DataQualityPanel, GapList, MeetingRequest, QuestionList, TaskChecklist } from '../components/CaseParts';
import { Button, ConfidenceMark, Disclosure, EmptyState, ErrorState, InfoStatusMark, KeyFigure, Kbd, KindTag, ProvenanceTag, Segmented, Skeleton } from '../design-system/primitives';
import { SidePanel } from '../design-system/SidePanel';
import './gallery.css';

/**
 * Komponentbibliotek (i stedet for Storybook i denne fase): alle komponenter
 * med rigtige fiktive data og alle tilstande. Kun til udvikling og demo.
 */
export function ComponentGallery() {
  const [cases, setCases] = useState<CaseFile[]>([]);
  const [why, setWhy] = useState<Card | null>(null);
  const [seg, setSeg] = useState<'a' | 'b'>('a');
  useEffect(() => {
    Promise.all(['TK-01', 'TK-02', 'TK-03', 'TK-04', 'TK-05', 'TK-06', 'TK-07'].map((id) => repository.get(id))).then(setCases);
  }, []);
  if (!cases.length) return <Skeleton />;
  const all = cases.flatMap((c) => c.cards);
  const sample = (k: AttentionKind) => all.find((c) => c.kind === k);
  const tk7 = cases[6];
  const tk6 = cases[5];
  const tk4 = cases[3];

  const swatches = [
    ['--ink', 'Tekst'],
    ['--ink-2', 'Sekundær tekst'],
    ['--muted', 'Metadata'],
    ['--line', 'Linje'],
    ['--canvas', 'Lærred'],
    ['--accent', 'Interaktion (foreløbig)'],
    ['--critical', 'Kritisk'],
    ['--deadline', 'Frist'],
    ['--legal', 'Lovkrav'],
    ['--conflict', 'Modstrid'],
    ['--missing', 'Mangler'],
    ['--risk', 'Økonomisk risiko'],
    ['--opportunity', 'Mulighed'],
    ['--product', 'Produktforslag'],
  ];

  return (
    <div className="gal">
      <div className="gal__in">
        <header>
          <h1>Komponentbibliotek · Samba Rådgivning v0.1</h1>
          <p>Alle komponenter med fiktive testdata. Farver og skrift er foreløbige (ingen brandmanual). Dokumentation: design/COMPONENT-REGISTRY.md.</p>
        </header>

        <section>
          <h2>Farver</h2>
          <div className="gal__sw">
            {swatches.map(([v, l]) => (
              <div key={v}>
                <span style={{ background: `var(${v})` }} />
                <code>{v}</code>
                <small>{l}</small>
              </div>
            ))}
          </div>
        </section>

        <section>
          <h2>Typografi</h2>
          <div className="gal__type">
            <p style={{ fontSize: 'var(--fs-3xl)', fontWeight: 700 }}>28 · Ét nøgletal eller sidetitel</p>
            <p style={{ fontSize: 'var(--fs-2xl)', fontWeight: 600 }}>22 · Sideoverskrift</p>
            <p style={{ fontSize: 'var(--fs-xl)', fontWeight: 600 }}>18 · Sektion og korttitel i detalje</p>
            <p style={{ fontSize: 'var(--fs-lg)' }}>16 · Læsetekst i briefing</p>
            <p style={{ fontSize: 'var(--fs-md)' }}>14 · Brødtekst i arbejdsflade</p>
            <p style={{ fontSize: 'var(--fs-sm)' }}>13 · Labels og tabeller</p>
            <p style={{ fontSize: 'var(--fs-xs)', color: 'var(--muted)' }}>12 · Metadata (aldrig brødtekst)</p>
          </div>
        </section>

        <section>
          <h2>Opmærksomhedsklasser</h2>
          <table className="gal__kinds">
            <tbody>
              {KIND_ORDER.map((k) => (
                <tr key={k}>
                  <td>
                    <KindTag kind={k} />
                  </td>
                  <td>
                    <KindTag kind={k} emphasis />
                  </td>
                  <td>{KIND_DESCRIPTION[k]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section>
          <h2>Oprindelse, belæg og datastatus</h2>
          <div className="gal__row">
            <ProvenanceTag provenance="agent" />
            <ProvenanceTag provenance="motor" />
            <ProvenanceTag provenance="forhaandsskrevet" />
          </div>
          <div className="gal__row">
            <ConfidenceMark confidence="sufficient" />
            <ConfidenceMark confidence="conditional" />
            <ConfidenceMark confidence="unresolved" />
          </div>
          <div className="gal__row">
            <InfoStatusMark status="documented" />
            <InfoStatusMark status="customer_stated" />
            <InfoStatusMark status="missing" />
            <InfoStatusMark status="conflicting" />
            <InfoStatusMark status="assumed" />
            <InfoStatusMark status="calculated" />
          </div>
        </section>

        <section>
          <h2>Kontroller</h2>
          <div className="gal__row">
            <Button variant="primary">Primær</Button>
            <Button>Sekundær</Button>
            <Button variant="ghost">Diskret</Button>
            <Button aria-pressed>Valgt</Button>
            <Segmented label="Eksempel" value={seg} onChange={setSeg} options={[{ value: 'a', label: 'Opmærksomhed', count: 9 }, { value: 'b', label: 'Økonomi' }]} />
            <span>
              <Kbd>j</Kbd> <Kbd>k</Kbd>
            </span>
          </div>
          <Disclosure summary="Fold ud (progressive disclosure)">
            <p>Indhold vises først, når rådgiveren beder om det.</p>
          </Disclosure>
        </section>

        <section>
          <h2>Rådgiverkort: varianter</h2>
          <div className="gal__cards">
            {(['critical', 'deadline', 'legal', 'conflict', 'missing', 'risk', 'opportunity', 'info', 'product'] as AttentionKind[]).map((k) => {
              const c = sample(k);
              if (!c) return null;
              const owner = cases.find((x) => x.cards.includes(c))!;
              return (
                <div key={k}>
                  <p className="gal__lbl">
                    {k} · {owner.id}
                  </p>
                  <AdvisorCard card={c} onWhy={setWhy} emphasis={c.section === 'first'} allocation={owner.financials.allocation} onToggleReviewed={() => undefined} />
                </div>
              );
            })}
            <div>
              <p className="gal__lbl">kompakt · gennemgået</p>
              <AdvisorCard card={tk4.cards[1]} onWhy={setWhy} density="compact" reviewed onToggleReviewed={() => undefined} />
            </div>
          </div>
        </section>

        <section className="gal__two">
          <div>
            <h2>Mødeønske og opgaver</h2>
            <MeetingRequest caseFile={tk6} size="lg" />
            <div style={{ marginTop: 12 }}>
              <TaskChecklist tasks={tk6.tasks} />
            </div>
          </div>
          <div>
            <h2>Nøgletal</h2>
            <div className="gal__figs">
              <KeyFigure figure={tk4.financials.netIncome} />
              <KeyFigure figure={tk4.financials.disposable} />
              <KeyFigure figure={{ ...tk4.financials.netIncome, value: null, status: 'missing', note: 'Ikke registreret' }} />
            </div>
          </div>
        </section>

        <section className="gal__two">
          <div>
            <h2>Cashflow (TK-04)</h2>
            <CashflowBars net={tk4.financials.netIncome} fixed={tk4.financials.fixedCosts} disposable={tk4.financials.disposable} />
          </div>
          <div>
            <h2>Aktiver og gæld (TK-06)</h2>
            <BalanceBars assets={tk6.financials.assets} debts={tk6.financials.debts} unknownItems={tk6.financials.unknownItems} />
          </div>
          <div>
            <h2>Profil mod allokering (TK-07)</h2>
            {tk7.financials.allocation && <AllocationGauge allocation={tk7.financials.allocation} />}
          </div>
          <div>
            <h2>Frister (TK-06)</h2>
            <DeadlineTimeline caseFile={tk6} referenceDate={REFERENCE_DATE} />
          </div>
          <div>
            <h2>Statusstribe</h2>
            <StatusStrip label="Bolig" documented={8} stated={3} missing={4} conflicting={1} other={1} />
          </div>
          <div>
            <h2>Mangler</h2>
            <GapList gaps={tk6.gaps.slice(0, 3)} />
          </div>
        </section>

        <section className="gal__two">
          <div>
            <h2>Datakvalitet (TK-03)</h2>
            <DataQualityPanel caseFile={cases[2]} />
          </div>
          <div>
            <h2>Spørgsmål (TK-07)</h2>
            <QuestionList caseFile={tk7} />
          </div>
        </section>

        <section className="gal__two">
          <div>
            <h2>Tom tilstand</h2>
            <EmptyState title="Ingen forhold kræver handling før mødet">Agenterne har ikke fundet frister, lovkrav eller afgørende mangler.</EmptyState>
          </div>
          <div>
            <h2>Fejltilstand</h2>
            <ErrorState title="Kundens materiale kunne ikke indlæses" detail="Sagen TK-99 findes ikke i datasættet." onRetry={() => undefined} />
          </div>
          <div>
            <h2>Indlæsning</h2>
            <Skeleton lines={4} />
          </div>
        </section>
      </div>
      <SidePanel open={!!why} onOpenChange={(o) => !o && setWhy(null)} title={why?.headline ?? ''} subtitle={why && <ExplanationSubtitle card={why} />}>
        {why && <Explanation card={why} />}
      </SidePanel>
    </div>
  );
}
