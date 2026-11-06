# Scale smoke test: 200 PDFs

| Measure | Value |
|---|---|
| pdfs | 200 |
| ingest ok | 200 |
| ingest failed | 0 |
| pages | 250 |
| passages | 1000 |
| tenders | 50 |
| ingest wall seconds | 33.38 |
| index db mb | 1.07 |
| originals mb | 27.49 |
| queries | 60 |
| query latency ms p50 | 11.86 |
| query latency ms p95 | 14.14 |
| status counts | {'supported': 60} |

Environment: {"python": "3.12.6", "platform": "Windows-11-10.0.26300-SP0", "processor": "Intel64 Family 6 Model 140 Stepping 1, GenuineIntel", "logical_cpus": 8, "ram_gb": 7.7, "mode": "deterministic offline; in-process TestClient; 2 ingest workers; warm process; first query rebuilds the pack context cache"}
