# Evaluation: `dev` suite

Run at 2026-11-05T18:04:16+00:00 · in-process TestClient, fresh temporary database · deterministic (offline, no provider key) · Python 3.12.6 · SQLite 3.45.3 · Windows-11-10.0.26300-SP0

> Gold labels drafted by the coding agent; provisional until human review. Synthetic, fictional documents only: external validity pending.

| Metric | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Complete evidence in top-10 (multi-document answerable) | 2/3 (67%) | 3/3 (100%) | 3/3 (100%) |
| Correct decision with required citations (answerable) | 5/9 (56%) | 9/9 (100%) | 9/9 (100%) |
| Correct decision (all questions) | 6/10 (60%) | 10/10 (100%) | 10/10 (100%) |
| Unsupported definitive decisions on missing/conflict cases (target 0) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| Correct abstentions (needs_input / insufficient) | 1/1 (100%) | 1/1 (100%) | 1/1 (100%) |
| Conflicts flagged with both excerpts | 0/0 | 0/0 | 0/0 |
| Automatic citation precision (gold page match; not reviewer-confirmed) | 7/8 (88%) | 14/15 (93%) | 14/16 (88%) |
| Displayed citations that resolve (pack, page, quote) | 10/10 (100%) | 17/17 (100%) | 18/18 (100%) |
| Query latency p50 / p95 (ms, HTTP round trip) | 11.56 / 17.39 | 10.91 / 30.61 | 11.53 / 16.96 |

## By question category (correct decisions)

| Category | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| amendment | 2/3 (67%) | 3/3 (100%) | 3/3 (100%) |
| direct | 3/3 (100%) | 3/3 (100%) | 3/3 (100%) |
| missing | 1/1 (100%) | 1/1 (100%) | 1/1 (100%) |
| time_scope | 0/3 (0%) | 3/3 (100%) | 3/3 (100%) |

## Per question

| ID | Category | Expected | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|---|---|
| D01 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| D02 | amendment | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| D03 | time_scope | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| D04 | time_scope | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| D05 | missing | needs_input | ✅ needs_input | ✅ needs_input | ✅ needs_input |
| D06 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| D07 | amendment | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| D08 | amendment | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| D09 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ | ✅ supported · ev✓ |
| D10 | time_scope | supported | ❌ insufficient_evidence · ev✗ | ✅ supported · ev✓ | ✅ supported · ev✓ |

## Misses

- **D02 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender W-204.
- **D03 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender W-204.
- **D04 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender W-204.
- **D10 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender RFP-88.
