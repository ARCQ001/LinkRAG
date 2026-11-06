# LinkRAG AI — tender evidence beta (local)

Answers one question for Indian tender consultants reviewing English tender packs:

> **For this bidder and lot, what rule applies as of this date, and which passages establish it?**

You upload the documents of a tender pack in any order and ask a question. LinkRAG finds the cross-document
links itself (base clause → amendment/exception → definition), decides which rule applies for the bidder
category, lot and date, and shows verbatim quotes with clickable physical PDF pages. Nothing depends on file
names. When the documents do not establish which tender a document belongs to, the answer asks a reviewer to
confirm it instead of guessing.

Answers assess **one criterion only** (e.g. turnover), never full bid eligibility. Status is always one of
`supported`, `needs_input`, `conflicting_evidence`, `insufficient_evidence`.

This is a **local beta**: one process, one data folder, no login. The demo and evaluation documents are fictional.
**Release notes, supported scope, verified checks and known blockers: [RELEASE.md](RELEASE.md).**

## Quickstart (Windows PowerShell)

Tested on Windows 11 with Python 3.12.6 (Python 3.11 was not installed on the test machine, so 3.11 is untested;
3.11–3.13 should work). Calling the venv interpreter directly avoids PowerShell activation-policy problems.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt      # or requirements-tested.txt for exact versions
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
# In a second PowerShell in the same folder
.\.venv\Scripts\python.exe -m scripts.seed_demo --url http://127.0.0.1:8000
.\.venv\Scripts\python.exe -m scripts.evaluate --suite heldout --compare bm25,linkrag
```

Open **http://127.0.0.1:8000** and select the pack **Demo T-17 (fictional)**. For the association review flow,
also run `.\.venv\Scripts\python.exe -m scripts.seed_review_demo --url http://127.0.0.1:8000` and select
**Review demo (fictional)** (walkthrough in RELEASE.md).

Other commands:

| Command | Purpose |
|---|---|
| `python -m scripts.fixtures` | Regenerate the fictional demo PDFs and the dev/held-out suites (deterministic). |
| `python -m scripts.evaluate --suite dev` | Development suite (the only data used for tuning). |
| `python -m scripts.evaluate --suite heldout --no-distractors` | Held-out suite without the boilerplate distractor PDFs. |
| `python -m scripts.evaluate --suite heldout --url http://127.0.0.1:8000` | Same benchmark against a running server. |
| `python -m scripts.scale_smoke --pdfs 100` | Ingest 100 distinct PDFs into one pack and time queries. |
| `python -m scripts.browser_check --url http://127.0.0.1:8000` | Optional browser run (needs `pip install playwright` and Edge/Chrome). |
| `python -m scripts.browser_review_check --url http://127.0.0.1:8000 [--reuse]` | Browser run of the review flow: ambiguous association, confirm, recomputed answer, citation, reject, invalidation; `--reuse` after a restart checks persistence. |
| `python -I scripts/real_docs.py acquire eval/real/negd_885957/sources.json external/negd_885957` | Re-download the official NeGD PDFs (git-ignored) and record hashes. `inspect` writes provenance. |
| `python -m scripts.real_diagnostic --url … --db … --spec … --gold … --out …` | Disclosed real-document diagnostic with per-stage failure classification. |
| `python -m scripts.evaluate --manifest eval/real/blind_negd_890571/manifest.json --compare bm25,bm25_suppressed,linkrag --worksheet` | Blind real-document run plus an anonymised reviewer worksheet. Each upload sends the family's `sources.json` entry as its `source`. Add `--run-label "…"` to state what kind of run it is (e.g. a post-fix regression run). Add `--associations <decisions.json>` to apply reviewers' association decisions before asking; they are recorded in the results, so a manually confirmed run stays separate from an automatic one. |
| `python -m scripts.stage_probe --family eval/real/fresh_cdac_asp --out eval/real/fresh_cdac_asp/stages/automatic` | Per case, the first failing stage (table extraction, document identity, retrieval, rule interpretation, amendment applicability, answer generation) through the normal upload and ask endpoints. Later stages are still checked. With `--assume <decisions.json>` the output is labelled a diagnostic, never a manually confirmed result. |
| `python -m scripts.identity_probe --manifest eval/real/fresh_cdac_asp/manifest.json --out …` | Roles, tenders, association evidence and criterion rules of a family; runs on any code version (`--no-sources` omits the archive rows). |
| `python -m scripts.review_kit --family eval/real/fresh_negd_786826 --results results/fresh_negd_786826.json --key results/fresh_negd_786826_reviewer_key.json --out review` | Printable consultant kit (Part A determine, Part B citations, Part C draft) with CSVs and a completeness check. |
| `python -m scripts.review_import --kit … --results … --key …` | Validate a returned worksheet and write human-adjudicated scores next to (never over) the original scores. |
| `python -m scripts.repro_890571 --code-dir snapshots/v0.3.0_pre_blind --out …` | Reproduce the 890571 failures on any code version and name each case's first failing stage. |
| `python -m scripts.regression_report --family … [--before …] --after … --out …` | Reconciled per-case report, before/after or single run. Each case gets exactly one outcome class (`scripts/outcomes.py`), and each measure has its own denominator. Wrong values are kept apart from inadequate citations. |

## 90-second demo

1. Select **Demo T-17 (fictional)**. Point at *Documents in pack*: four PDFs uploaded in shuffled order; each
   shows its detected tender (T-17 or T-71), role, issue date and effective date.
2. Click **Check** with the preset question: *"Our registered micro-enterprise has ₹3 crore turnover and is bidding
   for Lot B. Do we meet the turnover requirement on 2 July 2026?"* → **SUPPORTED · Yes, for this criterion**:
   ₹2 crore applies (clause 4.2 of T-17 as modified by Amendment No. 1, effective 1 July 2026). The chain cites the
   base clause (page 3), the amendment (page 2), the Annexure C definition and its accepted evidence (page 1).
   The warning beside the decision says T-71 was excluded.
3. Click **Open page 3** and **Open page 2**: the original PDF opens at that physical page with the quote alongside.
4. Type `A` in **Lot** → **No**: ₹5 crore base rule. Clear the lot, set the date to 30 June 2026 → base rule again.
5. Clear the date and replace "Our registered micro-enterprise" with "Our firm" → **NEEDS INPUT** with the single
   follow-up that changes the outcome; click **registered micro enterprise** → Yes again.
6. Select **Demo T-17 conflict (fictional)** and ask with date 2 August 2026 → **CONFLICTING EVIDENCE**: two
   Amendment No. 2 revisions (₹2.5 crore vs ₹1.5 crore) with both excerpts, unresolved.
7. Select **Demo competitor pack (fictional)** → ₹7 crore there; the first pack is unaffected (isolation).

## How it works

1. **Index once.** PDF/TXT → physical pages (unreadable scanned pages are listed) → paragraph/clause passages with
   offsets → SQLite FTS5. Dedupe by SHA-256 happens before any parsing. Each upload is a durable job; the document,
   its pack membership and all derived rules/links are published in **one transaction**, so partial indexes are
   never visible. After every upload the whole pack is re-derived, so amendment-first and base-first orders give
   the same links.
2. **Identity.** A document's role comes from its own heading.
   - **Evidence for its tender:** stated ID, file number, table cells it quotes or that quote it, quoted title,
     issuer-archive row, cited dates.
   - **Thresholds:** one strong item, or two medium items of different types.
   - **When evidence is short or conflicting** (e.g. CPPP suffixes `_1` vs `_2`), the document waits for a reviewer.
     Answers that depend on it ask for that decision.
3. **Rules.** A deterministic parser extracts requirements, modifications, definitions and references: clause
   labels, tender IDs, amounts (₹/Rs./INR, crore/lakh, normalized for comparison, displayed as written), lots,
   bidder categories (built-in list plus terms and aliases defined in the pack), effective/issue dates and
   amendment language.
4. **Links** (typed, directional, pack-scoped): `amends`, `exception_to`, `defines`, `references`,
   `conflicts_with`. A link is *accepted* only when tender identity, clause (or, without a clause ID, a unique
   same-subject requirement with compatible lot scope), issuing authority and lot scope check out. Everything else
   stays a *candidate* shown as a review warning, never used for a verdict. Same clause number in another tender
   ⇒ no link.
5. **Answer.** Retrieval reserves context slots for the discovered chain, then fills with pack-scoped BM25
   (budget 10 passages). The decision enumerates the unknown inputs (category, lot, date); if they change the
   outcome it asks for exactly those (`needs_input`). Precedence comes only from the documents (explicit
   supersession, or higher amendment number **and** later stated issue date) — never upload time, file name or
   model confidence. Every supported answer is validated (passage in pack, quote at stored offsets, value and lot
   inside the quote) or downgraded.

## Modes

- **Deterministic (default, offline).** No API key needed; all demo and benchmark results use this mode.
- **Model-assisted (optional).** Requires the server-side env var `OPENAI_API_KEY` **and** an explicit per-pack
  opt-in: `PATCH /v1/packs/{id}` with `{"model_assist": true}`. Timeout 20 s, 500 output tokens, 6,000 input
  characters and 50 calls per pack per process. The model can only propose `model_proposed` links between already
  retrieved passages; they never change a decision status. Provider failure returns the deterministic result with
  a warning. Not tested against a real provider in this build.
- The starter's generic Q&A (`/v1/ask`, "Generic Q&A" tab) still works on the default pack.

## API

Legacy (default pack only, unchanged response shapes): `GET /`, `GET /v1/health`, `GET|POST /v1/documents`,
`POST /v1/ask`, `GET /v1/graph`. OpenAPI docs at `/docs`.

| Endpoint | Contract |
|---|---|
| `POST /v1/packs` · `GET /v1/packs` · `GET|PATCH /v1/packs/{id}` | Create/list packs; detected tenders, categories, lots; model-assist opt-in. |
| `POST /v1/packs/{id}/documents` | One file per request. 202 + job, or 200 + existing membership for the same bytes. Optional form field `source`: JSON with `url`, `archive_page`, `archive_row`, `archive_ids` (where the file was published; used as issuer-archive evidence). |
| `GET /v1/packs/{id}/associations` · `POST /v1/packs/{id}/associations` | Documents whose tender is unresolved, unassociated or in conflict, with their evidence, plus suffix conflicts. POST `{document_id, tender_id, decision: confirm\|reject\|clear, reviewer, note, actor_kind: human\|simulation}` stores the decision apart from the automatic result, re-derives every rule of the pack and returns the rule counts before and after. Answers carry `association_basis` (automatic, human_review, simulated_review) and `pack_revision`. |
| `GET /v1/packs/{id}/associations/log` | Append-only log of every decision: previous decision, evidence shown, reviewer, kind, rule counts. |
| `GET /v1/packs/{id}/documents/{doc_id}/ocr` · `…/ocr/{page}/image` · `…/ocr/{page}/crop/{index}` | Identity OCR records of scanned pages: text, readings with their validation status, page image and the crop each reading was checked against. |
| `GET /v1/packs/{id}/documents` · `GET /v1/packs/{id}/jobs[/{job_id}]` | States `queued`, `processing`, `ready`, `partial`, `failed`, `interrupted`; counts; warnings. |
| `POST /v1/packs/{id}/jobs/{job_id}/retry` | Re-run a failed or interrupted job from the stored original. |
| `POST /v1/packs/{id}/ask` | `question`, optional `bidder_category`, `lot`, `as_of` (YYYY-MM-DD), `bidder_value`, `tender_id`; `retrieval` = `linkrag` (default), `bm25` or `bm25_suppressed` (evaluation baselines). Returns `status`, `mode`, `criterion`, `conclusion` (statements with source IDs), `required_input`, `source_chain`, `links`, `warnings`, `review_required`. |
| `GET /v1/packs/{id}/documents/{doc_id}/file` | Original PDF/TXT with correct media type, after a membership check. |
| `GET /v1/packs/{id}/sources/{chunk_id}` | Exact passage, physical page, offsets and `page_url` (`…/file#page=N`). |
| `GET /v1/packs/{id}/graph` | Pack rules and typed links. |

## Data, persistence and reset

- Default database: `data/linkrag.sqlite3`, originals in `data/files/<sha256>.<ext>` (generated names). Override
  with `LINKRAG_DB_PATH`. The folder is currently inside OneDrive; for heavier use point `LINKRAG_DB_PATH` outside
  synced folders.
- **Reset:** stop the server and delete the `data` folder.
- Starter databases migrate in place (`PRAGMA user_version` 0 → 5; version 5 adds the decision kind, the evidence
  shown and the decision log) keeping document, chunk, fact and FTS IDs;
  migrated documents join the default pack and show stored text until their original is re-uploaded. Version 3 adds
  `chunks.provenance` (page, table, physical row range and columns of a rebuilt table row). Version 4 adds
  `ocr_pages` (identity OCR records), `association_decisions` (reviewers' decisions) and the upload's `source` on jobs
  and memberships. OCR page images are stored under `data/files/ocr/<sha256>/`. Rules are re-derived on
  startup, but passages are not re-extracted. A document stored before v0.4 keeps its old passages, including table
  rows split at line wraps and no provenance, until it is uploaded into a fresh database.
- On restart, queued/processing jobs become `interrupted` and can be retried; packs are re-derived when the
  parser version changes.

## Supported input and known limitations

- Text-based English PDFs and UTF-8 TXT (form feed = page break), ≤ 20 MiB and ≤ 500 pages. Encrypted PDFs are
  rejected. Scanned pages are listed as unreadable and answers that could depend on them are flagged
  `review_required`.
- **OCR is for identity only, and only on Windows** (Windows.Media.Ocr, English, through PowerShell).
  - Scope: at most two unreadable pages, both among a document's first two pages.
  - What it reads: role, tender ID, the document's own date, dates it cites and file numbers.
  - Validation: each reading is re-read on a 400 dpi crop. A reading that differs is shown for review and never used.
  - OCR text is never searchable and never becomes a rule.
  - Without Windows OCR, scanned pages simply stay unreadable.
- Criteria understood: annual turnover, net worth, similar-work value, EMD/bid security. Other questions return
  `insufficient_evidence` with related passages.
- The parser handles common phrasing ("may meet clause X with ₹Y", "stands modified … in place of …",
  "is hereby replaced", "relaxed to", "notwithstanding clause", "w.e.f.", "with effect from"). Unusual drafting,
  multi-column layouts and complex tables can be missed; ruled tables are rendered as "Header: value" rows and
  ambiguous alignment is flagged, but tables are lightly tested.
- When the question names no tender, the tender with the most documents in the pack is used (stated in a warning);
  ties ask the user.
- Category matching is lexical (with aliases defined in the pack); it does not reason about category hierarchies.
- **Release v0.6.0 (2026-11-06):** on the C-DAC family, now disclosed development data, LinkRAG answers 7 of 12
  correctly (all 6 in-scope answerable questions; G12 is an uninterpreted absence, see RELEASE.md), with no wrong definitive answer in any family. No fresh family has
  been run on this build yet, and no human review exists (RELEASE.md, "Not met").
- **Real-document status (2026-11-06, v0.5.0 first run).** On the latest untouched family, C-DAC's AI Service Providers RFE (a
  different issuer, code frozen before selection), the system gave no definitive answer:
  - 1 of 12 questions was correct (a correct "not in the documents");
  - 4 questions waited for one reviewer decision about which tender the RFE belongs to;
  - 2 in-scope questions (net worth, EMD) were missed at rule interpretation;
  - no unsafe answer.

  Earlier, the first blind family (2026-11-05) had 5 wrong definitive answers. Those were fixed on that family, which
  is now a disclosed regression set. **Do not rely on it for real client documents.** See
  `eval/real/fresh_cdac_asp/REPORT.md` and `docs/EVALUATION.md`.
- All labels (synthetic and real) were drafted by the coding agent and still need human review.
- No accounts or authorization; pack selection is not security. Keep the server on 127.0.0.1.
- Do not upload confidential client documents without permission; with model assistance enabled, passage text is
  sent to the configured provider.

See `docs/EVALUATION.md` for measured results, `docs/PROGRESS.md` for the build log and `docs/ARCHITECTURE.md`.
