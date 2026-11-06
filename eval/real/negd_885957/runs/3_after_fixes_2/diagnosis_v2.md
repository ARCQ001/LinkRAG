# Diagnosis v2 (every stage checked): after fixes, run 2 (issuer and issue date)

Stage order follows this architecture: extraction, then ingest-time authority attribution (tender, issuer, bidder vs issuer text), then retrieval (LinkRAG's chain depends on attribution), then amendment applicability (accepted revision-to-base link), then the final answer.

| Case | System | Status | First failing step | All failing checks |
|---|---|---|---|---|
| N1 revised turnover threshold | bm25 | supported | **retrieval** | retrieval, answer_generation |
| N1 revised turnover threshold | linkrag | supported | **pass** | — |
| N2 exemption evidence continuing onto the next page | bm25 | supported | **pass** | — |
| N2 exemption evidence continuing onto the next page | linkrag | supported | **pass** | — |
| N3 deleted net-worth clause | bm25 | supported | **pass** | — |
| N3 deleted net-worth clause | linkrag | supported | **pass** | — |
| N4 bidder suggestion versus issuer ruling | bm25 | insufficient_evidence | **retrieval** | retrieval, answer_generation |
| N4 bidder suggestion versus issuer ruling | linkrag | supported | **pass** | — |
