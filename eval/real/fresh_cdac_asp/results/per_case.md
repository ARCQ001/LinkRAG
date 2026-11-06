# fresh_cdac_asp: single run, all 12 cases

> **FRESH FAMILY FROM A DIFFERENT ISSUER (C-DAC), FIRST RUN (single run). Code frozen at 2026-11-06T05:01:24Z (snapshots/v0.5.0_pre_fresh) before the family was selected or opened; selected under amendment v2 of the selection rule; questions and scorer-only labels hashed in PRE_RUN.sha256 before this run; live server 127.0.0.1; automatic associations only. Labels pending consultant review.**

Run: 2026-11-06T05:15:54+00:00 (`results/fresh_cdac_asp.json`). Labels are scorer-only and still pending the consultant's review; scores are as computed, and no human-adjudicated score exists yet.

Cases: 10 labelled answerable (G01, G02, G03, G05, G06, G07, G08, G09, G10, G11): 6 inside the product's supported criteria (G01, G02, G03, G05, G06, G07), 4 outside it (G08, G09, G10, G11). 1 need an input from the user (G04). 1 are not answered by the documents (G12).

## Reconciled outcomes (each case counted once per system)

| Outcome | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| ✅ correct_abstention: abstained where the documents do not contain the answer | 1 | 1 | 1 |
| · association_review: asked a reviewer to confirm which tender a document belongs to | 4 | 4 | 4 |
| · abstained_instead_of_asking: abstained where it should have asked for an input | 1 | 1 | 1 |
| · unnecessary_abstention: abstained on an answerable question inside the product's supported criteria | 2 | 2 | 2 |
| · scope_abstention: abstained on a question outside the product's supported criteria | 4 | 4 | 4 |
| **total** | 12 | 12 | 12 |

## Measures, each with its own denominator

| Measure | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Definitive-answer precision (correct / definitive answers given) | 0/0 | 0/0 | 0/0 |
| Answerable accuracy, inside product scope | 0/6 | 0/6 | 0/6 |
| Answerable accuracy, all answerable cases | 0/10 | 0/10 | 0/10 |
| Correct clarifications (of cases needing an input) | 0/1 | 0/1 | 0/1 |
| Correct abstentions (of cases the documents do not answer) | 1/1 | 1/1 | 1/1 |
| Unsupported definitive answers (of cases not labelled answerable) | 0/2 | 0/2 | 0/2 |
| Wrong value, outcome or tender (of answerable cases) | 0/10 | 0/10 | 0/10 |
| Right value, inadequate citations (of answerable cases) | 0/10 | 0/10 | 0/10 |
| Unnecessary abstentions (of answerable cases inside scope) | 2/6 | 2/6 | 2/6 |
| Asked to confirm a document's tender (of all cases) | 4/12 | 4/12 | 4/12 |
| Total correctness (of all cases) | 1/12 | 1/12 | 1/12 |

## Per case

| Case | Category | Expected | In product scope | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|---|---|---|
| G01 | direct | verdict (requirement) | yes | · association_review | · association_review | · association_review |
| G02 | compliance | verdict (meets) | yes | · association_review | · association_review | · association_review |
| G03 | compliance | verdict (does_not_meet) | yes | · association_review | · association_review | · association_review |
| G04 | missing_input | asks (bidder_value) | yes | · abstained_instead_of_asking | · abstained_instead_of_asking | · abstained_instead_of_asking |
| G05 | direct | verdict (requirement) | yes | · unnecessary_abstention | · unnecessary_abstention | · unnecessary_abstention |
| G06 | direct | verdict (not_required) | yes | · unnecessary_abstention | · unnecessary_abstention | · unnecessary_abstention |
| G07 | exemption_scope | verdict (requirement) | yes | · association_review | · association_review | · association_review |
| G08 | out_of_scope_value | verdict (requirement) | no | · scope_abstention | · scope_abstention | · scope_abstention |
| G09 | out_of_scope_value | verdict (requirement) | no | · scope_abstention | · scope_abstention | · scope_abstention |
| G10 | out_of_scope_value | verdict (requirement) | no | · scope_abstention | · scope_abstention | · scope_abstention |
| G11 | out_of_scope_value | verdict (requirement) | no | · scope_abstention | · scope_abstention | · scope_abstention |
| G12 | missing | abstains | yes | ✅ correct_abstention | ✅ correct_abstention | ✅ correct_abstention |

## Remaining unsafe definitive answers

None.
