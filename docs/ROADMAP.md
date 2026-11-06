# 7-Day execution roadmap — LinkRAG AI

Goal: **demonstrable beta MVP**, not guaranteed production-scale accuracy or enterprise readiness.

| Day | Feature | Exit criteria |
|---|---|---|
| 1 | Working FastAPI / SQLite starter, uploads, page-aware chunks, FTS, evidence, demo graph | 3 docs, 2+ hop path, all tests green |
| 2 | Section-aware chunking, structured LLM relation extraction, canonical entity IDs + aliases, dedup, job states | links across paraphrased entity names, grounded quotes with pages |
| 3 | Real embedding model + vector index, BM25 hybrid fusion + reranking | baseline keyword vs hybrid retrieval compared on 25+ questions |
| 4 | Graph-based query planner, 2–3 hop chains, contradiction candidates, clear abstention behavior | 10 cross-PDF multi-hop evaluation tasks with complete citation paths |
| 5 | OKF v0.2 export (type, source metadata, generated/verified signals), graph visualizer, interactive source inspection | exported bundle validates against spec; user can trace claims |
| 6 | Auth/workspace isolation, asynchronous ingestion, quotas, retry, secure file handling, deployment/staging | multi-user test and access isolation passing, 50 PDFs ingestion test |
| 7 | Benchmark versus baseline RAG + LightRAG, fix critical failures, pitch/demo video, beta deploy | 100–200 text PDFs attempted under documented constraints; publish measured recall/citation and latency; no invented results |

## Product hypothesis

A system that automatically relates evidence scattered across PDFs and makes every supported answer auditable is more useful than ordinary keyword-only PDF chat for policy, compliance and internal technical documentation. Validate with human reviewers; do not assume it is novel or better than GraphRAG, LightRAG, or Neo4j solutions.

## Metrics to capture on real test data

- Retrieval Recall@10 / Recall@20: whether gold evidence chunks appear among retrieved passages
- Multi-hop path recall: whether the system found every required edge and document
- Citation precision: whether each generated claim's linked source actually supports it
- Unsupported-claim rate and abstention quality
- Indexing time, total model/token cost, and p50/p95 question latency
- Re-indexing time after one document update

## Explicit scope cuts for 7 days

- Start with mostly text-based English PDFs, not arbitrary scans, complex tables or multimodal PDFs.
- Target a functional benchmark **attempt** for up to 200 small/medium PDFs; speed and accuracy are not guaranteed.
- Prioritize strong provenance and evidence retrieval over polished chat features.
- Enterprise SSO, SOC 2, complex RBAC, legal compliance and large distributed indexing belong to later releases.
