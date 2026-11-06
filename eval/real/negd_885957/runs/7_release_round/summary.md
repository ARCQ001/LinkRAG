# Diagnostic run: 7 release round (v0.6 candidate)

2026-11-06T09:34:44+00:00 · http://127.0.0.1:8072 · ingest 82.4 s

> DISCLOSED DIAGNOSTIC. The four cases were named by the owner before the run, so this is not a blind benchmark. Labels were drafted by the coding agent from the documents and still need human review.

## Ingestion

| File | Job state | Pages | Passages | Tender | Role | Warnings |
|---|---|---|---|---|---|---|
| Tender-Doc.pdf | ready | 100 | 1014 | 2025_DIT_885957_1 | base | Page 35: table with merged or misaligned cells; row/column alignment is ambiguous and needs review; Page 45: table with merged or misaligned cells; row/column a |
| CB_20251121173949-2.pdf | partial | 4 | 0 | None | amendment | No page has a text layer (scanned document): 1, 2, 3, 4. Their content is not searchable (OCR is used only to identify the document); review them manually.; OCR |
| Pre-Bid-Meeting-1.pdf | ready | 1 | 7 | 2025_DIT_885957_1 | other |  |
| document-3.pdf | ready | 208 | 846 | 2025_DIT_885957_1 | amendment | Page 2: table with merged or misaligned cells; row/column alignment is ambiguous and needs review; Page 3: table with merged or misaligned cells; row/column ali |

## Results

| Case | System | Status | First failing step | Answer |
|---|---|---|---|---|
| N1 revised turnover threshold | bm25 | insufficient_evidence | **retrieval** | No answer for the annual turnover requirement for tender 2025_DIT_885957_1: the retrieved evidence holds the requirement, but the pack also holds an accepted change to it that was not retrieved (pages listed). Stating th |
| N1 revised turnover threshold | bm25_suppressed | insufficient_evidence | **retrieval** | No answer for the annual turnover requirement for tender 2025_DIT_885957_1: the retrieved evidence holds the requirement, but the pack also holds an accepted change to it that was not retrieved (pages listed). Stating th |
| N1 revised turnover threshold | linkrag | supported | **pass** | Under tender 2025_DIT_885957_1, clause 5.2 as modified by Amendment, the annual turnover requirement for a bidder outside the relaxed categories bidding for the lot on 20 December 2025 is INR 25 Crores. |
| N2 exemption evidence continuing onto the next page | bm25 | supported | **pass** | Exempt, for the annual turnover criterion only. Under tender 2025_DIT_885957_1, Amendment exempts msme, startup from this criterion, so no annual turnover threshold applies to a bidder in the category 'msme' on 20 Decemb |
| N2 exemption evidence continuing onto the next page | bm25_suppressed | supported | **pass** | Exempt, for the annual turnover criterion only. Under tender 2025_DIT_885957_1, Amendment exempts msme, startup from this criterion, so no annual turnover threshold applies to a bidder in the category 'msme' on 20 Decemb |
| N2 exemption evidence continuing onto the next page | linkrag | supported | **pass** | Exempt, for the annual turnover criterion only. Under tender 2025_DIT_885957_1, Amendment exempts msme, startup from this criterion, so no annual turnover threshold applies to a bidder in the category 'msme' on 20 Decemb |
| N3 deleted net-worth clause | bm25 | supported | **pass** | Not required. Under tender 2025_DIT_885957_1, the net worth requirement of clause 5.2 was removed by Amendment; it no longer applies on 20 December 2025. |
| N3 deleted net-worth clause | bm25_suppressed | supported | **pass** | Not required. Under tender 2025_DIT_885957_1, the net worth requirement of clause 5.2 was removed by Amendment; it no longer applies on 20 December 2025. |
| N3 deleted net-worth clause | linkrag | supported | **pass** | Not required. Under tender 2025_DIT_885957_1, the net worth requirement of clause 5.2 was removed by Amendment; it no longer applies on 20 December 2025. |
| N4 bidder suggestion versus issuer ruling | bm25 | insufficient_evidence | **retrieval** | No supporting passage was retrieved for the annual turnover requirement for tender 2025_DIT_885957_1, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved. |
| N4 bidder suggestion versus issuer ruling | bm25_suppressed | insufficient_evidence | **retrieval** | No supporting passage was retrieved for the annual turnover requirement for tender 2025_DIT_885957_1, but the pack holds one (see the pages listed). No answer is given from evidence that was not retrieved. |
| N4 bidder suggestion versus issuer ruling | linkrag | supported | **pass** | Exempt, for the annual turnover criterion only. Under tender 2025_DIT_885957_1, Amendment exempts msme, startup from this criterion, so no annual turnover threshold applies to a bidder in the category 'msme' on 20 Decemb |
