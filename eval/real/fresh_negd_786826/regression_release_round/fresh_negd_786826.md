# Evaluation: `fresh_negd_786826` suite

> **DISCLOSED DEVELOPMENT RUN, release round (v0.6 candidate), live server 127.0.0.1, automatic associations only. 786826 is a disclosed regression set.**

Run at 2026-11-06T09:32:57+00:00 · live server http://127.0.0.1:8072 · deterministic (offline, no provider key) · Python 3.12.6 · SQLite 3.45.3 · Windows-11-10.0.26300-SP0

> FRESH FAMILY, FIRST RUN, PENDING HUMAN REVIEW. Expected answers were drafted by the coding agent after the system freeze (2026-11-05T19:23:53Z, snapshots/v0.4.0_pre_fresh) from the official PDFs (physical pages). They are scorer-only and provisional until a consultant submits verdicts. RFE = RFE_consulting_agencies_21.12.2023-1.pdf; C2 = Corrigendum/Addendum-2 (dated 15 January 2024 on its scanned cover page; pre-bid responses and Annexures C1(A)-C1(D)).

| Metric | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Complete evidence in top-10 (multi-document answerable) | 2/4 (50%) | 0/4 (0%) | 2/4 (50%) |
| Correct decision with required citations (answerable) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Correct decision (all questions) | 1/12 (8%) | 1/12 (8%) | 1/12 (8%) |
| Unsupported definitive decisions on missing/conflict cases (target 0) | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| Wrong definitive decisions on answerable questions | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Correct abstentions (needs_input / insufficient) | 1/2 (50%) | 1/2 (50%) | 1/2 (50%) |
| Conflicts flagged with both excerpts | 0/0 | 0/0 | 0/0 |
| Automatic citation precision (gold page match; not reviewer-confirmed) | 0/0 | 0/0 | 0/0 |
| Displayed citations that resolve (pack, page, quote) | 12/12 (100%) | 12/12 (100%) | 12/12 (100%) |
| Query latency p50 / p95 (ms, HTTP round trip) | 33.47 / 134.5 | 34.8 / 327.28 | 33.11 / 56.84 |

## Reconciled outcomes (each case counted once)

| Outcome | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| unconfirmed_absence: abstained where the documents do not contain the answer, but for a blocker (unassociated, unreadable or uninterpreted pages, or a run made before v0.6 that did not establish absence): right status, absence not shown | 1 | 1 | 1 |
| association_review: asked a reviewer to confirm which tender a document belongs to | 7 | 7 | 7 |
| unnecessary_abstention: abstained on an answerable question inside the product's supported criteria | 1 | 1 | 1 |
| scope_abstention: abstained on a question outside the product's supported criteria | 3 | 3 | 3 |
| **total** | 12 | 12 | 12 |

| Measure (explicit denominator) | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Definitive-answer precision (correct / definitive answers given) | 0/0 | 0/0 | 0/0 |
| Answerable accuracy, inside product scope | 0/7 (0%) | 0/7 (0%) | 0/7 (0%) |
| Answerable accuracy, all answerable cases | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Correct clarifications (of cases needing an input) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| Correct abstentions (of cases the documents do not answer) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| Unsupported definitive answers (of cases not labelled answerable) | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| Wrong value, outcome or tender (of answerable cases) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Right value, inadequate citations (of answerable cases) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Unnecessary abstentions (of answerable cases inside scope) | 1/7 (14%) | 1/7 (14%) | 1/7 (14%) |
| Asked to confirm a document's tender (of all cases) | 7/12 (58%) | 7/12 (58%) | 7/12 (58%) |
| Total correctness (of all cases) | 0/12 (0%) | 0/12 (0%) | 0/12 (0%) |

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
| F01 | amendment | supported | ❌ needs_input · ev✗ | ❌ needs_input · ev✗ | ❌ needs_input · ev✗ |
| F02 | amendment_compliance | supported | ❌ needs_input · ev✓ | ❌ needs_input · ev✗ | ❌ needs_input · ev✓ |
| F03 | time_scope | supported | ❌ needs_input · ev✗ | ❌ needs_input · ev✗ | ❌ needs_input · ev✗ |
| F04 | missing_input | needs_input | ❌ needs_input | ❌ needs_input | ❌ needs_input |
| F05 | direct | supported | ❌ needs_input · ev✗ | ❌ needs_input · ev✗ | ❌ needs_input · ev✗ |
| F06 | exemption_scope | supported | ❌ needs_input · ev✗ | ❌ needs_input · ev✗ | ❌ needs_input · ev✗ |
| F07 | bidder_suggestion | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| F08 | missing | insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence |
| F09 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| F10 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ | ❌ insufficient_evidence · ev✗ |
| F11 | out_of_scope_evidence | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| F12 | amendment_compliance | supported | ❌ needs_input · ev✓ | ❌ needs_input · ev✗ | ❌ needs_input · ev✓ |

## Misses

- **F01 / bm25**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F01 / bm25_suppressed**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F01 / linkrag**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F02 / bm25**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F02 / bm25_suppressed**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F02 / linkrag**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F03 / bm25**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F03 / bm25_suppressed**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F03 / linkrag**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F04 / bm25**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F04 / bm25_suppressed**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F04 / linkrag**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F05 / bm25**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p16 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the earnest money deposit (bid security) rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F05 / bm25_suppressed**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p16 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the earnest money deposit (bid security) rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F05 / linkrag**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p16 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the earnest money deposit (bid security) rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F06 / bm25**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p16 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the earnest money deposit (bid security) rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F06 / bm25_suppressed**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p16 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the earnest money deposit (bid security) rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F06 / linkrag**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p16 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the earnest money deposit (bid security) rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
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
- **F12 / bm25**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F12 / bm25_suppressed**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
- **F12 / linkrag**: got `needs_input`; chain: RFE_consulting_agencies_21.12.2023-1.pdf p10 [base_rule_tender_unconfirmed], RFE_consulting_agencies_21.12.2023-1.pdf p42 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. RFE_consulting_agencies_21.12.2023-1.pdf could belong to 2023_DIT_786826_1 or 2023_DIT_786826_2 (cited date → 2023_DIT_786826_1, issuer archive → 2023_DIT_786826_1, quoted by → 2023_DIT_786826_1, title quoted → 2023_DIT_786826_2).
