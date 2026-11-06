# blind_negd_890571: before / after, all 12 cases

> **POST-FIX REGRESSION RUN on a disclosed set. 890571 was opened blind once (first run preserved in results/); its five wrong LinkRAG answers were then reproduced and fixed, so from 2026-11-06 it is a disclosed regression set and this run is not a blind result.**

Before: preserved first run 2026-11-05T18:11:47+00:00 (`results/blind_negd_890571.json`). After: 2026-11-05T19:19:26+00:00 (`regression_post_fix/blind_negd_890571.json`). Same documents, same 12 questions, same context budget and answer logic for all systems. Labels are scorer-only and still pending the consultant's review; original scores are as computed, and no human-adjudicated score exists yet.

Runs made before v0.5 stored only each answer's text: their outcome, value and tender are parsed from it (`scripts/outcomes.py`, `answer_facts`). Citation checks use the stored file and page.

Cases: 10 labelled answerable (B01, B02, B03, B05, B06, B07, B08, B09, B10, B11): 7 inside the product's supported criteria (B01, B02, B03, B05, B06, B07, B11), 3 outside it (B08, B09, B10). 2 need an input from the user (B04, B12). 0 are not answered by the documents (none).

## Reconciled outcomes (each case counted once per system)

| Outcome | bm25 before → after | bm25_suppressed before → after | linkrag before → after |
|---|---|---|---|
| ✅ correct_answer: correct definitive answer: value or outcome, tender and every required citation | 1 → 3 | 1 → 1 | 1 → 7 |
| ✅ correct_clarification: asked for the input the label requires | 0 → 2 | 0 → 1 | 1 → 2 |
| ⚠️ wrong_value: definitive answer with a wrong value, outcome or tender | 0 → 0 | 0 → 0 | 2 → 0 |
| ⚠️ inadequate_citations: right value and outcome, but the citations miss required evidence | 0 → 1 | 0 → 0 | 3 → 0 |
| ⚠️ unsupported_definitive: definitive answer where the label expects a question or an abstention | 1 → 0 | 1 → 0 | 1 → 0 |
| · abstained_instead_of_asking: abstained where it should have asked for an input | 1 → 0 | 1 → 1 | 0 → 0 |
| · unnecessary_abstention: abstained on an answerable question inside the product's supported criteria | 6 → 3 | 6 → 6 | 1 → 0 |
| · scope_abstention: abstained on a question outside the product's supported criteria | 3 → 3 | 3 → 3 | 3 → 3 |
| **total** | 12 → 12 | 12 → 12 | 12 → 12 |

## Measures, each with its own denominator

| Measure | bm25 before → after | bm25_suppressed before → after | linkrag before → after |
|---|---|---|---|
| Definitive-answer precision (correct / definitive answers given) | 1/2 → 3/4 | 1/2 → 1/1 | 1/7 → 7/7 |
| Answerable accuracy, inside product scope | 1/7 → 3/7 | 1/7 → 1/7 | 1/7 → 7/7 |
| Answerable accuracy, all answerable cases | 1/10 → 3/10 | 1/10 → 1/10 | 1/10 → 7/10 |
| Correct clarifications (of cases needing an input) | 0/2 → 2/2 | 0/2 → 1/2 | 1/2 → 2/2 |
| Correct abstentions (of cases the documents do not answer) | 0/0 → 0/0 | 0/0 → 0/0 | 0/0 → 0/0 |
| Unsupported definitive answers (of cases not labelled answerable) | 1/2 → 0/2 | 1/2 → 0/2 | 1/2 → 0/2 |
| Wrong value, outcome or tender (of answerable cases) | 0/10 → 0/10 | 0/10 → 0/10 | 2/10 → 0/10 |
| Right value, inadequate citations (of answerable cases) | 0/10 → 1/10 | 0/10 → 0/10 | 3/10 → 0/10 |
| Unnecessary abstentions (of answerable cases inside scope) | 6/7 → 3/7 | 6/7 → 6/7 | 1/7 → 0/7 |
| Asked to confirm a document's tender (of all cases) | 0/12 → 0/12 | 0/12 → 0/12 | 0/12 → 0/12 |
| Total correctness (of all cases) | 1/12 → 5/12 | 1/12 → 2/12 | 2/12 → 9/12 |

## Per case

| Case | Category | Expected | In product scope | bm25 before → after | bm25_suppressed before → after | linkrag before → after |
|---|---|---|---|---|---|---|
| B01 | direct | verdict (requirement) | yes | · unnecessary_abstention → ✅ correct_answer | · unnecessary_abstention → · unnecessary_abstention | ⚠️ inadequate_citations → ✅ correct_answer |
| B02 | bidder_suggestion | verdict (does_not_meet) | yes | · unnecessary_abstention → ✅ correct_answer | · unnecessary_abstention → · unnecessary_abstention | ⚠️ inadequate_citations → ✅ correct_answer |
| B03 | bidder_suggestion | verdict (requirement) | yes | · unnecessary_abstention → ⚠️ inadequate_citations | · unnecessary_abstention → · unnecessary_abstention | ⚠️ wrong_value → ✅ correct_answer |
| B04 | missing_input | asks (bidder_category) | yes | ⚠️ unsupported_definitive → ✅ correct_clarification | ⚠️ unsupported_definitive → ✅ correct_clarification | ⚠️ unsupported_definitive → ✅ correct_clarification |
| B05 | direct | verdict (requirement) | yes | ✅ correct_answer → · unnecessary_abstention | ✅ correct_answer → · unnecessary_abstention | ✅ correct_answer → ✅ correct_answer |
| B06 | exemption_by_reference | verdict (exempt) | yes | · unnecessary_abstention → · unnecessary_abstention | · unnecessary_abstention → · unnecessary_abstention | ⚠️ wrong_value → ✅ correct_answer |
| B07 | direct | verdict (requirement) | yes | · unnecessary_abstention → ✅ correct_answer | · unnecessary_abstention → ✅ correct_answer | · unnecessary_abstention → ✅ correct_answer |
| B08 | out_of_scope_evidence | verdict (yes) | no | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention |
| B09 | out_of_scope_value | verdict (requirement) | no | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention |
| B10 | out_of_scope_value | verdict (requirement) | no | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention |
| B11 | exemption_scope | verdict (requirement) | yes | · unnecessary_abstention → · unnecessary_abstention | · unnecessary_abstention → · unnecessary_abstention | ⚠️ inadequate_citations → ✅ correct_answer |
| B12 | missing_input | asks (bidder_value) | yes | · abstained_instead_of_asking → ✅ correct_clarification | · abstained_instead_of_asking → · abstained_instead_of_asking | ✅ correct_clarification → ✅ correct_clarification |

## Remaining unsafe definitive answers (after)

- **B03 / bm25: inadequate_citations** (failed checks: citations). Under tender N-21/180/2025-DIC, clause 9.4 (no applicable amendment), the annual turnover requirement for the bidder bidding for the lot (no as-of date needed for this outcome) is ₹40 crores. Cited: Document.pdf p20, Corrigendum.pdf p1, Corrigendum.pdf p1, Corrigendum.pdf p5. Labelled evidence: Document.pdf p12, Corrigendum.pdf p1.
