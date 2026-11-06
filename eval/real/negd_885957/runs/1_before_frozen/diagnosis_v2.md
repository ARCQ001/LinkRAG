# Diagnosis v2 (every stage checked): first run, frozen v0.2.1

Stage order follows this architecture: extraction, then ingest-time authority attribution (tender, issuer, bidder vs issuer text), then retrieval (LinkRAG's chain depends on attribution), then amendment applicability (accepted revision-to-base link), then the final answer.

| Case | System | Status | First failing step | All failing checks |
|---|---|---|---|---|
| N1 revised turnover threshold | bm25 | insufficient_evidence | **authority_attribution** | authority_attribution, retrieval, amendment_applicability, answer_generation |
| N1 revised turnover threshold | linkrag | insufficient_evidence | **authority_attribution** | authority_attribution, retrieval, amendment_applicability, answer_generation |
| N2 exemption evidence continuing onto the next page | bm25 | insufficient_evidence | **authority_attribution** | authority_attribution, amendment_applicability, answer_generation |
| N2 exemption evidence continuing onto the next page | linkrag | insufficient_evidence | **authority_attribution** | authority_attribution, amendment_applicability, answer_generation |
| N3 deleted net-worth clause | bm25 | insufficient_evidence | **authority_attribution** | authority_attribution, amendment_applicability, answer_generation |
| N3 deleted net-worth clause | linkrag | insufficient_evidence | **authority_attribution** | authority_attribution, amendment_applicability, answer_generation |
| N4 bidder suggestion versus issuer ruling | bm25 | insufficient_evidence | **authority_attribution** | authority_attribution, retrieval, amendment_applicability, answer_generation |
| N4 bidder suggestion versus issuer ruling | linkrag | insufficient_evidence | **authority_attribution** | authority_attribution, retrieval, amendment_applicability, answer_generation |
