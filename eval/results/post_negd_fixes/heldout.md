# Evaluation: `heldout` suite

Run at 2026-11-05T18:13:26+00:00 · in-process TestClient, fresh temporary database · deterministic (offline, no provider key) · Python 3.12.6 · SQLite 3.45.3 · Windows-11-10.0.26300-SP0

> Scorer-only gold labels. Drafted by the coding agent; provisional until human review.

| Metric | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Complete evidence in top-10 (multi-document answerable) | 1/11 (9%) | 8/11 (73%) | 11/11 (100%) |
| Correct decision with required citations (answerable) | 8/22 (36%) | 17/22 (77%) | 22/22 (100%) |
| Correct decision (all questions) | 10/30 (33%) | 24/30 (80%) | 30/30 (100%) |
| Unsupported definitive decisions on missing/conflict cases (target 0) | 0/8 (0%) | 0/8 (0%) | 0/8 (0%) |
| Wrong definitive decisions on answerable questions | 0/22 (0%) | 0/22 (0%) | 0/22 (0%) |
| Correct abstentions (needs_input / insufficient) | 2/4 (50%) | 3/4 (75%) | 4/4 (100%) |
| Conflicts flagged with both excerpts | 0/4 (0%) | 4/4 (100%) | 4/4 (100%) |
| Automatic citation precision (gold page match; not reviewer-confirmed) | 9/9 (100%) | 27/29 (93%) | 41/49 (84%) |
| Displayed citations that resolve (pack, page, quote) | 9/9 (100%) | 44/44 (100%) | 66/66 (100%) |
| Query latency p50 / p95 (ms, HTTP round trip) | 29.37 / 44.85 | 30.48 / 52.91 | 31.57 / 40.6 |

## By question category (correct decisions)

| Category | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| amendment | 1/8 (12%) | 6/8 (75%) | 8/8 (100%) |
| conflict | 0/4 (0%) | 4/4 (100%) | 4/4 (100%) |
| definition | 0/4 (0%) | 3/4 (75%) | 4/4 (100%) |
| direct | 6/6 (100%) | 6/6 (100%) | 6/6 (100%) |
| missing | 2/4 (50%) | 3/4 (75%) | 4/4 (100%) |
| time_scope | 1/4 (25%) | 2/4 (50%) | 4/4 (100%) |

## Per question

| ID | Category | Expected | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|---|---|
| H01 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H02 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H03 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H04 | amendment | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H05 | amendment | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H06 | time_scope | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H07 | time_scope | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H08 | definition | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ |
| H09 | missing | needs_input | ❌ insufficient_evidence | ❌ insufficient_evidence | ✅ needs_input |
| H10 | missing | insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence |
| H11 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H12 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H13 | amendment | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H14 | time_scope | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H15 | amendment | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H16 | definition | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H17 | amendment | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H18 | missing | needs_input | ❌ insufficient_evidence | ✅ needs_input | ✅ needs_input |
| H19 | definition | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H20 | amendment | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H21 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H22 | amendment | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H23 | conflict | conflicting_evidence | ❌ insufficient_evidence | ✅ conflicting_evidence | ✅ conflicting_evidence |
| H24 | conflict | conflicting_evidence | ❌ insufficient_evidence | ✅ conflicting_evidence | ✅ conflicting_evidence |
| H25 | amendment | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H26 | conflict | conflicting_evidence | ❌ insufficient_evidence | ✅ conflicting_evidence | ✅ conflicting_evidence |
| H27 | time_scope | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H28 | definition | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H29 | missing | insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence |
| H30 | conflict | conflicting_evidence | ❌ insufficient_evidence | ✅ conflicting_evidence | ✅ conflicting_evidence |

## Misses

- **H04 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H04 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H05 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H05 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H06 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H06 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H07 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H07 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H08 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H08 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H09 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H09 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender NIT/2026/341.
- **H15 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender KL-2026-07.
- **H16 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender KL-2026-07.
- **H17 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender KL-2026-07.
- **H18 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender KL-2026-07.
- **H19 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender KL-2026-07.
- **H20 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender KL-2026-07.
- **H22 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H23 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H24 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H25 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H26 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H27 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H28 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
- **H30 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender PB-55.
