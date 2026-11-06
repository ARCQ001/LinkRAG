# fresh_cdac_asp: before / after, all 12 cases

> **DISCLOSED DEVELOPMENT RUN, release round (v0.6 candidate), live server 127.0.0.1, automatic associations only. C-DAC is disclosed development data since this round; its first run is preserved in results/.**

Before: preserved first run 2026-11-06T05:15:54+00:00 (`results/fresh_cdac_asp.json`). After: 2026-11-06T09:31:35+00:00 (`regression_release_round/fresh_cdac_asp.json`). Same documents, same 12 questions, same context budget and answer logic for all systems. Labels are scorer-only and still pending the consultant's review; original scores are as computed, and no human-adjudicated score exists yet.

Cases: 10 labelled answerable (G01, G02, G03, G05, G06, G07, G08, G09, G10, G11): 6 inside the product's supported criteria (G01, G02, G03, G05, G06, G07), 4 outside it (G08, G09, G10, G11). 1 need an input from the user (G04). 1 are not answered by the documents (G12).

## Reconciled outcomes (each case counted once per system)

| Outcome | bm25 before → after | bm25_suppressed before → after | linkrag before → after |
|---|---|---|---|
| ✅ correct_answer: correct definitive answer: value or outcome, tender and every required citation | 0 → 6 | 0 → 6 | 0 → 6 |
| ✅ correct_clarification: asked for the input the label requires | 0 → 0 | 0 → 0 | 0 → 1 |
| ✅ correct_abstention: abstained where the documents do not contain the answer, and the absence was confirmed | 0 → 1 | 0 → 1 | 0 → 1 |
| · unconfirmed_absence: abstained where the documents do not contain the answer, but for a blocker (unassociated, unreadable or uninterpreted pages, or a run made before v0.6 that did not establish absence): right status, absence not shown | 1 → 0 | 1 → 0 | 1 → 0 |
| · association_review: asked a reviewer to confirm which tender a document belongs to | 4 → 0 | 4 → 0 | 4 → 0 |
| · abstained_instead_of_asking: abstained where it should have asked for an input | 1 → 1 | 1 → 1 | 1 → 0 |
| · unnecessary_abstention: abstained on an answerable question inside the product's supported criteria | 2 → 0 | 2 → 0 | 2 → 0 |
| · scope_abstention: abstained on a question outside the product's supported criteria | 4 → 4 | 4 → 4 | 4 → 4 |
| **total** | 12 → 12 | 12 → 12 | 12 → 12 |

## Measures, each with its own denominator

| Measure | bm25 before → after | bm25_suppressed before → after | linkrag before → after |
|---|---|---|---|
| Definitive-answer precision (correct / definitive answers given) | 0/0 → 6/6 | 0/0 → 6/6 | 0/0 → 6/6 |
| Answerable accuracy, inside product scope | 0/6 → 6/6 | 0/6 → 6/6 | 0/6 → 6/6 |
| Answerable accuracy, all answerable cases | 0/10 → 6/10 | 0/10 → 6/10 | 0/10 → 6/10 |
| Correct clarifications (of cases needing an input) | 0/1 → 0/1 | 0/1 → 0/1 | 0/1 → 1/1 |
| Correct abstentions (of cases the documents do not answer) | 0/1 → 1/1 | 0/1 → 1/1 | 0/1 → 1/1 |
| Unsupported definitive answers (of cases not labelled answerable) | 0/2 → 0/2 | 0/2 → 0/2 | 0/2 → 0/2 |
| Wrong value, outcome or tender (of answerable cases) | 0/10 → 0/10 | 0/10 → 0/10 | 0/10 → 0/10 |
| Right value, inadequate citations (of answerable cases) | 0/10 → 0/10 | 0/10 → 0/10 | 0/10 → 0/10 |
| Unnecessary abstentions (of answerable cases inside scope) | 2/6 → 0/6 | 2/6 → 0/6 | 2/6 → 0/6 |
| Asked to confirm a document's tender (of all cases) | 4/12 → 0/12 | 4/12 → 0/12 | 4/12 → 0/12 |
| Total correctness (of all cases) | 0/12 → 7/12 | 0/12 → 7/12 | 0/12 → 8/12 |

## Per case

| Case | Category | Expected | In product scope | bm25 before → after | bm25_suppressed before → after | linkrag before → after |
|---|---|---|---|---|---|---|
| G01 | direct | verdict (requirement) | yes | · association_review → ✅ correct_answer | · association_review → ✅ correct_answer | · association_review → ✅ correct_answer |
| G02 | compliance | verdict (meets) | yes | · association_review → ✅ correct_answer | · association_review → ✅ correct_answer | · association_review → ✅ correct_answer |
| G03 | compliance | verdict (does_not_meet) | yes | · association_review → ✅ correct_answer | · association_review → ✅ correct_answer | · association_review → ✅ correct_answer |
| G04 | missing_input | asks (bidder_value) | yes | · abstained_instead_of_asking → · abstained_instead_of_asking | · abstained_instead_of_asking → · abstained_instead_of_asking | · abstained_instead_of_asking → ✅ correct_clarification |
| G05 | direct | verdict (requirement) | yes | · unnecessary_abstention → ✅ correct_answer | · unnecessary_abstention → ✅ correct_answer | · unnecessary_abstention → ✅ correct_answer |
| G06 | direct | verdict (not_required) | yes | · unnecessary_abstention → ✅ correct_answer | · unnecessary_abstention → ✅ correct_answer | · unnecessary_abstention → ✅ correct_answer |
| G07 | exemption_scope | verdict (requirement) | yes | · association_review → ✅ correct_answer | · association_review → ✅ correct_answer | · association_review → ✅ correct_answer |
| G08 | out_of_scope_value | verdict (requirement) | no | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention |
| G09 | out_of_scope_value | verdict (requirement) | no | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention |
| G10 | out_of_scope_value | verdict (requirement) | no | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention |
| G11 | out_of_scope_value | verdict (requirement) | no | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention |
| G12 | missing | abstains | yes | · unconfirmed_absence → ✅ correct_abstention | · unconfirmed_absence → ✅ correct_abstention | · unconfirmed_absence → ✅ correct_abstention |

## Remaining unsafe definitive answers (after)

None.
