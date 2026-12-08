// Fiktive testkunder (TK-01–08), bygget af `python -m samba_assistent.byg_frontend`.
import type { CaseFixture, SharedIndex } from './types'
import idx from '../../fixtures/cases/index.json'
import tk01 from '../../fixtures/cases/TK-01.json'
import tk02 from '../../fixtures/cases/TK-02.json'
import tk03 from '../../fixtures/cases/TK-03.json'
import tk04 from '../../fixtures/cases/TK-04.json'
import tk05 from '../../fixtures/cases/TK-05.json'
import tk06 from '../../fixtures/cases/TK-06.json'
import tk07 from '../../fixtures/cases/TK-07.json'
import tk08 from '../../fixtures/cases/TK-08.json'

export const INDEX = idx as unknown as SharedIndex
export const CASES: Record<string, CaseFixture> = Object.fromEntries(
  [tk01, tk02, tk03, tk04, tk05, tk06, tk07, tk08].map((c) => [(c as unknown as CaseFixture).samba.case_id, c as unknown as CaseFixture]),
)
export const CASE_IDS = Object.keys(CASES)
