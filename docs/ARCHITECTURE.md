# Architecture and engineering decisions

## Tender mode (current release)

```
upload ──► SHA-256 dedupe ──► original stored as data/files/<digest>.<ext> ──► job (queued)
                                                                                  │ worker (2)
            extract_document: physical pages, unreadable-page detection ◄─────────┘
            identity_ocr: unreadable pages among the first 2 only (max 2), identity fields only
            segment_pages: paragraph/clause passages with page offsets
                                   │
      ONE transaction: document + pages + passages + FTS + OCR records + pack membership
                       + relink_pack (doc metadata, association, rules, typed links for the whole pack)
                                   │
ask ─► parse inputs (criterion, tender, lot, category, date, value; form overrides)
    ─► context: reserved slots for chain (base → amends/exception_to → defines → evidence) + BM25 fill (10)
    ─► decide: enumerate unknown inputs → needs_input if they change the outcome; precedence from the documents only
    ─► validate quotes/values/lots against stored passages ─► supported | needs_input | conflicting | insufficient
```

| Module | Responsibility |
|---|---|
| `backend/extraction.py` | Starter chunker (legacy) and tender-mode page/passage extraction. |
| `backend/store.py` | Migrations (`PRAGMA user_version`), packs, memberships, jobs, pack-scoped FTS, rules/links, legacy graph. |
| `backend/ingest.py` | Bounded worker pool, durable jobs, retry, atomic publish. |
| `backend/tender.py` | Rule extraction, link discovery, applicability decisions, answer assembly and validation. |
| `backend/identity.py` | Document roles from their own headings; evidence-backed association of documents with tenders. |
| `backend/ocr.py`, `backend/ocr_windows.ps1` | Bounded identity OCR (Windows.Media.Ocr) with crop re-reading. |
| `backend/provider.py` | Optional, per-pack opt-in model proposals (review only). |
| `backend/api.py` | Legacy routes (default pack) and pack routes. |

Every tender query joins through `pack_documents`, so passages, files, jobs and links from another pack are not
visible. The legacy fact graph is unchanged in shape, but now uses indexed neighbor queries scoped to the default pack.

**Tables and issuer rulings (v0.4).**

*Table rows.*
- A ruled table row is rendered as `Header: value; …`.
- A physical row whose first cell is covered by a row-spanning cell continues the logical row. Its wrapped lines are
  joined back into one cell.
- The passage carries `provenance`: page, table, physical row range, and the physical columns and rows of each cell.
  It is stored in `chunks.provenance` (schema v3) and shown in citations.
- A table row is never cut at an inline clause number.

*Cell authority.* Each cell's header decides who speaks:
- issuer: response, revised;
- restated: "Relevant Content from RFE", existing;
- bidder: query, suggestion;
- otherwise neutral.

Restated and bidder cells never create rules.

*Rulings in issuer response cells.*
- "As per RFE" is a `confirmation` linked (`confirms`) to the requirement whose value the row restates.
- "As per Sl. No. N" follows row N of the same document (depth 3, loops refused). The row then becomes a
  `confirmation` or a `reference` (`references`, `row_ref`) to row N's ruling.
- A bare "ok" turns the bidder's proposition into issuer text only when exactly one proposition exists. The rule's
  quote spans the proposition and the response.
- Anything unresolved becomes an `unresolved_ruling` (`unresolved_ruling_on`). Its row is reserved in LinkRAG's
  context, and an answer on that criterion shows it and gives no verdict.
- One document that both keeps a requirement and accepts a change to it is a conflict.

*Tender attribution* (v0.4) was replaced in v0.5 by evidence-backed association (below).

**Document identity, bounded OCR and association (v0.5, schema v4).**

*Roles.* `identity.classify_role` reads a document's own heading lines: the text layer, or validated OCR lines of a
scanned cover. It recognises:
- change notices (corrigendum, addendum, amendment), which become `amendment`;
- pre-bid response documents, which also become `amendment`;
- letters whose subject announces an outcome (empanelment, award, rate revision), office orders and work orders,
  which become `other`;
- annexures that start a document, which become `annexure`.

The file name is never used.

*Tables.* A header row is carried to the next page only when three conditions hold:
- the previous table reaches the bottom quarter of its page;
- the new table starts in the top fifth of its page;
- the columns overlap by at least 60%.

A first row with an empty serial number continues the previous page's last row. `provenance` records `header_from`
and `continues`. Each table gets a kind (eligibility, scoring, pre-bid response): amounts in a scoring table never
become requirements, and a pre-bid response table separates the bidder's proposal from the issuer's response and
from restated text.

*OCR* (`backend/ocr.py`) runs only on unreadable pages among the first two of a document, at most two pages, and stops
once identity facts are found.
- **Reading.** The page is rendered at 200 dpi. It reads the role heading, tender IDs, the document's own date, dates
  it cites, and file numbers (only with an "F. No." or "File No." prefix).
- **Validation.** Each reading is re-read on a 400 dpi crop of its line, in one batched call. A reading that differs
  stays `unresolved`. It is shown to the reviewer, with links to the page image and the crop, and is never used as
  metadata.
- **Storage.** Page images, text, engine, dpi and checks are stored in `ocr_pages`.
- **Limits.** OCR text never becomes a passage or a rule. Without Windows OCR, the scanned page stays unreadable and
  the warning says so.

*Association* (`identity.associate`, run by `relink_pack` for the whole pack).
- **Candidates.** Found after normalising spelling (e.g. "Organisations/Organizations"), whitespace and punctuation.
- **Evidence and strength.**

  | Evidence | Strength |
  |---|---|
  | stated ID | strong |
  | file number | strong |
  | quotes another document's table cells | strong at 2 or more cells |
  | quoted by another document | strong at 2 or more cells, or page-checked |
  | quoted title | medium |
  | issuer-archive row (the upload's `source`) | medium |
  | cited date | medium if exact, weak within 3 days |
  | contradicting file number or date | refutes the candidate |
- **Threshold.** An association needs one strong item, or two medium items of different types.
- **CPPP suffixes.** IDs with suffixes `_1` and `_2` that are linked to each other form a suffix conflict. Every
  document involved is held as `conflict`; suffixes are never equated.
- **Statuses.** `stated`, `inferred`, `confirmed`, `conflict`, `unresolved`, `unassociated`. The evidence,
  conflicts, candidates and ruled-out tenders are stored in the document's metadata.
- **Pending rules.** Rules from documents without an established tender carry `candidate_tenders`. They link only as
  candidates and produce a `needs_input` request with field `document_association`, not an answer.

*Review.*
- `GET /v1/packs/{id}/associations` lists documents that need review and the suffix conflicts.
- `POST /v1/packs/{id}/associations` takes `{document_id, tender_id, decision: confirm|reject|clear, reviewer, note}`.
  Decisions are stored in `association_decisions` and override the automatic result.
- Anything inferred through a decision is marked `depends_on_review`. Answers that use it are marked too, so automatic
  and manually confirmed runs stay separately measurable.
- OCR records: `GET …/documents/{doc}/ocr`, with `…/ocr/{page}/image` and `…/ocr/{page}/crop/{index}`, confined to
  the files directory.

---

Original Day-1 notes follow.

```
                 upload PDFs/TXT
                       |
                 Parse pages, split
                       |
         +-------------+-------------+
         |                           |
       FTS5                        fact extractor
         |                      (LLM or demo patterns)
         |                           |
      Search                 Entity normalization
         |                           |
         |                      Graph facts with
         |                      chunk+page evidence
         +-------------+-------------+
                       |
                 Graph expansion
                       |
                 Source-grounded QA
                       |
          Answer + citations + paths
```

Initial stack: Python/FastAPI, PyMuPDF, SQLite/FTS5; optional LLM. Chunks and facts are page-attributed. `backend/store.py` handles SQL and entity links, `backend/extraction.py` handles extraction, and `backend/api.py` handles public routes and optional answer synthesis.

**Later production-oriented stack**: FastAPI; PostgreSQL/pgvector, pg_trgm & full-text search; Redis + RQ/Celery; object storage; Neo4j only if graph access patterns justify it; React/Next.js frontend; signed URL file access and background workers. Do not introduce many databases before benchmarks.

**Differentiation candidates**: Automatic cross-file fact reconciliation, claim-level provenance, contradiction review, OKF export, incremental re-index, benchmark-driven hybrid/graph routing. These are hypotheses, not established market exclusivity.

**Graph confidence model to add**: each fact carries a precise supporting span and exact source page; LLM confidence is not the same as factual correctness. Flag contradictions for human review; keep original provenance. Never rewrite or discard facts solely because a model prefers one.

**Security**: isolate every query by tenant/workspace ID, validate uploads, enforce quotas, rate limit requests, record audit events, protect secrets, and block prompt-injection in source material. Day 1 starter is isolated to localhost only.

**OKF**: target [Google's canonical v0.2 repository](https://github.com/GoogleCloudPlatform/open-knowledge-format). OKF is a portable knowledge-document interchange format, not a substitute for retrieval or graph reasoning.

**Competitor benchmarks**: [Microsoft GraphRAG](https://github.com/microsoft/graphrag) and [LightRAG](https://github.com/HKUDS/LightRAG). Score their output on the same question+document dataset and compute/index budget as ours.
