# Build log (for resuming in another session)

Session date: 2026-11-05 (single session, about 4 hours). Environment: Windows 11 Pro, Python 3.12.6 (3.11 not installed),
SQLite 3.45.3 with FTS5, PyMuPDF 1.28.2. Exact package versions: `requirements-tested.txt`.

## What happened, in order

1. The workspace was empty; the Day-1 starter came from `Downloads\LinkRAG_AI_Day1_Starter.zip` (18 files under
   `linkrag-ai-starter/`). Member paths were checked (no traversal) and extracted without overwriting anything.
2. Baseline: `python -m pytest -q` on the untouched starter gave **4 passed**.
3. Built: versioned migrations and packs (`backend/store.py`), page/passage extraction with unreadable-page detection
   (`backend/extraction.py`), durable job queue (`backend/ingest.py`), the deterministic tender engine
   (`backend/tender.py`), an opt-in provider adapter (`backend/provider.py`), pack endpoints (`backend/api.py`) and the UI
   (`web/index.html`).
4. Fixtures: `python -m scripts.fixtures` writes the demo pack, variants and the dev/held-out suites.
5. Bug found in the smoke run: PyMuPDF returns typographic ligatures ("Eﬀective"), which hid effective dates. Fixed by
   normalizing U+FB00–FB06 during extraction.
6. Tests: 26 passing (4 starter + 22 new) covering migration, isolation, demo variants, ingestion robustness, conflicts
   and model-assist rules.
7. Evaluation: on dev, BM25 and LinkRAG were tied on small clean packs. Before running held-out, same-tender boilerplate
   distractor PDFs were added to the design. The code was then frozen (`eval/frozen_code_hashes.txt`) and held-out was
   run once: LinkRAG 28/30, BM25 10/30. The post-holdout alias fix is reported separately. See `docs/EVALUATION.md`.
8. Live verification: server on 127.0.0.1:8000, then `scripts.seed_demo` twice (the second run reports every file
   as "already present"). `scripts.browser_check` drove headless Microsoft Edge through Playwright and passed 14/14
   checks on a fresh session. The server was restarted and the persisted pack passed 13/13 (logs and screenshots are
   in `docs/`).
9. Clean install: the source was copied to a temp folder, then a new venv, `pip install -r requirements.txt`,
   pytest (26 passed), the server on port 8001, seed, held-out evaluation over HTTP (same numbers), and a restart
   (still supported, ₹2 crore, 4 sources).
10. Scale: 100 PDFs ingested in 10.2 s (p50 10.6 ms); the 200-PDF stretch ingested in 33.4 s (p50 11.9 ms).

## Release gates

| Gate | State |
|---|---|
| Demo variants of §3 through HTTP, offline | observed passing (tests and browser) |
| Browser flow (upload, ask, change lot, follow-up, open both pages, restart) | observed passing in headless Edge; PDF pixels not rendered headless (only the URL `#page=N` and the served PDF were checked) |
| Windows clean install of documented commands | observed passing (Windows 11, Python 3.12.6) |
| Evidence ≥ 80% / decisions ≥ 80% on held-out (synthetic, agent labels) | met on frozen code: 100% / 91%; external validity pending |
| Zero unsupported definitive decisions on missing/conflict cases | met (0/8) |
| Citation integrity 100%, zero cross-pack disclosure in tests | met |
| Authentic tender pack, human-reviewed labels, reviewer citation precision | not done (owner) |
| Real provider (model-assisted mode) | unverified (only tested with a fake provider) |
| Python 3.11 | unverified (not installed) |

## Session 2 (2026-11-05): real documents

1. The code was frozen in `snapshots/v0.2.1_pre_negd` (`MANIFEST.sha256`, `CONFIG.json`) before any change.
2. NeGD tender 2025_DIT_885957_1 was found through the issuer archive (`negd.gov.in/closed-tender/`). Twelve files
   were downloaded with hashes, HTTP metadata and page/text-layer data (`scripts/real_docs.py`,
   `eval/real/negd_885957/PROVENANCE.md`). Findings:
   - the archive's "RFE" file embeds Corrigendum-I as **scanned** pages;
   - the stand-alone RFE never states its tender ID;
   - Corrigendum-I exists as a scan and as a text duplicate;
   - the 2026 re-opening is a different tender.
3. **First run on frozen code**, through the normal upload/ask endpoints of a live server: 0/4 for BM25 and LinkRAG.
   The scanned corrigendum failed ingestion. Raw outputs are in `eval/real/negd_885957/runs/1_before_frozen`; every
   stage is classified in `diagnosis_v2.md`.
4. Eight fixes, each tied to a reproduced failure and covered by a regression test that fails on the frozen code
   (`tests/test_real_structures.py`). One preventive change is disclosed, and one wrong-hypothesis change was reverted.
   Details in `eval/real/negd_885957/REPORT.md`.
5. An intermediate run exposed **7 wrong definitive answers** (wrong issuer "CA" blocked the amendment links). After
   the final fixes: LinkRAG 4/4, BM25 2/4 with one wrong definitive answer, BM25 + suppression 2/4.
6. Added the boilerplate-suppressed BM25 baseline (`retrieval: "bm25_suppressed"`, `tests/test_baselines.py`). It
   closes most of the synthetic gap: held-out 24/30 vs LinkRAG 30/30 and plain BM25 10/30.
7. **Blind run.** The code was frozen again (`snapshots/v0.3.0_pre_blind`, 2026-11-05T18:07:03Z). The family was then
   chosen by a pre-written rule (`eval/real/blind_selection.md`): NeGD call centre RFE 2025_DIT_890571_1. Labels were
   drafted after the freeze and the run was done once. Result: BM25 1/12, BM25 + suppression 1/12, LinkRAG 2/12, with
   **5 wrong definitive LinkRAG answers**. The human review worksheet is ready; **review pending**.
   See `eval/real/blind_negd_890571/REPORT.md`.

Tests: 36 passed (26 earlier + 8 real-structure regressions + 2 baseline tests).

## Session 3 (2026-11-06): repair round

1. **Preserved.** Frozen code, labels and raw first-run outputs of both earlier families are hash-listed in
   `eval/real/PRESERVED.sha256` and checked by `tests/test_preserved.py`. 890571 is a disclosed regression set from
   2026-11-06.
2. **Reviewer export rebuilt** (`scripts/review_kit.py`). The old PDF stopped midway through B10. The new kit has three
   parts in a fixed order:
   - Part A: the consultant determines the answer, pages and passages from the PDFs alone;
   - Part B: the three anonymous outputs, with all 36 citation judgments;
   - Part C: the coding agent's draft.

   Each part has a CSV, a completeness check and a rendered final page. `scripts/review_import.py` validates a
   returned worksheet and scores it separately (`human_adjudicated.*`); original scores are never overwritten. The
   reviewer page was republished with the same order: step 1 is locked before any output is shown, and document
   answerability is recorded apart from product scope (`scope.json`).
3. **Five wrong answers reproduced** on the frozen code (`scripts/repro_890571.py`, `repro/before_v0.3.0`). Fixes:
   - wrapped table cells rebuilt into one row, keeping page, table, row range and column provenance (schema v3,
     `chunks.provenance`, shown in citations);
   - "Relevant Content from RFE" read as restated text;
   - a corrigendum without an ID attributed to the tender whose documents it quotes word for word;
   - "As per RFE" read as a confirmation that is cited;
   - "As per Sl. No. N" resolved to row N (depth 3, loops refused);
   - "ok" read as accepting the bidder's proposition only when exactly one exists; otherwise the row is shown and
     no verdict is given;
   - figures that bidders requested are not read as the bidder's own figure, and "what applies?" is kept apart from
     "do we qualify?";
   - scoring bands are not thresholds;
   - a numbered all-caps heading starts a new clause;
   - questions about evidence acceptance get no verdict.

   `tests/test_repair_round.py` has 28 tests: 26 fail on the frozen backend and 2 are minimal-pair controls.
4. **Post-fix regression run** on 890571 (labelled as such). LinkRAG went from 1 correct / 6 wrong definitive to
   7 correct / 0 wrong. BM25 has one unsafe answer left (B03, wrong page cited). Synthetic suites are unchanged
   field by field. NeGD 885957: LinkRAG is unchanged at 4/4, and N1 now passes for both BM25 baselines
   (`runs/5_post_repair_round`).
5. **Frozen again** (`snapshots/v0.4.0_pre_fresh`). A new family was chosen by a pre-written rule
   (`eval/real/fresh_selection.md`): NeGD consulting organisations, 2023_DIT_786826_2, nine files. Questions and labels
   were hashed before the single run. Result: 0 wrong definitive answers and 0/10 correct for all three systems.
   Every in-scope question was abstained on because of tender attribution (`eval/real/fresh_negd_786826/REPORT.md`).
   Consultant kit ready; **review pending**.

Tests: 68 passed.

## Session 4 (2026-11-06): document identity and table interpretation

786826 became a disclosed regression family. Its first run, `PRE_RUN.sha256` and freeze are unchanged and preserved.

1. **Reconciled scoring** (`scripts/outcomes.py`, `scripts/regression_report.py`). Each case gets exactly one
   outcome class per system, and each measure has its own denominator. Wrong values are kept apart from inadequate
   citations. On 890571, LinkRAG's first-run "5 wrong" splits into 2 wrong values (B03, B06) and 3 right values with
   the wrong page (B01, B02, B11).

   786826's F08 was the only correct case in its first run, and it is not diagnostic. The same "not in the evidence"
   sentence answered F01, whose requirement exists.
2. **Evidence-backed document association** (`backend/identity.py`, schema v4, table `association_decisions`).
   - **Matching.** Candidates are found after normalising spelling, whitespace and punctuation.
   - **Evidence types.** Stated ID, file number, quoted table cells (checked against the page), quoted title,
     issuer-archive row, and cited date. Contradicting file numbers or dates refute a candidate.
   - **Threshold.** An association needs one strong item, or two medium items of different types.
   - **CPPP suffixes.** Suffixes `_1` and `_2` linked to each other are held as a conflict, never merged.
   - **Review.** Unresolved and conflicting documents are listed at `GET /v1/packs/{id}/associations`, and in the UI
     with Confirm and Reject. A reviewer's decision is stored apart from the automatic result. Answers that rely on it
     are marked, so automatic and manually confirmed runs can be measured separately.
   - **Pending documents.** Rules from a document awaiting review produce a `document_association` request, not an
     answer.
3. **Bounded OCR** (`backend/ocr.py`, Windows.Media.Ocr).
   - Scope: only unreadable pages among a document's first two, at most two pages, and only to read role, ID, own
     date, cited date and file number.
   - Validation: each reading is re-read on a 400 dpi crop. A reading that differs is shown as unresolved and never
     becomes metadata.
   - Storage: page images, text and provenance are kept (`ocr_pages`; endpoints under `/documents/{doc}/ocr`).
   - OCR text never becomes a passage or a rule.
4. **Roles and tables together.** Reproduced on frozen v0.4.0 (`repro/identity_before_v0.4.0`):
   - Corrigendum-2 was classed as an annexure;
   - two bogus Rs. 1 Crore turnover rules;
   - an EMD rule from "Column 4";
   - Rs. 10 Crores read as a base requirement.

   All are fixed (`repro/identity_after_v0.5.0`):
   - headers are carried across pages only when the columns overlap;
   - continuation rows are merged;
   - table kinds are recognised: eligibility, scoring, pre-bid response;
   - roles come from the document's own heading;
   - restated text is recognised.
5. **Counterexamples first** (`tests/test_identity.py`, 13 tests; all fail on v0.4.0):
   - similar titles of distinct tenders;
   - conflicting suffixes;
   - a revision with no metadata;
   - several amendments in date order, with unrelated scoring and rate amounts kept out;
   - an unconfirmed OCR reading;
   - renaming and upload order;
   - a pre-bid table continuing without its header.
6. **Regression runs** through the normal upload and ask flow. 885957 run 6: LinkRAG 4/4, BM25 3/4. 890571: LinkRAG
   9/12 (7/7 in scope, 0 unsafe), BM25 5/12 with one inadequate citation. 786826: 7 association requests caused by
   the suffix conflict, 0 unsafe.

   With an agent-diagnostic decision, F01 and F02 ask for an assessment date where the labels expect the final
   value. That is a policy question for the consultant. All answers were confirmed identical on the frozen code
   (`eval/real/freeze_check_v0.5.0/`).
7. **Frozen** as `snapshots/v0.5.0_pre_fresh` (05:01:24Z, 81 tests).

   **Selection.** Rule v1 (`eval/real/fresh2_selection.md`) found no family. Amendment v2 is a disclosed deviation,
   written before any document was opened. It selected C-DAC's AI Service Providers RFE
   (C-DAC/GPU/01/2026, 2026_DIT_929273_1).

   **Result of one run.**
   - Automatic coverage: 2 of 3 documents associated; the RFE needs one decision; no OCR needed.
   - Answer quality: 1/12 correct, 0 definitive answers, 0 unsafe, 4 association requests.
   - First failing stages: identity (split ID cell, "Ref No" pattern) and rule interpretation (net worth with "also",
     no EMD rule).
   - Misleading "not found" wording while the base waits for review.
   - Wrong corrigendum issue dates from date-change tables.
   - Kit ready; **review pending** (`eval/real/fresh_cdac_asp/REPORT.md`).

Tests: 81 passed.

## Session 5 (2026-11-06): release round, v0.6.0

C-DAC is disclosed development data from this session. Its first run is preserved, and its failures were reproduced on v0.5.0 (`eval/real/fresh_cdac_asp/repro/before_v0.5.0`).

1. **Absence answers name their blocker.**
   - The reason is one of: awaiting association, not_retrieved (including an accepted change that was not retrieved), unassociated, not_interpreted, unreadable, confirmed_absence. The relevant pages are listed.
   - LinkRAG reserves the rules of documents that are pending review.
   - Scoring counts only a confirmed absence as correct.
2. **Identity from document structure.**
   - A split CPPP Tender ID cell is rebuilt only from the "Tender ID" field, in CPPP order, with one underscore per separator.
   - RFE reference labels are read as reference numbers.
   - Date-change table columns are not issue dates.
3. **Rules.**
   - "should also have" is read as a requirement cue.
   - A Bid Securing Declaration in lieu of an EMD means no deposit for all bidders, or an exemption for a named category.
   - A band that earns marks is never an eligibility rule.
4. **Review flow in the browser.**
   - The association list shows evidence, page links, conflicting IDs, OCR readings and decisions, with Confirm, Reject, "Reject instead" and Clear.
   - After a decision, every rule is re-derived and the last answer is recomputed.
   - Schema v5 stores the decision kind (human or simulation) and the evidence shown, in an append-only log.
   - Answers carry `association_basis`. Decision files used by scripts count as simulations unless they say `"actor_kind": "human"`.
5. **Verification.** 104 tests pass. Browser checks pass on a clean start and after a restart. Synthetic suites are unchanged. Packaged as `dist/linkrag_beta_v0.6.0.zip` (`RELEASE.md`).
6. **Not done.**
   - A fresh family with scanned pages.
   - Human review.
   - Database-wide FTS statistics affect BM25 abstentions (a known blocker).

## Release gates (updated)

| Gate | State |
|---|---|
| Authentic public tender pack with provenance | done: NeGD 885957 (diagnostic), 890571 and 786826 (both now disclosed), C-DAC 929273 (fresh, different issuer); PDFs git-ignored, hashes recorded |
| Human-reviewed labels, reviewer-confirmed citation support | **pending** (no consultant verdicts yet) |
| Accuracy on unseen real documents | **missed**: C-DAC fresh family 0/6 in scope without a reviewer's association decision |
| Zero wrong definitive answers on real documents | met on C-DAC, 786826 and LinkRAG's 890571 run; **missed** for BM25 on 890571 (B11 cites a restatement) |
| Manually confirmed association run | **pending**: no human decision exists; the agent-diagnostic runs are labelled as such |

## Next steps

1. A tender consultant completes the reviews without seeing the keys. Part A comes first in every case.
   - 890571 first run: the reviewer page https://claude.ai/artifact/T3kMDxsxWG2fp3AqBbZsz4 (share as Contributor) or
     `eval/real/blind_negd_890571/review/`.
   - 890571 post-fix outputs: `regression_post_fix/review/`.
   - 786826: `eval/real/fresh_negd_786826/review/`.
   - C-DAC: `eval/real/fresh_cdac_asp/review/`.

   Import each with `scripts.review_import`; human-adjudicated scores stay separate. The consultant also decides the
   786826 suffix conflict, the C-DAC RFE association, and the assessment-date policy (F01/F02 vs synthetic H18).
2. C-DAC findings, to fix only as a disclosed round (that family then stops being fresh):
   - keep underscores in table-cell IDs;
   - read "RFE Ref No / Tender Reference Number" as a reference number;
   - reject table column headers ("Existing date", "Revised date") as issue-date cues;
   - reserve the rules of a pending base document in the context, and say "awaiting association" rather than
     "not found";
   - "should also have" as a requirement cue;
   - "in lieu of EMD … Bid Securing Declaration";
   - scoring bullets that contain "minimum".
3. Then freeze and open another untouched family by a written rule, ideally one with scanned pages so that OCR is
   exercised.
4. Earlier items still open: incremental re-derivation for large packs, F07's "work experience" vocabulary, and a
   real-provider test of model-assisted mode on fictional data.
