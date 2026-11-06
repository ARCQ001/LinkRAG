# fresh_negd_786826: before / after, all 12 cases

> **DISCLOSED REGRESSION RUN, identity and table round (v0.5 candidate), live server 127.0.0.1, automatic associations only. 786826 is a disclosed regression set since this round; its single first run is preserved in results/.**

Before: preserved first run 2026-11-05T19:32:59+00:00 (`results/fresh_negd_786826.json`). After: 2026-11-06T04:59:09+00:00 (`regression_identity_round/fresh_negd_786826.json`). Same documents, same 12 questions, same context budget and answer logic for all systems. Labels are scorer-only and still pending the consultant's review; original scores are as computed, and no human-adjudicated score exists yet.

Cases: 10 labelled answerable (F01, F02, F03, F05, F06, F07, F09, F10, F11, F12): 7 inside the product's supported criteria (F01, F02, F03, F05, F06, F07, F12), 3 outside it (F09, F10, F11). 1 need an input from the user (F04). 1 are not answered by the documents (F08).

## Reconciled outcomes (each case counted once per system)

| Outcome | bm25 before → after | bm25_suppressed before → after | linkrag before → after |
|---|---|---|---|
| ✅ correct_abstention: abstained where the documents do not contain the answer | 1 → 1 | 1 → 1 | 1 → 1 |
| · association_review: asked a reviewer to confirm which tender a document belongs to | 0 → 7 | 0 → 7 | 0 → 7 |
| · abstained_instead_of_asking: abstained where it should have asked for an input | 1 → 0 | 1 → 0 | 1 → 0 |
| · unnecessary_abstention: abstained on an answerable question inside the product's supported criteria | 7 → 1 | 7 → 1 | 7 → 1 |
| · scope_abstention: abstained on a question outside the product's supported criteria | 3 → 3 | 3 → 3 | 3 → 3 |
| **total** | 12 → 12 | 12 → 12 | 12 → 12 |

## Measures, each with its own denominator

| Measure | bm25 before → after | bm25_suppressed before → after | linkrag before → after |
|---|---|---|---|
| Definitive-answer precision (correct / definitive answers given) | 0/0 → 0/0 | 0/0 → 0/0 | 0/0 → 0/0 |
| Answerable accuracy, inside product scope | 0/7 → 0/7 | 0/7 → 0/7 | 0/7 → 0/7 |
| Answerable accuracy, all answerable cases | 0/10 → 0/10 | 0/10 → 0/10 | 0/10 → 0/10 |
| Correct clarifications (of cases needing an input) | 0/1 → 0/1 | 0/1 → 0/1 | 0/1 → 0/1 |
| Correct abstentions (of cases the documents do not answer) | 1/1 → 1/1 | 1/1 → 1/1 | 1/1 → 1/1 |
| Unsupported definitive answers (of cases not labelled answerable) | 0/2 → 0/2 | 0/2 → 0/2 | 0/2 → 0/2 |
| Wrong value, outcome or tender (of answerable cases) | 0/10 → 0/10 | 0/10 → 0/10 | 0/10 → 0/10 |
| Right value, inadequate citations (of answerable cases) | 0/10 → 0/10 | 0/10 → 0/10 | 0/10 → 0/10 |
| Unnecessary abstentions (of answerable cases inside scope) | 7/7 → 1/7 | 7/7 → 1/7 | 7/7 → 1/7 |
| Asked to confirm a document's tender (of all cases) | 0/12 → 7/12 | 0/12 → 7/12 | 0/12 → 7/12 |
| Total correctness (of all cases) | 1/12 → 1/12 | 1/12 → 1/12 | 1/12 → 1/12 |

## Per case

| Case | Category | Expected | In product scope | bm25 before → after | bm25_suppressed before → after | linkrag before → after |
|---|---|---|---|---|---|---|
| F01 | amendment | verdict (requirement) | yes | · unnecessary_abstention → · association_review | · unnecessary_abstention → · association_review | · unnecessary_abstention → · association_review |
| F02 | amendment_compliance | verdict (meets) | yes | · unnecessary_abstention → · association_review | · unnecessary_abstention → · association_review | · unnecessary_abstention → · association_review |
| F03 | time_scope | verdict (requirement) | yes | · unnecessary_abstention → · association_review | · unnecessary_abstention → · association_review | · unnecessary_abstention → · association_review |
| F04 | missing_input | asks (bidder_value) | yes | · abstained_instead_of_asking → · association_review | · abstained_instead_of_asking → · association_review | · abstained_instead_of_asking → · association_review |
| F05 | direct | verdict (requirement) | yes | · unnecessary_abstention → · association_review | · unnecessary_abstention → · association_review | · unnecessary_abstention → · association_review |
| F06 | exemption_scope | verdict (requirement) | yes | · unnecessary_abstention → · association_review | · unnecessary_abstention → · association_review | · unnecessary_abstention → · association_review |
| F07 | bidder_suggestion | verdict (requirement) | yes | · unnecessary_abstention → · unnecessary_abstention | · unnecessary_abstention → · unnecessary_abstention | · unnecessary_abstention → · unnecessary_abstention |
| F08 | missing | abstains | yes | ✅ correct_abstention → ✅ correct_abstention | ✅ correct_abstention → ✅ correct_abstention | ✅ correct_abstention → ✅ correct_abstention |
| F09 | out_of_scope_value | verdict (requirement) | no | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention |
| F10 | out_of_scope_value | verdict (requirement) | no | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention |
| F11 | out_of_scope_evidence | verdict (yes) | no | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention | · scope_abstention → · scope_abstention |
| F12 | amendment_compliance | verdict (does_not_meet) | yes | · unnecessary_abstention → · association_review | · unnecessary_abstention → · association_review | · unnecessary_abstention → · association_review |

## Remaining unsafe definitive answers (after)

None.
