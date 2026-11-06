# Freeze equivalence check, v0.5.0

The step-6 regression runs were made at 04:56-04:59Z. Two edits followed before the freeze at 2026-11-06T05:01:24Z (`snapshots/v0.5.0_pre_fresh`):
- the wording of the scanned-page warning in `backend/extraction.py` ("no OCR" became "OCR is used only to identify the document");
- the `RULES_VERSION` stamp in `backend/tender.py` (4 became 5).

To show that neither edit changed an answer, the three disclosed families were run again on the frozen code, through the same live-server upload and ask flow (127.0.0.1:8061, fresh database). `backend/`, `web/` and `tests/` were byte-identical to the snapshot at the time. Each stored answer was compared on every field except latency, after replacing database IDs. This file is written by a script from the files beside it.

| Family | Step-6 run | Rerun on frozen code | Answers compared | Differ |
|---|---|---|---|---|
| blind_negd_890571 | 2026-11-06T04:58:41+00:00 | 2026-11-06T05:28:01+00:00 | 36 | 0 |
| fresh_negd_786826 | 2026-11-06T04:59:09+00:00 | 2026-11-06T05:28:29+00:00 | 36 | 0 |
| negd_885957 | 2026-11-06T04:58:18+00:00 (runs/6_identity_round) | 2026-11-06T05:27:41+00:00 | 12 | 0 |

Only latency differs. The step-6 results therefore stand for the frozen implementation. The reruns are kept here as raw files and are not reported as separate results.
