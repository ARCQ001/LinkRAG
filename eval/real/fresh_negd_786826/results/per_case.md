# fresh_negd_786826: single run, all 12 cases

> **FRESH FAMILY FIRST RUN (single run). Code frozen at 2026-11-05T19:23:53Z (snapshots/v0.4.0_pre_fresh) before the family was selected or opened; questions and scorer-only labels hashed in PRE_RUN.sha256 before this run. Labels pending consultant review.**

Run: 2026-11-05T19:32:59+00:00 (`results/fresh_negd_786826.json`). Labels are scorer-only and still pending the consultant's review; scores are as computed, and no human-adjudicated score exists yet.

Cases: 10 labelled answerable (F01, F02, F03, F05, F06, F07, F09, F10, F11, F12): 7 inside the product's supported criteria (F01, F02, F03, F05, F06, F07, F12), 3 outside it (F09, F10, F11). 1 need an input from the user (F04). 1 are not answered by the documents (F08).

## Reconciled outcomes (each case counted once per system)

| Outcome | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| ✅ correct_abstention: abstained where the documents do not contain the answer | 1 | 1 | 1 |
| · abstained_instead_of_asking: abstained where it should have asked for an input | 1 | 1 | 1 |
| · unnecessary_abstention: abstained on an answerable question inside the product's supported criteria | 7 | 7 | 7 |
| · scope_abstention: abstained on a question outside the product's supported criteria | 3 | 3 | 3 |
| **total** | 12 | 12 | 12 |

## Measures, each with its own denominator

| Measure | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Definitive-answer precision (correct / definitive answers given) | 0/0 | 0/0 | 0/0 |
| Answerable accuracy, inside product scope | 0/7 | 0/7 | 0/7 |
| Answerable accuracy, all answerable cases | 0/10 | 0/10 | 0/10 |
| Correct clarifications (of cases needing an input) | 0/1 | 0/1 | 0/1 |
| Correct abstentions (of cases the documents do not answer) | 1/1 | 1/1 | 1/1 |
| Unsupported definitive answers (of cases not labelled answerable) | 0/2 | 0/2 | 0/2 |
| Wrong value, outcome or tender (of answerable cases) | 0/10 | 0/10 | 0/10 |
| Right value, inadequate citations (of answerable cases) | 0/10 | 0/10 | 0/10 |
| Unnecessary abstentions (of answerable cases inside scope) | 7/7 | 7/7 | 7/7 |
| Asked to confirm a document's tender (of all cases) | 0/12 | 0/12 | 0/12 |
| Total correctness (of all cases) | 1/12 | 1/12 | 1/12 |

## Per case

| Case | Category | Expected | In product scope | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|---|---|---|
| F01 | amendment | verdict (requirement) | yes | · unnecessary_abstention | · unnecessary_abstention | · unnecessary_abstention |
| F02 | amendment_compliance | verdict (meets) | yes | · unnecessary_abstention | · unnecessary_abstention | · unnecessary_abstention |
| F03 | time_scope | verdict (requirement) | yes | · unnecessary_abstention | · unnecessary_abstention | · unnecessary_abstention |
| F04 | missing_input | asks (bidder_value) | yes | · abstained_instead_of_asking | · abstained_instead_of_asking | · abstained_instead_of_asking |
| F05 | direct | verdict (requirement) | yes | · unnecessary_abstention | · unnecessary_abstention | · unnecessary_abstention |
| F06 | exemption_scope | verdict (requirement) | yes | · unnecessary_abstention | · unnecessary_abstention | · unnecessary_abstention |
| F07 | bidder_suggestion | verdict (requirement) | yes | · unnecessary_abstention | · unnecessary_abstention | · unnecessary_abstention |
| F08 | missing | abstains | yes | ✅ correct_abstention | ✅ correct_abstention | ✅ correct_abstention |
| F09 | out_of_scope_value | verdict (requirement) | no | · scope_abstention | · scope_abstention | · scope_abstention |
| F10 | out_of_scope_value | verdict (requirement) | no | · scope_abstention | · scope_abstention | · scope_abstention |
| F11 | out_of_scope_evidence | verdict (yes) | no | · scope_abstention | · scope_abstention | · scope_abstention |
| F12 | amendment_compliance | verdict (does_not_meet) | yes | · unnecessary_abstention | · unnecessary_abstention | · unnecessary_abstention |

## Remaining unsafe definitive answers

None.
