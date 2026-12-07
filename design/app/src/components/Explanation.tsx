import type { AdvisorCard } from '../data/types';
import { AGENT_LABEL, DOMAIN_LABEL, PROVENANCE_DESCRIPTION, PROVENANCE_LABEL, SECTION_LABEL, VERIFICATION_LABEL } from '../data/labels';
import { dateShort, relDays, tidyExpression } from '../data/format';
import { ConfidenceMark, Disclosure, InfoStatusMark, KindTag, ProvenanceTag } from '../design-system/primitives';
import './explanation.css';

/**
 * "Se hvorfor": niveau 4 for ét kort. Rækkefølgen svarer på rådgiverens
 * spørgsmål i den orden, de typisk stilles: hvorfor står det her, hvad bygger
 * det på, hvor sikkert er det, hvad mangler, og hvor kommer det fra.
 */
export function Explanation({ card }: { card: AdvisorCard }) {
  return (
    <div className="xp">
      <section className="xp__sec" aria-labelledby={`${card.id}-why`}>
        <h3 id={`${card.id}-why`}>Hvorfor vises det</h3>
        <ul className="xp__reasons">
          {card.reasons.slice(0, 3).map((r, i) => (
            <li key={i}>{r}</li>
          ))}
        </ul>
        {card.significance && !card.reasons.includes(card.significance) && <p className="xp__p">{card.significance}</p>}
      </section>

      {card.deadline && (
        <section className="xp__sec">
          <h3>Frist</h3>
          <dl className="xp__dl">
            <dt>Seneste tidspunkt</dt>
            <dd>
              {card.deadline.lastTime ? (
                <>
                  {dateShort(card.deadline.lastTime)} ({relDays(card.deadline.daysFromReference ?? 0)})
                </>
              ) : (
                <strong>Ukendt: startdatoen er ikke dokumenteret</strong>
              )}
            </dd>
            {card.deadline.basis && (
              <>
                <dt>Grundlag</dt>
                <dd>{card.deadline.basis}</dd>
              </>
            )}
          </dl>
        </section>
      )}

      {card.calcs.length > 0 && (
        <section className="xp__sec">
          <h3>Beregning</h3>
          {card.calcs.map((c, i) => (
            <div key={i} className="xp__calc">
              <p className="xp__expr num">{tidyExpression(c.expression)}</p>
              <p className="xp__calcmeta">
                <span>{c.engine}</span>
                {c.formulaRef && <span>{c.formulaRef}</span>}
                <span className={c.status === 'calculated' ? '' : 'xp__warn'}>
                  {c.status === 'calculated' ? 'Beregnet' : c.status === 'interval_only' ? 'Kun spænd: input mangler' : c.status}
                </span>
                {c.parameters.length > 0 && <span>Parametre: {c.parameters.join(', ')}</span>}
              </p>
              {c.missing.length > 0 && <p className="xp__calcmiss">Mangler til beregningen: {c.missing.join(', ')}</p>}
            </div>
          ))}
        </section>
      )}

      {(card.evidence.length > 0 || card.unresolvedEvidence.length > 0) && (
        <section className="xp__sec">
          <h3>Datagrundlag</h3>
          <table className="xp__table">
            <thead>
              <tr>
                <th scope="col">Oplysning</th>
                <th scope="col">Værdi og status</th>
                <th scope="col">Kilde</th>
              </tr>
            </thead>
            <tbody>
              {card.evidence.map((e) => (
                <tr key={e.id}>
                  <td>
                    {e.label}
                    {e.subject !== 'person:kunde' && <span className="xp__subj"> · {e.subjectLabel}</span>}
                  </td>
                  <td className="num">
                    {e.display}
                    <br />
                    <InfoStatusMark status={e.status} />
                  </td>
                  <td>
                    {e.sourceLabel}
                    {e.receivedAt && <span className="xp__date"> · {dateShort(e.receivedAt)}</span>}
                    {e.invented && <span className="xp__inv"> · opfundet testværdi</span>}
                  </td>
                </tr>
              ))}
              {card.unresolvedEvidence.map((id) => (
                <tr key={id}>
                  <td colSpan={3} className="xp__unres">
                    Henvisning {id} (beregningspost eller oplysning uden for testkundens fil)
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      {card.assumptions.length > 0 && (
        <section className="xp__sec">
          <h3>Antagelser</h3>
          <ul className="xp__list">
            {card.assumptions.map((a, i) => (
              <li key={i}>
                <strong>{a.id}</strong> {a.text} <span className="xp__status">{a.status}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {card.missing.length > 0 && (
        <section className="xp__sec">
          <h3>Mangler for at kunne konkludere</h3>
          <ul className="xp__list">
            {card.missing.map((m, i) => (
              <li key={i}>
                {m.decisive && <strong>Afgørende: </strong>}
                {m.description} <span className="xp__status">Kan leveres af {m.who.toLowerCase()}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {card.product && (
        <section className="xp__sec">
          <h3>Produktforslagets betingelser</h3>
          <ul className="xp__list">
            {card.product.conditions.map((c, i) => (
              <li key={i}>{c}</li>
            ))}
          </ul>
          <p className="xp__note">
            Behovet er {card.product.needPrewritten ? 'forhåndsskrevet i demo-datalaget, fordi fagagenterne endnu ikke afleverer behov' : 'fra agent'}.
            Forretningsværdi: ukendt, indtil banken leverer økonomidata (P-22 §5).
          </p>
        </section>
      )}

      {card.legalBasis.length > 0 && (
        <section className="xp__sec">
          <h3>Lov- og regelgrundlag</h3>
          <p className="xp__p">{card.legalBasis.join(' · ')}</p>
        </section>
      )}

      {card.notes && (
        <section className="xp__sec">
          <h3>Note til rådgiveren</h3>
          <p className="xp__p">{card.notes}</p>
        </section>
      )}

      <section className="xp__sec">
        <h3>Hvorfor står det i «{SECTION_LABEL[card.section]}»</h3>
        {card.rank !== undefined && card.reasons.length > 0 ? (
          <ul className="xp__list">
            {card.reasons.map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        ) : (
          <p className="xp__p">{card.sectionReason}</p>
        )}
        <p className="xp__note">
          {card.rank !== undefined
            ? `Placeret af prioriteringsmotoren (nr. ${card.rank} i sektionen${card.valueClass ? `, kundeværdiklasse ${card.valueClass}` : ''}). Vægtene (A-053) er foreløbige, så scoren vises ikke. Forretningsværdi er ukendt.`
            : 'Sektionen er sat af demo-reglen i datalaget. Der er ingen rådgivningsscore og ingen forretningsværdi.'}
        </p>
      </section>

      <section className="xp__sec xp__sec--meta">
        <h3>Oprindelse og kontrol</h3>
        <dl className="xp__dl">
          <dt>Oprindelse</dt>
          <dd>
            <ProvenanceTag provenance={card.provenance} agentLabel={card.agentLabel} /> {PROVENANCE_DESCRIPTION[card.provenance]}
          </dd>
          <dt>Fagområde</dt>
          <dd>
            {DOMAIN_LABEL[card.domain]} ({AGENT_LABEL[card.sourceAgent] ?? card.sourceAgent})
          </dd>
          <dt>Belæg</dt>
          <dd>
            <ConfidenceMark confidence={card.confidence} />
          </dd>
          {card.verification && (
            <>
              <dt>Blind kontrol</dt>
              <dd>
                {VERIFICATION_LABEL[card.verification.status]} ({dateShort(card.verification.checked)}). {card.verification.note}
              </dd>
            </>
          )}
          {card.ruleVersions.length > 0 && (
            <>
              <dt>Regelversioner</dt>
              <dd>{card.ruleVersions.join(', ')}</dd>
            </>
          )}
        </dl>
        <Disclosure summary={`Vis kortkontrakt (${PROVENANCE_LABEL[card.provenance].toLowerCase()})`}>
          <pre className="xp__raw">{JSON.stringify(card.raw ?? { card_id: card.id, note: 'Ingen rå kortkontrakt: kortet er bygget af datalaget.' }, null, 2)}</pre>
        </Disclosure>
      </section>
    </div>
  );
}

export function ExplanationSubtitle({ card }: { card: AdvisorCard }) {
  return (
    <>
      <KindTag kind={card.kind} emphasis />
      <span className="xp__subdomain">{DOMAIN_LABEL[card.domain]}</span>
      <ConfidenceMark confidence={card.confidence} />
    </>
  );
}
