# Diagnostic run: first run, frozen v0.2.1

2026-11-05T14:10:20+00:00 · http://127.0.0.1:8010 · ingest 41.6 s

> DISCLOSED DIAGNOSTIC. The four cases were named by the owner before the run, so this is not a blind benchmark. Labels were drafted by the coding agent from the documents and still need human review.

## Ingestion

| File | Job state | Pages | Passages | Tender | Role | Warnings |
|---|---|---|---|---|---|---|
| Tender-Doc.pdf | ready | 100 | 982 | None | other | Page 35: table with merged or misaligned cells; row/column alignment is ambiguous and needs review; Page 45: table with merged or misaligned cells; row/column a |
| CB_20251121173949-2.pdf | failed | None | None | None | None |  |
| Pre-Bid-Meeting-1.pdf | ready | 1 | 7 | None | other |  |
| document-3.pdf | ready | 208 | 1179 | None | amendment | Page 2: table with merged or misaligned cells; row/column alignment is ambiguous and needs review; Page 3: table with merged or misaligned cells; row/column ali |

## Results

| Case | System | Status | First failing step | Answer |
|---|---|---|---|---|
| N1 revised turnover threshold | bm25 | insufficient_evidence | **retrieval** | No annual turnover requirement was found in this pack. |
| N1 revised turnover threshold | linkrag | insufficient_evidence | **retrieval** | No annual turnover requirement was found in this pack. |
| N2 exemption evidence continuing onto the next page | bm25 | insufficient_evidence | **authority_attribution** | No annual turnover requirement was found in this pack. |
| N2 exemption evidence continuing onto the next page | linkrag | insufficient_evidence | **authority_attribution** | No annual turnover requirement was found in this pack. |
| N3 deleted net-worth clause | bm25 | insufficient_evidence | **authority_attribution** | No net worth requirement was found in this pack. |
| N3 deleted net-worth clause | linkrag | insufficient_evidence | **authority_attribution** | No net worth requirement was found in this pack. |
| N4 bidder suggestion versus issuer ruling | bm25 | insufficient_evidence | **retrieval** | No annual turnover requirement was found in this pack. |
| N4 bidder suggestion versus issuer ruling | linkrag | insufficient_evidence | **retrieval** | No annual turnover requirement was found in this pack. |
