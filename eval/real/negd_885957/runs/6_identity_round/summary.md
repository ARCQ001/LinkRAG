# Diagnostic run: 6 identity round (v0.5 candidate)

2026-11-06T04:58:18+00:00 · http://127.0.0.1:8041 · ingest 82.3 s

> DISCLOSED DIAGNOSTIC. The four cases were named by the owner before the run, so this is not a blind benchmark. Labels were drafted by the coding agent from the documents and still need human review.

## Ingestion

| File | Job state | Pages | Passages | Tender | Role | Warnings |
|---|---|---|---|---|---|---|
| Tender-Doc.pdf | ready | 100 | 1014 | 2025_DIT_885957_1 | base | Page 35: table with merged or misaligned cells; row/column alignment is ambiguous and needs review; Page 45: table with merged or misaligned cells; row/column a |
| CB_20251121173949-2.pdf | partial | 4 | 0 | None | amendment | No page has a text layer (scanned document): 1, 2, 3, 4. Their content is not searchable (no OCR); review them manually.; OCR read scanned page(s) 1 for identit |
| Pre-Bid-Meeting-1.pdf | ready | 1 | 7 | 2025_DIT_885957_1 | other |  |
| document-3.pdf | ready | 208 | 846 | 2025_DIT_885957_1 | amendment | Page 2: table with merged or misaligned cells; row/column alignment is ambiguous and needs review; Page 3: table with merged or misaligned cells; row/column ali |

## Results

| Case | System | Status | First failing step | Answer |
|---|---|---|---|---|
| N1 revised turnover threshold | bm25 | supported | **pass** | Under tender 2025_DIT_885957_1, clause 5.2 as modified by Amendment, the annual turnover requirement for a bidder outside the relaxed categories bidding for the lot on 20 December 2025 is INR 25 Crores. |
| N1 revised turnover threshold | bm25_suppressed | supported | **pass** | Under tender 2025_DIT_885957_1, clause 5.2 as modified by Amendment, the annual turnover requirement for a bidder outside the relaxed categories bidding for the lot on 20 December 2025 is INR 25 Crores. |
| N1 revised turnover threshold | linkrag | supported | **pass** | Under tender 2025_DIT_885957_1, clause 5.2 as modified by Amendment, the annual turnover requirement for a bidder outside the relaxed categories bidding for the lot on 20 December 2025 is INR 25 Crores. |
| N2 exemption evidence continuing onto the next page | bm25 | supported | **pass** | Exempt, for the annual turnover criterion only. Under tender 2025_DIT_885957_1, Amendment exempts msme, startup from this criterion, so no annual turnover threshold applies to a bidder in the category 'msme' on 20 Decemb |
| N2 exemption evidence continuing onto the next page | bm25_suppressed | supported | **pass** | Exempt, for the annual turnover criterion only. Under tender 2025_DIT_885957_1, Amendment exempts msme, startup from this criterion, so no annual turnover threshold applies to a bidder in the category 'msme' on 20 Decemb |
| N2 exemption evidence continuing onto the next page | linkrag | supported | **pass** | Exempt, for the annual turnover criterion only. Under tender 2025_DIT_885957_1, Amendment exempts msme, startup from this criterion, so no annual turnover threshold applies to a bidder in the category 'msme' on 20 Decemb |
| N3 deleted net-worth clause | bm25 | supported | **pass** | Not required. Under tender 2025_DIT_885957_1, the net worth requirement of clause 5.2 was removed by Amendment; it no longer applies on 20 December 2025. |
| N3 deleted net-worth clause | bm25_suppressed | supported | **pass** | Not required. Under tender 2025_DIT_885957_1, the net worth requirement of clause 5.2 was removed by Amendment; it no longer applies on 20 December 2025. |
| N3 deleted net-worth clause | linkrag | supported | **pass** | Not required. Under tender 2025_DIT_885957_1, the net worth requirement of clause 5.2 was removed by Amendment; it no longer applies on 20 December 2025. |
| N4 bidder suggestion versus issuer ruling | bm25 | insufficient_evidence | **retrieval** | The evidence does not contain a annual turnover requirement for tender 2025_DIT_885957_1. |
| N4 bidder suggestion versus issuer ruling | bm25_suppressed | insufficient_evidence | **retrieval** | The evidence does not contain a annual turnover requirement for tender 2025_DIT_885957_1. |
| N4 bidder suggestion versus issuer ruling | linkrag | supported | **pass** | Exempt, for the annual turnover criterion only. Under tender 2025_DIT_885957_1, Amendment exempts msme, startup from this criterion, so no annual turnover threshold applies to a bidder in the category 'msme' on 20 Decemb |
