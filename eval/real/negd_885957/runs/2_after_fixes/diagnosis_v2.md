# Diagnosis v2 (every stage checked): after fixes, run 1

Stage order follows this architecture: extraction, then ingest-time authority attribution (tender, issuer, bidder vs issuer text), then retrieval (LinkRAG's chain depends on attribution), then amendment applicability (accepted revision-to-base link), then the final answer.

| Case | System | Status | First failing step | All failing checks |
|---|---|---|---|---|
| N1 revised turnover threshold | bm25 | supported | **retrieval** | retrieval, amendment_applicability, answer_generation |
| N1 revised turnover threshold | linkrag | supported | **retrieval** | retrieval, amendment_applicability, answer_generation |
| N2 exemption evidence continuing onto the next page | bm25 | supported | **amendment_applicability** | amendment_applicability, answer_generation |
| N2 exemption evidence continuing onto the next page | linkrag | supported | **amendment_applicability** | amendment_applicability, answer_generation |
| N3 deleted net-worth clause | bm25 | supported | **amendment_applicability** | amendment_applicability, answer_generation |
| N3 deleted net-worth clause | linkrag | supported | **amendment_applicability** | amendment_applicability, answer_generation |
| N4 bidder suggestion versus issuer ruling | bm25 | insufficient_evidence | **retrieval** | retrieval, amendment_applicability, answer_generation |
| N4 bidder suggestion versus issuer ruling | linkrag | supported | **retrieval** | retrieval, amendment_applicability, answer_generation |
