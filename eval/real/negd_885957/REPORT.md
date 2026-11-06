# Real-document diagnostic: NeGD 2025_DIT_885957_1 (disclosed, not blind)

**Nature.** These four cases were named by the owner before the run, so they are a diagnostic, not a benchmark. The
expected answers were drafted by the coding agent from the PDFs (`diagnostic_gold.json`) and still need human review.
Every answer below came through the normal upload and ask HTTP endpoints of a live server. All raw outputs are kept,
including failures, under `runs/`.

**Corpus (as of 20 December 2025).** Original RFE `Tender-Doc.pdf` (100 pages), Corrigendum-I as archived
(`CB_20251121173949-2.pdf`, 4 scanned pages), the pre-bid meeting notice, and Corrigendum/Addendum `document-3.pdf`
dated 16.12.2025 (208 pages). Excluded: duplicates B and C, and the later Corrigendum III/IV/V and the 2026 re-opening
(see `PROVENANCE.md`).

| Case | Question (abridged) | Expected (agent draft, pending review) | Required evidence |
|---|---|---|---|
| N1 revised turnover | non-MSME bidder, minimum turnover on 20 Dec 2025 | **INR 25 crore** | RFE p32 (INR 50 Cr) + Corr. p8 (INR 25 Cr) |
| N2 exemption evidence across pages | MSME: evidence to claim turnover exemption | **Exempt**; DPIIT / Udyam certificate | RFE p32 + Corr. p8 + Corr. p9 |
| N3 deleted net worth | is positive net worth needed on 20 Dec 2025 | **Not required** (clause removed) | RFE p32 + Corr. p9 |
| N4 bidder suggestion vs ruling | MSME turnover after pre-bid queries | **Exempt**, not the ₹200 Cr / INR 5 Cr / ₹15 Cr that bidders suggested | RFE p32 + Corr. p8 |

## Before: first run on frozen code (`runs/1_before_frozen`)

The code was frozen in `snapshots/v0.2.1_pre_negd` (hashes and config in `MANIFEST.sha256` and `CONFIG.json`) and
served from that snapshot. Result: **0 of 4 correct for both BM25 and LinkRAG**; all eight answers were
`insufficient_evidence`. The scanned Corrigendum-I **failed ingestion** ("No selectable text found").

`diagnosis_v2.md` checks every stage for every answer (`diagnosis.json` keeps the first, simpler classifier's output):

| Case | First failing step (both systems) | Other failing checks | What actually happened |
|---|---|---|---|
| N1 | authority attribution | retrieval, amendment applicability, answer | No document got a tender: the RFE never states its ID, and the CPPP form `2025_DIT_885957_1` was not recognised. Without a tender LinkRAG could not reserve its chain, so Corr. p8 was not retrieved |
| N2 | authority attribution | amendment applicability, answer | Same tender failure. The revised INR 25 Cr rule was also given the scope `[msme, startup]` from the next sentence, which says those categories are *exempt* |
| N3 | authority attribution | amendment applicability, answer | No rule at all for "positive net worth" (no amount), and no notion of a deleted clause |
| N4 | authority attribution | retrieval, amendment applicability, answer | **Latent:** Corrigendum 2 produced 16 "modification" rules, including bidder suggestions (₹200 Cr p179, ₹15 Cr p199, INR 5 Cr p206) and restated RFE text ("Statement as per RFE", "Existing Covenants"). They stayed unlinked only because the tender was unknown |

The text of every gold quote was extracted correctly. PDF/table extraction was **not** the first failure, but two
extraction defects fed the attribution errors:
- merged table header cells became "Column 8–11", so revised cells lost their "Revised Covenants" label;
- a nested "existing" table lost its context.

## Fixes (each tied to a failure reproduced in these runs)

| # | Change | Failure it fixes (where reproduced) | Regression test (fails on frozen code, passes now) |
|---|---|---|---|
| 1 | Recognise CPPP tender IDs. A base document with no ID takes the tender of a document that quotes ≥ 8 consecutive words of its title. "Request for Empanelment" counts as a base document | Tender `None` on every document; RFE role `other` (run 1) | `test_cppp_tender_id_and_rfe_attributed_by_quoted_title` |
| 2 | Keep fully scanned PDFs as `partial`, list the pages, and route answers to review | Corrigendum-I ingestion failed (run 1) | `test_fully_scanned_corrigendum_is_kept_and_routes_answers_to_review` |
| 3 | Carry merged table headers to the right; give nested tables their outer column's name; only issuer cells (Revised / Response) and neutral cells may create rules; drop wrapped header fragments | 16 rules from bidder and restated cells (run 1 database) | `test_bidder_suggestions_and_restated_text_never_become_rules`, `test_revised_column_applies_and_existing_column_is_ignored` |
| 4 | Exemption rules ("are exempted from this Criterion"). An exemption sentence no longer sets the scope of the revised value. Inside one document, a provision for the bidder's category beats a general one | INR 25 Cr rule scoped to `[msme, startup]` (runs 1–2) | `test_exemption_with_evidence_continuing_on_next_page`, `test_revised_column_…` |
| 5 | A cell that ends mid-sentence continues in the same column on the next page; the continuation is cited as its own source | Evidence on Corr. p9 not linked to p8 (run 1) | `test_exemption_with_evidence_continuing_on_next_page` |
| 6 | Non-monetary requirement ("positive net worth") and deletion rules ("This clause is removed") | No net-worth rule and no deletion (runs 1–2) | `test_deleted_non_monetary_clause_is_not_required` |
| 7 | Issuer and issue date only from the document's own first page or letter header; skip dates in sentences that refer to another document ("vide …, dated 18.11.2025") | Issuer "CA" taken from "certificate issued by CA" on a later page, which blocked every amendment link. Issue dates 2020-11-12 and 2025-11-18 were wrong; the corrigendum is dated 16.12.2025 (run 2) | `test_issuer_and_issue_date_come_from_the_documents_own_header` |
| 8 | Split a numbered heading glued onto the previous list ("…evaluation. 5.2 Eligibility …") | Answers said "clause 5.1.4" for the turnover row of section 5.2 (run 3) | `test_numbered_heading_glued_to_previous_list_starts_a_new_clause` |

Disclosed rather than hidden:
- **Preventive change, no reproduced failure.** If a base document states the same requirement twice with the
  same value, an implicit amendment link is accepted for both instead of becoming an ambiguity. No test exercises it.
  It is in the frozen blind version, so it was kept.
- **Reverted.** A change for header-only tables was based on a wrong hypothesis and was removed.

All 26 earlier tests still pass; 36 tests pass in total. Re-run on the current code, the synthetic suites gave the same
numbers as the previous post-holdout run (dev 10/10 vs BM25 6/10; held-out 30/30 vs 10/30; a tie without distractors).
Those files are in `eval/results/post_negd_fixes/`. The frozen synthetic result files were not touched.

## Intermediate run (kept on purpose): `runs/2_after_fixes`

After fixes 1–6, tender attribution worked, but every amendment link stayed a review candidate. The cause was the
wrong issuer "CA" (fixed later in fix 7). The engine then gave **7 wrong definitive answers**: INR 50 Cr instead of
INR 25 Cr, and "positive net worth required" instead of "not required". Fixing one stage can expose a more dangerous
failure further down the pipeline.

## After: final code (`runs/4_after_final`)

| Case | BM25 | BM25 + boilerplate suppression | LinkRAG |
|---|---|---|---|
| N1 revised turnover | **wrong `supported`: INR 50 crore** (retrieval missed Corr. p8) | **wrong `supported`: INR 50 crore** | ✅ INR 25 crore (RFE p32 + Corr. p8) |
| N2 exemption evidence across pages | ✅ exempt; cites p8 and continuation p9 | ✅ | ✅ |
| N3 deleted net worth | ✅ not required (RFE p32 + Corr. p9) | ✅ | ✅ |
| N4 bidder suggestion vs ruling | `insufficient_evidence` (retrieval) | `insufficient_evidence` | ✅ exempt; no bidder value used |
| **Correct** | **2/4** | **2/4** | **4/4** |

Every answer carries `review_required`, because the archived Corrigendum-I has no text layer.

The BM25 N1 failure matters beyond this case. When the amendment is not in the context, the shared answer generator
states the base rule as current. LinkRAG avoids this here only because it found the link. If link discovery misses an
amendment, it would fail the same way.

## Still open after the fixes

- A discretionary mention in the RFE ("MSMEs/startups may be considered for exemption") is classed as a modification
  inside the base document. It is unused, but wrong.
- A corrigendum without a number is labelled just "Amendment"; quotes keep line-break artifacts ("MSM Es").
- There is no OCR, so Corrigendum-I stays unreadable.
- Four disclosed cases cannot show general accuracy. See the blind evaluation in `../blind_negd_890571/REPORT.md`.
