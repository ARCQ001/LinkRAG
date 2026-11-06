# Evaluation: `heldout` suite

Run at 2026-11-05T13:41:16+00:00 · in-process TestClient, fresh temporary database · deterministic (offline, no provider key) · Python 3.12.6 · SQLite 3.45.3 · Windows-11-10.0.26300-SP0

> Gold labels drafted by the coding agent; provisional until human review. Synthetic, fictional documents only: external validity pending.

| Metric | bm25 | linkrag |
|---|---|---|
| Complete evidence in top-10 (multi-document answerable) | 1/11 (9%) | 11/11 (100%) |
| Correct decision with required citations (answerable) | 8/22 (36%) | 20/22 (91%) |
| Correct decision (all questions) | 10/30 (33%) | 28/30 (93%) |
| Unsupported definitive decisions on missing/conflict cases (target 0) | 0/8 (0%) | 0/8 (0%) |
| Correct abstentions (needs_input / insufficient) | 2/4 (50%) | 4/4 (100%) |
| Conflicts flagged with both excerpts | 0/4 (0%) | 4/4 (100%) |
| Automatic citation precision (gold page match; not reviewer-confirmed) | 9/9 (100%) | 37/41 (90%) |
| Displayed citations that resolve (pack, page, quote) | 9/9 (100%) | 64/64 (100%) |
| Query latency p50 / p95 (ms, HTTP round trip) | 9.35 / 14.84 | 10.29 / 12.52 |

## By question category (correct decisions)

| Category | bm25 | linkrag |
|---|---|---|
| amendment | 1/8 (12%) | 7/8 (88%) |
| conflict | 0/4 (0%) | 4/4 (100%) |
| definition | 0/4 (0%) | 3/4 (75%) |
| direct | 6/6 (100%) | 6/6 (100%) |
| missing | 2/4 (50%) | 4/4 (100%) |
| time_scope | 1/4 (25%) | 4/4 (100%) |

## Per question

| ID | Category | Expected | bm25 | linkrag |
|---|---|---|---|---|
| H01 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H02 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H03 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H04 | amendment | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H05 | amendment | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H06 | time_scope | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H07 | time_scope | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H08 | definition | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H09 | missing | needs_input | ❌ insufficient_evidence | ✅ needs_input |
| H10 | missing | insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence |
| H11 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H12 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H13 | amendment | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H14 | time_scope | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H15 | amendment | supported | ❌ insufficient_evidence · ev✗ | ❌ needs_input · ev✓ |
| H16 | definition | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H17 | amendment | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H18 | missing | needs_input | ❌ insufficient_evidence | ✅ needs_input |
| H19 | definition | supported | ❌ insufficient_evidence · ev✗ | ❌ needs_input · ev✓ |
| H20 | amendment | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H21 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H22 | amendment | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H23 | conflict | conflicting_evidence | ❌ insufficient_evidence | ✅ conflicting_evidence |
| H24 | conflict | conflicting_evidence | ❌ insufficient_evidence | ✅ conflicting_evidence |
| H25 | amendment | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H26 | conflict | conflicting_evidence | ❌ insufficient_evidence | ✅ conflicting_evidence |
| H27 | time_scope | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H28 | definition | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H29 | missing | insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence |
| H30 | conflict | conflicting_evidence | ❌ insufficient_evidence | ✅ conflicting_evidence |

## Misses

- **H04 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H05 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H06 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H07 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H08 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H09 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H15 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender KL-2026-07.
- **H15 / linkrag**: got `needs_input`; chain: kl07_tender.pdf p2 [base_rule], kl07_addendum_1.pdf p1 [amendment], kl07_addendum_2.pdf p1 [amendment]; conclusion: More information is needed because it changes the outcome: Is the bidder a women owned enterprise?
- **H16 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender KL-2026-07.
- **H17 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender KL-2026-07.
- **H18 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender KL-2026-07.
- **H19 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender KL-2026-07.
- **H19 / linkrag**: got `needs_input`; chain: kl07_tender.pdf p2 [base_rule], kl07_addendum_1.pdf p1 [amendment], kl07_addendum_2.pdf p1 [amendment]; conclusion: More information is needed because it changes the outcome: Is the bidder a women owned enterprise?
- **H20 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender KL-2026-07.
- **H22 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H23 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H24 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H25 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H26 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H27 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H28 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H30 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
