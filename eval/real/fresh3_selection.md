# Fresh family with scanned pages from a new issuer: selection rule (written before any listing was read)

Recorded 2026-11-06 (local), after the freeze of release build v0.6.1 (`snapshots/v0.6.1_release`, frozen
2026-11-06T10:14:36Z). NeGD, Digital India Corporation and C-DAC are excluded: every earlier family came from them.

**Rule.** Try these issuers in this order. Use the first whose public tenders listing can be read without login or
captcha.

1. NIELIT (National Institute of Electronics & Information Technology): https://www.nielit.gov.in/content/tenders
2. STPI (Software Technology Parks of India): https://stpi.in/en/tenders
3. ERNET India: https://ernet.in/tenders
4. UIDAI (Unique Identification Authority of India): https://uidai.gov.in/en/about-uidai/work-with-uidai/tenders.html

On that listing, going from the newest entry, take the first tender family that meets all three conditions:

- **(a)** It lists a base tender document (RFP, RFE, RFQ, NIT, EOI or tender document) and at least one corrigendum,
  addendum or pre-bid response. All of them must be PDF links that download without login.
- **(b)** Its base document is in English.
- **(c)** At least one page of one of its documents has no text layer. This is decided only by the text-layer check of
  `scripts/real_docs.py inspect` after download. Nothing in the documents is read to apply it.

Rules for checking families:
- At most five families per issuer are checked; then the next issuer.
- Every family checked and skipped is recorded with the condition it failed.
- Downloads of skipped families are deleted and never used.
- If no issuer qualifies, stop and report that.
- The chosen family is accepted whatever it contains, with every document the issuer lists for it.

Questions and expected answers are drafted from the official PDFs after acquisition. The scanned pages are read as
images. Those drafts go only into the scorer's label file, hashed before the run, and stay pending until a consultant
submits verdicts. The three systems run once on the frozen build, with automatic associations only. The first-run
outputs are kept unchanged.

## Applying the rule (listings read 2026-11-06 local; no document opened or downloaded)

Each listing was fetched with curl (HTTP status shown) and rendered in headless Edge, because some pages build their
content with JavaScript. Only the visible listing text was read.

| Order | Issuer page | Result |
|---|---|---|
| 1 | NIELIT https://www.nielit.gov.in/content/tenders | HTTP 200, but it is a JavaScript application. Rendered, it shows "Page Not Found – The page you are looking for does not exist". The automated fetcher also failed certificate verification. **Not readable.** |
| 2 | STPI https://stpi.in/en/tenders | HTTP 200. Rendered, the "Tenders" page lists **no entries** ("Page Last Updated on: 25-01-2021"). No qualifying family. |
| 3 | ERNET India https://ernet.in/tenders | Rendered: "Page not found – The requested page "/tenders" could not be found". **Not readable.** |
| 4 | UIDAI https://uidai.gov.in/en/about-uidai/work-with-uidai/tenders.html | Rendered: "Web Page Blocked! … Attack ID 20000051" (a web application firewall). **Not readable.** |

**The rule selected no family, so it stops here, as written.** No amendment was made. Writing one after seeing the
listings would be a second protocol deviation; it needs the owner's approval first. One option: the issuers' tender
pages found through their home-page navigation, or the CPPP archive of each issuer. No family with scanned pages has
been evaluated on v0.6.1.
