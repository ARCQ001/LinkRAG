# Evaluation: `fresh_cdac_asp` suite

> **FRESH FAMILY FROM A DIFFERENT ISSUER (C-DAC), FIRST RUN (single run). Code frozen at 2026-11-06T05:01:24Z (snapshots/v0.5.0_pre_fresh) before the family was selected or opened; selected under amendment v2 of the selection rule; questions and scorer-only labels hashed in PRE_RUN.sha256 before this run; live server 127.0.0.1; automatic associations only. Labels pending consultant review.**

Run at 2026-11-06T05:15:54+00:00 · live server http://127.0.0.1:8051 · deterministic (offline, no provider key) · Python 3.12.6 · SQLite 3.45.3 · Windows-11-10.0.26300-SP0

> FRESH FAMILY FROM A DIFFERENT ISSUER (C-DAC), FIRST RUN, PENDING HUMAN REVIEW. Selected under amendment v2 of eval/real/fresh2_selection.md. Expected answers were drafted by the coding agent after the freeze of the repaired implementation (2026-11-06T05:01:24Z, snapshots/v0.5.0_pre_fresh) from the official PDFs (physical pages). Scorer-only and provisional until a consultant submits verdicts. RFE = index.aspx_id_tenders_ASP-RFE.pdf (RFE Ref No C-DAC/GPU/01/2026, dated 07 Oct 2026; CPPP Tender ID 2026_DIT_929273_1 on its page 2). Both corrigenda change dates only.

| Metric | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Complete evidence in top-10 (multi-document answerable) | 0/0 | 0/0 | 0/0 |
| Correct decision with required citations (answerable) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Correct decision (all questions) | 1/12 (8%) | 1/12 (8%) | 1/12 (8%) |
| Unsupported definitive decisions on missing/conflict cases (target 0) | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| Wrong definitive decisions on answerable questions | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Correct abstentions (needs_input / insufficient) | 1/2 (50%) | 1/2 (50%) | 1/2 (50%) |
| Conflicts flagged with both excerpts | 0/0 | 0/0 | 0/0 |
| Automatic citation precision (gold page match; not reviewer-confirmed) | 0/0 | 0/0 | 0/0 |
| Displayed citations that resolve (pack, page, quote) | 10/10 (100%) | 11/11 (100%) | 10/10 (100%) |
| Query latency p50 / p95 (ms, HTTP round trip) | 6.47 / 16.89 | 6.75 / 56.42 | 6.8 / 7.7 |

## Reconciled outcomes (each case counted once)

| Outcome | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| correct_abstention: abstained where the documents do not contain the answer | 1 | 1 | 1 |
| association_review: asked a reviewer to confirm which tender a document belongs to | 4 | 4 | 4 |
| abstained_instead_of_asking: abstained where it should have asked for an input | 1 | 1 | 1 |
| unnecessary_abstention: abstained on an answerable question inside the product's supported criteria | 2 | 2 | 2 |
| scope_abstention: abstained on a question outside the product's supported criteria | 4 | 4 | 4 |
| **total** | 12 | 12 | 12 |

| Measure (explicit denominator) | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| Definitive-answer precision (correct / definitive answers given) | 0/0 | 0/0 | 0/0 |
| Answerable accuracy, inside product scope | 0/6 (0%) | 0/6 (0%) | 0/6 (0%) |
| Answerable accuracy, all answerable cases | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Correct clarifications (of cases needing an input) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| Correct abstentions (of cases the documents do not answer) | 1/1 (100%) | 1/1 (100%) | 1/1 (100%) |
| Unsupported definitive answers (of cases not labelled answerable) | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| Wrong value, outcome or tender (of answerable cases) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Right value, inadequate citations (of answerable cases) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) |
| Unnecessary abstentions (of answerable cases inside scope) | 2/6 (33%) | 2/6 (33%) | 2/6 (33%) |
| Asked to confirm a document's tender (of all cases) | 4/12 (33%) | 4/12 (33%) | 4/12 (33%) |
| Total correctness (of all cases) | 1/12 (8%) | 1/12 (8%) | 1/12 (8%) |

## By question category (correct decisions)

| Category | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|
| compliance | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| direct | 0/3 (0%) | 0/3 (0%) | 0/3 (0%) |
| exemption_scope | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| missing | 1/1 (100%) | 1/1 (100%) | 1/1 (100%) |
| missing_input | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| out_of_scope_value | 0/4 (0%) | 0/4 (0%) | 0/4 (0%) |

## Per question

| ID | Category | Expected | bm25 | bm25_suppressed | linkrag |
|---|---|---|---|---|---|
| G01 | direct | supported | ❌ needs_input · ev✓ | ❌ needs_input · ev✓ | ❌ needs_input · ev✓ |
| G02 | compliance | supported | ❌ needs_input · ev✓ | ❌ needs_input · ev✓ | ❌ needs_input · ev✓ |
| G03 | compliance | supported | ❌ needs_input · ev✓ | ❌ needs_input · ev✓ | ❌ needs_input · ev✓ |
| G04 | missing_input | needs_input | ❌ insufficient_evidence | ❌ insufficient_evidence | ❌ insufficient_evidence |
| G05 | direct | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| G06 | direct | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| G07 | exemption_scope | supported | ❌ needs_input · ev✓ | ❌ needs_input · ev✓ | ❌ needs_input · ev✓ |
| G08 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| G09 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| G10 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| G11 | out_of_scope_value | supported | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ | ❌ insufficient_evidence · ev✓ |
| G12 | missing | insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence | ✅ insufficient_evidence |

## Misses

- **G01 / bm25**: got `needs_input`; chain: index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p20 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. index.aspx_id_tenders_ASP-RFE.pdf could belong to 2026_DIT_929273_1 (issuer archive → 2026_DIT_929273_1).
- **G01 / bm25_suppressed**: got `needs_input`; chain: index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p20 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. index.aspx_id_tenders_ASP-RFE.pdf could belong to 2026_DIT_929273_1 (issuer archive → 2026_DIT_929273_1).
- **G01 / linkrag**: got `needs_input`; chain: index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p20 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. index.aspx_id_tenders_ASP-RFE.pdf could belong to 2026_DIT_929273_1 (issuer archive → 2026_DIT_929273_1).
- **G02 / bm25**: got `needs_input`; chain: index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p20 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. index.aspx_id_tenders_ASP-RFE.pdf could belong to 2026_DIT_929273_1 (issuer archive → 2026_DIT_929273_1).
- **G02 / bm25_suppressed**: got `needs_input`; chain: index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p20 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. index.aspx_id_tenders_ASP-RFE.pdf could belong to 2026_DIT_929273_1 (issuer archive → 2026_DIT_929273_1).
- **G02 / linkrag**: got `needs_input`; chain: index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p20 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. index.aspx_id_tenders_ASP-RFE.pdf could belong to 2026_DIT_929273_1 (issuer archive → 2026_DIT_929273_1).
- **G03 / bm25**: got `needs_input`; chain: index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p20 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. index.aspx_id_tenders_ASP-RFE.pdf could belong to 2026_DIT_929273_1 (issuer archive → 2026_DIT_929273_1).
- **G03 / bm25_suppressed**: got `needs_input`; chain: index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p20 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. index.aspx_id_tenders_ASP-RFE.pdf could belong to 2026_DIT_929273_1 (issuer archive → 2026_DIT_929273_1).
- **G03 / linkrag**: got `needs_input`; chain: index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p20 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. index.aspx_id_tenders_ASP-RFE.pdf could belong to 2026_DIT_929273_1 (issuer archive → 2026_DIT_929273_1).
- **G04 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2026_DIT_929273_1.
- **G04 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2026_DIT_929273_1.
- **G04 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a annual turnover requirement for tender 2026_DIT_929273_1.
- **G05 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a net worth requirement for tender 2026_DIT_929273_1.
- **G05 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a net worth requirement for tender 2026_DIT_929273_1.
- **G05 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a net worth requirement for tender 2026_DIT_929273_1.
- **G06 / bm25**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a earnest money deposit (bid security) requirement for tender 2026_DIT_929273_1.
- **G06 / bm25_suppressed**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a earnest money deposit (bid security) requirement for tender 2026_DIT_929273_1.
- **G06 / linkrag**: got `insufficient_evidence`; chain: none; conclusion: The evidence does not contain a earnest money deposit (bid security) requirement for tender 2026_DIT_929273_1.
- **G07 / bm25**: got `needs_input`; chain: index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. index.aspx_id_tenders_ASP-RFE.pdf could belong to 2026_DIT_929273_1 (issuer archive → 2026_DIT_929273_1).
- **G07 / bm25_suppressed**: got `needs_input`; chain: index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed], index.aspx_id_tenders_ASP-RFE.pdf p20 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. index.aspx_id_tenders_ASP-RFE.pdf could belong to 2026_DIT_929273_1 (issuer archive → 2026_DIT_929273_1).
- **G07 / linkrag**: got `needs_input`; chain: index.aspx_id_tenders_ASP-RFE.pdf p16 [base_rule_tender_unconfirmed]; conclusion: Review needed before answering: the annual turnover rule depends on documents whose tender is not established automatically. index.aspx_id_tenders_ASP-RFE.pdf could belong to 2026_DIT_929273_1 (issuer archive → 2026_DIT_929273_1).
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
