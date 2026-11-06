# Diagnostic run: after fixes, run 1

2026-11-05T14:24:34+00:00 · http://127.0.0.1:8011 · ingest 22.8 s

> DISCLOSED DIAGNOSTIC. The four cases were named by the owner before the run, so this is not a blind benchmark. Labels were drafted by the coding agent from the documents and still need human review.

## Ingestion

| File | Job state | Pages | Passages | Tender | Role | Warnings |
|---|---|---|---|---|---|---|
| Tender-Doc.pdf | ready | 100 | 982 | 2025_DIT_885957_1 | base | Page 35: table with merged or misaligned cells; row/column alignment is ambiguous and needs review; Page 45: table with merged or misaligned cells; row/column a |
| CB_20251121173949-2.pdf | partial | 4 | 0 | None | None | No page has a text layer (scanned document): 1, 2, 3, 4. Their content is not searchable (no OCR); review them manually. |
| Pre-Bid-Meeting-1.pdf | ready | 1 | 7 | 2025_DIT_885957_1 | other |  |
| document-3.pdf | ready | 208 | 898 | 2025_DIT_885957_1 | amendment | Page 2: table with merged or misaligned cells; row/column alignment is ambiguous and needs review; Page 3: table with merged or misaligned cells; row/column ali |

## Results

| Case | System | Status | First failing step | Answer |
|---|---|---|---|---|
| N1 revised turnover threshold | bm25 | supported | **retrieval** | Under tender 2025_DIT_885957_1, clause 5.1.4 (no applicable amendment), the annual turnover requirement for a bidder outside the relaxed categories bidding for the lot on 20 December 2025 is INR 50 Crores. |
| N1 revised turnover threshold | linkrag | supported | **retrieval** | Under tender 2025_DIT_885957_1, clause 5.1.4 (no applicable amendment), the annual turnover requirement for a bidder outside the relaxed categories bidding for the lot on 20 December 2025 is INR 50 Crores. |
| N2 exemption evidence continuing onto the next page | bm25 | supported | **amendment_applicability** | Under tender 2025_DIT_885957_1, clause 5.1.4 (no applicable amendment), the annual turnover requirement for a bidder in the category 'msme' bidding for the lot on 20 December 2025 is INR 50 Crores. |
| N2 exemption evidence continuing onto the next page | linkrag | supported | **amendment_applicability** | Under tender 2025_DIT_885957_1, clause 5.1.4 (no applicable amendment), the annual turnover requirement for a bidder in the category 'msme' bidding for the lot on 20 December 2025 is INR 50 Crores. |
| N3 deleted net-worth clause | bm25 | supported | **amendment_applicability** | Under tender 2025_DIT_885957_1, clause 5.1.4 (no applicable amendment), the net worth requirement for the bidder bidding for the lot on 20 December 2025 is positive net worth. |
| N3 deleted net-worth clause | linkrag | supported | **amendment_applicability** | Under tender 2025_DIT_885957_1, clause 5.1.4 (no applicable amendment), the net worth requirement for the bidder bidding for the lot on 20 December 2025 is positive net worth. |
| N4 bidder suggestion versus issuer ruling | bm25 | insufficient_evidence | **retrieval** | The evidence does not contain a annual turnover requirement for tender 2025_DIT_885957_1. |
| N4 bidder suggestion versus issuer ruling | linkrag | supported | **retrieval** | Under tender 2025_DIT_885957_1, clause 5.1.4 (no applicable amendment), the annual turnover requirement for a bidder in the category 'msme' bidding for the lot on 20 December 2025 is INR 50 Crores. |
