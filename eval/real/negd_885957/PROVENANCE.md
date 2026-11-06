# Provenance: NeGD tender 2025_DIT_885957_1

**Issuer:** National e-Governance Division (NeGD), MeitY, Government of India.
**Title:** Request for Empanelment (RFE) of Partner Agencies for Deployment of AI/ML Resources and Discovery of Rates for
AI-Specific Manpower under Digital India.
**Archive used:** NeGD "Closed Tender Notices" (https://negd.gov.in/closed-tender/, page 1) and "Empanelment by NeGD"
(https://negd.gov.in/empanelment-by-negd/). Both were fetched on 2026-11-05. The current "Tender Notice" page lists no
tenders.

All files were downloaded on **2026-11-05 (UTC)** with HTTP 200 and the PDF signature checked. Each file sits in its own
folder under `external/negd_885957/` (git-ignored, because the redistribution terms are not stated). To reproduce, run
`python -m scripts.real_docs acquire eval/real/negd_885957/sources.json external/negd_885957`, then compare the hashes
below. Raw metadata, including HTTP `Last-Modified` and per-page text-layer status, is in `provenance.json`. The server
`Last-Modified` values for the 2025 files are all February 2026, which looks like a site migration, so they are **not**
publication dates.

| ID | Archive title (post date) | Document date (from the document) | Pages | Text layer | SHA-256 | Role in diagnostic |
|---|---|---|---|---|---|---|
| A | Not in the archive listing; issuer-hosted `negd.gov.in/wp-content/uploads/2025/11/Tender-Doc.pdf`, found by web search | Cover "November 2025"; Important Dates: release 18 Nov 2025, deadline 15 Dec 2025 | 100 | all 100 pages | `a73f914397c9ddf7fd94e2880495419a43e70e1f99d7b179c460ffeb6e2d5a0d` | **Original RFE (used)** |
| B | "RFE … – Last Date Extended!" (2025-11-18) | Pages 1–4: scanned Corrigendum-I (dated 18 Nov 2025); pages 5–104: the RFE | 104 | pages 5–104 only | `c62a853d479dc0fa6d8051b0ab11f426cffe945fe501be0933c931b45e3766da` | **Excluded.** It embeds the amendment as scanned images, and its 100 RFE pages are textually identical to A, so including it would duplicate every RFE page |
| C | Not in the archive listing; issuer-hosted `Corrigendum-AI-RFP_updated201125-1-1.pdf`, found by web search | "Corrigendum – I … Date: 18 November 2025" | 3 | yes | `3a47da05aff0a7e0c0aa8bde2e3f17de34a754668a7cf8bc6a6d15392b3322ed` | **Excluded duplicate.** It is the born-digital text of D; the content was compared visually on D pages 1–2 |
| D | "Corrigendum 1 – …" (2025-11-21) | "Corrigendum – I … Date: 18 November 2025" (scanned; Corrigendum 2 calls it "Corrigendum issued dated 21st November 2025") | 4 (page 4 blank) | **none (scanned)** | `3290e57c146a2674f818e059121653ff4ce4cc2c9685e6f2f29e030907afd767` | **Applicable revision (used)**: dates, and net-worth years changed to FY 2022-23 to 2024-25 |
| E | "Pre Bid Meeting details – …" (2025-12-02) | Meeting on 3 Dec 2025 | 1 | yes | `6b1f4f8b05448b9169fab4695f5501c20c82e283dddead2569ebe407ffbba360` | Family document (used); not a revision |
| F | "Corrigendum 2 – Pre Bid Queries Response – …" (2025-12-18) | **16.12.2025**, N/52/2025-NeGD | 208 | yes | `565450f73035e7cdccb7d000d05cbae964533fe9e24cdd7f69855d6e687edba2` | **Applicable revision (used)**: "Existing vs Revised Covenants" table on pages 2–~15, then the bidder-query table (Annexure "A") |
| G | "Corrigendum 3 – Pre Bid Queries Response – …" (2025-12-24) | "Corrigendum – III … Date: 24 December 2025" (scanned) | 7 | none | `7332ffebac9c7de30a87bbad14331247cc7ef87c6fc1ab104ef56684b3f421bc` | **Later revision, kept separate** |
| H | "Corrigendum IV – …" (2026-01-16) | January 2026 | 17 | 16 pages | `5df7c862e4d7560458e8161179ce8efe3cb6bf4e9a10d93add8362380eb8a880` | Later, kept separate |
| I | "Corrigendum V – …" (2026-01-19) | 19.01.2026 | 16 | 15 pages | `3c68bdb3a26104481918cca1537e15aae9399d9e32b0b2a4c68ce4306c2421cf` | Later, kept separate |
| J | "Re-Opening of Request for Empanelment …" (2026-08-13) | **New tender 2026_DIT_920971_1**, RFE 10 Aug 2026 | 147 | 121 pages | `fcdeee8caa73be4f16aa64899b49e6ba813e33e7edf345a28a0ccd6354dacb74` | A different tender (re-opening), kept separate |
| K | "Corrigendum for Extension … Pre-Bid Queries …" (2026-08-19) | RFE reference NeGD-DI-AI-RFE-2026/02, August 2026 | 146 | 119 pages | `a13d55bf5e201a76c7a3e3b7608540a306da580da063f641aa0aca08cb15cdac` | A different tender, kept separate; 119 pages shared with J |
| L | Empanelment page: "Notification of Empanelment …" (2026-04-23) | 23 Apr 2026 (scanned) | 26 | none | `66ddda5b3c5d6a321bf0069c1445107e198bef603854b3ef8cf0100efd70202a` | Outcome notice, not used |


## Duplicates (kept out so they cannot inflate retrieval)

- No two files are byte-identical.
- A pages 1–100 ≈ B pages 5–104: page-level shingle Jaccard ≥ 0.8 for all 100 pages. Only A is uploaded.
- C ≈ D: the same Corrigendum-I as text (C) and as a signed scan (D). Only the archive copy, D, is uploaded. D has no text
  layer, so its content is invisible to the system and is reported as unreadable pages.
- Three RFE pages recur in J/K (the re-opened 2026 tender), and one Corrigendum 2 page recurs in Corrigendum IV.
  J and K are separate tenders and are not uploaded.

## Does the base PDF embed amendments?

Yes, for the archive's RFE posting (B). Corrigendum-I is prepended as four **scanned** pages, so a text-only pipeline sees
an unamended RFE inside a file whose title says "with corrigendum". The stand-alone original (A) contains no amendment
text. Its own Important Dates still show the pre-corrigendum deadline (15 December 2025).

## Other observations that matter for parsing

- The RFE itself never states the tender ID. Only the corrigenda do ("Tender ID.: 2025_DIT_885957_1", "vide
  2025_DIT_885957_1"), in the CPPP format `YYYY_ORG_NNNNNN_N`.
- Corrigendum 2's covenant table puts *Existing* and *Revised* side by side. In plain text order the header words come
  out in a different order from the columns.
- The text layer of Corrigendum 2 contains mis-encoded rupee signs (`â‚¹50 Cr`) inside bidder queries.
