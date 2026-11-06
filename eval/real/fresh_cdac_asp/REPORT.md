# Fresh family from a different issuer, first run: C-DAC RFE C-DAC/GPU/01/2026 (2026_DIT_929273_1)

> **From the release round (2026-11-06) this family is disclosed development data.** Its first run below, its labels,
> `PRE_RUN.sha256` and the v0.5.0 freeze are unchanged and preserved. The failures were reproduced on v0.5.0 through
> the normal upload and ask endpoints (`repro/before_v0.5.0/`) and repaired:
>
> - the split CPPP Tender ID cell is rebuilt only from its field, in CPPP order;
> - "RFE Ref No / Tender Reference Number" are read as reference numbers;
> - date-change table columns are no longer issue dates;
> - net worth is read with words between "should" and "have";
> - a Bid Securing Declaration in lieu of an EMD is understood;
> - scoring slabs never become eligibility rules;
> - an abstention names its blocker.
>
> Release-round run (`regression_release_round/before_after.md`), first run → release:
>
> | System | Total correct | Answerable in scope |
> |---|---|---|
> | LinkRAG | 0/12 → 7/12 | 6/6 |
> | BM25 | 0/12 → 6/12 | 6/6 |
> | BM25 + suppression | 0/12 → 6/12 | 6/6 |
>
> No system gave a wrong value or an unsupported definitive answer. Every stage passes (`repro/after_release_round/`).
>
> G12's first-run abstention is re-scored as `unconfirmed_absence`: the RFE was unassociated, so the absence was
> never established. The v0.6.0 release called G12 a confirmed absence. That was unsupported, because page 20 says
> "Previous Similar Experience". In v0.6.1 the answer is `not_interpreted` and lists that page, so G12 is not counted
> correct; the release-round counts above already reflect it. These are development results on a family the repairs were made
> for, not a fresh evaluation.

**Status: one run, scored against the coding agent's draft labels; consultant verdicts pending.** No human-adjudicated
score exists. The run used automatic associations only. A manually confirmed run has not been made, because no human
association decision exists yet. This is an internal result on one tender family. It is not evidence of a market
advantage, and none is claimed.

## Protocol

1. The repaired implementation was frozen at 2026-11-06T05:01:24Z (`snapshots/v0.5.0_pre_fresh`, `MANIFEST.sha256`,
   `CONFIG.json`; 81 tests passing at the freeze). Every earlier family came from NeGD or Digital India Corporation;
   this one comes from C-DAC.
2. The selection rule was written before any listing was read (`../fresh2_selection.md`). Rule v1 selected no family:
   - the C-DAC tenders page listed no corrigenda;
   - NICSI keeps its corrigenda on GeM;
   - MeitY returned HTTP 403.

   **Amendment v2 is a protocol deviation.** It was written after v1 came up empty and before any document of any
   family was opened. It adds the listing pages each issuer links for tender-type entries. Under v2 the family is
   entry 4 of the C-DAC "Expression of Interest" list. It has three documents, all uploaded as published
   (`PROVENANCE.md`): the RFE (47 pages) and two date-change corrigenda (2 pages each).
3. The following were drafted from the official PDFs after the freeze: twelve questions, scorer-only labels, the scope
   file (`scope.json`) and the diagnostic expectations (`repro_spec.json`). They were hashed together with the PDFs and
   the selection record in `PRE_RUN.sha256` at 05:15:32Z. The run started at 05:15:54Z. All hashes still verify.
4. Before the run, `backend/`, `web/` and `tests/` were identical to the snapshot. One tooling file differed,
   `scripts/real_docs.py`: its inspector accepts non-numeric tender IDs, and its downloader appends `.pdf` to URLs
   without an extension. It takes no part in answering.
5. **One run** of plain BM25, BM25 with boilerplate suppression and LinkRAG:
   - live server on 127.0.0.1:8051;
   - same corpus, same 10-passage budget, same deterministic answer logic;
   - no association decisions (`association_decisions: []` in the raw results);
   - outputs in `results/fresh_cdac_asp.md`, the raw `.json`, and the anonymised worksheet and key.
6. After the run, only report and diagnostic tooling changed, and no answer changed:
   - `scripts/regression_report.py` wrote `results/per_case.md`;
   - `scripts/review_kit.py` built `review/`;
   - `scripts/stage_probe.py` gained a criterion check. Its rule check had matched only the rule kind and value, so a
     turnover rule in the same passage passed a net-worth case. It now also requires the case's criterion from
     `scope.json`. This moved G05 and G06 from amendment_applicability to rule_interpretation. The probes of 890571,
     786826 and this family were re-run with it: no other first failing stage changed.

## Automatic coverage

| Item | Result |
|---|---|
| Documents | 3 |
| Associated automatically | 2 of 3: both corrigenda (each states Tender ID 2026_DIT_929273_1) |
| Needs a reviewer's decision | 1: the RFE. Its only evidence is the issuer-archive row, reached through both corrigenda. That is two items of the same type, both medium, and association needs one strong item or two medium items of different types. |
| Suffix conflicts | 0 |
| Roles | RFE: base. Corrigenda: amendment. All correct. |
| Issue dates | RFE 2026-10-07: correct. Corrigendum 1: 2026-10-22, **wrong** (published 13-Oct-2026). Corrigendum 2: 2026-10-29, **wrong** (published 27-Oct-2026). Both were taken from the date-change table (see remaining failures). |
| OCR | 0 pages: no page is scanned. OCR is not exercised by this family. |
| Unresolved OCR readings | 0 |

## Answer quality (`results/per_case.md`)

All three systems gave the same outcome on every case.

| Outcome (each case counted once) | Count per system |
|---|---|
| correct_abstention (G12: the documents set no similar-work value) | 1 |
| association_review (G01, G02, G03, G07: asked a reviewer to confirm the RFE's tender) | 4 |
| abstained_instead_of_asking (G04) | 1 |
| unnecessary_abstention (G05 net worth, G06 EMD) | 2 |
| scope_abstention (G08-G11: outside the supported criteria) | 4 |
| **total** | 12 |

| Measure (explicit denominator) | Each system |
|---|---|
| Definitive answers given | 0 |
| Answerable accuracy, inside product scope | 0/6 |
| Answerable accuracy, all answerable cases | 0/10 |
| Correct clarifications | 0/1 |
| Correct abstentions | 1/1 |
| Unsupported definitive answers | 0/2 |
| Wrong value, outcome or tender | 0/10 |
| Right value, inadequate citations | 0/10 |
| Unnecessary abstentions (answerable, inside scope) | 2/6 |
| Asked to confirm a document's tender | 4/12 |
| Total correctness | 1/12 |

**No unsafe definitive answer was given.** The product answered none of the six answerable questions inside its
scope without help. Four of them wait for a single association decision.

## Manual review this family needs

1. **One association decision.** Confirm or reject that `index.aspx_id_tenders_ASP-RFE.pdf` belongs to
   2026_DIT_929273_1. Do it in the web UI ("Document associations to review") or with
   `POST /v1/packs/{id}/associations`. A confirmed decision is stored separately, so automatic and manually confirmed
   runs stay separately measurable.
2. **Consultant review of the labels and citations** with the kit in `review/`.

**Diagnostic, not a measured or manual result.** The coding agent assumed the RFE decision only to look past the
identity stage (`stages/assumed_decisions_AGENT_DIAGNOSTIC.json`, `stages/assumed_diagnostic/`). Results under that
assumption:
- G01, G02, G03 and G07 return Rs. 120 Crore with the outcome the labels expect, citing RFE page 16 only;
- G04 asks for the bidder's turnover;
- G05 and G06 still abstain.

## First failing stage (`stages/automatic/`, `stages/assumed_diagnostic/`)

| Case | Automatic associations | With the agent's assumed RFE decision (diagnostic) |
|---|---|---|
| G01-G03, G07 | document_identity | pass |
| G04 | document_identity; retrieval also failed | pass (asks for the bidder's turnover) |
| G05 | document_identity; rule_interpretation also failed | **rule_interpretation** |
| G06 | document_identity; rule_interpretation also failed | **rule_interpretation** |

G08-G11 are outside the product's criteria. G12 is correct.

## Remaining failures found on this family (not fixed: the code stays frozen for this run)

| Stage | Defect | Effect here |
|---|---|---|
| pdf_table_extraction → document_identity | In the CPPP table on RFE page 2, the cell "2026_DIT_929273_1" is stored as "2026 DIT 929273 1 _ _ _": the underscore glyphs are moved after the digits. | The RFE's own Tender ID is not read. |
| document_identity | "RFE Ref No", "Tender Reference Number" and "Reference Number: C-DAC/GPU/01/2026" are not recognised as a reference number: the pattern requires an "F. No." or "File No." prefix. | The strong RFE-to-corrigenda match on the shared reference number is missed. |
| document_identity | The corrigenda word the title differently ("…for provisioning of AI Compute Services"). | No title evidence. Only the issuer archive remains, which is not enough on its own (by design). |
| document_identity (metadata) | Issue date cue: a table cell "Revised date: 22-10-2026" or "Existing date: 29-10-2026" is read as the document's date. The real publication dates are only in the CPPP printout on page 2. | Wrong issue dates are published as established metadata. No answer here depends on them, but an as-of question would. |
| retrieval / decision | When the base document waits for review, its rules are not reserved in the context. | G04, G05 and G06 answer "The evidence does not contain a … requirement". The requirement exists, so the reason is misleading. It is an abstention, not a definitive answer, but the wording can be misread as "no requirement". |
| rule_interpretation | "The Bidder should **also** have Positive Net Worth": the requirement cue needs "should have" with nothing in between. | No net-worth rule (G05). |
| rule_interpretation | "In lieu of the Earnest Money Deposit (EMD), the bidder must submit a Bid Securing Declaration" has no representation. Only a reference rule is extracted. | No EMD rule (G06). |
| rule_interpretation | The technical-scoring bullet on page 20, "minimum ₹120 crore: 10 marks", is extracted as turnover requirement R114. It is prose, not a table row with a scoring header, and "minimum" passes the threshold cue. | Same value as the eligibility threshold, so no wrong value. It is listed among the pending evidence of G01-G03 and G07. A scoring slab with a different amount would become a false requirement. |

## Review

The consultant kit:
- `review/part_A.pdf` (12 pages): determine each answer from the PDFs first;
- `review/part_B.pdf` (15 pages): the three anonymous outputs per case, 36 citation judgments;
- `review/part_C.pdf` (4 pages): the coding agent's drafts;
- `part_A_determine.csv`, `part_B_citations.csv` and `part_C_draft.csv` record the verdicts.

The completeness check passes: each case appears once per part, and all 36 judgments can be recorded. Sample pages
were rendered and inspected. Score a returned worksheet with `python -m scripts.review_import`. Its results are
written separately and never replace the scores above.
