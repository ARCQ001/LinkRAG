# Fresh tender family: selection rule (written before any document was opened)

Recorded 2026-11-06 (local), after the system freeze at 2026-11-05T19:23:53Z (`snapshots/v0.4.0_pre_fresh`,
`MANIFEST.sha256` 1075c773…). Nothing below was written after seeing a document of the selected family.

**Rule.** On the issuer page "Empanelment by NeGD" (https://negd.gov.in/empanelment-by-negd/), go down the list from
the newest entry and take the first tender family that

- (a) is not 2025_DIT_885957_1 or its re-opening (diagnostic family), not 2025_DIT_890571_1 (now a disclosed regression
  set) and not 2025_DIT_882655_1 (a web-search snippet about it was seen during the previous selection), and
- (b) lists a base document and at least one corrigendum, addendum or pre-bid response.

Accept that family whatever it contains, and add every revision the issuer lists for it. Do not try other families to
find a better-looking result. If the page cannot be read or no family qualifies, stop and report that instead of
picking a family from another source.

Only the page's list of families and links is read to apply the rule. Questions and expected answers are drafted
after acquisition, from the official PDFs, stored only in the scorer's label file, and stay pending until a consultant
submits verdicts. All three systems are run once on the family with the frozen code; no system change after the
freeze counts for that run.

## Applying the rule

Listing read 2026-11-06 (local) from https://negd.gov.in/empanelment-by-negd/ (HTTP 200; page footer "Last updated:
05-11-2026"). Only titles, IDs, dates and link file names were read; no linked PDF was opened.

| Order on the page | Family | Corrigendum listed? | Decision |
|---|---|---|---|
| 1 | UI/UX designers rate contract (F. No. N22018/4/2019) | no | skip (rule b) |
| 2 | AI/ML RFE 2025_DIT_885957_1 | no file in this row | excluded (rule a: diagnostic family) |
| 3 | On-premises security audit rate contract 2026_DIT_900413_1 | no | skip (rule b) |
| 4 | Call Centre agencies 2025_DIT_890571_1 | yes | excluded (rule a: disclosed regression set) |
| 5 | Multi-channel messaging RFE 2025_DIT_882655_1 | yes | excluded (rule a: snippet seen earlier) |
| 6 | Merchandise and Printing Agencies (RFE No. N-21/44/2022-NeGD) | no | skip (rule b) |
| 7 | **Consulting Organisations for Implementing Initiatives under Digital India Program, 2023_DIT_786826_2** | **yes (5 files)** | **selected** |
| 8 | Event Management Agencies (RFE No. N-21/44/2022-NeGD) | no | not reached |

The selected row lists nine files: the RFE, five corrigenda (one titled as a notification about the bid submission
date), an empanelment letter with revised rates for 2026-27 and two office orders revising rates. All nine go into the
pack as published, as the call-centre family's letter did; nothing is added or removed. The row's titles and links were
also on the listing read for the previous selection; no document of this family had been opened before this freeze.
