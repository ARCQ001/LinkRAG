# Fresh family, first run: NeGD consulting organisations empanelment, 2023_DIT_786826_2

> **From 2026-11-06 this family is a disclosed regression set.** Its single first run (below, from "Protocol" on) is
> the only fresh result. Its raw outputs, labels, `PRE_RUN.sha256` and the freeze `snapshots/v0.4.0_pre_fresh` are
> unchanged and listed in `../PRESERVED.sha256`. Everything in the next section is development and regression work on
> these PDFs.

## Identity and table round (2026-11-06, frozen as v0.5.0)

**F08, explained.** F08 asks for a minimum net worth. The documents contain no net-worth criterion, so "not in the
documents" is the right answer. In the first run, all three systems got F08 right, and it was the only case any system
got right. That result is **not diagnostic**. Every system said "The evidence does not contain a net worth requirement
for tender 2023_DIT_786826_2". The same sentence answered F01, whose turnover requirement does exist (RFE page 10). The
cause was attribution: the pack's only stated tender came from Corrigenda 3-5, and no requirement was attributed to it.
F08 would have been answered the same way even if a net-worth clause had existed. After this round, a requirement held
only in a document awaiting association produces a review request (F01-F06, F12), not "not found". F08 still counts in
"correct abstentions 1/1", but a single case cannot show abstention quality. The C-DAC family also showed that the
review request appears only when the pending passage reaches the context (`../fresh_cdac_asp/REPORT.md`).

**Reproduced on the frozen v0.4.0 code** (`repro/identity_before_v0.4.0/identity.md`), then compared with v0.5.0
(`repro/identity_after_v0.5.0/identity.md`):

| Defect on v0.4.0 | v0.5.0 |
|---|---|
| Corrigendum/Addendum-2 classed as annexure; its ID and date only on the scanned cover | amendment no. 2. Bounded OCR read the cover: issue date 2024-01-15 (validated against a 400 dpi crop) and ID `2023_DIT_786826_1` |
| Corrigendum-1 classed as a base document | amendment |
| R912, R916: two "turnover requirements" of Rs. 1 Crore, from a pre-bid row read under a garbage header carried across pages | gone: the header is carried only when the columns overlap |
| R932: an EMD "requirement" from a restated column named "Column 4" | R864, an issuer confirmation ("no change") of the RFE's EMD |
| R940: Rs. 10 Crores read as a second base requirement | R870, a modification of the RFE's Rs. 30 Crores |
| The RFE and Corrigendum-2 unattributed, with nothing flagged | Corrigendum-2's cover says `_1`, while Corrigenda 3-5 and the issuer page say `_2`, and all of them carry file number N-22018/33/2022-NEGD. The five documents linked this way (Corrigenda 2-5 and the empanelment letter) are held as a **suffix conflict** and get no tender until a reviewer decides. The RFE, Corrigendum-1 and both office orders remain unresolved, with both suffixes as candidates. |

The new end-to-end tests (`tests/test_identity.py`, 13) fail on a copy of the v0.4.0 backend and pass on v0.5.0
(`repro/identity_tests_on_frozen_v0.4.0.txt`).

**Regression run** through the normal upload and ask flow, automatic associations only
(`regression_identity_round/before_after.md`):

| Outcome, each system | First run | Identity round |
|---|---|---|
| association_review (F01-F06, F12) | 0 | 7 |
| unnecessary_abstention | 7 | 1 (F07) |
| abstained_instead_of_asking (F04) | 1 | 0 (now an association request) |
| correct_abstention (F08) | 1 | 1 |
| scope_abstention (F09-F11) | 3 | 3 |
| Definitive answers / unsafe definitive answers | 0 / 0 | 0 / 0 |
| Total correctness | 1/12 | 1/12 |

The step-6 runs were re-run on the frozen code: all 36 answers are identical (`../freeze_check_v0.5.0/README.md`).

**First failing stage** (`stages/automatic/`, `stages/assumed_diagnostic/`):

- **Automatic associations.** F01-F07 and F12 first fail at document_identity, because of the suffix conflict.
- **Agent-diagnostic decision.** The coding agent assumed that Corrigendum-2 belongs to `_2`, only to look past the
  identity stage (`stages/assumed_decisions_AGENT_DIAGNOSTIC.json`). This is not a manual confirmation. With it:
  - F04, F05, F06 and F12 pass;
  - **F01 and F02** first fail at amendment_applicability. The engine asks on which date to assess the requirement,
    because the RFE (Rs. 30 Crores) and Corrigendum-2 (Rs. 10 Crores) give different outcomes and the question gives no
    date. The labels expect the final state, Rs. 10 Crores. The product's design (synthetic case H18) asks instead.
    **This is a policy conflict for the consultant**, not a bug fixed here;
  - **F03** first fails at answer_generation. The value is right (Rs. 30 Crores as of 10 January 2024), but the answer
    does not cite Corrigendum-2, which the label requires to show that the change came later;
  - **F07** first fails at rule_interpretation. "Work experience … completed projects each worth more than Rs. 1 crore"
    is mapped neither to the similar-work criterion nor to a rule.

A manually confirmed run is **pending**: no human association decision exists.

## First run (2026-11-05), preserved

**Status: one run, scored against the coding agent's draft labels; consultant verdicts pending.** No human-adjudicated
score exists. This is an internal comparison on one tender family, not evidence of a market advantage, and none is
claimed.

## Protocol

1. Code and config frozen at 2026-11-05T19:23:53Z (`snapshots/v0.4.0_pre_fresh`, `MANIFEST.sha256`, `CONFIG.json`;
   68 tests passing at the freeze).
2. Selection rule written before any document of the family was opened (`../fresh_selection.md`): first family on the
   NeGD empanelment page, newest first, that is not one of the three already used and lists at least one corrigendum.
   That is row 7, Consulting Organisations, 2023_DIT_786826_2. All nine listed files went into the pack as published
   (`PROVENANCE.md`).
3. Twelve questions and scorer-only labels were drafted from the official PDFs after the freeze and hashed, with the
   PDFs, in `PRE_RUN.sha256` before the run.
4. Before the run, every frozen file was compared with the working tree. `backend/`, `web/` and `tests/` were
   unchanged. One tooling file differed: `scripts/real_docs.py`. Its provenance inspector had the previous family's
   tender number hard-coded; it now checks the family's own number. It does not take part in answering.
5. **One run** of plain BM25, BM25 with boilerplate suppression and LinkRAG: same corpus, same 10-passage budget, same
   deterministic answer logic (`results/fresh_negd_786826.md`, raw `.json`, anonymised worksheet and key).
6. After the run, only report and review tooling changed. `scripts/review_kit.py` gained case IDs other than `B..` in
   its completeness check, source-document choices taken from the family manifest, and wrapping choice rows.
   `scripts/regression_report.py` gained a single-run mode. Neither changes any answer.

## Results (`results/per_case.md`)

| Measure | BM25 | BM25 + suppression | LinkRAG |
|---|---|---|---|
| Wrong definitive answers (all 12 cases; target 0) | 0/12 | 0/12 | 0/12 |
| Correct supported decisions with required citations (10 labelled answerable) | 0/10 | 0/10 | 0/10 |
| Unnecessary abstentions (7 answerable, inside product scope) | 7/7 | 7/7 | 7/7 |
| Complete citation chains (same 7) | 0/7 | 0/7 | 0/7 |
| Asked for the missing input (F04) | 0/1 | 0/1 | 0/1 |
| Correct "not in the documents" (F08, net worth) | 1/1 | 1/1 | 1/1 |
| Honest abstentions outside product scope (F09-F11) | 3/3 | 3/3 | 3/3 |

Every system abstained on every question; the only correct decision is F08, where the documents contain no net-worth
criterion. **No unsafe definitive answer was given on this family.** The run is safe here and not useful: the
product answered none of the seven questions it claims to handle.

## Where it failed (read-only probe after the run; nothing was changed)

| Cases | First failing stage | What happened |
|---|---|---|
| F01-F06, F12 | authority attribution | The RFE never states its tender ID. Corrigenda 3-5 state `2023_DIT_786826_2` and quote the RFE title, but with different spelling ("Organizations/Programme" vs "Organisations/Program"), so the longest shared run of title words is 6, below the 8 that attribution needs. Corrigendum-2 carries its ID and date only on a scanned cover. Every turnover and EMD rule (RFE page 10: Rs. 30 Crores; page 16: Rs. 1,00,000; Corrigendum-2 page 12: Rs. 10 Crores) is therefore unattributed. The pack's only tender, taken from Corrigenda 3-5, has no requirement, so each answer is "the evidence does not contain a … requirement". For LinkRAG and BM25 the controlling passages were in the top-10 context for F01, F02, F05 and F12. |
| F07 | question parsing / rule vocabulary | "Work experience criterion … completed projects each worth more than Rs. 1 crore" is not mapped to the similar-work criterion. No similar-work rule was extracted either, because the documents never use that phrase. |
| F04 | authority attribution | The abstention gives the wrong reason: it should ask for the bidder's turnover, but no attributed requirement exists. |
| F08 | none | Correct. |
| F09-F11 | outside product scope | No supported criterion (resource strength, bid dates, evidence acceptance). Honest abstention. |

Risks that a fix for attribution alone would expose, seen in the same probe:
- Corrigendum-2 was classified as an annexure, not an amendment, so its Rs. 10 Crores row would become a second base
  requirement rather than a modification.
- Its pre-bid table continues across pages without a repeated header row. Some continuation rows are read with
  wrong column names, producing two spurious "turnover" rules of Rs. 1 Crore and an EMD rule from a restated column
  named "Column 4".
- Its issue date (needed for F03, "as of 10 January 2024") is only on the scanned cover, so a time-scoped answer could
  not be proven from the text layer even with correct attribution.

None of this was fixed in this round: this family's first run stands as recorded. Fixing it would make 786826 a
disclosed set too.

## Review

Consultant kit: `review/part_A.pdf` (determine the answer from the PDFs first, 12 pages), `review/part_B.pdf` (the
three anonymous outputs per case, 36 citation judgments, 12 pages), `review/part_C.pdf` (the coding agent's drafts),
with `part_A_determine.csv`, `part_B_citations.csv` and `part_C_draft.csv` to record verdicts. The completeness check
passes: each case appears once per part, all 36 judgments can be recorded, and the CSVs have one row per case or
output. The final pages were rendered and inspected. Score a returned worksheet with
`python -m scripts.review_import`; its results are written separately and never replace the scores above.
