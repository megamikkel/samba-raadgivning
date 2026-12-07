// "Se hvorfor": den faglige baggrund for én observation, vist i højre panel i stedet for listen (ingen tredje kolonne).
// Afsnit uden indhold udelades, så intet gentages unødigt (UX_PRINCIPLES P5).

import type { ReactNode } from 'react'
import { calcsForItem, infoForItem, type CaseModel, type ObsItem } from '../../domain/adapter'
import { CONFIDENCE_DA, OUTCOME_DA, STATUS_DA, WHO_DA, conceptLabel } from '../../domain/labels'
import { formatValue, sambaDate } from '../../domain/format'
import type { PipelineItem } from '../../domain/types'
import { MarkerText, SelectBox } from './parts'

function Block({ title, children, testid }: { title: string; children: ReactNode; testid?: string }) {
  return (
    <section className="ra-why-block" data-testid={testid}>
      <h4>{title}</h4>
      {children}
    </section>
  )
}

export function WhyView({ model, item, checked, onToggle, onBack }: { model: CaseModel; item: ObsItem; checked: boolean; onToggle: () => void; onBack: () => void }) {
  const its = item.items
  const p = its[0]
  const c = p.card
  const info = dedupe(its.flatMap((it) => infoForItem(model, it)), (x) => x.id)
  const docs = info.filter((x) => x.rec.status === 'documented' || x.rec.status === 'customer_stated' || x.rec.status === 'assumed' || x.rec.status === 'outdated')
  const missing = dedupe(its.flatMap((it) => it.card.missing_fields).filter((m) => m.field !== 'need.confidence' && m.field !== 'adviser.review'), (m) => m.field)
    .sort((a, b) => Number(b.decisive) - Number(a.decisive))
  const calcs = dedupe(its.flatMap((it) => calcsForItem(model, it)), (x) => x.calc_id)
  const legal = c.legal.map((l) => model.legal[l]).filter(Boolean)
  const qlog = model.fixture.pipeline.quality_log.filter((q) => its.some((it) => it.card.card_id === q.card_id) && q.check !== 'relation')
  const questions = dedupe([c.first_question, ...missing.filter((m) => m.decisive && m.who_can_supply === 'customer').map((m) => `Kan du sende os: ${lower(m.description)}`)].filter(Boolean) as string[], (q) => q)

  return (
    <div className="ra-whyview" data-testid="why-view">
      <button type="button" className="ra-back" onClick={onBack}>‹ Tilbage til opmærksomhedspunkter</button>
      <div className="ra-why-head">
        <h3><MarkerText item={item} />{item.title}</h3>
        <p className="ra-obs">{item.observation}</p>
        <SelectBox item={item} checked={checked} onToggle={onToggle} labelled />
      </div>

      {model.byOutcome && (
        <Block title="Hvorfor denne placering" testid="why-placement">
          <p><b>{OUTCOME_DA[item.outcome].replace(' …', '')}</b>{p.outcome_rank ? ` (nr. ${p.outcome_rank} i motorens forslag)` : ''}. {p.priority_reasons.join(' ')}</p>
          {item.condition && <p>Medtag, hvis: {item.condition.charAt(0).toLowerCase() + item.condition.slice(1)}</p>}
          {item.prepare && <p>{item.prepare}</p>}
          {item.omitReason && <p className="ra-muted">{item.omitReason}</p>}
          <p className="ra-muted">Kundens mødeønske: "{model.meeting.request}" · {c.meeting_request_link.relation === 'direct' ? 'direkte svar på mødeønsket' : 'ikke nævnt i mødeønsket'}.</p>
          {item.dependsOn.length > 0 && <p className="ra-muted">Afhænger af: {item.dependsOn.map((d) => model.cardIndex[d]?.title ?? d).join('; ')}.</p>}
          {item.prerequisiteFor.length > 0 && <p className="ra-muted">Skal afklares før: {item.prerequisiteFor.map((d) => model.cardIndex[d]?.title ?? d).join('; ')}.</p>}
          <p className="ra-muted">Kilderne står under "Kundeoplysninger" og "Kilder og lovgrundlag". Motoren foreslår; du godkender eller ændrer placeringen i listen.</p>
        </Block>
      )}

      <Block title="Faglig begrundelse" testid="why-reason">
        {its.length > 1 ? (
          <ul className="ra-products">
            {its.map((it) => (
              <li key={it.card.card_id}>
                <b>{it.card.headline.replace(/^Forslag:\s*/, '').replace(/\s*\([^()]*\)\s*$/, '')}</b>
                <span>{it.card.why}</span>
                {it.card.conditions?.map((x) => <span key={x} className="ra-muted">Betingelse: {x}</span>)}
              </li>
            ))}
          </ul>
        ) : (
          <>
            {c.significance && <p>{c.significance}</p>}
            <p className="ra-muted">{c.why}</p>
            {c.conditions?.map((x) => <p key={x} className="ra-muted">Betingelse: {x}</p>)}
          </>
        )}
        {!model.byOutcome && p.priority_reasons.length > 0 && (
          <p className="ra-muted">Placeret under "{model.sections.find((s) => s.key === item.section)?.label}": {p.priority_reasons.join(' ')}</p>
        )}
        {item.origin === 'assistant' && <p className="ra-muted">Tilføjet af rådgiveren fra rådgivningsassistenten. Dannet af fagagent og kvalitetsport som de øvrige punkter.</p>}
      </Block>

      {docs.length > 0 && (
        <Block title="Kundeoplysninger" testid="why-docs">
          <dl className="ra-facts">
            {docs.map(({ id, rec }) => (
              <div key={id}>
                <dt>{conceptLabel(rec.concept)}</dt>
                <dd>{formatValue(rec.value, rec.unit)} <span className={`ra-status st-${rec.status}`}>{STATUS_DA[rec.status] ?? rec.status}{rec.status === 'outdated' ? ` (${rec.document_type?.replace('[OPFUNDET] ', '') ?? 'dokument'})` : ''}{rec.document_type && rec.status === 'documented' && !rec.document_type.startsWith('[') ? `, ${rec.document_type}` : ''}</span></dd>
              </div>
            ))}
          </dl>
        </Block>
      )}

      {missing.length > 0 && (
        <Block title="Manglende oplysninger" testid="why-missing">
          <ul className="ra-missing">
            {missing.map((m) => (
              <li key={m.field} className={m.decisive ? 'decisive' : ''}>
                {m.decisive && <span className="ra-gaplabel">Afgørende</span>}
                {m.description} <span className="ra-muted">({WHO_DA[m.who_can_supply] ?? m.who_can_supply})</span>
              </li>
            ))}
          </ul>
        </Block>
      )}

      {calcs.length > 0 && (
        <Block title="Beregninger" testid="why-calcs">
          <ul className="ra-calcs">
            {calcs.map((k) => (
              <li key={k.calc_id}>
                <span>{k.expression || (k.result_status === 'unknown' ? 'Kan ikke beregnes: ' + (k.missing ?? []).join(', ') : formatValue(k.result.value, k.result.unit))}</span>
                <span className="ra-muted">Beregningsmotor {k.engine}{k.formula_ref ? ` · ${k.formula_ref}` : ''}</span>
              </li>
            ))}
          </ul>
        </Block>
      )}

      <Block title="Datakvalitet" testid="why-quality">
        <p>{CONFIDENCE_DA[c.confidence]}.</p>
        {p.data_basis.summary_da && p.data_basis.summary_da !== 'ingen tal' && <p className="ra-muted">Tal i punktet: {p.data_basis.summary_da}.</p>}
        {c.assumptions.length > 0 && <p className="ra-muted">Bygger på antagelser: {c.assumptions.join(', ')} (ikke godkendt af banken).</p>}
        {qlog.map((q, i) => <p key={i} className="ra-muted">Kvalitetskontrol: {q.reason ?? q.action}</p>)}
      </Block>

      <Block title="Kilder og lovgrundlag" testid="why-sources">
        {legal.map((l) => (
          <p key={l.legal_instance_id}>
            {l.rule_id}: {l.action}
            {l.deadline?.last_time ? ` Frist: ${sambaDate(l.deadline.last_time)}.` : ''}
            <span className="ra-muted"> Regelkatalog {l.catalogue_version}.</span>
          </p>
        ))}
        {c.notes_for_adviser && <p className="ra-muted">{c.notes_for_adviser}</p>}
        <p className="ra-muted">Regler: {dedupe(its.flatMap((it) => it.card.rule_versions), (r) => r.rule_set).map((r) => `${r.rule_set} ${r.version}`).join(', ')}.</p>
      </Block>

      {questions.length > 0 && (
        <Block title="Forslag til spørgsmål" testid="why-questions">
          <ul className="ra-questions">{questions.map((q) => <li key={q}>{q}</li>)}</ul>
        </Block>
      )}
    </div>
  )
}

function dedupe<T>(xs: T[], key: (x: T) => string): T[] {
  const seen = new Set<string>()
  return xs.filter((x) => (seen.has(key(x)) ? false : (seen.add(key(x)), true)))
}
function lower(s: string) { return s.charAt(0).toLowerCase() + s.slice(1) }
export type { PipelineItem }
