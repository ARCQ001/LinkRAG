# v0.6.1 delivery checks (2026-11-06)

Tested artifact: `dist/linkrag_beta_v0.6.1.zip`. The `dist/` folder is local only and is not tracked.

- SHA-256 `55a9ba422419164db616819174e60d43787d7ceff19b307c2dc1e84bd0b201c4`.
- Built with `git archive` from commit `07d528d`. That commit holds the frozen snapshot `snapshots/v0.6.1_release`,
  frozen at 2026-11-06T10:14:36Z.
- Building the archive again from that commit gives the same hash.

Exact commands and exit codes: `docs/delivery_v0.6.1/commands.log`. `$BASE` stands for a new empty directory, and
`$REPO` for the project folder.

## 1. Clean install from the ZIP

| Step | Outcome |
|---|---|
| Extract to a new directory; `py -3.12 -m venv .venv`; `pip install -r requirements-tested.txt` | exit 0 |
| `pytest -q` | 105 passed |
| Start `uvicorn backend.api:app --host 127.0.0.1 --port 8000`; `/v1/health` | ok, schema 5 |
| `scripts.seed_demo`, `scripts.seed_review_demo` | exit 0 |
| `scripts.browser_check`: upload, ask, citation opening (`#page=N` and the served PDF) | 14/14 pass |
| `scripts.browser_review_check`: review list, confirm, recomputed answer, citation, reject, invalidation | 9/9 pass |
| Stop the server, start it on the same data folder, run both checks with `--reuse` | 13/13 and 4/4 pass |

Playwright 1.64.1 was installed separately for the browser checks, as the release notes say. The checks used the
installed Edge in headless mode, so PDF pixels were not rendered.

## 2. Real-family smoke runs from the packaged build

Setup:
- The official PDFs were copied from the local `external/` folder. They are not in the ZIP.
- Live server on 127.0.0.1:8001, fresh database, automatic associations only.
- The packaged build includes the review-list fix: three packs list documents for review (890571: the letter;
  786826: nine documents; 885957: the scanned corrigendum).

| Family | BM25 | BM25 + suppression | LinkRAG | Unsafe definitive answers |
|---|---|---|---|---|
| C-DAC (12, disclosed) | 6/12 | 6/12 | 7/12 | 0 |
| NeGD 890571 (12) | 5/12 | 2/12 | 9/12 | BM25: 1 (B11, inadequate citations) |
| NeGD 786826 (12) | 0/12 | 0/12 | 0/12 | 0 |
| NeGD 885957 (4) | 2/4 | 2/4 | 4/4 | 0 |

Each answer is identical, field by field, to a run of the same commit from the working tree. Outputs:
`eval/real/*/regression_v0.6.1_package/` and `eval/real/negd_885957/runs/8_v0.6.1_package/`.

## 3. Audit of claims

**G12 "confirmed absence" (v0.6.0) was unsupported.**
- The check only matched the criterion's own terms. RFE page 20 says "Previous Similar Experience", and the label
  cites that page.
- v0.6.1 also matches related wording and reports G12 as `not_interpreted`, with page 20. It no longer counts as
  correct, so C-DAC LinkRAG went from 8/12 to 7/12.
- Every absence answer now carries `coverage`: method, terms, related wording, passages searched, pages without a
  text layer, and documents with ambiguous tables.
- The confirmed-absence wording says it is a lexical check.

**Amendment guard.**
- It reads the pack's rule and link index, not the retrieved context.
- For the BM25 baselines, an abstention (never a verdict) can therefore depend on link metadata that BM25 retrieval
  does not have.
- Listed pages are marked `pages_provenance`: not retrieved evidence, not citations.
- What each method can access is set out in `RELEASE.md`, "How coverage is established".

## 4. Fresh issuer family with scanned pages

**Not run.** The selection rule (`eval/real/fresh3_selection.md`) was written after the v0.6.1 freeze and before any
listing was read. It selected no family:
- NIELIT: the named page is "Page Not Found";
- STPI: no entries;
- ERNET: page not found;
- UIDAI: blocked by a web application firewall.

The rule says to stop. Amending it would be a second protocol deviation, so it waits for the owner's approval. There
are no first-run results, no OCR results and no review needs to report for a new family.

## 5. Repository and package contents

**Secrets:** none in the 602 tracked files or the ZIP. The scan covered OpenAI, GitHub, AWS and Google keys, Slack
tokens and private-key blocks. `.env.example` has an empty key, and `.env`, `data/`, `external/` and `dist/` are
ignored.

**PDFs.**
- The synthetic fixtures, demo and evaluation PDFs are fictional and generated.
- No official tender PDF is tracked or packaged.
- 12 reviewer-kit PDFs (`eval/real/*/review`, `regression_post_fix/review`) and the evaluation JSON and Markdown
  files contain verbatim excerpts of NeGD and C-DAC tender documents. **The issuers state no redistribution terms, so
  this is unclear.**

**Personal data.**
- The only e-mail addresses in tracked files are two official issuer addresses quoted from tender documents.
- No phone numbers.
- The commit author metadata contains the owner's personal e-mail address.

**Repository.** `origin` is `github.com/ARCQ001/LinkRAG`, and its visibility is **PUBLIC**. Local commits after
`d2a0d0a` were **not pushed**, because the intended target is a private repository and this one is not configured as
private.

**Blocker.** Before anything else is pushed, the owner should:
- make the repository private, or name a private one;
- decide whether the reviewer kits and quoted excerpts may be published;
- decide whether to rewrite the author e-mail to a GitHub no-reply address.

Content pushed earlier (`fcf6d8a`, `54562d5`, `d2a0d0a`) is already public and may have been cached.
