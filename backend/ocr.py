"""Bounded OCR of the pages that establish a document's identity or role (scanned cover pages).

Only scanned pages among the first IDENTITY_PAGES of a document are read, one at a time, and reading stops once a
page yields identity facts (MAX_PAGES at most). The text serves identity metadata only: tender ID, file number,
the document's own date, the date it cites for the tender, and its role heading ("Corrigendum / Addendum - 2"). It
never becomes a searchable passage or a rule.

Every tender ID, date and amount read from a page is read again from a higher-resolution crop of its line. A
reading that changes, or that only parses with a guessed separator and is not confirmed by the crop, stays
"unresolved": it is kept and shown for review but never published as established metadata. Page images, crops,
recognised lines with word boxes, and the engine used are all retained.

Engine: the Windows built-in OCR (Windows.Media.Ocr, offline) called through PowerShell. On other systems, or when it
fails, OCR is reported as unavailable and the document keeps its warning about unreadable pages.
"""
import json
import platform
import re
import shutil
import subprocess
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:  # PyMuPDF < 1.24.3
    import fitz

from backend.tender import AMEND_NO_RE, ROLE_RE, find_amounts, find_dates

ENGINE = "Windows.Media.Ocr"
LANGUAGE = "en-US"
IDENTITY_PAGES = 2
MAX_PAGES = 2
RENDER_DPI = 200
VERIFY_DPI = 400
TIMEOUT_S = 90
SCRIPT = Path(__file__).with_name("ocr_windows.ps1")
_override = None

# OCR turns "2023_DIT_786826_1" into "2023 DIT 786826 1": separators are read leniently and the value normalised.
OCR_ID_RE = re.compile(r"(?<![\w/])(?P<y>20\d{2})\s*[ _]\s*(?P<org>[A-Z]{2,12})\s*[ _]\s*(?P<num>\d{4,8})\s*[ _]\s*"
                       r"(?P<n>\d{1,3})(?![\w/])")
FILE_NO_RE = re.compile(r"\b(?:F\.?\s*(?:N|No)\.?|File\s+No\.?)\s*[:.]?\s*(?P<v>[A-Z]{0,4}-?\s?\d{2,6}(?:\s?/\s?[\w.]+){1,4}"
                        r"(?:\s?-\s?[A-Za-z]+){0,2})", re.I)
# "RFE Ref No: C-DAC/GPU/01/2026", "Tender Reference Number | …", "Reference Number: …": the issuer's own reference,
# a file number by another name. The value needs two slashes and a digit, so blank form fields ("Ref No: ____") and
# words never match.
REF_NO_RE = re.compile(r"\b(?:(?:RFE|RFP|RFQ|NIT|EOI|Tender)\s+Ref(?:erence)?\.?\s*(?:No\.?|Number)|Reference\s+Number"
                       r"|(?:RFE|RFP|RFQ|NIT|EOI)\s+No\.?)\s*[:|.]?\s*"
                       r"(?P<v>[A-Z][A-Za-z0-9&.-]*(?:/[A-Za-z0-9&.-]+){2,5})", re.I)
OWN_DATE_RE = re.compile(r"^\s*(?:dated?|date)\s*[:.\-]?\s*", re.I)
REFERENCED_DATE_RE = re.compile(r"\b(?:tender\s+id|vide|floated|rfe|rfp|nit)\b.*?\bdated\s+", re.I)


def set_engine(engine):
    """Tests replace the engine with a function png_path -> {"width", "height", "lines": [...]}."""
    global _override
    _override = engine


def available() -> bool:
    if _override is not None:
        return True
    return platform.system() == "Windows" and SCRIPT.exists() and bool(shutil.which("powershell.exe"))


def engine_label() -> str:
    if _override is not None:
        return getattr(_override, "label", "test engine")
    return f"{ENGINE} ({LANGUAGE}; Windows {platform.version()})"


def recognize_many(pngs: list[Path]) -> list[dict]:
    """One engine call for several images (each call starts PowerShell, about two seconds)."""
    if not pngs:
        return []
    if _override is not None:
        return [_override(p) for p in pngs]
    run = subprocess.run([shutil.which("powershell.exe"), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                          "-File", str(SCRIPT), "-Image", "|".join(str(p) for p in pngs), "-Language", LANGUAGE],
                         capture_output=True, timeout=TIMEOUT_S)
    if run.returncode != 0:
        raise RuntimeError("OCR engine failed: " + run.stderr.decode("utf-8", "replace")[-300:])
    result = json.loads(run.stdout.decode("utf-8-sig"))
    return result if isinstance(result, list) else [result]


def recognize(png: Path) -> dict:
    return recognize_many([png])[0]


def normalise_file_no(raw: str) -> str:
    return re.sub(r"\s+", "", raw).upper().rstrip(".-")


def readings(text: str) -> list[dict]:
    """Identity readings in one line of OCR text: tender IDs, file numbers, dates (own or cited) and amounts."""
    out = []
    for m in OCR_ID_RE.finditer(text):
        exact = re.fullmatch(r"20\d{2}_[A-Z]{2,12}_\d{4,8}_\d{1,3}", m.group(0)) is not None
        out.append({"kind": "tender_id", "value": f"{m['y']}_{m['org']}_{m['num']}_{m['n']}", "raw": m.group(0),
                    "separators_guessed": not exact})
    for m in FILE_NO_RE.finditer(text):
        out.append({"kind": "file_no", "value": normalise_file_no(m["v"]), "raw": m.group(0)})
    for m in REF_NO_RE.finditer(text):
        if re.search(r"\d", m["v"]):
            out.append({"kind": "file_no", "value": normalise_file_no(m["v"]), "raw": m.group(0), "label": "reference"})
    own = OWN_DATE_RE.match(text)
    cited = REFERENCED_DATE_RE.search(text)
    for d, s, e in find_dates(text):
        kind = "own_date" if own and s <= own.end() + 2 else "cited_date" if cited and s >= cited.end() - 1 else "date"
        out.append({"kind": kind, "value": d.isoformat(), "raw": text[s:e]})
    for a in find_amounts(text):
        out.append({"kind": "amount", "value": a.inr, "raw": a.display})
    return out


def role_heading(lines: list[str]) -> dict | None:
    """The first heading line naming a revision ("Corrigendum / Addendum - 2"), with its number."""
    for line in lines[:15]:
        m = ROLE_RE.search(line)
        if m and m["amend"] and len(line) <= 120:
            number = AMEND_NO_RE.search(line)
            return {"line": line, "role": "amendment", "amendment_no": int(number.group(1)) if number else None}
    return None


def _line_box(line: dict) -> tuple[float, float, float, float] | None:
    words = line.get("words") or []
    if not words:
        return None
    return (min(w["x"] for w in words), min(w["y"] for w in words), max(w["x"] + w["w"] for w in words),
            max(w["y"] + w["h"] for w in words))


def _crop(page, line: dict, out_dir: Path, name: str) -> Path | None:
    box = _line_box(line)
    if box is None:
        return None
    scale = 72 / RENDER_DPI
    clip = fitz.Rect(box[0] * scale - 8, box[1] * scale - 6, box[2] * scale + 8, box[3] * scale + 6) & page.rect
    crop = out_dir / f"{name}.png"
    page.get_pixmap(dpi=VERIFY_DPI, clip=clip).save(crop)
    return crop


def _check(reading: dict, crop: Path | None, again: dict | None) -> dict:
    """The reading stands only if the higher-resolution crop of its line yields the same value again."""
    if crop is None or again is None:
        return {"status": "unresolved", "why": "no word boxes to crop"}
    text = " ".join(l["text"] for l in again.get("lines", []))
    values = [r["value"] for r in readings(text) if r["kind"] == reading["kind"] or
              (reading["kind"].endswith("date") and r["kind"].endswith("date"))]
    same = reading["value"] in values
    return {"status": "validated" if same else "unresolved", "crop": str(crop), "crop_text": text,
            "crop_values": values, "why": None if same else "the higher-resolution crop reads it differently"}


def read_identity_pages(pdf_bytes: bytes, pages: list[int], out_dir: Path) -> list[dict]:
    """OCR the given scanned pages in order (bounded), stopping once identity facts are found."""
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    records = []
    try:
        for number in [n for n in pages if 1 <= n <= doc.page_count][:MAX_PAGES]:
            page = doc[number - 1]
            image = out_dir / f"p{number}.png"
            page.get_pixmap(dpi=RENDER_DPI).save(image)
            lines = recognize(image).get("lines", [])
            fields, crops = [], []
            for i, line in enumerate(lines):
                for r in readings(line["text"]):
                    r |= {"line": i, "line_text": line["text"], "box": _line_box(line)}
                    fields.append(r)
                    crops.append(_crop(page, line, out_dir, f"p{number}_l{i}_{r['kind']}"))
            again = dict(zip([c for c in crops if c], recognize_many([c for c in crops if c])))
            for r, crop in zip(fields, crops):
                r["check"] = _check(r, crop, again.get(crop))
            record = {"page": number, "image": str(image), "dpi": RENDER_DPI, "verify_dpi": VERIFY_DPI,
                      "engine": engine_label(), "text": "\n".join(l["text"] for l in lines), "lines": lines,
                      "fields": fields, "role": role_heading([l["text"] for l in lines])}
            records.append(record)
            if record["role"] or any(f["kind"] in ("tender_id", "own_date", "file_no") for f in fields):
                break
    finally:
        doc.close()
    return records
