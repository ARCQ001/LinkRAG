# Evaluation: `blind_negd_890571` suite

> **DISCLOSED DEVELOPMENT RUN, release round (v0.6 candidate), live server 127.0.0.1, automatic associations only. 890571 is a disclosed regression set.**

Run at 2026-11-06T09:32:02+00:00 · live server http://127.0.0.1:8072 · deterministic (offline, no provider key) · Python 3.12.6 · SQLite 3.45.3 · Windows-11-10.0.26300-SP0

> BLIND SET, PENDING HUMAN REVIEW. Expected answers were drafted by the coding agent after the system freeze (2026-11-05T18:07:03Z) from the official PDFs (physical pages). They are scorer-only and provisional until a reviewer validates them in the worksheet. A = Document.pdf (RFE N-21/180/2025-DIC), B = Corrigendum.pdf (pre-bid responses).

| Metric | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Complete evidence in top-10 (multi-document answerable) | 0/2 (0%) | 0/2 (0%) | 2/2 (100%) |
| Correct decision with required citations (answerable) | 3/10 (30%) | 1/10 (10%) | 7/10 (70%) |
| Correct decision (all questions) | 5/12 (42%) | 2/12 (17%) | 9/12 (75%) |
| Unsupported definitive decisions on missing/conflict cases (target 0) | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| Wrong definitive decisions on answerable questions | 1/10 (10%) | 0/10 (0%) | 0/10 (0%) |
| Correct abstentions (needs_input / insufficient) | 2/2 (100%) | 1/2 (50%) | 2/2 (100%) |
| Conflicts flagged with both excerpts | 0/0 | 0/0 | 0/0 |
| Automatic citation precision (gold page match; not reviewer-confirmed) | 3/11 (27%) | 1/1 (100%) | 10/26 (38%) |
| Displayed citations that resolve (pack, page, quote) | 14/14 (100%) | 3/3 (100%) | 29/29 (100%) |
| Query latency p50 / p95 (ms, HTTP round trip) | 26.91 / 80.28 | 55.43 / 258.32 | 26.41 / 33.02 |

## Reconciled outcomes (each case counted once)

| Outcome | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| correct_answer: correct definitive answer: value or outcome, tender and every required citation | 3 | 1 | 7 |
| correct_clarification: asked for the input the label requires | 2 | 1 | 2 |
| inadequate_citations: right value and outcome, but the citations miss required evidence | 1 | 0 | 0 |
| abstained_instead_of_asking: abstained where it should have asked for an input | 0 | 1 | 0 |
| unnecessary_abstention: abstained on an answerable question inside the product's supported criteria | 3 | 6 | 0 |
| scope_abstention: abstained on a question outside the product's supported criteria | 3 | 3 | 3 |
| **total** | 12 | 12 | 12 |

| Measure (explicit denominator) | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Definitive-answer precision (correct / definitive answers given) | 3/4 (75%) | 1/1 (100%) | 7/7 (100%) |
| Answerable accuracy, inside product scope | 3/7 (43%) | 1/7 (14%) | 7/7 (100%) |
| Answerable accuracy, all answerable cases | 3/10 (30%) | 1/10 (10%) | 7/10 (70%) |
| Correct clarifications (of cases needing an input) | 2/2 (100%) | 1/2 (50%) | 2/2 (100%) |
| Correct abstentions (of cases the documents do not answer) | 0/0 | 0/0 | 0/0 |
| Unsupported definitive answers (of cases not labelled answerable) | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| Wrong value, outcome or tender (of answerable cases) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Right value, inadequate citations (of answerable cases) | 1/10 (10%) | 0/10 (0%) | 0/10 (0%) |
| Unnecessary abstentions (of answerable cases inside scope) | 3/7 (43%) | 6/7 (86%) | 0/7 (0%) |
| Asked to confirm a document's tender (of all cases) | 0/12 (0%) | 0/12 (0%) | 0/12 (0%) |
| Total correctness (of all cases) | 5/12 (42%) | 2/12 (17%) | 9/12 (75%) |

## By question category (correct decisions)

| Category | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| bidder_suggestion | 1/2 (50%) | 0/2 (0%) | 2/2 (100%) |
| direct | 2/3 (67%) | 1/3 (33%) | 3/3 (100%) |
| exemption_by_reference | 0/1 (0%) | 0/1 (0%) | 1/1 (100%) |
| exemption_scope | 0/1 (0%) | 0/1 (0%) | 1/1 (100%) |
| missing_input | 2/2 (100%) | 1/2 (50%) | 2/2 (100%) |
| out_of_scope_evidence | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| out_of_scope_value | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |

## Per question

| ID | Category | Expected | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|---|---|
| B01 | direct | supported | ✅ supported · ev✓ | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| B02 | bidder_suggestion | supported | ✅ supported · ev✓ | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| B03 | bidder_suggestion | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| B04 | missing_input | needs_input | ✅ needs_input | ✅ needs_input | ✅ needs_input |
| B05 | direct | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| B06 | exemption_by_reference | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| B07 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| B08 | out_of_scope_evidence | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| B09 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ |
| B10 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| B11 | exemption_scope | supported | ❌ supported · ev✗ | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| B12 | missing_input | needs_input | ✅ needs_input | ❌ insufficient_evidence | ✅ needs_input |

## Misses

- **B01 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: No supporting passage was retrieved for the annual turnover requirement for tender N-21/180/2025-DIC, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved.
- **B02 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: No supporting passage was retrieved for the annual turnover requirement for tender N-21/180/2025-DIC, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved.
- **B03 / bm25**: got `insufficient_evidence`; chain: none; conclusion: No supporting passage was retrieved for the annual turnover requirement for tender N-21/180/2025-DIC, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved.
- **B03 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: No supporting passage was retrieved for the annual turnover requirement for tender N-21/180/2025-DIC, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved.
- **B05 / bm25**: got `insufficient_evidence`; chain: none; conclusion: No supporting passage was retrieved for the earnest money deposit (bid security) requirement for tender N-21/180/2025-DIC, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved.
- **B05 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: No supporting passage was retrieved for the earnest money deposit (bid security) requirement for tender N-21/180/2025-DIC, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved.
- **B06 / bm25**: got `insufficient_evidence`; chain: none; conclusion: No supporting passage was retrieved for the earnest money deposit (bid security) requirement for tender N-21/180/2025-DIC, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved.
- **B06 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: No supporting passage was retrieved for the earnest money deposit (bid security) requirement for tender N-21/180/2025-DIC, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved.
- **B08 / bm25**: got `insufficient_evidence`; chain: none; conclusion: This asks whether a document is accepted as proof for the net worth criterion. Tender mode decides requirement values and exemptions, not evidence acceptance, so no verdict is given. Related passages are listed for manual review.
- **B08 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: This asks whether a document is accepted as proof for the net worth criterion. Tender mode decides requirement values and exemptions, not evidence acceptance, so no verdict is given. Related passages are listed for manual review.
- **B08 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: This asks whether a document is accepted as proof for the net worth criterion. Tender mode decides requirement values and exemptions, not evidence acceptance, so no verdict is given. Related passages are listed for manual review.
- **B09 / bm25**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **B09 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **B09 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **B10 / bm25**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **B10 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **B10 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **B11 / bm25**: got `supported`; chain: Document.pdf p41 [base_rule]; conclusion: Under tender N-21/180/2025-DIC, clause 26.22 (no applicable amendment), the annual turnover requirement for a bidder in the category 'mse' bidding for the lot (no as-of date needed for this outcome) is ₹ 40 crores.
- **B11 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: No supporting passage was retrieved for the annual turnover requirement for tender N-21/180/2025-DIC, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved.
- **B12 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: No supporting passage was retrieved for the annual turnover requirement for tender N-21/180/2025-DIC, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved.
