import * as Tabs from '@radix-ui/react-tabs';
import type { ReactNode } from 'react';
import type { CaseFile } from '../data/types';
import { dateShort } from '../data/format';
import { EmptyState } from '../design-system/primitives';
import { TaskChecklist, taskSummary } from '../components/CaseParts';
import './shell.css';

/**
 * Neutral efterligning af Samba-sagsbilledet (ARCHITECTURE §13, D-32): sagshoved,
 * sagsfelter og fanerne Beskeder, Opgaver og den nye fane Mødeforberedelse.
 * Ingen bankens logo, navne eller kundenumre.
 */
export function CaseShell({ caseFile, children, tab, onTab }: { caseFile: CaseFile; children: ReactNode; tab: string; onTab: (t: string) => void }) {
  const ts = taskSummary(caseFile.tasks);
  return (
    <div className="shell">
      <header className="shell__case">
        <div className="shell__crumbs">
          <span>Sager</span>
          <span aria-hidden>/</span>
          <span>Testkunde {caseFile.id}</span>
          <span className="shell__fict">Fiktiv testkunde</span>
        </div>
        <div className="shell__row">
          <h1 className="shell__subject" title="Sagens emne (redigerbart i Samba)">
            {caseFile.title}
          </h1>
          <dl className="shell__fields">
            <div>
              <dt>Kunde</dt>
              <dd>Testkunde {caseFile.id}</dd>
            </div>
            <div>
              <dt>Rådgiver</dt>
              <dd>Demo-rådgiver</dd>
            </div>
            <div>
              <dt>Tidsfrist</dt>
              <dd>{dateShort(caseFile.meeting.date)}</dd>
            </div>
            <div>
              <dt>Børn</dt>
              <dd>{caseFile.household.children ?? 'Ukendt'}</dd>
            </div>
          </dl>
        </div>
      </header>
      <Tabs.Root value={tab} onValueChange={onTab} className="shell__tabs">
        <Tabs.List className="shell__tablist" aria-label="Sagens faner">
          <Tabs.Trigger value="beskeder" className="shell__tab">
            Beskeder
          </Tabs.Trigger>
          <Tabs.Trigger value="opgaver" className="shell__tab">
            Opgaver
            <span className="shell__tabcount num">
              {ts.delivered}/{ts.relevant}
            </span>
          </Tabs.Trigger>
          <Tabs.Trigger value="moede" className="shell__tab">
            Mødeforberedelse
          </Tabs.Trigger>
        </Tabs.List>
        <Tabs.Content value="beskeder" className="shell__panel shell__panel--pad">
          <EmptyState title="Ingen beskeder">Beskeder fra Samba er ikke en del af prototypen.</EmptyState>
        </Tabs.Content>
        <Tabs.Content value="opgaver" className="shell__panel shell__panel--pad">
          <div className="shell__tasks">
            <h2>Opgaver til kunden</h2>
            <p className="shell__note">Flueben betyder, at kunden har leveret materialet. Det betyder ikke, at hver oplysning er dokumenteret.</p>
            <TaskChecklist tasks={caseFile.tasks} />
          </div>
        </Tabs.Content>
        <Tabs.Content value="moede" className="shell__panel">
          {children}
        </Tabs.Content>
      </Tabs.Root>
    </div>
  );
}
