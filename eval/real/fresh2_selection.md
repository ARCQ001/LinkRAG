# Fresh family from a different issuer: selection rule (written before any listing or document was read)

Recorded 2026-11-06 (local), after the freeze of the repaired implementation at 2026-11-06T05:01:24Z
(`snapshots/v0.5.0_pre_fresh`, `MANIFEST.sha256` 51863e6b…). NeGD and Digital India Corporation are excluded: all three
earlier families came from them.

**Rule.** Try these issuers in this order and use the first whose public tenders page can be read without login or
captcha:

1. C-DAC (Centre for Development of Advanced Computing): https://www.cdac.in/index.aspx?id=tenders
2. NICSI (National Informatics Centre Services Inc.): https://nicsi.com/tenders
3. MeitY (Ministry of Electronics and Information Technology): https://www.meity.gov.in/tenders

On that page, going from the newest entry, take the first tender family that

- (a) lists a base tender document (RFP, RFE, RFQ, NIT, EOI or tender document) and at least one corrigendum, addendum
  or pre-bid response, as PDF links that download without login, and
- (b) has a base document in English (the product reads English only).

Accept that family whatever it contains. Add every document the issuer lists for it, and nothing else. Do not try
other families or issuers to find a better-looking result. Families skipped under (a) or (b) are recorded. If no
issuer qualifies, stop and report that.

Only the listing pages are read to apply the rule. Questions and expected answers are drafted after acquisition
from the official PDFs, stored only in the scorer's label file, hashed before the run, and stay pending until a
consultant submits verdicts. The three systems are run once, with automatic associations only, on the frozen code.

## Applying rule v1 (listings read 2026-11-06 local; no document opened)

| Order | Issuer page | Readable? | Result |
|---|---|---|---|
| 1 | C-DAC https://www.cdac.in/index.aspx?id=tenders | yes (HTTP 200) | 10 entries (Hyderabad 1, Pune 6, Thiruvananthapuram 3), each with one link "Click here to download Tender Document" and **no corrigendum, addendum or pre-bid response**. The page links a separate "Expression of Interest" list (`index.aspx?id=tenders_eoi`), which v1 did not name. |
| 2 | NICSI https://nicsi.com/tenders → https://nicsi.nic.in/nicsi/nicsi-gem-bids/ | yes | "NICSI GeM Bids": 0 current, 101 archived; page 1 lists 10 bids, each with only "View PDF". The page states that corrigenda are on the GeM Portal. **No qualifying family.** |
| 3 | MeitY https://www.meity.gov.in/tenders | **no** (HTTP 403) | not read |

**Rule v1 selected no family.** It said to stop and report in that case.

## Amendment v2 (a protocol deviation, recorded before any document of any family was opened)

Written after rule v1 came up empty. At that point only listing pages had been read (titles, dates, link texts).

- Same issuers, same order, same criteria (a) and (b).
- The listing pages that each issuer's tenders page links for tender-type entries also count. For C-DAC that is the
  "Expression of Interest" list https://www.cdac.in/index.aspx?id=tenders_eoi.
- That list shows no publish dates, so entries are taken in page order.
- A link counts as a PDF link only if a plain download returns a PDF without login. If the base or a corrigendum link
  does not, the entry fails (a) and the next entry is taken.

Everything else in v1 stands: accept the family whatever it contains, add every document listed for it, no other
families or issuers.

## Applying amendment v2

C-DAC "Expression of Interest" list (HTTP 200, 55 entries, page order):

- Entries 1–3 list no corrigendum, addendum or pre-bid response, so they fail (a).
- Entry 4, "Request for Empanelment (RFE) of AI Service Providers (ASP) for Provisioning of AI Compute Capacity",
  lists the RFE and two links, "Corrigendum" and "Corrigendum 2". All three downloaded without login as
  `application/pdf` (`eval/real/fresh_cdac_asp/sources.json`, `provenance.json`). The RFE is in English: RFE Ref No
  C-DAC/GPU/01/2026, dated 07 Oct 2026, CPPP Tender ID 2026_DIT_929273_1.

**Selected: C-DAC RFE C-DAC/GPU/01/2026 (2026_DIT_929273_1).** The family is three documents: the RFE (47 pages)
and two date-change corrigenda (2 pages each). No page is scanned, so this family does not exercise OCR.
