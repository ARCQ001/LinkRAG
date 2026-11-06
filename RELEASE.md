# LinkRAG tender evidence beta v0.6.1 (local)

Build: `snapshots/v0.6.1_release` (freeze time in its `CONFIG.json`; v0.6.0 plus the audit corrections below). The ZIP's SHA-256 is recorded outside the ZIP, in `dist/linkrag_beta_v0.6.1.zip.sha256` and `docs/DELIVERY_v0.6.1.md`. Tested on Windows 11, Python 3.12.6, SQLite 3.45.3; exact package versions in `requirements-tested.txt` (FastAPI 0.162.0, uvicorn 0.54.0, PyMuPDF 1.28.2, pydantic 2.14.3, pytest 9.2.0; Playwright 1.64.1 only for the optional browser checks).

This is a local beta for one user on one machine. Do not rely on it for real client documents: see "Not met" below.

## What it does, and what it does not

For one qualification criterion at a time, it answers "which rule applies to this bidder, lot and date, and which
passages establish it". It cites physical PDF pages.

| Supported | Not supported |
|---|---|
| Annual turnover, net worth, similar-work value, EMD / bid security. A Bid Securing Declaration in lieu of an EMD is understood, for all bidders or for one category. | Other criteria (bank guarantees, dates, capacity, scoring marks, evidence acceptance). These get an honest "outside scope" answer with related passages. |
| English PDFs with a text layer, and UTF-8 TXT; up to 20 MiB and 500 pages. | Full bid-eligibility decisions. Questions in other languages. |
| Amendments, exemptions, deletions and pre-bid rulings across documents, uploaded in any order. | Scanned pages as content: OCR (Windows only) reads only a document's identity (role, ID, dates, file number) from its first two pages. |
| Which tender a document belongs to, from stated IDs, reference numbers, quoted text, titles, issuer archive rows and dates. When that is not established, a reviewer confirms or rejects it in the browser. | Multi-user use, login, access control. Keep it on 127.0.0.1. |

Every answer has one of four statuses: `supported`, `needs_input`, `conflicting_evidence` or `insufficient_evidence`.
An `insufficient_evidence` answer names its reason:

| Reason | Meaning |
|---|---|
| `confirmed_absence` | No readable passage mentions the criterion. |
| `not_retrieved` | The pack holds the rule, or an accepted change to it, that the retrieved evidence missed. |
| `not_interpreted` | Pages mention the criterion, but no rule was read from them. |
| `unreadable` | Pages without a text layer were not searched. |
| `unassociated` | The rule sits in a document that belongs to no tender. |

`confirmed_absence` is the strongest, and it is still a lexical check of the extracted text (see "How coverage is established").

## Start (Windows PowerShell, in the project folder)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-tested.txt
.\.venv\Scripts\python.exe -m pytest -q                      # expect: 105 passed
.\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

In a second PowerShell window, in the same folder:

```powershell
.\.venv\Scripts\python.exe -m scripts.seed_demo --url http://127.0.0.1:8000
.\.venv\Scripts\python.exe -m scripts.seed_review_demo --url http://127.0.0.1:8000
```

Open http://127.0.0.1:8000.
- **Data:** `data\linkrag.sqlite3` and `data\files\`. Set `LINKRAG_DB_PATH` to use another location; a folder outside
  OneDrive is better for heavy use.
- **Reset:** stop the server and delete `data\`.
- **Older databases:** they migrate in place (schema 0 → 5).
- **Optional browser checks:**

  ```powershell
  .\.venv\Scripts\python.exe -m pip install playwright==1.64.1
  .\.venv\Scripts\python.exe -m scripts.browser_check --url http://127.0.0.1:8000
  .\.venv\Scripts\python.exe -m scripts.browser_review_check --url http://127.0.0.1:8000
  ```

  They use the installed Edge.

## Demo walkthrough (about 5 minutes)

1. **Pack "Demo T-17 (fictional)".** Click Check with the preset question. The answer is supported: ₹2 crore applies
   and the bidder meets it. It cites the base clause (page 3), Amendment No. 1 (page 2) and the Annexure C
   definition. Click "Open page 3": the original PDF opens at that page with the quote alongside.
2. **Missing input.** In the question, replace "Our registered micro-enterprise" with "Our firm". The answer is
   `needs_input` with a single follow-up. Click "registered micro enterprise" to get the verdict.
3. **Pack "Review demo (fictional)".** Ask "What minimum average annual turnover must a bidder have?"
   - The answer asks for an association review. The RFE states reference TST-ORG/GPU/01/2026; the corrigendum states
     tender 2026_TST_555555_1 under a different reference, so their link is not established.
   - In "Document associations to review", the RFE is listed with its evidence and page links.
   - Click "Confirm 2026_TST_555555_1". The rules are re-derived and the answer is recomputed: Rs. 120 Crore, marked
     "relies on a human-confirmed association".
4. **Reject it.** Click "Reject instead". The answer is recomputed again. The requirement is no longer used, and the
   page says why: "associated with no tender".
   - Every decision is logged with reviewer, kind (human or simulation), the evidence shown, and rule counts before
     and after: `GET /v1/packs/{id}/associations/log`.
5. **Persistence.** Stop and restart the server. The decision and the log persist.

## Verification of this build

Run on 2026-11-06 against a clean data folder, through the browser (headless Edge) and the HTTP API.

| Check | Result |
|---|---|
| Clean startup, demo seeding | pass |
| Upload, ask, citation opening (`#page=N` and the served PDF; headless browsers do not render PDF pixels) | pass: 14/14 checks (`docs/browser_check_fresh.log`) |
| Review flow: list, confirm, recomputed answer, citation, reject, invalidation | pass: 9/9 (`docs/browser_review_check_fresh.log`) |
| Restart: persisted pack, decisions and log | pass: 13/13 and 4/4 (`docs/browser_check_restart.log`, `docs/browser_review_check_restart.log`) |
| Test suite | 105 passed. That includes 23 new focused regressions in `tests/test_release_round.py`: reconstructed IDs, reference labels, issue dates, net worth, Bid Securing Declaration, scoring slabs, absence reasons, review flow. |
| Synthetic suites (dev 10, held-out 30) | unchanged from the last baseline, case by case. LinkRAG 10/10 and 30/30, no wrong definitive answer. |

## Results on real documents (all disclosed; labels drafted by the coding agent, consultant review pending)

Cells give total correctness (each case counted once), as first run → this release.

| Family | BM25 | BM25 + suppression | LinkRAG | Wrong values or unsupported definitive answers |
|---|---|---|---|---|
| C-DAC C-DAC/GPU/01/2026 (12): development data since this release | 0/12 → 6/12 | 0/12 → 6/12 | 0/12 → **7/12** | 0 → 0 |
| NeGD 890571 (12), against the last round | 5/12 → 5/12 | 2/12 → 2/12 | 9/12 → 9/12 | 0; BM25 still cites a restatement on B11 |
| NeGD 786826 (12), against the last round | 0/12 → 0/12 | 0/12 → 0/12 | 0/12 → 0/12 | 0; 7 cases wait for the suffix-conflict review by design |
| NeGD 885957 (4), against run 6 | 3/4 → 2/4 | 3/4 → 2/4 | 4/4 → 4/4 | 0 (see N1 below) |

**C-DAC.** All six in-scope answerable questions are now right for every system: turnover, compliance, net worth, and
EMD (a Bid Securing Declaration). G04 asks for the bidder's value (LinkRAG); both BM25 variants abstain there instead.
The RFE now gets its tender automatically, because its split CPPP Tender ID cell is rebuilt and "RFE Ref No" is read
as a reference number.

Re-scored without any new run:
- The first-run "correct" G12 (C-DAC) and F08 (786826) now count as `unconfirmed_absence`, not correct. When they ran,
  the absence was not established: C-DAC's RFE was unassociated, and 786826 has scanned office orders that were never
  searched.
- **Corrected in v0.6.1.** v0.6.0 called G12 a confirmed absence. That was unsupported: RFE page 20 says "Previous Similar Experience", which the label itself cites. G12 is now `not_interpreted` and lists page 20, so it is not counted correct. F08 still names the unread pages.

**885957 N1 (BM25 variants).** Run 6 passed it. This run made the same four uploads after three other families in
the same database, and the base answer without the amendment would have been INR 50 crore instead of 25 crore. The
new guard withholds it and names the unretrieved amendment. Run alone, both variants pass again
(`runs/7_release_round/order_check_alone_summary.md`).

Raw outputs: `eval/real/*/regression_release_round/`, `eval/real/negd_885957/runs/7_release_round/`. C-DAC's first
run stays in `eval/real/fresh_cdac_asp/results/`, and its failures reproduced on v0.5.0 are in `repro/before_v0.5.0/`.

## How coverage is established, and what each comparison method can access

**Retrieval differs by system.**

| System | What its context contains |
|---|---|
| BM25 | the top 10 passages from the pack's SQLite FTS5 index. Results are pack-scoped, but the ranking statistics are database-wide. |
| BM25 + suppression | the same, with boilerplate passages of the pack suppressed. |
| LinkRAG | evidence-chain passages reserved first, then BM25 fill. The chain comes from the pack's rule and link index: requirements, accepted amendments, rulings, definitions, and rules from documents awaiting review. |

**The decision layer is shared by all three.** A verdict uses only the passages in the system's context. But when no
verdict is given, the blocker is named from pack-wide metadata, the same for every system:
- the rule and link index;
- the association status of each document;
- the stored text of every passage;
- the list of pages without a text layer.

So the BM25 baselines are not purely lexical whenever they abstain. In particular, the guard that withholds a base rule
while an accepted change to it was not retrieved reads the pack's link index (885957 N1). Their abstention there
relies on link knowledge that BM25 retrieval itself does not have. Their verdicts never do.

**Pages listed with an abstention** come from that index or scan. They are not retrieved evidence and not
citations, and the answer says so (`absence.pages_provenance`).

**Coverage for an absence** is established lexically.
- **What is searched:** every stored passage of the documents of the selected tender, plus documents with no tender.
- **What it looks for:** the criterion's terms, and related wording (for similar-work value: "similar experience /
  projects / services", "completed projects", "work experience").
- **Where the answer reports it:** `absence.coverage` lists the method, the terms, the number of passages searched,
  the pages without a text layer, and the documents whose tables were flagged as ambiguous. Ambiguous tables also set
  `review_required`.
- **What it cannot see:**
  - wording outside these lists;
  - text lost in extraction;
  - pages with no text layer, which are reported instead.
  That is why even `confirmed_absence` is worded as "no match", not "the documents do not contain".

## Not met, plainly

- **No human review.** Every real-document label was drafted by the coding agent. Consultant kits are ready, but no
  verdicts exist. There is no human-adjudicated score, and no human association decision on any real family. OCR
  accuracy is unverified: there is no ground truth.
- **No fresh evaluation of this build.** The repairs were made with C-DAC in view. Accuracy on an unseen family after
  this release is unknown. The planned run of a new issuer family with scanned pages was not done in this round.
- **BM25 ranking depends on the other packs in the same database.** SQLite FTS5 statistics are database-wide. Answers
  stay pack-scoped, and the guard prevents a stale rule from being stated, but abstentions vary with database
  contents. LinkRAG reserves its evidence chain and was not affected here.
- **Dates.** A corrigendum that does not date its own letter gets no issue date. The CPPP printout's publication date
  is not used.
- **786826.** Corrigendum-2's scanned cover says `_1` where the other documents say `_2`. This is held for review by
  design. F07's "work experience" wording is not mapped to similar work. Whether an undated question should get the
  final value or a date question (F01/F02) is a policy decision for the consultant.
- **Model-assisted mode** is untested against a real provider.
- **Process.** The real-family release runs were made before two final non-answering edits: the API's review list now
  also includes unassociated documents with candidates, and a test assertion was added. The answers are unaffected,
  but strictly they ran on a build one edit older than the snapshot.
