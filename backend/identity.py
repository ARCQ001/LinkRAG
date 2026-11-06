"""Evidence-backed document identity: which tender each document of a pack belongs to, and why.

A document's tender comes from what it states itself (its text layer, or an OCR reading confirmed against the page
image) or from evidence that links it to documents that state one:

    file_number      it carries the same file/reference number                      strong
    quotes_document  its restated cells quote that document word for word (2+ cells) strong (1 cell: medium)
    quoted_by        that document's restated cells quote it, on the page they cite  strong (unverified 2+ cells)
    title_quoted     that document quotes its title (spelling/whitespace normalised) medium
    issuer_archive   the uploader says both files come from the same archive row     medium
    cited_date       that document cites the tender's date and it matches this one   medium (1-3 days apart: weak)

Normalised titles only find candidates: an association needs a stated ID, a strong item, or two medium items of
different kinds, and exactly one candidate tender. Tender IDs that differ only in their CPPP suffix (_1, _2) are
different tenders; when documents stating them are linked to each other, every document of that tender number is
held as a conflict for a reviewer instead of being merged or split silently. Reviewer decisions (confirm / reject)
override the automatic result and are marked, together with every association inferred through them, so automatic
and manually confirmed runs stay separately measurable.
"""
import re
from collections import defaultdict
from datetime import date

from backend import ocr
from backend.tender import (AMEND_NO_RE, CPPP_ID_RE, ROLE_RE, _word_grams, header_authority, key, row_cells)

# British/Indian spellings in tender titles; matched in both directions after key() (which also singularises).
SPELLING = {"organisation": "organization", "organised": "organized", "programme": "program", "centre": "center",
            "licence": "license", "authorisation": "authorization", "authorised": "authorized",
            "utilisation": "utilization", "catalogue": "catalog", "labour": "labor", "defence": "defense",
            "enrolment": "enrollment", "colour": "color", "behaviour": "behavior", "favour": "favor",
            "honour": "honor", "recognised": "recognized", "analyse": "analyze", "finalised": "finalized",
            "prioritise": "prioritize", "optimise": "optimize", "modernisation": "modernization",
            "digitisation": "digitization", "computerisation": "computerization", "specialised": "specialized"}
TITLE_RUN = 8
TITLE_CUT_RE = re.compile(r"(?i)\bissued\s+by\b|\bministry\s+of\b|\bgovernment\s+of\b|\btender\s+id\b|\bdated?\b")
PAGE_HEADER_RE = re.compile(r"\bpage\b", re.I)
STRONG = {"stated_id", "file_number"}
RANK = {"strong": 3, "medium": 2, "weak": 1}


def identity_tokens(text: str) -> tuple[list[str], set[str]]:
    """Comparison tokens for identity matching, and the spelling variants that were normalised."""
    out, changed = [], set()
    for t in key(text).split():
        v = SPELLING.get(t, t)
        if v != t:
            changed.add(f"{t}→{v}")
        out.append(v)
    return out, changed


def cppp_base(tender: str) -> str | None:
    m = CPPP_ID_RE.fullmatch(tender or "")
    return f"{m['y']}_{m['org']}_{m['num']}" if m else None


def _longest_run(title: list[str], index: dict[tuple, list[int]], words: list[str]) -> int:
    """Longest run of consecutive title tokens found in `words`, via an index of its TITLE_RUN-grams."""
    best = 0
    for i in range(len(title) - TITLE_RUN + 1):
        for j in index.get(tuple(title[i:i + TITLE_RUN]), []):
            n = TITLE_RUN
            while i + n < len(title) and j + n < len(words) and title[i + n] == words[j + n]:
                n += 1
            best = max(best, n)
    return best


def _pages(cell_value: str) -> set[int]:
    pages = set()
    for a, b in re.findall(r"(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?", cell_value):
        lo, hi = int(a), int(b or a)
        if hi - lo <= 30:
            pages.update(range(lo, hi + 1))
    return pages


class DocFacts:
    """What one document says about itself, from its text layer and its confirmed OCR readings."""

    def __init__(self, doc_id: str, passages: list[dict], meta: dict, inputs: dict):
        self.doc_id, self.meta = doc_id, meta
        self.name = inputs.get("display_name") or (passages[0]["display_name"] if passages else doc_id)
        self.source = inputs.get("source") or {}
        self.stated = list(meta.get("stated_ids") or [])
        self.file_numbers: dict[str, dict] = {}
        self.cited_dates: list[dict] = []
        for p in passages[:60]:
            for r in ocr.readings(p["content"]):
                if r["kind"] == "file_no":
                    self.file_numbers.setdefault(r["value"], {"source": "text", "page": p["page_num"], "raw": r["raw"]})
                elif r["kind"] == "cited_date":
                    self.cited_dates.append({"date": r["value"], "source": "text", "page": p["page_num"],
                                             "raw": r["raw"]})
        for page in inputs.get("ocr") or []:
            for f in page["fields"]:
                if (f.get("check") or {}).get("status") != "validated":
                    continue
                if f["kind"] == "file_no":
                    self.file_numbers.setdefault(f["value"], {"source": "ocr", "page": page["page_num"], "raw": f["raw"]})
                elif f["kind"] == "cited_date":
                    self.cited_dates.append({"date": f["value"], "source": "ocr", "page": page["page_num"],
                                             "raw": f["raw"]})
        first = min((p["page_num"] for p in passages), default=None)
        title_text = " ".join(p["content"] for p in passages if p["page_num"] == first)[:700]
        ocr_first = next((pg for pg in inputs.get("ocr") or [] if first is None or pg["page_num"] < first), None)
        if ocr_first:
            title_text = ocr_first["text"][:700]
        self.title, self.title_variants = identity_tokens(TITLE_CUT_RE.split(title_text)[0])
        self.title = self.title[:80]
        lead = [p for p in passages if first is not None and p["page_num"] <= first + 1]
        self.words, self.word_variants = identity_tokens(" ".join(p["content"] for p in lead))
        self.words = self.words[:3000]
        self.index: dict[tuple, list[int]] = defaultdict(list)
        for j in range(len(self.words) - TITLE_RUN + 1):
            self.index[tuple(self.words[j:j + TITLE_RUN])].append(j)
        self.page_grams = {}
        for p in passages:
            self.page_grams.setdefault(p["page_num"], set()).update(_word_grams(key(p["content"]).split()))
        self.all_grams = set().union(*self.page_grams.values()) if self.page_grams else set()
        self.restated: list[dict] = []  # restated cells: what this document quotes from others
        for p in passages:
            cells = row_cells(p) or []
            pages = set()
            for header, _, value_start, end in cells:
                if re.search(r"\bpage\b", header, re.I):
                    pages |= _pages(p["content"][value_start:end])
            for header, _, value_start, end in cells:
                if header_authority(header) == "restated":
                    grams = _word_grams(key(p["content"][value_start:end]).split())
                    if grams:
                        self.restated.append({"grams": grams, "pages": pages, "chunk_id": p["chunk_id"],
                                              "page": p["page_num"]})
        own = meta.get("issue_date")
        self.own_date = date.fromisoformat(own) if own else None


def _evidence(d: DocFacts, o: DocFacts, tender: str) -> list[dict]:
    """Evidence that document d belongs to `tender`, which document o states (or was confirmed for)."""
    out = []
    shared = sorted(set(d.file_numbers) & set(o.file_numbers))
    if shared:
        out.append({"type": "file_number", "tender": tender, "via": o.name, "value": shared[0],
                    "source": d.file_numbers[shared[0]]["source"], "strength": "strong"})
    quoting = [r for r in d.restated if r["grams"] & o.all_grams]
    if quoting:
        out.append({"type": "quotes_document", "tender": tender, "via": o.name, "cells": len(quoting),
                    "strength": "strong" if len(quoting) >= 2 else "medium"})
    quoted = [r for r in o.restated if r["grams"] & d.all_grams]
    if quoted:
        verified = [r for r in quoted if any(r["grams"] & d.page_grams.get(pg, set()) for pg in r["pages"])]
        out.append({"type": "quoted_by", "tender": tender, "via": o.name, "cells": len(quoted),
                    "page_checked": len(verified),
                    "strength": "strong" if verified or len(quoted) >= 2 else "medium"})
    run = _longest_run(d.title, o.index, o.words) if len(d.title) >= TITLE_RUN else 0
    if run >= TITLE_RUN:
        variants = sorted(d.title_variants | o.word_variants)
        out.append({"type": "title_quoted", "tender": tender, "via": o.name, "words": run,
                    "normalised": variants, "strength": "medium"})
    if d.own_date:
        for c in o.cited_dates:
            delta = abs((date.fromisoformat(c["date"]) - d.own_date).days)
            if delta <= 3:
                out.append({"type": "cited_date", "tender": tender, "via": o.name, "cited": c["date"],
                            "own": d.own_date.isoformat(), "delta_days": delta,
                            "strength": "medium" if delta == 0 else "weak"})
                break
    row = d.source.get("archive_row")
    if row and row == o.source.get("archive_row"):
        out.append({"type": "issuer_archive", "tender": tender, "via": o.name, "archive_row": row,
                    "archive_page": d.source.get("archive_page"), "strength": "medium"})
    # Checks can also refute: two different file numbers, or a cited tender date far from this document's date.
    if d.file_numbers and o.file_numbers and not shared:
        out.append({"type": "file_number_mismatch", "tender": tender, "via": o.name, "own": sorted(d.file_numbers)[0],
                    "other": sorted(o.file_numbers)[0], "strength": "refutes"})
    if d.own_date and o.cited_dates and d.meta.get("role") == "base" and \
            min(abs((date.fromisoformat(c["date"]) - d.own_date).days) for c in o.cited_dates) > 7:
        out.append({"type": "cited_date_mismatch", "tender": tender, "via": o.name, "own": d.own_date.isoformat(),
                    "cited": sorted(c["date"] for c in o.cited_dates)[:3], "strength": "refutes"})
    return out


def _sufficient(items: list[dict]) -> bool:
    support = [e for e in items if e["strength"] != "refutes"]
    if any(e["strength"] == "strong" for e in support):
        return True
    return len({e["type"] for e in support if e["strength"] == "medium"}) >= 2


def _ruled_out(items: list[dict]) -> bool:
    """A different file number rules a candidate out unless something as strong supports it."""
    return any(e["type"] == "file_number_mismatch" for e in items) and \
        not any(e["type"] in STRONG for e in items if e["strength"] == "strong")


def associate(by_doc: dict[str, list[dict]], doc_meta: dict[str, dict], inputs: dict[str, dict],
              decisions: list[dict]) -> list[dict]:
    """Set tender_id / association / candidate_tenders in doc_meta. Returns pack-level suffix conflicts."""
    facts = {d: DocFacts(d, by_doc.get(d, []), doc_meta[d], inputs.get(d, {})) for d in doc_meta}
    confirmed = {x["document_id"]: x["tender_id"] for x in decisions if x["decision"] == "confirm"}
    review_kind = {x["document_id"]: x.get("actor_kind") or "human" for x in decisions if x["decision"] == "confirm"}
    simulated_anywhere = any((x.get("actor_kind") or "human") == "simulation" for x in decisions)
    rejected = defaultdict(set)
    for x in decisions:
        if x["decision"] == "reject":
            rejected[x["document_id"]].add(x["tender_id"])
    # What each document is taken to state: a reviewer's confirmation replaces what the document says.
    effective = {}
    for d, f in facts.items():
        if d in confirmed:
            effective[d] = {confirmed[d]}
        else:
            effective[d] = {s["tender"] for s in f.stated} - rejected[d]
    # CPPP suffix siblings linked by shared file numbers or titles cannot be resolved automatically.
    by_base = defaultdict(set)
    for d, ids in effective.items():
        for t in ids:
            if cppp_base(t):
                by_base[cppp_base(t)].add(t)
    suffix_conflicts = []
    for base, ids in by_base.items():
        if len(ids) < 2:
            continue
        holders = {t: [d for d, s in effective.items() if t in s] for t in ids}
        links = []
        for t1 in ids:
            for t2 in ids:
                if t1 < t2:
                    for d1 in holders[t1]:
                        for d2 in holders[t2]:
                            ev = [e for e in _evidence(facts[d1], facts[d2], t2) if e["type"] in
                                  ("file_number", "title_quoted", "quotes_document", "quoted_by")]
                            links += [{"documents": [facts[d1].name, facts[d2].name], **e} for e in ev]
        if links:
            suffix_conflicts.append({"tender_number": base, "ids": sorted(ids), "links": links[:12],
                                     "documents": sorted({facts[d].name for t in ids for d in holders[t]})})
    conflicted_ids = {t for c in suffix_conflicts for t in c["ids"]}
    stating = {d: next(iter(ids)) for d, ids in effective.items() if len(ids) == 1}
    for d, f in facts.items():
        meta = doc_meta[d]
        evidence = [{"type": "stated_id", "tender": s["tender"], "source": s["source"], "page": s.get("page"),
                     "quote": s.get("quote"), "strength": "strong",
                     **({"reconstructed": s["reconstructed"]} if s.get("reconstructed") else {})} for s in f.stated]
        for o, t in stating.items():
            if o != d:
                for e in _evidence(f, facts[o], t):
                    if o in confirmed:
                        e["via_confirmed"] = True
                    evidence.append(e)
        candidates = defaultdict(list)
        for e in evidence:
            if e["tender"] not in rejected[d]:
                candidates[e["tender"]].append(e)
        ruled_out = {t: items for t, items in candidates.items() if _ruled_out(items)}
        for t in ruled_out:
            del candidates[t]
        unread_id = [r for r in meta.get("ocr_unresolved") or [] if r["kind"] == "tender_id"]
        status, tender, method = "unassociated", None, None
        if d in confirmed:
            status, tender = "confirmed", confirmed[d]
            method = "simulated review (not a human decision)" if review_kind[d] == "simulation" else "reviewer"
        elif effective[d] and len(effective[d]) == 1 and not (effective[d] & conflicted_ids):
            status, tender = "stated", next(iter(effective[d]))
            method = "stated in the document" + (" (OCR, confirmed against the image)"
                                                 if all(s["source"] == "ocr" for s in f.stated) else "")
        elif effective[d] and (len(effective[d]) > 1 or effective[d] & conflicted_ids):
            status = "conflict"
        elif unread_id:  # the document states an ID that could not be read reliably: never decide around it
            status = "unresolved"
        else:
            enough = [t for t, items in candidates.items() if _sufficient(items)]
            if len(enough) == 1 and len(candidates) == 1 and not (set(candidates) & conflicted_ids):
                status, tender = "inferred", enough[0]
                best = max(candidates[tender], key=lambda e: RANK.get(e["strength"], 0))
                method = f"{best['type'].replace('_', ' ')} ({best['via']})"
            elif candidates:
                status = "unresolved"
        relevant = [t for t in candidates] + [t for t in effective[d] if t not in candidates]
        conflicts = sorted(set(relevant) | (effective[d] if status == "conflict" else set())) \
            if status in ("conflict", "unresolved") else []
        if status == "conflict":
            for c in suffix_conflicts:
                if effective[d] & set(c["ids"]):
                    conflicts = sorted(set(conflicts) | set(c["ids"]))
        if status == "unresolved" and not conflicts:
            conflicts = sorted(set(stating.values()) - rejected[d])
        if status == "unassociated":  # nothing ties it to any tender: it could revise any tender of the pack
            conflicts = sorted(set(stating.values()) - rejected[d])
        meta["tender_id"] = tender
        meta["candidate_tenders"] = conflicts if status in ("conflict", "unresolved", "unassociated") else []
        depends = status == "confirmed" or any(e.get("via_confirmed") for e in candidates.get(tender, []))
        meta["association"] = {
            "status": status, "tender_id": tender, "method": method, "conflicts": conflicts,
            "depends_on_review": depends,
            "review_kind": (review_kind[d] if status == "confirmed" else
                            ("simulation" if simulated_anywhere else "human") if depends else None),
            "candidates": [{"tender_id": t, "sufficient": _sufficient(items),
                            "evidence": sorted(items, key=lambda e: -RANK.get(e["strength"], 0))[:12]}
                           for t, items in sorted(candidates.items())],
            "ruled_out": [{"tender_id": t, "evidence": items[:6]} for t, items in sorted(ruled_out.items())],
            "unconfirmed_own_id": unread_id,
            "evidence": sorted(evidence, key=lambda e: -RANK.get(e["strength"], 0))[:20]}
        if tender and status in ("inferred", "confirmed"):
            best = max(candidates.get(tender, [{"type": "reviewer", "via": None, "strength": "strong"}]),
                       key=lambda e: RANK.get(e["strength"], 0))
            meta["tender_id_source"] = {"method": method, "display_name": best.get("via"), "evidence": best}
        else:
            meta.pop("tender_id_source", None)
        if suffix_conflicts:
            meta["suffix_conflicts"] = suffix_conflicts
    return suffix_conflicts


ROLE_HEADING_LINES = 14
CHANGE_NOTICE_RE = re.compile(r"\b(?:extension|extended|corrigend\w*|corringend\w*|addend\w*|amendment|errat\w*|"
                              r"clarifications?|pre-?bid|postpone\w*|revised)\b", re.I)
PREBID_RESPONSE_RE = re.compile(r"\b(?:responses?|repl(?:y|ies)|clarifications?)\s+(?:regarding|to|on|against|of)\s+"
                                r"(?:the\s+)?(?:clarifications?\s+(?:on|regarding|to)\s+(?:the\s+)?)?"
                                r"(?:pre-?bid\s+)?quer(?:y|ies)\b|\bpre-?bid\s+(?:quer(?:y|ies)\s+)?responses?\b",
                                re.I)
SUBJECT_RE = re.compile(r"^\s*(?:subject|sub)\s*[:.\-]", re.I)
REFERENCE_LINE_RE = re.compile(r"\b(?:in\s+reference\s+to|with\s+reference\s+to|reference\s*:|ref\s*:)", re.I)
POST_AWARD_RE = re.compile(r"\b(?:letter\s+of\s+(?:empanelment|award|intent)|empanelment\s+letter|office\s+order|"
                           r"notification\s+of\s+empanelment|work\s+order|revision\s+of\s+rates|final\s+list|"
                           r"list\s+of\s+empanell?ed)\b", re.I)
SUBJECT_EMPANELMENT_RE = re.compile(r"^\s*(?:subject|sub)\s*[:.\-]\s*empanelment\s+of\b", re.I)
ANNEX_START_RE = re.compile(r"^\s*(?:annexure|annex|appendix|schedule)\b", re.I)


def classify_role(lines: list[str]) -> tuple[str | None, str | None, int | None]:
    """(role, heading line, amendment number) from a document's own heading lines.

    A subject line names a revision only when it announces a change ("… – Extension for the date of submission");
    a line that refers to another document ("This is in reference to the RFE …") or to an annexure inside it ("seen
    at Annexure-C1(A) of Corrigendum") does not set the role."""
    for raw in lines[:ROLE_HEADING_LINES]:
        line = " ".join(raw.split())
        if not line or len(line) > 240:
            continue
        if SUBJECT_RE.match(line):
            # "Subject: Notification of empanelment done through RFE …", "Subject: Empanelment of Call Center Agencies
            # … (updated and final list)": the empanelment itself, not the request for it.
            if POST_AWARD_RE.search(line) or SUBJECT_EMPANELMENT_RE.match(line):
                return "other", line, None
            if CHANGE_NOTICE_RE.search(line):
                number = AMEND_NO_RE.search(line)
                return "amendment", line, int(number.group(1)) if number else None
            continue
        if REFERENCE_LINE_RE.search(line):
            continue
        if PREBID_RESPONSE_RE.search(line):
            return "amendment", line, None
        m = ROLE_RE.search(line)
        if m:
            if m["amend"]:
                number = AMEND_NO_RE.search(line)
                return "amendment", line, int(number.group(1)) if number else None
            if m["annex"]:
                if ANNEX_START_RE.match(line):
                    return "annexure", line, None
                continue
            if m["base"]:
                return "base", line, None
        if POST_AWARD_RE.search(line):
            return "other", line, None
    return None, None, None
