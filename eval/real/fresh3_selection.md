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

## Amendment v2 (approved by the owner on 2026-11-06, written before any further listing was read)

The owner approved continuing under the revised instructions proposed above. This is a disclosed protocol deviation.

- **Same issuers, same order, same conditions (a), (b) and (c), same limit of five families per issuer.**
- **Listing page.** For each issuer, the listing is the page linked as "Tender" or "Tenders" from its home page or main
  menu. An archived or old website linked from the home page counts too, and so does a tenders page that site links.
  The home pages are https://www.nielit.gov.in, https://stpi.in, https://ernet.in and https://uidai.gov.in.
- **Fallback.** If none of those pages can be read without login or captcha, the issuer's entries in the CPPP archive
  (https://eprocure.gov.in) are used. This applies only if they can be read without login or captcha.
- **Everything else in the rule stands.** The family is accepted whatever it contains. Condition (c) is decided only
  by the text-layer check after download. Skipped families are recorded and their downloads deleted.

## Applying amendment v2 (2026-11-06 local)

Listings were rendered in headless Edge. Candidate families were downloaded with `scripts.real_docs acquire` into
their own folder, and checked for condition (c) only with `scripts.real_docs inspect` (pages without a text layer).
No document content was read. Downloads of every skipped family were deleted. Hash prefixes are kept below as the
record.

| Issuer | Listing used | Family (page order) | Result |
|---|---|---|---|
| NIELIT | Home page https://www.nielit.gov.in has no Tender link, only "Old Website" (https://www.nielit.in/), which has no Tender link either. CPPP fallback: the organisation-wise list needs a captcha before it shows any tender. | — | **Not readable** |
| STPI | https://stpi.in/en/main-tenders, from the main menu ("निविदाएं" / Tenders): "no active records". Its "Archive Tenders" tab: https://stpi.in/en/archive-tenders | 1. Empanelment of Software Development Agencies (2026_DIT_920778_1): RFP 24 pp, Corrigendum 1 29 pp, NIT 1 p (sha256 25f72c1d…, c21e787f…, 775df8b5…) | fails (c): every page has a text layer |
| | | 2. Wi-fi access points (GEM/2026/B/7430061): RFP only | fails (a) |
| | | 3. Network devices (GEM/2026/B/7562151): RFP 8 pp, Corrigendum 7 pp (64cecd57…, c56ed670…) | fails (c) |
| | | 4. EoI Professional Services (cancelled): RFP 56 pp, Corrigendum-1 1 p, NIT 3 pp (5ffa7ee4…, b787d51c…, fcf741bd…) | fails (c) |
| | | 5. Event management, AI Impact Expo (GeM 8553907): RFP 6 pp, Responses to Queries 8 pp, RFP 75 pp (4e6160f8…, 0d70f718…, 0b58e785…) | fails (c); five-family limit reached |
| ERNET India | https://ernet.in/tender, from the main menu ("निविदाएं"). Its archive page lists the same three entries. | 1. Cyber security solutions (GeM 10127383): bid document only | fails (a) |
| | | 2. CAMC of IT equipment (GeM 9783565): bid document only | fails (a) |
| | | 3. ICT in KGBVs (GeM 9545022): bid 9 pp, corrigendum 2 pp, extension notice 1 p (94b1fa91…, 8d69a98e…, 5438dbe7…) | fails (c) |
| UIDAI | Home page https://uidai.gov.in: the name did not resolve (ERR_NAME_NOT_RESOLVED); the tenders URL earlier returned a firewall block. CPPP fallback needs a captcha. | — | **Not readable** |

**Amendment v2 selected no family either.** Every family that could be checked had a text layer on every page. No
scanned-page family has been evaluated on the frozen v0.6.1 build. Going further needs another owner decision, for
example:
- more issuers;
- relaxing condition (c);
- a CPPP route through the browser where the owner enters the captcha.
