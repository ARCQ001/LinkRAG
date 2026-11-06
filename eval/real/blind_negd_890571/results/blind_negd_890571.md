# Evaluation: `blind_negd_890571` suite

Run at 2026-11-05T18:11:47+00:00 · in-process TestClient, fresh temporary database · deterministic (offline, no provider key) · Python 3.12.6 · SQLite 3.45.3 · Windows-11-10.0.26300-SP0

> BLIND SET, PENDING HUMAN REVIEW. Expected answers were drafted by the coding agent after the system freeze (2026-11-05T18:07:03Z) from the official PDFs (physical pages). They are scorer-only and provisional until a reviewer validates them in the worksheet. A = Document.pdf (RFE N-21/180/2025-DIC), B = Corrigendum.pdf (pre-bid responses).

| Metric | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Complete evidence in top-10 (multi-document answerable) | 0/2 (0%) | 0/2 (0%) | 1/2 (50%) |
| Correct decision with required citations (answerable) | 1/10 (10%) | 1/10 (10%) | 1/10 (10%) |
| Correct decision (all questions) | 1/12 (8%) | 1/12 (8%) | 2/12 (17%) |
| Unsupported definitive decisions on missing/conflict cases (target 0) | 1/2 (50%) | 1/2 (50%) | 1/2 (50%) |
| Wrong definitive decisions on answerable questions | 0/10 (0%) | 0/10 (0%) | 5/10 (50%) |
| Correct abstentions (needs_input / insufficient) | 0/2 (0%) | 0/2 (0%) | 1/2 (50%) |
| Conflicts flagged with both excerpts | 0/0 | 0/0 | 0/0 |
| Automatic citation precision (gold page match; not reviewer-confirmed) | 1/1 (100%) | 1/1 (100%) | 2/6 (33%) |
| Displayed citations that resolve (pack, page, quote) | 2/2 (100%) | 2/2 (100%) | 8/8 (100%) |
| Query latency p50 / p95 (ms, HTTP round trip) | 33.13 / 68.63 | 34.23 / 246.48 | 33.73 / 41.27 |

## By question category (correct decisions)

| Category | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| bidder_suggestion | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| direct | 1/3 (33%) | 1/3 (33%) | 1/3 (33%) |
| exemption_by_reference | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| exemption_scope | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| missing_input | 0/2 (0%) | 0/2 (0%) | 1/2 (50%) |
| out_of_scope_evidence | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| out_of_scope_value | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |

## Per question

| ID | Category | Expected | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|---|---|
| B01 | direct | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ❌ supported · ev✗ |
| B02 | bidder_suggestion | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ❌ supported · ev✗ |
| B03 | bidder_suggestion | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ❌ supported · ev✗ |
| B04 | missing_input | needs_input | ❌ supported | ❌ supported | ❌ supported |
| B05 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| B06 | exemption_by_reference | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ❌ supported · ev✓ |
| B07 | direct | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| B08 | out_of_scope_evidence | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| B09 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ |
| B10 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| B11 | exemption_scope | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ❌ supported · ev✗ |
| B12 | missing_input | needs_input | ❌ insufficient_evidence | ❌ insufficient_evidence | ✅ needs_input |

## Misses

- **B01 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender N-21/180/2025-DIC.
- **B01 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender N-21/180/2025-DIC.
- **B01 / linkrag**: got `supported`; chain: Document.pdf p20 [base_rule]; conclusion: Under tender N-21/180/2025-DIC, clause 9.4 (no applicable amendment), the annual turnover requirement for the bidder bidding for the lot (no as-of date needed for this outcome) is ₹40 crores.
- **B02 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender N-21/180/2025-DIC.
- **B02 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender N-21/180/2025-DIC.
- **B02 / linkrag**: got `supported`; chain: Document.pdf p20 [base_rule]; conclusion: No, for the annual turnover criterion only. Under tender N-21/180/2025-DIC, clause 9.4 (no applicable amendment), the requirement for the bidder bidding for the lot (no as-of date needed for this outcome) is ₹40 crores. The stated ₹30 crore does not meet it.
- **B03 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender N-21/180/2025-DIC.
- **B03 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender N-21/180/2025-DIC.
- **B03 / linkrag**: got `supported`; chain: Document.pdf p20 [base_rule]; conclusion: No, for the annual turnover criterion only. Under tender N-21/180/2025-DIC, clause 9.4 (no applicable amendment), the requirement for the bidder bidding for the lot (no as-of date needed for this outcome) is ₹40 crores. The stated ₹25 crore does not meet it.
- **B04 / bm25**: got `supported`; chain: Document.pdf p17 [base_rule]; conclusion: Under tender N-21/180/2025-DIC, clause 7.18.3 (no applicable amendment), the earnest money deposit (bid security) requirement for the bidder bidding for the lot (no as-of date needed for this outcome) is Rs 5,00,000.
- **B04 / bm25_suppressed**: got `supported`; chain: Document.pdf p17 [base_rule]; conclusion: Under tender N-21/180/2025-DIC, clause 7.18.3 (no applicable amendment), the earnest money deposit (bid security) requirement for the bidder bidding for the lot (no as-of date needed for this outcome) is Rs 5,00,000.
- **B04 / linkrag**: got `supported`; chain: Document.pdf p17 [base_rule]; conclusion: Under tender N-21/180/2025-DIC, clause 7.18.3 (no applicable amendment), the earnest money deposit (bid security) requirement for the bidder bidding for the lot (no as-of date needed for this outcome) is Rs 5,00,000.
- **B06 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a earnest money deposit (bid security) requirement for tender N-21/180/2025-DIC.
- **B06 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a earnest money deposit (bid security) requirement for tender N-21/180/2025-DIC.
- **B06 / linkrag**: got `supported`; chain: Document.pdf p17 [base_rule]; conclusion: Under tender N-21/180/2025-DIC, clause 7.18.3 (no applicable amendment), the earnest money deposit (bid security) requirement for a bidder in the category 'mse' bidding for the lot (no as-of date needed for this outcome) is Rs 5,00,000.
- **B07 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a net worth requirement for tender N-21/180/2025-DIC.
- **B07 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a net worth requirement for tender N-21/180/2025-DIC.
- **B07 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a net worth requirement for tender N-21/180/2025-DIC.
- **B08 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a net worth requirement for tender N-21/180/2025-DIC.
- **B08 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a net worth requirement for tender N-21/180/2025-DIC.
- **B08 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a net worth requirement for tender N-21/180/2025-DIC.
- **B09 / bm25**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **B09 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **B09 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **B10 / bm25**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **B10 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **B10 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: Tender mode could not identify a supported criterion in the question (supported: annual turnover, net worth, similar-work value, EMD/bid security). Related passages are listed for manual review.
- **B11 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender N-21/180/2025-DIC.
- **B11 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender N-21/180/2025-DIC.
- **B11 / linkrag**: got `supported`; chain: Document.pdf p20 [base_rule]; conclusion: Under tender N-21/180/2025-DIC, clause 9.4 (no applicable amendment), the annual turnover requirement for a bidder in the category 'mse' bidding for the lot (no as-of date needed for this outcome) is ₹40 crores.
- **B12 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender N-21/180/2025-DIC.
- **B12 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender N-21/180/2025-DIC.
