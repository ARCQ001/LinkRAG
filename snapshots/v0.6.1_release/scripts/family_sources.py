"""Uploader-stated source for each file of a real family: the URL it was downloaded from and the issuer archive row
that lists it, read from the family's sources.json (the same record kept for provenance).

The application treats this as evidence ("issuer_archive"), never as a tender ID: files listed in the same archive
row support each other's association; they do not create one.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_sources(manifest: dict) -> dict[str, dict]:
    """File path (as in the manifest) -> source dict for the upload form, when the family has a sources.json."""
    out = {}
    labels = ROOT / manifest["labels"] if manifest.get("labels") else None
    path = labels.parent / "sources.json" if labels else None
    if not path or not path.exists():
        return out
    spec = json.loads(path.read_text(encoding="utf-8"))
    row = (spec.get("archive_pages") or [None])[0]
    page = re.match(r"\s*(https?://\S+)", row).group(1) if row and re.match(r"\s*https?://", row) else None
    by_id = {d["id"]: d for d in spec.get("documents", [])}
    for files in manifest["packs"].values():
        for f in files:
            doc = by_id.get(Path(f).parent.name)
            if doc:
                out[f] = {k: v for k, v in {"url": doc.get("url"), "archive_page": page,
                                            "archive_row": row[:500] if row else None}.items() if v}
    return out
