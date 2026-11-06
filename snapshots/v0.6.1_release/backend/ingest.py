"""Bounded background ingestion with durable job state.

upload -> SHA-256 -> dedupe (before any parsing) -> original saved under a generated, content-addressed
name -> job queued -> worker parses and segments -> document, pack membership and derived rules/links are
published in ONE transaction. A restart marks unfinished jobs 'interrupted'; retry re-runs from the stored
original. Partial work is never visible because nothing is committed before the publish transaction.
"""
import hashlib
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from backend import ocr
from backend.extraction import extract_document, segment_pages
from backend.tender import relink_pack

log = logging.getLogger("linkrag.ingest")
MEDIA_TYPES = {".pdf": "application/pdf", ".txt": "text/plain"}


class QueueFull(Exception):
    pass


class Ingestor:
    def __init__(self, store, files_dir: Path, max_workers: int = 2, max_pending: int = 400):
        self.store = store
        self.files_dir = Path(files_dir)
        self.files_dir.mkdir(parents=True, exist_ok=True)
        self.max_pending = max_pending
        self.executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="linkrag-ingest")

    def relink(self, cx, pack_id: str) -> int:
        return relink_pack(self.store, cx, pack_id)

    def stored_path(self, digest: str, suffix: str) -> Path:
        return self.files_dir / f"{digest}{suffix}"

    def save_original(self, digest: str, suffix: str, data: bytes) -> Path:
        path = self.stored_path(digest, suffix)
        if not path.exists():
            tmp = path.with_name(f"{path.name}.{uuid4().hex}.tmp")
            tmp.write_bytes(data)
            os.replace(tmp, path)
        return path

    def submit(self, pack_id: str, filename: str, data: bytes, source: dict | None = None) -> dict:
        if self.store.active_job_count() >= self.max_pending:
            raise QueueFull()
        digest = hashlib.sha256(data).hexdigest()
        self.save_original(digest, Path(filename).suffix.lower(), data)
        result = self.store.begin_upload(pack_id, digest, filename, len(data), source)
        if not result["duplicate"]:
            self.executor.submit(self._run, result["job"]["id"])
        return result

    def retry(self, pack_id: str, job_id: str) -> dict | None:
        job = self.store.requeue_job(pack_id, job_id)
        if job:
            self.executor.submit(self._run, job_id)
        return job

    def _run(self, job_id: str):
        job = self.store.claim_job(job_id)
        if not job:
            return
        try:
            self.process(job)
        except ValueError as exc:  # our own user-safe parsing messages
            self.store.update_job(job_id, state="failed", error=str(exc)[:300], finished_at=_now())
        except Exception:
            log.exception("ingest job %s failed", job_id)  # never log document text
            self.store.update_job(job_id, state="failed", error="Document processing failed; inspect server logs.",
                                  finished_at=_now())

    def process(self, job: dict):
        suffix = Path(job["filename"]).suffix.lower()
        path = self.stored_path(job["digest"], suffix)
        if not path.exists():
            raise ValueError("Stored original is missing; upload the file again.")
        common = dict(pack_id=job["pack_id"], digest=job["digest"], display_name=job["filename"],
                      stored_path=str(path), media_type=MEDIA_TYPES.get(suffix), size=job.get("size_bytes"),
                      job_id=job["id"], relink=self.relink, source=_loads(job.get("source")))
        existing = self.store.document_by_digest(job["digest"])
        if existing:
            # Same bytes already indexed for another pack or the legacy flow: reuse passages, no re-extraction.
            unreadable = self.store.unreadable_pages(existing["id"])
            warnings = [_unreadable_warning(unreadable)] if unreadable else []
            self.store.publish(parsed=None, passages=None, warnings=warnings, partial=bool(unreadable),
                               job_fields={"pages_total": existing["page_count"]}, **common)
            return
        data = path.read_bytes()
        parsed = extract_document(data, job["filename"])
        passages = segment_pages(parsed.pages)
        if not passages and not parsed.unreadable_pages:
            raise ValueError("No readable passages were found in the file.")
        ocr_pages = self.identity_ocr(job["digest"], data, parsed)
        self.store.publish(parsed=parsed, passages=passages, warnings=parsed.warnings, ocr_pages=ocr_pages,
                           job_fields={"pages_total": len(parsed.pages), "passages": len(passages),
                                       "pages_readable": sum(p.status == "ok" for p in parsed.pages)}, **common)

    def identity_ocr(self, digest: str, data: bytes, parsed) -> list[dict]:
        """Bounded OCR of scanned pages that can hold the document's identity (its first pages only)."""
        targets = [p.number for p in parsed.pages if p.status == "unreadable" and p.number <= ocr.IDENTITY_PAGES]
        if not targets or parsed.media_type != "application/pdf":
            return []
        if not ocr.available():
            parsed.warnings.append(f"Scanned identity page(s) {', '.join(map(str, targets))}: OCR is not available on "
                                   "this system, so the document's tender ID, date and role may be missing.")
            return []
        try:
            pages = ocr.read_identity_pages(data, targets, self.files_dir / "ocr" / digest)
        except Exception:
            log.exception("identity OCR failed")  # never log document text
            parsed.warnings.append("OCR of the scanned identity page failed; its tender ID, date and role are not "
                                   "known. Review the page.")
            return []
        unresolved = [f for p in pages for f in p["fields"] if f.get("check", {}).get("status") == "unresolved"]
        parsed.warnings.append(f"OCR read scanned page(s) {', '.join(str(p['page']) for p in pages)} for identity only"
                               + (f"; {len(unresolved)} reading(s) could not be confirmed and are not used"
                                  if unresolved else "") + ". The page text is not searchable.")
        return pages


def _loads(value):
    import json
    try:
        return json.loads(value) if value else None
    except (TypeError, ValueError):
        return None


def _unreadable_warning(pages) -> str:
    return ("Pages without a text layer (likely scanned): " + ", ".join(map(str, pages))
            + ". Their content is not searchable; review them manually.")


def _now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
