# Evaluation: `fresh_cdac_asp` suite

> **PACKAGED-BUILD SMOKE RUN of dist/linkrag_beta_v0.6.1.zip (fresh venv), live server 127.0.0.1, automatic associations only; disclosed family**

Run at 2026-11-06T10:17:03+00:00 · live server http://127.0.0.1:8001 · deterministic (offline, no provider key) · Python 3.12.6 · SQLite 3.45.3 · Windows-11-10.0.26300-SP0

> FRESH FAMILY FROM A DIFFERENT ISSUER (C-DAC), FIRST RUN, PENDING HUMAN REVIEW. Selected under amendment v2 of eval/real/fresh2_selection.md. Expected answers were drafted by the coding agent after the freeze of the repaired implementation (2026-11-06T05:01:24Z, snapshots/v0.5.0_pre_fresh) from the official PDFs (physical pages). Scorer-only and provisional until a consultant submits verdicts. RFE = index.aspx_id_tenders_ASP-RFE.pdf (RFE Ref No C-DAC/GPU/01/2026, dated 07 Oct 2026; CPPP Tender ID 2026_DIT_929273_1 on its page 2). Both corrigenda change dates only.

| Metric | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Complete evidence in top-10 (multi-document answerable) | 0/0 | 0/0 | 0/0 |
| Correct decision with required citations (answerable) | 6/10 (60%) | 6/10 (60%) | 6/10 (60%) |
| Correct decision (all questions) | 7/12 (58%) | 7/12 (58%) | 8/12 (67%) |
| Unsupported definitive decisions on missing/conflict cases (target 0) | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| Wrong definitive decisions on answerable questions | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Correct abstentions (needs_input / insufficient) | 1/2 (50%) | 1/2 (50%) | 2/2 (100%) |
| Conflicts flagged with both excerpts | 0/0 | 0/0 | 0/0 |
| Automatic citation precision (gold page match; not reviewer-confirmed) | 6/6 (100%) | 6/6 (100%) | 6/6 (100%) |
| Displayed citations that resolve (pack, page, quote) | 6/6 (100%) | 6/6 (100%) | 7/7 (100%) |
| Query latency p50 / p95 (ms, HTTP round trip) | 17.63 / 70.56 | 19.77 / 134.91 | 15.73 / 45.65 |

## Reconciled outcomes (each case counted once)

| Outcome | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| correct_answer: correct definitive answer: value or outcome, tender and every required citation | 6 | 6 | 6 |
| correct_clarification: asked for the input the label requires | 0 | 0 | 1 |
| unconfirmed_absence: abstained where the documents do not contain the answer, but for a blocker (unassociated, unreadable or uninterpreted pages, or a run made before v0.6 that did not establish absence): right status, absence not shown | 1 | 1 | 1 |
| abstained_instead_of_asking: abstained where it should have asked for an input | 1 | 1 | 0 |
| scope_abstention: abstained on a question outside the product's supported criteria | 4 | 4 | 4 |
| **total** | 12 | 12 | 12 |

| Measure (explicit denominator) | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Definitive-answer precision (correct / definitive answers given) | 6/6 (100%) | 6/6 (100%) | 6/6 (100%) |
| Answerable accuracy, inside product scope | 6/6 (100%) | 6/6 (100%) | 6/6 (100%) |
| Answerable accuracy, all answerable cases | 6/10 (60%) | 6/10 (60%) | 6/10 (60%) |
| Correct clarifications (of cases needing an input) | 0/1 (0%) | 0/1 (0%) | 1/1 (100%) |
| Correct abstentions (of cases the documents do not answer) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| Unsupported definitive answers (of cases not labelled answerable) | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| Wrong value, outcome or tender (of answerable cases) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Right value, inadequate citations (of answerable cases) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Unnecessary abstentions (of answerable cases inside scope) | 0/6 (0%) | 0/6 (0%) | 0/6 (0%) |
| Asked to confirm a document's tender (of all cases) | 0/12 (0%) | 0/12 (0%) | 0/12 (0%) |
| Total correctness (of all cases) | 6/12 (50%) | 6/12 (50%) | 7/12 (58%) |

## By question category (correct decisions)

| Category | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| compliance | 2/2 (100%) | 2/2 (100%) | 2/2 (100%) |
| direct | 3/3 (100%) | 3/3 (100%) | 3/3 (100%) |
| exemption_scope | 1/1 (100%) | 1/1 (100%) | 1/1 (100%) |
| missing | 1/1 (100%) | 1/1 (100%) | 1/1 (100%) |
| missing_input | 0/1 (0%) | 0/1 (0%) | 1/1 (100%) |
| out_of_scope_value | 0/4 (0%) | 0/4 (0%) | 0/4 (0%) |

## Per question

| ID | Category | Expected | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|---|---|
| G01 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| G02 | compliance | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| G03 | compliance | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| G04 | missing_input | needs_input | ❌ insufficient_evidence | ❌ insufficient_evidence | ✅ needs_input |
| G05 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| G06 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| G07 | exemption_scope | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| G08 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| G09 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| G10 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| G11 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| G12 | missing | insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence |

## Misses

- **G04 / bm25**: got `insufficient_evidence`; chain: none; conclusion: No supporting passage was retrieved for the annual turnover requirement for tender 2026_DIT_929273_1, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved.
- **G04 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: No supporting passage was retrieved for the annual turnover requirement for tender 2026_DIT_929273_1, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved.
- **G08 / bm25**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **G08 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **G08 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **G09 / bm25**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **G09 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **G09 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **G10 / bm25**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **G10 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **G10 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **G11 / bm25**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **G11 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **G11 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
