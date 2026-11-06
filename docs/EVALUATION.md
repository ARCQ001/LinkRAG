# Evaluation results (2026-11-05; repair round and identity round 2026-11-06)

All numbers are from actual runs on Windows 11 (Intel, 8 logical CPUs, 7.7 GB RAM), Python 3.12.6, SQLite 3.45.3,
deterministic offline mode (no provider key). Raw per-question output: `eval/results/*.json`.

**Read this first.**
- Every label here, synthetic or real, was drafted by the coding agent and is provisional until a human reviewer
  checks it. Reviewer-confirmed citation support is **pending** everywhere. No human-adjudicated score exists yet.
- These are internal baseline comparisons, not evidence of market superiority, and no such claim is made.

## Release round (2026-11-06, release build v0.6.0, audited as v0.6.1)

Details, verification and blockers: `RELEASE.md`. C-DAC is disclosed development data from this round.

| Run | BM25 | BM25 + suppression | LinkRAG |
|---|---|---|---|
| C-DAC (12), first run → release | 0/12 → 6/12 | 0/12 → 6/12 | 0/12 → 7/12 (in scope 6/6) |
| 890571 (12) | 5/12, unchanged | 2/12, unchanged | 9/12, unchanged |
| 786826 (12) | 0/12, unchanged | 0/12, unchanged | 0/12, unchanged |
| 885957 (4), against run 6 | 3/4 → 2/4 | 3/4 → 2/4 | 4/4, unchanged |
| Synthetic dev (10) and held-out (30) | unchanged | unchanged | 10/10 and 30/30, unchanged |

There are no wrong values and no unsupported definitive answers anywhere. BM25 B11 (890571) still has inadequate citations.

**Scoring change.** `correct_abstention` now requires a confirmed absence. Abstentions with a blocker, and every abstention from runs made before v0.6 (which recorded no reason), count as `unconfirmed_absence`. This re-scores two first-run results: C-DAC G12 and 786826 F08.

**885957 N1, BM25 variants.** The run made the same four uploads after other packs in the same database. Database-wide FTS statistics moved the amendment out of the BM25 top 10. A new guard withholds the base rule while an accepted change to it was not retrieved, so no wrong value was given. Run alone, the variants pass N1.

No fresh family was run on v0.6.0.

**Audit (v0.6.1).** The v0.6.0 claim that G12 is a confirmed absence was unsupported: RFE page 20 says "Previous Similar Experience". Absence checks now also match related wording and report how coverage was established. The BM25 baselines' abstentions (not their verdicts) use the shared pack-wide rule and link index, as described in `RELEASE.md`.

## Identity and table round (2026-11-06, frozen as v0.5.0)

Every case is now counted once, in exactly one outcome class (`scripts/outcomes.py`). Each measure states its own
denominator.

| Outcome class | Meaning |
|---|---|
| correct_answer | correct value or outcome, tender, and every required citation |
| correct_clarification | asked for the input the label requires |
| correct_abstention | the documents do not answer the question |
| wrong_value | wrong value, outcome or tender |
| inadequate_citations | right value and outcome, but required evidence is missing |
| unsupported_definitive | a definite answer where a question or an abstention was due |
| association_review | asked a reviewer to confirm which tender a document belongs to |
| abstained_instead_of_asking | abstained where it should have asked for an input |
| unnecessary_abstention | abstained on an answerable question inside the supported criteria |
| scope_abstention | abstained on a question outside the supported criteria |

Wrong values and inadequate citations are always reported separately. Runs made before v0.5 stored only the answer
text, so their facts are parsed from it, and the reports say so.

| Run | Nature | BM25 | BM25 + suppression | LinkRAG |
|---|---|---|---|---|
| NeGD 885957, run 6 (4 cases) | disclosed diagnostic | 3/4 | 3/4 | 4/4 |
| NeGD 890571, identity round (12) | disclosed regression | 5/12, 1 inadequate citation (B11) | 2/12 | 9/12 (7/7 in scope), 0 unsafe |
| NeGD 786826, identity round (12) | **disclosed regression** since this round | 1/12, 7 association reviews | 1/12, 7 | 1/12, 7 |
| **C-DAC C-DAC/GPU/01/2026, fresh, first run (12)** | fresh family, different issuer, frozen v0.5.0 | 1/12, 4 association reviews | 1/12, 4 | 1/12, 4 |

Cells give total correctness. No run gave a wrong value or an unsupported definitive answer. Details:
- `eval/real/fresh_cdac_asp/REPORT.md`;
- `eval/real/fresh_negd_786826/REPORT.md`, with the F08 explanation;
- `eval/real/blind_negd_890571/REPORT.md`;
- `eval/real/negd_885957/runs/6_identity_round/summary.md`.

**The C-DAC fresh family is the result to quote.**
- **Automatic coverage.** Two of three documents were associated automatically: both corrigenda state the tender ID.
  The RFE needs one reviewer decision. No page was scanned, so OCR was not exercised.
- **Answer quality.** No definitive answer was given. Four in-scope cases (G01-G03, G07) correctly wait for the
  association decision. G04 abstained where it should have asked. G05 (net worth) and G06 (EMD) abstained unnecessarily.
  G12 is correct, and G08-G11 are outside the supported criteria.
- **Manual review.** One association decision, plus the consultant's label and citation review (kit in `review/`).
  The agent assumed the RFE decision for a diagnostic only: under that assumption G01-G04 and G07 pass, and G05 and
  G06 fail at rule interpretation. That is not a measured or manually confirmed result. A manually confirmed run is
  pending: no human decision exists.

Remaining failures, each at its first failing stage (`stages/` in each family folder):

| Family | Stage | Failure |
|---|---|---|
| C-DAC | pdf_table_extraction → document_identity | The RFE's CPPP Tender ID is stored as "2026 DIT 929273 1 _ _ _". |
| C-DAC | document_identity | "RFE Ref No / Tender Reference Number" is not read as a reference number. |
| C-DAC | document_identity | The corrigenda's issue dates are read from date-change table cells (published as metadata, wrong). |
| C-DAC | retrieval / decision | While the base waits for review, its rules are not reserved in the context. The resulting "does not contain a … requirement" is misleading (G04-G06). |
| C-DAC | rule_interpretation | "should also have Positive Net Worth": no rule. "In lieu of the EMD … Bid Securing Declaration": no rule. |
| C-DAC | rule_interpretation | The page-20 scoring bullet "minimum ₹120 crore: 10 marks" is extracted as a requirement (same value, so no wrong answer here). |
| 786826 | document_identity | Corrigendum-2's scanned cover says `_1`, while the later corrigenda say `_2`: a suffix conflict, held for review by design. |
| 786826 (agent-diagnostic decision) | amendment_applicability | F01 and F02 ask for an assessment date, while the labels expect the final state. This is a policy conflict for the consultant. |
| 786826 (agent-diagnostic decision) | answer_generation | F03 has the right value, but Corrigendum-2 is not cited. |
| 786826 (agent-diagnostic decision) | rule_interpretation | F07: "work experience … completed projects each worth more than Rs. 1 crore". |
| 890571 | retrieval (BM25 only) | B05 is lost by both BM25 variants. B11 (BM25) cites the page-41 restatement. |
| 885957 | retrieval (BM25 only) | N4 is lost by both BM25 variants. The scanned Corrigendum-I is OCR-dated (18 November 2025, validated), but its tender stays unresolved. |

**Protocol notes.**
- The step-6 regression runs (04:56-04:59Z) preceded two edits made before the freeze: the wording of a warning, and
  the `RULES_VERSION` stamp. Re-running all three disclosed families on the frozen code gave identical answers
  (84 of 84; `eval/real/freeze_check_v0.5.0/README.md`).
- The C-DAC family was selected under amendment v2 of its selection rule, a disclosed deviation
  (`eval/real/fresh2_selection.md`).
- Two tooling files changed after the freeze; neither takes part in answering:
  - `scripts/real_docs.py`: non-numeric IDs, `.pdf` names;
  - `scripts/stage_probe.py`: the rule check now also requires the case's criterion.

## Repair round (2026-11-06)

> Superseded in part: 786826 became a disclosed regression set in the identity round, and the fresh result to quote is
> now the C-DAC family (above).

| Run | What it is | BM25 | BM25 + suppression | LinkRAG |
|---|---|---|---|---|
| NeGD 890571, first run (v0.3.0, blind) | preserved; correct / wrong definitive, all 12 cases | 1 / 1 | 1 / 1 | 1 / 6 |
| NeGD 890571, **post-fix regression run** (v0.4.0 code) | disclosed set since 2026-11-06 | 3 / 1 | 1 / 0 | 7 / 0 |
| **NeGD 786826, fresh family, first run** (frozen v0.4.0) | 12 questions, one run | 0 / 0 | 0 / 0 | 0 / 0 |

"Correct" here means a correct supported decision with the required citations, out of 10 labelled answerable cases.
Missing-input and "not in the documents" cases are counted separately in the reports. Details:
`eval/real/blind_negd_890571/REPORT.md` (and `regression_post_fix/before_after.md`) and
`eval/real/fresh_negd_786826/REPORT.md`.

- **890571 after the fixes.** LinkRAG has no wrong definitive answers and cites the controlling eligibility row in all
  7 in-scope answerable cases. The one remaining unsafe definitive answer is BM25's B03: the right value with the
  page-20 citation instead of the eligibility row.
- **786826, the fresh family, is the result to quote.** All three systems abstained everywhere except F08, where
  abstaining is correct because the documents contain no net-worth criterion. That gives 0 wrong definitive answers
  and 7/7 unnecessary abstentions on in-scope questions.
  - First failing stage: authority attribution. The RFE never states its tender ID, and the corrigenda quote its title
    with different spelling.
  - The corrigendum that changes the turnover (Rs. 30 → 10 Crores) has its ID and date only on a scanned cover.
- On real documents the system is now safer than in the blind run, but it is still not useful on an unseen family.

## Real documents (2026-11-05)

| Run | What it is | BM25 | BM25 + boilerplate suppression | LinkRAG |
|---|---|---|---|---|
| NeGD 2025_DIT_885957_1, first run on frozen v0.2.1 | 4 disclosed diagnostics (not blind) | 0/4 | not available then | 0/4 |
| Same diagnostics after the fixes they reproduced | 4 disclosed diagnostics, post-fix | 2/4 (1 wrong definitive) | 2/4 (1 wrong definitive) | 4/4 |
| **NeGD 2025_DIT_890571_1, blind, code frozen v0.3.0** | 12 questions, one run | **1/12** | **1/12** | **2/12 (5 wrong definitive)** |

Details: `eval/real/negd_885957/REPORT.md` and `eval/real/blind_negd_890571/REPORT.md`.

**The blind result is the one to quote: the system is not ready for real client documents.**
- Its dominant failure is PDF table extraction: wrapped lines of a cell become separate rows.
- Next comes authority that exists only by reference ("ok", "As per Sl. No. 1").
- On real documents LinkRAG produced *more wrong definitive answers* than the BM25 baselines, which mostly abstained.

## Boilerplate-suppressed BM25 (added 2026-11-05)

A stronger lexical baseline. It removes page furniture and near-duplicate clusters of three or more passages before
taking the same top 10, then applies the same answer logic. On the synthetic suites it closes most of LinkRAG's gap:

| Suite (current code; the held-out set is already contaminated) | BM25 | BM25 + suppression | LinkRAG |
|---|---|---|---|
| dev, with distractors | 6/10 | 10/10 | 10/10 |
| held-out, with distractors | 10/30 | 24/30 | 30/30 |

Most of the synthetic advantage was therefore templated boilerplate crowding the top 10, which a simple suppression
step removes. Files: `eval/results/post_negd_fixes/`.

## Synthetic suites (original results, unchanged below)

The documents in this section are synthetic and fictional, so their external validity is pending.

## Design

- Suites: `dev` (2 packs, 10 questions; the only data used for tuning) and `heldout` (3 packs, 30 questions: 6 direct,
  8 amendment/exception, 4 definition/alias, 4 time/scope distractors, 4 missing input/evidence, 4 conflicts). The
  families share no tenders, issuers, thresholds or phrasing templates.
- Each pack also gets one 6-page *same-tender* "General Conditions" PDF that repeats the query vocabulary but holds no
  rules or amounts, because real packs contain many such pages. `--no-distractors` removes it.
- Both systems use the same pages, question text, 10-passage context budget and the same deterministic answer
  generator. **BM25** = plain pack-scoped FTS5/BM25 top-10, no link expansion. **LinkRAG** = reserved slots for the
  discovered chain, then BM25 fill.
- Scoring uses document + physical page + quote substring (not chunk IDs). A decision counts as correct only if
  status, outcome, value, tender and **all** required citations match. Labels are read only by the scorer.

## Held-out, frozen code (the result to quote)

Code hashes at freeze: `eval/frozen_code_hashes.txt`. Run once, before any held-out-driven change.

| Metric | BM25 | LinkRAG | Target |
|---|---|---|---|
| Complete evidence in top-10, multi-document answerable | 1/11 (9%) | **11/11 (100%)** | ≥ 80% |
| Correct decision with all required citations, answerable | 8/22 (36%) | **20/22 (91%)** | ≥ 80% |
| Correct decision, all 30 | 10/30 (33%) | **28/30 (93%)** | — |
| Unsupported definitive decisions on the 8 missing/conflict cases | 0/8 | **0/8** | 0 |
| Correct abstentions (needs_input / insufficient) | 2/4 | 4/4 | — |
| Conflicts reported with both excerpts | 0/4 | 4/4 | — |
| Displayed citations resolving to pack + page + quote | 9/9 | 64/64 (100%) | 100% |
| Automatic citation precision (gold page match; *not reviewer-confirmed*) | 9/9 | 37/41 (90%) | reviewer pending |
| Query latency p50 / p95, HTTP round trip | 9.4 / 14.8 ms | 10.3 / 12.5 ms | — |

Same frozen code **without** the boilerplate distractor: BM25 28/30, LinkRAG 28/30 — a **tie** (`heldout_no_distractors_frozen.md`).
On small, clean packs the 10-passage budget already holds almost every passage, so lexical retrieval is enough. The
measured LinkRAG advantage appears only when same-tender boilerplate pushes the base clause or amendment out of the
top 10. BM25 never produced a wrong definitive answer here: it abstained (`insufficient_evidence`), because the shared
generator refuses to decide without the base clause.

### Failure analysis

- **H15, H19 (LinkRAG, frozen):** the alias "Women-Owned Enterprises (WOE)" was introduced inside an amendment
  sentence, not in a definition. The lexicon only collected aliases from definition sentences, so "We are a WOE" was
  not recognized and the system asked for the category (`needs_input`). Safe failure, but wrong.
- **BM25 misses (20):** the base clause and/or the amendment did not reach the top 10, crowded out by general
  conditions pages that repeat "turnover", the lot and the category. Every such case ended as an abstention.

## Post-holdout changes (not a release claim)

After the frozen run, aliases are collected from every sentence, and one shared `build_lexicon()` is used for both rule
derivation and question parsing. (The first attempt at this fix broke 4 conflict questions because the two lexicons
diverged; the shared function fixed that.) Re-running on the **same, now-contaminated** held-out data gives LinkRAG
30/30 and BM25 10/30 (`eval/results/post_holdout/`). A new, unseen held-out set is needed before claiming this number.

## Development suite (after all changes)

BM25 6/10, LinkRAG 10/10 with distractors (`eval/results/dev.md`).

## Scale smoke tests

Distinct small selectable-text PDFs (base tenders, amendments, annexures, notices across many tenders) in one pack,
uploaded over HTTP, 2 ingest workers, deterministic mode, warm process.

| PDFs | Ingested | Pages | Passages | Ingest wall time | Index (SQLite) | Originals | Query p50 / p95 (60 queries) |
|---|---|---|---|---|---|---|---|
| 100 | 100/100 | 125 | 500 | 10.2 s | 0.62 MB | 13.7 MB | 10.6 / 14.6 ms |
| 200 (stretch) | 200/200 | 250 | 1,000 | 33.4 s | 1.07 MB | 27.5 MB | 11.9 / 14.1 ms |

Ingest grows faster than linearly because every upload re-derives the whole pack (for order-independent links).
That is fine at this size but should become incremental for packs with thousands of pages. Paid-provider timings:
not measured (no provider access was used).

## Not done (owner follow-ups)

- **Human review of every label set**, and reviewer-confirmed citation support for the blind run. Worksheet:
  `eval/real/blind_negd_890571/results/blind_negd_890571_reviewer_worksheet.csv`; keep the key file from the reviewer.
- The redistribution terms of the NeGD PDFs are unknown, so they are git-ignored. Re-download them with
  `scripts/real_docs.py` and check the recorded SHA-256 hashes.
- After the next fixes, a **new** untouched official tender family. The 890571 family is now spent as a blind set.
- Consultant review-time measurement and an optional NotebookLM worksheet run by a human. No external run was
  performed.
