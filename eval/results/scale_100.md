# Scale smoke test: 100 PDFs

| Measure | Value |
|---|---|
| pdfs | 100 |
| ingest ok | 100 |
| ingest failed | 0 |
| pages | 125 |
| passages | 500 |
| tenders | 25 |
| ingest wall seconds | 10.23 |
| index db mb | 0.62 |
| originals mb | 13.74 |
| queries | 60 |
| query latency ms p50 | 10.62 |
| query latency ms p95 | 14.64 |
| status counts | {'supported': 60} |

Environment: {"python": "3.12.6", "platform": "Windows-11-10.0.26300-SP0", "processor": "Intel64 Family 6 Model 140 Stepping 1, GenuineIntel", "logical_cpus": 8, "ram_gb": 7.7, "mode": "deterministic offline; in-process TestClient; 2 ingest workers; warm process; first query rebuilds the pack context cache"}
