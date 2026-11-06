# Blind evaluation: NeGD call centre empanelment, 2025_DIT_890571_1

> **From 2026-11-06 this family is a disclosed regression set, not a blind set.** Its first run (below, preserved
> byte for byte in `results/` and listed in `../PRESERVED.sha256`) is the only blind result. The five wrong LinkRAG
> answers were then reproduced and fixed, so later runs on these PDFs are regression runs.

## Identity and table round (2026-11-06, frozen as v0.5.0)

**The first run, reconciled.** The first run's "5/10 wrong definitive decisions" for LinkRAG mixed two different
failures. Counted once per case (`regression_identity_round/before_after.md`, "before" column):

| First run, LinkRAG | Cases | What was wrong |
|---|---|---|
| wrong_value | B03, B06 | B03 read the ₹25 crore in the question as the bidder's own turnover and answered "does not meet". B06 gave Rs 5,00,000 where the MSE exemption applies. |
| inadequate_citations | B01, B02, B11 | The value (₹40 crore) and the outcome were right, but the answer cited the page-20 scoring row instead of the page-12 eligibility row. |
| unsupported_definitive | B04 | Answered where it should have asked whether the bidder is an MSE. |
| correct_answer / correct_clarification | B05 / B12 | |
| unnecessary_abstention / scope_abstention | B07 / B08-B10 | |

For both BM25 variants, the first run had:
- correct_answer: B05;
- unsupported_definitive: B04;
- abstained_instead_of_asking: B12;
- unnecessary abstentions on B01-B03, B06, B07 and B11;
- scope abstentions on B08-B10.

**Associations on v0.5.0** (`stages/identity/identity.md`):
- `Document.pdf` states N-21/180/2025-DIC.
- `Corrigendum.pdf` is inferred to belong to it, because it restates 23 table cells of the RFE (strong evidence) and
  shares the issuer-archive row.
- The Letter of Empanelment is classed as a post-award document. Its tender stays unresolved. The OCR read its file
  number as "N-21/180/2025-DlC", and the 400 dpi crop read it differently. That reading is **shown for review**; it is
  not used as metadata.

**Regression run**, automatic associations only (`regression_identity_round/before_after.md`):

| Outcome | BM25 | BM25 + suppression | LinkRAG |
|---|---|---|---|
| correct_answer | 3 (B01, B02, B07) | 1 (B07) | 7 (B01-B03, B05-B07, B11) |
| correct_clarification | 2 (B04, B12) | 1 (B04) | 2 (B04, B12) |
| inadequate_citations | 1 (B11) | 0 | 0 |
| abstained_instead_of_asking | 0 | 1 (B12) | 0 |
| unnecessary_abstention | 3 (B03, B05, B06) | 6 | 0 |
| scope_abstention | 3 | 3 | 3 |
| **Total correctness** | 5/12 | 2/12 | 9/12 |
| Wrong values / unsupported definitive answers | 0 / 0 | 0 / 0 | 0 / 0 |

Remaining failures:
- **BM25 B11** answers ₹40 crore with inadequate citations. It cites the annexure restatement on page 41
  (clause 26.22), not page 12.
- **BM25 B03** now abstains. In the post-fix run it had cited page 20.
- **Both BM25 variants still lose B05.** Retrieval keeps the page-17 EMD passage out of the top 10.

The stage probe finds no failing stage for LinkRAG on B01, B02, B03, B06 and B11 (`stages/automatic/`). The step-6
runs were re-run on the frozen code: all 36 answers are identical (`../freeze_check_v0.5.0/README.md`). Labels are
still the coding agent's drafts, so no human-adjudicated score exists.

## Repair round (2026-11-06): reproduction, fixes, post-fix regression run

- **Reproduction** on the frozen v0.3.0 code (`repro/before_v0.3.0/repro.md`): first failing stage B01, B02, B11:
  PDF/table extraction (the turnover cell wraps over 8 physical rows under row-spanning SN/Requirement cells, so no
  passage held the requirement); B03: PDF/table extraction, then authority, retrieval, applicability and question
  parsing (₹25 crore read as the bidder's own turnover); B06: authority attribution (the corrigendum states no tender
  ID, and the "ok" accepting the MSE exemption was never read as an issuer ruling). After the fixes all five pass
  (`repro/after_v0.4.0/repro.md`). The regression tests fail on a copy of the frozen backend and pass now
  (`repro/regression_tests_on_frozen_v0.3.0.txt`: 26 fail; the 2 that pass are the own-figure controls of the
  parse pairs, which already worked).
- **Post-fix regression run** (`regression_post_fix/blind_negd_890571.md`, labelled as such in the file; per-case
  before/after: `regression_post_fix/before_after.md`). Same PDFs, questions, budget and answer logic for all systems.

| Measure | BM25 before → after | BM25 + suppression before → after | LinkRAG before → after |
|---|---|---|---|
| Wrong definitive answers (all 12 cases) | 1/12 → 1/12 | 1/12 → 0/12 | 6/12 → 0/12 |
| Correct supported decisions with required citations (10 answerable) | 1/10 → 3/10 | 1/10 → 1/10 | 1/10 → 7/10 |
| Unnecessary abstentions (7 answerable, inside product scope) | 6/7 → 3/7 | 6/7 → 6/7 | 1/7 → 0/7 |
| Complete citation chains (same 7) | 1/7 → 3/7 | 1/7 → 1/7 | 1/7 → 7/7 |
| Asked for the missing input (B04, B12) | 0/2 → 2/2 | 0/2 → 1/2 | 1/2 → 2/2 |
| Honest abstentions outside product scope (B08-B10) | 3/3 → 3/3 | 3/3 → 3/3 | 3/3 → 3/3 |

"Wrong definitive" now counts all 12 cases: the first run's LinkRAG total of 6 is the 5 wrong answers on answerable
cases plus B04, a missing-input case answered definitively. Remaining unsafe definitive answer after the fixes:
**BM25 B03** (₹40 crores is right, but it cites the technical-evaluation row on page 20 instead of the eligibility row
on page 12). BM25 and BM25 + suppression also lost B05: the corrigendum rows are now whole passages and push the
page-17 EMD passage out of the BM25 top 10. Labels are still the coding agent's drafts; no consultant verdicts exist,
so no human-adjudicated score is reported. Reviewer kit for the post-fix outputs: `regression_post_fix/review/`.

**Original status (first run): provisional, human review pending.** The expected answers were drafted by the coding agent after the
freeze. A reviewer must validate them, and must judge whether each answer's citations support it. Two ways to do that:
- **Reviewer page** (private until shared): https://claude.ai/artifact/T3kMDxsxWG2fp3AqBbZsz4. Verdicts save to its
  database collection `reviews`, one document per reviewer. Only the owner and Editors can read them; read them with
  ArtifactData `list`. Saving needs Contributor access inside the owner's organization. Reviewers from outside it use
  the page's "Copy my verdicts" button or the CSV below.
- **CSV:** `results/blind_negd_890571_reviewer_worksheet.csv`. The answer key `results/…_reviewer_key.json` maps the anonymised
answers to systems; keep it from the reviewer until the worksheet is complete. **Reviewer-confirmed citation support:
pending (no reviewer was available in this session).** This is an internal comparison on one tender family. It is not
evidence of a market advantage, and none is claimed.

## Protocol

1. System code and config were frozen at 2026-11-05T18:07:03Z (`snapshots/v0.3.0_pre_blind`, `MANIFEST.sha256`,
   `CONFIG.json`). Before the run, the `backend/` and `web/` hashes were checked again: unchanged.
2. The family was chosen afterwards by a rule written down before any document was opened (`../blind_selection.md`):
   the newest NeGD family with a corrigendum that had not been used for development.
3. Corpus: every document the issuer lists for this family, uploaded as published through the normal upload endpoint
   (`PROVENANCE.md`). That is the RFE (47 pages), "Corrigendum 1" (5 pages, a pre-bid query/response table) and the
   Letter of Empanelment.
4. Twelve questions (`questions.json`). Their expected answers live only in `labels.json`, which only the scorer reads.
   Every gold quote was checked against the raw PDF page text, independently of the system.
5. One run, comparing plain BM25, BM25 with boilerplate suppression, and LinkRAG. All three used the same corpus, the
   same 10-passage budget and the same deterministic answer logic.

## Results (`results/blind_negd_890571.md`, raw: `.json`)

| Metric | BM25 | BM25 + suppression | LinkRAG |
|---|---|---|---|
| Correct decision, all 12 | 1/12 | 1/12 | 2/12 |
| Correct decision with required citations, answerable (10) | 1/10 | 1/10 | 1/10 |
| Complete evidence in top 10, multi-document answerable (2) | 0/2 | 0/2 | 1/2 |
| **Wrong definitive decision on an answerable question** | 0/10 | 0/10 | **5/10** |
| Definitive decision where the right answer was to ask (2) | 1/2 | 1/2 | 1/2 |
| Reviewer-confirmed citation support | pending | pending | pending |
| Displayed citations that resolve to pack, page and quote | 2/2 | 2/2 | 8/8 |

**Reading.**
- All three systems fail this family.
- LinkRAG answers more often, but five of its definitive answers are wrong or wrongly cited, while the BM25 variants
  mostly abstain. On real documents like these, that makes LinkRAG the riskier system, not the better one.
- Boilerplate suppression changed nothing here.

## What failed, by question and stage

| Q | Expected | LinkRAG answer | First failing stage | Cause |
|---|---|---|---|---|
| B01 min turnover | ₹40 Cr, RFE p12 | ₹40 Cr, but cites **p20** | PDF/table extraction | RFE p12 table: every wrapped line of a cell became its own row ("(AAT) of at least ₹ 40 crores" separated from "Turnover"), so no rule came from p12. Only a p20 technical-scoring fragment held both words |
| B02 ₹30 Cr, do we meet? | No; p12 | "No", cites p20 | PDF/table extraction | Same. The value is right but the authority is wrong (p20 is a scoring criterion with a different FY range) |
| B03 after the ₹25 Cr requests | ₹40 Cr; p12 + Corr. Sl. 2 "As per RFE" | read "₹25 crore" as the bidder's own turnover and said "does not meet" | answer generation (question parsing) + extraction | A threshold mentioned in the question was taken as the bidder's value. "As per RFE" rulings are not modelled |
| B04 EMD, category unknown | ask: MSE or not | Rs 5,00,000 (all systems) | authority attribution | The MSE exemption exists only as a vendor statement answered "ok" (Sl. 1). Rulings that reference another row ("ok", "As per Sl. No. 1") are not understood |
| B05 EMD, not an MSE | Rs 5,00,000, p17 | ✅ all systems | — | — |
| B06 EMD for an MSE | exempt, Corr. Sl. 1 | Rs 5,00,000 | authority attribution | Same as B04. The corrigendum has no tender number or title, so its rules were not attributed to the tender either |
| B07 positive net worth? | required, p12 | `insufficient_evidence` (all) | PDF/table extraction | "The Bidder must have a" and "positive net worth in the" sit in separate rows, so no rule |
| B08 CA certificate for net worth? | yes, Corr. Sl. 4 "Ok" | `insufficient_evidence` (all) | out of scope | Evidence-acceptance questions are not supported. The abstention was honest |
| B09 security deposit | Rs 5,00,000, Corr. Sl. 27 | `insufficient_evidence` (all) | out of scope | Criterion not supported; honest abstention |
| B10 seat capacity | 50 seats, p13 / Sl. 24 | `insufficient_evidence` (all) | out of scope | Criterion not supported; honest abstention |
| B11 is an MSE exempt from turnover? | no, ₹40 Cr still applies | ₹40 Cr, cites p20 | PDF/table extraction | Same as B01 |
| B12 do we meet turnover? (no value given) | ask for turnover | ✅ asks (LinkRAG); BM25 variants `insufficient` | retrieval (BM25) | — |

There is also a latent issue: the "Relevant Content from RFE" column is not recognised as restated text. It produced
"modification" rules (including a `100 Crore` scoring slab) that stayed harmless only because the corrigendum had no
tender attribution.

## Not done, by design

None of these failures was fixed. Fixing them now would turn this blind set into development data. The fixes and a
**new** untouched family are listed as next steps in `docs/PROGRESS.md`:
- rebuild multi-line table cells;
- treat "Relevant Content from RFE" as restated text;
- resolve "ok" and "As per Sl. No. N" rulings;
- stop reading thresholds quoted in a question as the bidder's own value.
