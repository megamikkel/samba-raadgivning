import type { CaseSummary } from '../data/types';
import { repository, REFERENCE_DATE } from '../data/repository';
import { dateShort } from '../data/format';
import { cx } from '../design-system/primitives';
import './chooser.css';

export type Direction = 'a' | 'b' | 'c';

export const DIRECTIONS: { id: Direction; name: string; short: string; idea: string; ia: string; nav: string; priority: string; flow: string; best: string }[] = [
  {
    id: 'a',
    name: 'A · Advisor Command Center',
    short: 'Kommandocentral',
    idea: 'Et tæt arbejdsredskab: alle punkter i én scanbar liste, den valgte post forklaret til højre.',
    ia: 'Tre kolonner: møder, punkter, detalje. Økonomi, datagrundlag og spørgsmål som visninger.',
    nav: 'Liste og detalje. Tastatur (j/k, 1–4, x), filtre pr. type og søgning.',
    priority: 'Sektionsgrupper, typeikon i fast kolonne, frist og belæg som kolonner.',
    flow: 'Rådgiveren scanner, filtrerer og arbejder sig ned gennem listen.',
    best: 'Erfarne rådgivere med mange møder og behov for hastighed.',
  },
  {
    id: 'b',
    name: 'B · Mødebriefing',
    short: 'Mødebriefing',
    idea: 'Et kurateret brief i mødets rækkefølge: før mødet, kundens ønske, øvrige emner, spørgsmål.',
    ia: 'Ét dokument med fortegnelse til venstre og kundens nøgletal til højre.',
    nav: 'Læs oppefra og ned. Fortegnelse med status pr. afsnit, n/p springer.',
    priority: 'Placering bærer prioriteten. Kun «Før mødet» er fremhævet.',
    flow: 'Rådgiveren læser og krydser af, som ved et fysisk mødebrief.',
    best: 'Forberedelse lige før mødet og nye rådgivere.',
  },
  {
    id: 'c',
    name: 'C · Kundearbejdsflade',
    short: 'Kundearbejdsflade',
    idea: 'Kundens økonomi som arbejdsflade: områder som fliser med nøgletal, mangler og observationer.',
    ia: 'Husstand og frister til venstre, økonomifliser i midten, valgt områdes kort til højre.',
    nav: 'Vælg område (1–8). Sammenhængende områder fremhæves. Skift mellem økonomi og datastatus.',
    priority: 'Tællere og markeringer pr. område. Fremhævning kun for «Håndtér først».',
    flow: 'Rådgiveren forstår helheden først og dykker derefter ned i områder.',
    best: 'Komplekse kunder med mange områder, der påvirker hinanden.',
  },
];

/** Designvælger: kun til udvikling og demonstration. Ikke en del af produktet. */
export function DevBar({
  route,
  page,
  cases,
  onNavigate,
}: {
  route: { dir: Direction; caseId: string } | null;
  page: string;
  cases: CaseSummary[];
  onNavigate: (hash: string) => void;
}) {
  const caseId = route?.caseId ?? 'TK-04';
  return (
    <header className="devbar" aria-label="Designvælger (kun demo)">
      <a className="skip-link" href="#indhold">
        Spring til indhold
      </a>
      <span className="devbar__label">Designvælger · kun demo</span>
      <nav className="devbar__dirs" aria-label="Designretning">
        {DIRECTIONS.map((d) => (
          <a key={d.id} href={`#${d.id}-${caseId.toLowerCase()}`} className={cx('devbar__dir', route?.dir === d.id && 'is-on')} aria-current={route?.dir === d.id ? 'page' : undefined}>
            <span className="devbar__letter">{d.id.toUpperCase()}</span>
            {d.short}
          </a>
        ))}
      </nav>
      <label className="devbar__case">
        <span>Testkunde</span>
        <select value={caseId} onChange={(e) => onNavigate(`#${route?.dir ?? 'a'}-${e.target.value.toLowerCase()}`)}>
          {cases.map((c) => (
            <option key={c.id} value={c.id}>
              {c.id} · {c.title}
            </option>
          ))}
        </select>
      </label>
      <span className="devbar__spacer" />
      <a href="#oversigt" className={cx('devbar__link', page === 'oversigt' && 'is-on')}>
        Oversigt
      </a>
      <a href="#komponenter" className={cx('devbar__link', page === 'komponenter' && 'is-on')}>
        Komponenter
      </a>
    </header>
  );
}

const SCENARIO: Record<string, string> = {
  'TK-01': 'Ønske om kredit med lavt rådighedsbeløb; lovkrav om kreditvurdering',
  'TK-02': 'Legitimation mangler; fælles hæftelse; flere produktforslag',
  'TK-03': 'Modstridende skattemæssigt hjemsted; husstandsindkomst',
  'TK-04': 'Frist (afdragsfrihed); profilafvigelse; mange observationer',
  'TK-05': 'Pension og profil 100 % aktier; få punkter',
  'TK-06': 'Kritisk frist om 4 dage; deponering; 7 mangler',
  'TK-07': 'Profilafvigelse og koncentration; flere skattemuligheder',
};

export function Overview({ cases, onNavigate }: { cases: CaseSummary[]; onNavigate: (h: string) => void }) {
  const meta = repository.meta();
  return (
    <div className="ov">
      <div className="ov__in">
        <header className="ov__head">
          <h1>Mødeforberedelse i Samba: tre designretninger</h1>
          <p>
            Samme fiktive testkunder, samme datalag og samme komponentbibliotek. Retningerne adskiller sig i informationsarkitektur, navigation,
            visuel prioritering og arbejdsgang. Vælg en retning og en kunde; skift frit med vælgeren øverst.
          </p>
        </header>
        <div className="ov__dirs">
          {DIRECTIONS.map((d) => (
            <section key={d.id} className="ov__dir" aria-labelledby={`ov-${d.id}`}>
              <h2 id={`ov-${d.id}`}>{d.name}</h2>
              <p className="ov__idea">{d.idea}</p>
              <dl>
                <dt>Informationsarkitektur</dt>
                <dd>{d.ia}</dd>
                <dt>Navigation</dt>
                <dd>{d.nav}</dd>
                <dt>Visuel prioritering</dt>
                <dd>{d.priority}</dd>
                <dt>Arbejdsgang</dt>
                <dd>{d.flow}</dd>
                <dt>Passer bedst til</dt>
                <dd>{d.best}</dd>
              </dl>
              <button type="button" className="ds-btn ds-btn--primary" onClick={() => onNavigate(`#${d.id}-tk-04`)}>
                Åbn retning {d.id.toUpperCase()}
              </button>
            </section>
          ))}
        </div>
        <section className="ov__cases" aria-labelledby="ov-cases">
          <h2 id="ov-cases">Fiktive testkunder</h2>
          <table>
            <thead>
              <tr>
                <th scope="col">Kunde</th>
                <th scope="col">Situation</th>
                <th scope="col">Tester</th>
                <th scope="col">Møde</th>
                <th scope="col">Åbn i</th>
              </tr>
            </thead>
            <tbody>
              {cases.map((c) => (
                <tr key={c.id}>
                  <th scope="row">{c.id}</th>
                  <td>{c.title}</td>
                  <td>{SCENARIO[c.id]}</td>
                  <td className="num">{dateShort(c.meetingDate)}</td>
                  <td className="ov__open">
                    {DIRECTIONS.map((d) => (
                      <a key={d.id} href={`#${d.id}-${c.id.toLowerCase()}`} aria-label={`Åbn ${c.id} i retning ${d.id.toUpperCase()}`}>
                        {d.id.toUpperCase()}
                      </a>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        <footer className="ov__foot">
          <p>
            Kun fiktive testkunder (P-23 og to opfundne). Ingen kreditafgørelse eller anbefaling. Prioriteringsmotoren er ikke bygget: sektionerne er en
            demo-regel, og der vises ingen score eller forretningsværdi. Designvalg og farver er foreløbige; bankens brandmanual er ikke tilgængelig.
          </p>
          <p>
            Datalag bygget {meta.builtAt.replace('T', ' ').slice(0, 16)} fra motor-commit {meta.motorCommit}. Referencedato for frister: {dateShort(REFERENCE_DATE)}.
          </p>
        </footer>
      </div>
    </div>
  );
}
