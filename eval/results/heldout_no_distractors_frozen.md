# Evaluation: `heldout` suite

Run at 2026-11-05T13:41:20+00:00 · in-process TestClient, fresh temporary database · deterministic (offline, no provider key) · Python 3.12.6 · SQLite 3.45.3 · Windows-11-10.0.26300-SP0

> Gold labels drafted by the coding agent; provisional until human review. Synthetic, fictional documents only: external validity pending.

| Metric | bm25 | linkrag |
|---|---|---|
| Complete evidence in top-10 (multi-document answerable) | 11/11 (100%) | 11/11 (100%) |
| Correct decision with required citations (answerable) | 20/22 (91%) | 20/22 (91%) |
| Correct decision (all questions) | 28/30 (93%) | 28/30 (93%) |
| Unsupported definitive decisions on missing/conflict cases (target 0) | 0/8 (0%) | 0/8 (0%) |
| Correct abstentions (needs_input / insufficient) | 4/4 (100%) | 4/4 (100%) |
| Conflicts flagged with both excerpts | 4/4 (100%) | 4/4 (100%) |
| Automatic citation precision (gold page match; not reviewer-confirmed) | 34/37 (92%) | 37/41 (90%) |
| Displayed citations that resolve (pack, page, quote) | 60/60 (100%) | 64/64 (100%) |
| Query latency p50 / p95 (ms, HTTP round trip) | 10.04 / 20.88 | 10.54 / 13.35 |

## By question category (correct decisions)

| Category | bm25 | linkrag |
|---|---|---|
| amendment | 7/8 (88%) | 7/8 (88%) |
| conflict | 4/4 (100%) | 4/4 (100%) |
| definition | 3/4 (75%) | 3/4 (75%) |
| direct | 6/6 (100%) | 6/6 (100%) |
| missing | 4/4 (100%) | 4/4 (100%) |
| time_scope | 4/4 (100%) | 4/4 (100%) |

## Per question

| ID | Category | Expected | bm25 | linkrag |
|---|---|---|---|---|
| H01 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H02 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H03 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H04 | amendment | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H05 | amendment | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H06 | time_scope | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H07 | time_scope | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H08 | definition | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H09 | missing | needs_input | ✅ needs_input | ✅ needs_input |
| H10 | missing | insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence |
| H11 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H12 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H13 | amendment | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H14 | time_scope | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H15 | amendment | supported | ❌ needs_input · ev✓ | ❌ needs_input · ev✓ |
| H16 | definition | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H17 | amendment | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H18 | missing | needs_input | ✅ needs_input | ✅ needs_input |
| H19 | definition | supported | ❌ needs_input · ev✓ | ❌ needs_input · ev✓ |
| H20 | amendment | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H21 | direct | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H22 | amendment | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H23 | conflict | conflicting_evidence | ✅ conflicting_evidence | ✅ conflicting_evidence |
| H24 | conflict | conflicting_evidence | ✅ conflicting_evidence | ✅ conflicting_evidence |
| H25 | amendment | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H26 | conflict | conflicting_evidence | ✅ conflicting_evidence | ✅ conflicting_evidence |
| H27 | time_scope | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H28 | definition | supported | ✅ supported · ev✓ | ✅ supported · ev✓ |
| H29 | missing | insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence |
| H30 | conflict | conflicting_evidence | ✅ conflicting_evidence | ✅ conflicting_evidence |

## Misses

- **H15 / bm25**: got `needs_input`; chain: kl07_tender.pdf p2 [base_rule], kl07_addendum_1.pdf p1 [amendment], kl07_addendum_2.pdf p1 [amendment]; conclusion: More information is needed because it changes the outcome: Is the bidder a women owned enterprise?
- **H15 / linkrag**: got `needs_input`; chain: kl07_tender.pdf p2 [base_rule], kl07_addendum_1.pdf p1 [amendment], kl07_addendum_2.pdf p1 [amendment]; conclusion: More information is needed because it changes the outcome: Is the bidder a women owned enterprise?
- **H19 / bm25**: got `needs_input`; chain: kl07_tender.pdf p2 [base_rule], kl07_addendum_1.pdf p1 [amendment], kl07_addendum_2.pdf p1 [amendment]; conclusion: More information is needed because it changes the outcome: Is the bidder a women owned enterprise?
- **H19 / linkrag**: got `needs_input`; chain: kl07_tender.pdf p2 [base_rule], kl07_addendum_1.pdf p1 [amendment], kl07_addendum_2.pdf p1 [amendment]; conclusion: More information is needed because it changes the outcome: Is the bidder a women owned enterprise?
