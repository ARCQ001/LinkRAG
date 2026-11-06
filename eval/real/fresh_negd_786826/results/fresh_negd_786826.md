# Evaluation: `fresh_negd_786826` suite

> **FRESH FAMILY FIRST RUN (single run). Code frozen at 2026-11-05T19:23:53Z (snapshots/v0.4.0_pre_fresh) before the family was selected or opened; questions and scorer-only labels hashed in PRE_RUN.sha256 before this run. Labels pending consultant review.**

Run at 2026-11-05T19:32:59+00:00 · in-process TestClient, fresh temporary database · deterministic (offline, no provider key) · Python 3.12.6 · SQLite 3.45.3 · Windows-11-10.0.26300-SP0

> FRESH FAMILY, FIRST RUN, PENDING HUMAN REVIEW. Expected answers were drafted by the coding agent after the system freeze (2026-11-05T19:23:53Z, snapshots/v0.4.0_pre_fresh) from the official PDFs (physical pages). They are scorer-only and provisional until a consultant submits verdicts. RFE = RFE_consulting_agencies_21.12.2023-1.pdf; C2 = Corrigendum/Addendum-2 (dated 15 January 2024 on its scanned cover page; pre-bid responses and Annexures C1(A)-C1(D)).

| Metric | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Complete evidence in top-10 (multi-document answerable) | 3/4 (75%) | 0/4 (0%) | 3/4 (75%) |
| Correct decision with required citations (answerable) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Correct decision (all questions) | 1/12 (8%) | 1/12 (8%) | 1/12 (8%) |
| Unsupported definitive decisions on missing/conflict cases (target 0) | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| Wrong definitive decisions on answerable questions | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Correct abstentions (needs_input / insufficient) | 1/2 (50%) | 1/2 (50%) | 1/2 (50%) |
| Conflicts flagged with both excerpts | 0/0 | 0/0 | 0/0 |
| Automatic citation precision (gold page match; not reviewer-confirmed) | 0/0 | 0/0 | 0/0 |
| Displayed citations that resolve (pack, page, quote) | 0/0 | 0/0 | 0/0 |
| Query latency p50 / p95 (ms, HTTP round trip) | 22.6 / 73.66 | 23.8 / 162.98 | 22.86 / 26.67 |

## By question category (correct decisions)

| Category | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| amendment | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| amendment_compliance | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| bidder_suggestion | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| direct | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| exemption_scope | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| missing | 1/1 (100%) | 1/1 (100%) | 1/1 (100%) |
| missing_input | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| out_of_scope_evidence | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| out_of_scope_value | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| time_scope | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |

## Per question

| ID | Category | Expected | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|---|---|
| F01 | amendment | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✓ |
| F02 | amendment_compliance | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✓ |
| F03 | time_scope | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ |
| F04 | missing_input | needs_input | ❌ insufficient_evidence | ❌ insufficient_evidence | ❌ insufficient_evidence |
| F05 | direct | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| F06 | exemption_scope | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ |
| F07 | bidder_suggestion | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| F08 | missing | insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence |
| F09 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| F10 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ |
| F11 | out_of_scope_evidence | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| F12 | amendment_compliance | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✓ |

## Misses

- **F01 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F01 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F01 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F02 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F02 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F02 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F03 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F03 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F03 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F04 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F04 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F04 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F05 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a earnest money deposit (bid security) requirement for tender 2023_DIT_786826_2.
- **F05 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a earnest money deposit (bid security) requirement for tender 2023_DIT_786826_2.
- **F05 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a earnest money deposit (bid security) requirement for tender 2023_DIT_786826_2.
- **F06 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a earnest money deposit (bid security) requirement for tender 2023_DIT_786826_2.
- **F06 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a earnest money deposit (bid security) requirement for tender 2023_DIT_786826_2.
- **F06 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a earnest money deposit (bid security) requirement for tender 2023_DIT_786826_2.
- **F07 / bm25**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **F07 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **F07 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **F09 / bm25**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **F09 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **F09 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **F10 / bm25**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **F10 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **F10 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **F11 / bm25**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **F11 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **F11 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **F12 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F12 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
- **F12 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2023_DIT_786826_2.
