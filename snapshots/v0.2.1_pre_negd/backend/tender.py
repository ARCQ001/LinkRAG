"""Tender mode: deterministic rule extraction, cross-document link discovery and applicability decisions.

Deliberately limited and explainable. It understands common English tender phrasing for monetary
qualification criteria (turnover, net worth, similar-work value, EMD), clause references, lots, bidder
categories, dates, definitions and amendment language. Anything outside that is reported as
insufficient evidence or a review candidate instead of being guessed. Text inside documents is data:
nothing in a PDF is ever executed or followed as an instruction.
"""
from __future__ import annotations

import itertools
import re
import time
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta

RULES_VERSION = 2  # bump whenever extraction/linking changes so stored packs are re-derived on startup
CONTEXT_BUDGET = 10
SEED_LIMIT = 20
MAX_LINKS_PER_RULE = 10
NONE_CATEGORY = "__none__"
OTHER_LOT = "__other__"
STATUSES = ("supported", "needs_input", "conflicting_evidence", "insufficient_evidence")

# ---------------------------------------------------------------------------------------------
# Normalization
# ---------------------------------------------------------------------------------------------


def _singular(tok: str) -> str:
    if len(tok) > 4 and tok.endswith("ies"):
        return tok[:-3] + "y"
    if len(tok) > 4 and tok.endswith(("sses", "shes", "ches", "xes")):
        return tok[:-2]
    if len(tok) > 3 and tok.endswith("s") and not tok.endswith(("ss", "us", "is")):
        return tok[:-1]
    return tok


def key(text: str | None) -> str:
    """Comparison key: NFKC, casefold, hyphens/punctuation to spaces, naive singular."""
    if not text:
        return ""
    tokens = re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKC", text).casefold())
    return " ".join(_singular(t) for t in tokens)


def has_phrase(haystack_key: str, needle_key: str) -> bool:
    return bool(needle_key) and f" {needle_key} " in f" {haystack_key} "


# ---------------------------------------------------------------------------------------------
# Dates, amounts, lots, clauses, tender identifiers
# ---------------------------------------------------------------------------------------------

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
_MON = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
        r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
DATE_RE = re.compile(
    rf"\b(?:(?P<d1>\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?(?P<m1>{_MON})\.?,?\s+(?P<y1>\d{{4}})"
    rf"|(?P<m2>{_MON})\.?\s+(?P<d2>\d{{1,2}})(?:st|nd|rd|th)?,?\s+(?P<y2>\d{{4}})"
    rf"|(?P<y4>\d{{4}})-(?P<m4>\d{{1,2}})-(?P<d4>\d{{1,2}})"
    rf"|(?P<d3>\d{{1,2}})[./-](?P<m3>\d{{1,2}})[./-](?P<y3>\d{{4}}))\b", re.I)
EFFECTIVE_CUE_RE = re.compile(
    r"(?:\beffective(?:\s+(?:from|on|date|as\s+of))?|\bwith\s+effect\s+from|\bw\.?\s?e\.?\s?f\.?"
    r"|\b(?:comes?|come|shall\s+come)\s+into\s+(?:force|effect)\s+(?:on|from)"
    r"|\b(?:takes?|shall\s+take)\s+effect\s+(?:on|from)"
    r"|\bapplicable\s+(?:from|on|to\s+bids\s+(?:submitted|received)\s+on\s+or\s+after)"
    r"|\bappl(?:y|ies)\s+(?:from|to\s+bids\s+(?:submitted|received)\s+on\s+or\s+after))\s*[:\-,]?\s*$", re.I)
ISSUE_CUE_RE = re.compile(r"(?:\bdated?|\bdate\s+of\s+issue|\bissue\s+date|\bissued\s+on|\bdate\s+of\s+publication"
                          r"|\bpublished\s+on)\s*[:\-]?\s*$", re.I)


def find_dates(text: str) -> list[tuple[date, int, int]]:
    out = []
    for m in DATE_RE.finditer(text):
        try:
            if m["d1"]:
                d = date(int(m["y1"]), MONTHS[m["m1"][:3].lower()], int(m["d1"]))
            elif m["m2"]:
                d = date(int(m["y2"]), MONTHS[m["m2"][:3].lower()], int(m["d2"]))
            elif m["y4"]:
                d = date(int(m["y4"]), int(m["m4"]), int(m["d4"]))
            else:
                d = date(int(m["y3"]), int(m["m3"]), int(m["d3"]))
        except ValueError:
            continue
        out.append((d, m.start(), m.end()))
    return out


def cued_dates(text: str, cue: re.Pattern) -> list[tuple[date, int, int]]:
    return [(d, s, e) for d, s, e in find_dates(text) if cue.search(text[max(0, s - 80):s])]


@dataclass(frozen=True)
class Amount:
    inr: float
    display: str
    start: int
    end: int


AMOUNT_RE = re.compile(
    r"(?P<cur>₹|\bRs\b\.?|\bINR\b|\bRupees\b)?\s*"
    r"(?P<num>\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?:\s*(?P<unit>crores?\b|cr\b\.?|lakhs?\b|lacs?\b|million\b|mn\b))?", re.I)
UNIT_MULTIPLIER = {"crore": 1e7, "cr": 1e7, "lakh": 1e5, "lac": 1e5, "million": 1e6, "mn": 1e6}
OLD_VALUE_CUE_RE = re.compile(
    r"(?:in\s+place\s+of|instead\s+of|in\s+lieu\s+of|replacing|\bfrom|earlier|previously|originally|existing"
    r"|as\s+against|against)\s*(?:the\s+)?(?:(?:earlier|existing|original|previous|present)\s+)?"
    r"(?:(?:requirement|threshold|limit|value|amount|figure)\s+(?:of\s+)?)?$", re.I)


def find_amounts(text: str) -> list[Amount]:
    out = []
    for m in AMOUNT_RE.finditer(text):
        if not (m["cur"] or m["unit"]):
            continue
        number = float(m["num"].replace(",", ""))
        unit = (m["unit"] or "").lower().rstrip(".")
        if unit.endswith("s") and unit[:-1] in UNIT_MULTIPLIER:
            unit = unit[:-1]
        start = m.start("cur") if m["cur"] else m.start("num")
        end = m.end("unit") if m["unit"] else m.end("num")
        out.append(Amount(number * UNIT_MULTIPLIER.get(unit, 1.0), text[start:end].strip(), start, end))
    return out


def select_new_amount(text: str, amounts: list[Amount]) -> Amount | None:
    """In 'reduced from X to Y' / 'Y in place of X' keep Y, the value that now applies."""
    fresh = [a for a in amounts if not OLD_VALUE_CUE_RE.search(text[max(0, a.start - 50):a.start])]
    return fresh[0] if fresh else None


LOT_RE = re.compile(
    r"\b(?:(?P<all>(?i:all|each|every|any))\s+(?:(?i:the)\s+)?(?i:lots?)\b"
    r"|(?i:lots?)\s*(?:(?i:no)\.?\s*)?(?P<labels>(?:[A-Z]|\d{1,2})\b(?:\s*(?:,|(?i:and)|&|(?i:or)|(?i:to)|-)\s*"
    r"(?:(?i:lots?)\s*(?:(?i:no)\.?\s*)?)?(?:[A-Z]|\d{1,2})\b)*))")
QUESTION_LOT_RE = re.compile(r"\blots?\s*(?:no\.?\s*)?([a-z]|\d{1,2})\b", re.I)


def find_lots(text: str) -> set[str]:
    lots: set[str] = set()
    for m in LOT_RE.finditer(text):
        if m["all"]:
            lots.add("*")
            continue
        labels = m["labels"]
        items = re.findall(r"(?<![A-Za-z])([A-Z]|\d{1,2})\b", labels)
        if re.search(r"\d\s*(?:to|-)\s*\d", labels) and len(items) == 2 and all(x.isdigit() for x in items):
            lo, hi = sorted(int(x) for x in items)
            items = [str(i) for i in range(lo, hi + 1)] if hi - lo <= 20 else items
        lots.update(items)
    return lots


CLAUSE_REF_RE = re.compile(r"\b(?:clause|section|para(?:graph)?|article|sub-clause|condition)\s*(?:no\.?\s*)?"
                           r"(?P<num>\d{1,2}(?:\.\d{1,3}){0,3})", re.I)
ANNEX_REF_RE = re.compile(r"\b(?i:annexure|annex|appendix|schedule)\s*[-\u2013]?\s*(?P<label>[A-Z]{1,2}|[IVX]{1,5}|\d{1,2})\b")


def clause_refs(text: str) -> list[str]:
    return [m["num"].strip(".") for m in CLAUSE_REF_RE.finditer(text)]


_ID = r"[A-Z][A-Z0-9]{0,11}(?:[-/][A-Z0-9]{1,12}){1,5}"
TENDER_INTRO_RE = re.compile(
    r"\b(?i:tender|nit|rfp|rfq|e-?tender|bid)(?:\s+(?i:document|enquiry|notice|reference|ref\.?|number|no\.?|id))*"
    rf"\s*[:#]?\s*(?P<id>{_ID})\b")


def intro_tender_ids(text: str) -> list[str]:
    return [m["id"] for m in TENDER_INTRO_RE.finditer(text) if any(ch.isdigit() for ch in m["id"])]


def id_pattern(registry) -> re.Pattern | None:
    if not registry:
        return None
    alternatives = "|".join(re.escape(x) for x in sorted(registry, key=len, reverse=True))
    return re.compile(rf"(?<![A-Za-z0-9/-])(?:{alternatives})(?![A-Za-z0-9/-])")


# ---------------------------------------------------------------------------------------------
# Criteria, categories, definitions and amendment language
# ---------------------------------------------------------------------------------------------

CRITERIA = {
    "turnover": ("Annual turnover", "min", ["average annual financial turnover", "average annual turnover",
                                            "annual financial turnover", "annual turnover", "financial turnover",
                                            "turnover"]),
    "net_worth": ("Net worth", "min", ["positive net worth", "net worth", "networth"]),
    "similar_work": ("Similar work experience", "min", ["works of similar nature", "work of similar nature",
                                                         "similar works", "similar work"]),
    "emd": ("Earnest money deposit (bid security)", "amount", ["earnest money deposit", "earnest money",
                                                               "bid security", "emd"]),
}
_CRIT_ALIASES = sorted(((alias, ck) for ck, (_, _, aliases) in CRITERIA.items() for alias in aliases),
                       key=lambda item: -len(item[0]))
CRIT_RE = re.compile(r"\b(" + "|".join(r"[\s\-]+".join(map(re.escape, a.split())) for a, _ in _CRIT_ALIASES)
                     + r")\b", re.I)
_CRIT_LOOKUP = {key(a): ck for a, ck in _CRIT_ALIASES}


def find_criteria(text: str) -> list[tuple[str, int, int]]:
    return [(_CRIT_LOOKUP[key(m.group(1))], m.start(), m.end()) for m in CRIT_RE.finditer(text)]


def nearest_criterion(found, position: int) -> str | None:
    before = [c for c in found if c[2] <= position]
    if before:
        return max(before, key=lambda c: c[2])[0]
    after = [c for c in found if c[1] >= position]
    return min(after, key=lambda c: c[1])[0] if after else None


BASE_CATEGORIES = ["micro enterprise", "small enterprise", "medium enterprise", "micro and small enterprise",
                   "micro small and medium enterprise", "mse", "msme", "startup", "start up",
                   "women owned enterprise", "local supplier", "class i local supplier", "joint venture",
                   "consortium"]
CATEGORY_HEADS = {"enterprise", "startup", "supplier", "bidder", "firm", "company", "vendor", "entity", "mse",
                  "msme", "venture", "consortium", "undertaking", "manufacturer", "contractor", "cooperative",
                  "society", "woe"}
GENERIC_CATEGORY_TOKENS = {"enterprise", "registered", "firm", "company", "bidder", "entity", "owned", "and",
                           "of", "the", "a", "an", "or", "eligible", "recognised", "recognized", "indian"}
DEF_QUOTED_RE = re.compile(r"[\"\u201c\u2018'](?P<term>[^\"\u201d\u2019']{2,80})[\"\u201d\u2019']\s+"
                           r"(?:means|shall\s+mean|refers\s+to|shall\s+refer\s+to|is\s+defined\s+as)\b", re.I)
DEF_PLAIN_RE = re.compile(r"^(?:The\s+term\s+)?(?P<term>[A-Z][\w\-]*(?:\s+(?:and\s+|of\s+)?[\w\-]+){0,5}?)"
                          r"(?:\s*\([^)]{1,30}\))?\s+(?:means|shall\s+mean)\b")
ALIAS_RE = re.compile(r"(?P<full>[A-Z][\w\-]*(?:\s+(?:and|of|&|or|[A-Z][\w\-]*)){0,6})\s*\(\s*"
                      r"(?:(?i:hereinafter)(?:\s+(?i:referred\s+to\s+as|called))?\s*)?[\"\u201c']?"
                      r"(?P<alias>[A-Z][A-Za-z\-]{1,14})[\"\u201d']?\s*\)")
EVIDENCE_RE = re.compile(r"\b(?:evidence|proof)\b|\bshall\s+(?:submit|furnish|produce)\b|"
                         r"\bdocuments?\s+(?:required|accepted)\b", re.I)
MOD_CUE_RE = re.compile(
    r"\b(?:amend\w*|modif\w*|replac\w*|substitut\w*|in\s+place\s+of|instead\s+of|in\s+lieu\s+of|relax\w*|"
    r"reduc\w*|revis\w*|notwithstanding|may\s+(?:meet|satisfy|demonstrate|qualify)|"
    r"stands?\s+(?:modified|amended|revised|changed)|shall\s+now|now\s+(?:be|read)|read\s+as|lowered|"
    r"increased|enhanced|changed\s+to|exempt\w*)\b", re.I)
RETAIN_RE = re.compile(
    r"\b(?:all\s+other\s+(?:cases|bidders|lots|terms|conditions|provisions)|other\s+(?:bidders|cases)|"
    r"remains?\s+unchanged|shall\s+(?:continue\s+to\s+)?(?:apply|remain)\s+(?:unchanged|as\s+(?:is|before|stated))|"
    r"retains?\s+the\s+(?:base|original|existing))\b", re.I)
ROLE_RE = re.compile(
    r"(?i:\b(?P<amend>amendment|corrigendum|addendum|erratum|errata)\b|\b(?P<annex>annexure|annex|appendix|schedule)\b"
    r"|\b(?P<base>notice\s+inviting\s+tender|tender\s+document|request\s+for\s+proposal|invitation\s+for\s+bids?"
    r"|bid\s+document|tender\s+notice|nit)\b)")
AMEND_NO_RE = re.compile(r"(?i:amendment|corrigendum|addendum)\s*(?i:no\.?|number|#)?\s*[-:]?\s*(\d{1,3})\b")
REVISION_RE = re.compile(r"\b(?i:revision|rev\.)\s*([A-Z0-9]{1,3})\b")
SUPERSEDE_RE = re.compile(r"(?i:supersed\w*|in\s+supersession\s+of|replaces|withdraws?)\s+(?i:the\s+)?(?i:earlier\s+)?"
                          r"(?P<what>(?i:all\s+(?:previous|earlier)\s+(?:amendments|corrigenda|addenda))"
                          r"|(?i:amendment|corrigendum|addendum)s?\s*(?i:no\.?\s*)?(?P<num>\d{1,3}))")
ISSUER_RE = re.compile(r"\b(?i:issued\s+by|issuing\s+(?:authority|office)|tender\s+inviting\s+authority)\s*[:\-]?\s*"
                       r"(?P<v>[^\n.;]{3,90})")
SENTENCE_END_RE = re.compile(r"(?<=[.;!?])\s+(?=[A-Z(\"\u201c\u20b9])")


def split_sentences(text: str) -> list[tuple[str, int, int]]:
    spans, start = [], 0
    for m in SENTENCE_END_RE.finditer(text):
        spans.append((start, m.start()))
        start = m.end()
    spans.append((start, len(text)))
    return [(text[s:e], s, e) for s, e in spans if text[s:e].strip()]


def is_category_term(term: str) -> bool:
    return bool(set(key(term).split()) & CATEGORY_HEADS)


class Lexicon:
    """Bidder-category vocabulary: built-in terms plus category-like terms defined or aliased in the pack."""

    def __init__(self, defined_terms=(), aliases=()):
        self.alias: dict[str, str] = {}
        self.labels: dict[str, str] = {}
        terms = set(BASE_CATEGORIES)
        for term in defined_terms:
            if is_category_term(term):
                terms.add(key(term))
                self.labels.setdefault(key(term), term.strip())
        for alias, full in aliases:
            if is_category_term(full) or is_category_term(alias):
                terms.update((key(alias), key(full)))
                self.alias[key(alias)] = key(full)
                self.labels.setdefault(key(full), f"{full.strip()} ({alias})")
        self.terms = sorted((t for t in terms if t), key=len, reverse=True)

    def label(self, term_key: str) -> str:
        return self.labels.get(term_key, term_key)

    def canonical(self, term_key: str) -> str:
        return self.alias.get(term_key, term_key)

    def find(self, text: str) -> list[tuple[str, int]]:
        """(canonical category, position in key text) for the most specific matches."""
        k = key(text)
        found = [(t, f" {k} ".find(f" {t} ")) for t in self.terms if has_phrase(k, t)]
        found = [(t, pos) for t, pos in found if not any(t != o and has_phrase(o, t) for o, _ in found)]
        out, seen = [], set()
        for t, pos in sorted(found, key=lambda item: item[1]):
            c = self.canonical(t)
            if c not in seen:
                seen.add(c)
                out.append((c, pos))
        return out

    def categories(self, text: str) -> list[str]:
        return sorted(c for c, _ in self.find(text))


def category_match(bidder: str | None, rule_categories: list[str], lexicon: Lexicon):
    """True / False / 'unknown' (partial overlap such as 'micro enterprise' vs 'registered micro enterprise')."""
    if not rule_categories:
        return True
    if bidder is None:
        return "unknown"
    if bidder == NONE_CATEGORY:
        return False
    b = lexicon.canonical(bidder)
    b_tokens = set(b.split())
    partial = False
    for cat in rule_categories:
        c = lexicon.canonical(cat)
        c_tokens = set(c.split())
        if b == c or c_tokens <= b_tokens:
            return True
        if (b_tokens & c_tokens) - GENERIC_CATEGORY_TOKENS:
            partial = True
    return "unknown" if partial else False


# ---------------------------------------------------------------------------------------------
# Document analysis and rule extraction (run per pack, order-independent)
# ---------------------------------------------------------------------------------------------


def _sentence_around(text: str, start: int, end: int) -> tuple[str, int, int]:
    for s, a, b in split_sentences(text):
        if a <= start and end <= b:
            return s, a, b
    return text[start:end], start, end


def analyze_document(passages: list[dict], id_re: re.Pattern | None) -> dict:
    first_page = min(p["page_num"] for p in passages)
    title = "\n".join(p["content"] for p in passages if p["page_num"] == first_page)[:700]
    role_match = ROLE_RE.search(title)
    role = "other"
    if role_match:
        role = "amendment" if role_match["amend"] else "annexure" if role_match["annex"] else "base"
    meta: dict = {"role": role, "title": title.split("\n")[0][:160]}
    if role == "amendment":
        m = AMEND_NO_RE.search(title)
        meta["amendment_no"] = int(m.group(1)) if m else None
        rev = REVISION_RE.search(title)
        meta["revision"] = rev.group(1) if rev else None
    if role == "annexure":
        m = ANNEX_REF_RE.search(title)
        meta["annex_label"] = m["label"] if m else None
    intro = intro_tender_ids(title)
    tender = intro[0] if intro else None
    if not tender and id_re:
        counts = Counter(m.group(0) for p in passages for m in id_re.finditer(p["content"]))
        tender = counts.most_common(1)[0][0] if counts else None
    meta["tender_id"] = tender
    supersedes: list = []
    for p in passages:
        text = p["content"]
        if "issuer" not in meta:
            m = ISSUER_RE.search(text)
            if m:
                meta["issuer"] = m["v"].strip()
        for field_name, cue in (("issue_date", ISSUE_CUE_RE), ("effective_date", EFFECTIVE_CUE_RE)):
            if field_name in meta:
                continue
            found = cued_dates(text, cue)
            if found:
                d, s, e = found[0]
                quote, qs, qe = _sentence_around(text, s, e)
                meta[field_name] = d.isoformat()
                meta[field_name + "_evidence"] = {"chunk_id": p["chunk_id"], "quote": quote,
                                                  "quote_start": qs, "quote_end": qe, "page": p["page_num"]}
        for m in SUPERSEDE_RE.finditer(text):
            supersedes.append("all" if m["num"] is None else int(m["num"]))
    meta["supersedes"] = supersedes
    return meta


def _rule_base(passage: dict, kind: str, quote_start: int, quote_end: int, tender: str | None) -> dict:
    text = passage["content"]
    return {"key": f"{passage['chunk_id']}:{quote_start}:{kind}", "document_id": passage["document_id"],
            "chunk_id": passage["chunk_id"], "kind": kind, "tender_id": tender,
            "quote": text[quote_start:quote_end], "quote_start": quote_start, "quote_end": quote_end,
            "data": {}}


def extract_rules(passage: dict, meta: dict, lexicon: Lexicon, id_re, next_passage: dict | None) -> list[dict]:
    text = passage["content"]
    sentences = []
    for s, a, b in split_sentences(text):
        ids = [m.group(0) for m in id_re.finditer(s)] if id_re else []
        sentences.append({"text": s, "start": a, "end": b, "amounts": find_amounts(s), "lots": find_lots(s),
                          "cats": lexicon.categories(s), "eff": cued_dates(s, EFFECTIVE_CUE_RE),
                          "retain": bool(RETAIN_RE.search(s)), "refs": clause_refs(s),
                          "annex": [m["label"] for m in ANNEX_REF_RE.finditer(s)], "ids": ids})
    scope = [s for s in sentences if not s["amounts"]]
    others_retain = any(s["retain"] for s in sentences)
    rules = []
    for s in sentences:
        sentence = s["text"]
        tender = s["ids"][0] if s["ids"] else meta.get("tender_id")
        definition = DEF_QUOTED_RE.search(sentence) or DEF_PLAIN_RE.match(sentence)
        if definition:
            term = definition["term"].strip()
            evidence = [o for o in sentences if o is not s and EVIDENCE_RE.search(o["text"])]
            span = [s] + evidence
            rule = _rule_base(passage, "definition", min(x["start"] for x in span), max(x["end"] for x in span),
                              tender)
            rule["term"] = term
            rule["aliases"] = [[m["alias"], m["full"]] for m in ALIAS_RE.finditer(sentence)]
            if not evidence and next_passage and next_passage["document_id"] == passage["document_id"] \
                    and EVIDENCE_RE.search(next_passage["content"]):
                rule["data"]["evidence_chunk_id"] = next_passage["chunk_id"]
            rules.append(rule)
            continue
        if s["amounts"] and not (s["retain"] and not MOD_CUE_RE.search(sentence)):
            new = select_new_amount(sentence, s["amounts"])
            if new is None:
                continue
            found = find_criteria(sentence)
            criterion = nearest_criterion(found, new.start)
            if criterion is None and not s["refs"]:
                continue
            is_mod = bool(MOD_CUE_RE.search(sentence)) or meta.get("role") == "amendment"
            used = [s]
            lots = set(s["lots"])
            if not lots:
                for o in scope:
                    if o["lots"]:
                        lots |= o["lots"]
                        used.append(o)
            cats = list(s["cats"])
            if not cats and is_mod:
                for o in scope:
                    if o["cats"] and not DEF_QUOTED_RE.search(o["text"]):
                        cats = list(o["cats"])
                        used.append(o)
                        break
            eff, eff_source, eff_evidence = None, None, None
            if s["eff"]:
                eff, eff_source = s["eff"][0][0], "sentence"
            else:
                for o in scope:
                    if o["eff"]:
                        eff, eff_source = o["eff"][0][0], "passage"
                        used.append(o)
                        break
            if eff is None and is_mod and meta.get("effective_date"):
                eff, eff_source = date.fromisoformat(meta["effective_date"]), "document"
                eff_evidence = meta.get("effective_date_evidence")
            qs, qe = min(x["start"] for x in used), max(x["end"] for x in used)
            kind = "modification" if is_mod else "requirement"
            rule = _rule_base(passage, kind, qs, qe, tender)
            comparator = CRITERIA[criterion][1] if criterion else "min"
            if re.search(r"\b(?:maximum|not\s+exceed\w*|up\s+to)\b", sentence, re.I) and comparator == "min":
                comparator = "max"
            rule["aliases"] = [[m["alias"], m["full"]] for m in ALIAS_RE.finditer(sentence)]
            rule.update(clause=passage.get("clause") or (s["refs"][0] if (s["refs"] and not is_mod) else None),
                        target_clause=s["refs"][0] if (is_mod and s["refs"]) else None, criterion=criterion,
                        value_inr=new.inr, value_display=new.display, comparator=comparator,
                        lots=sorted(lots), categories=cats, effective_date=eff.isoformat() if eff else None)
            rule["data"].update(others_retain=others_retain, effective_source=eff_source,
                                effective_evidence=eff_evidence,
                                value_offsets=[s["start"] + new.start, s["start"] + new.end])
            rules.append(rule)
        elif s["refs"] or s["annex"]:
            rule = _rule_base(passage, "reference", s["start"], s["end"], tender)
            rule["data"].update(clause_refs=s["refs"], annex_refs=s["annex"])
            rules.append(rule)
    return rules


def _lots_compatible(base_lots, mod_lots) -> bool:
    return not base_lots or "*" in base_lots or not mod_lots or set(mod_lots) <= set(base_lots)


def overrides(a_meta: dict, b_meta: dict, a_doc: str, b_doc: str) -> bool:
    """Document-stated precedence only: explicit supersession, or a higher amendment number AND a later
    stated issue date. Upload order, file names and model confidence never establish precedence."""
    if a_doc == b_doc:
        return False
    sup = a_meta.get("supersedes") or []
    b_no = b_meta.get("amendment_no")
    if b_no is not None and b_no in sup:
        return True
    a_issue, b_issue = a_meta.get("issue_date"), b_meta.get("issue_date")
    if "all" in sup and a_issue and b_issue and a_issue > b_issue:
        return True
    a_no = a_meta.get("amendment_no")
    return bool(a_no is not None and b_no is not None and a_no > b_no and a_issue and b_issue and a_issue > b_issue)


def link_rules(rules: list[dict], doc_meta: dict[str, dict], lexicon: Lexicon) -> list[dict]:
    links = []

    def add(src, dst, relation, state, reason=None, **data):
        links.append({"source": src["key"], "target": dst["key"], "source_chunk_id": src["chunk_id"],
                      "target_chunk_id": dst["chunk_id"], "relation": relation, "tender_id": dst.get("tender_id"),
                      "clause": dst.get("clause"), "validation_state": state, "reason": reason, "data": data})

    requirements = [r for r in rules if r["kind"] == "requirement"]
    by_clause, by_criterion = defaultdict(list), defaultdict(list)
    for r in requirements:
        by_clause[(r["tender_id"], r.get("clause"))].append(r)
        by_criterion[(r["tender_id"], r.get("criterion"))].append(r)
    for mod in (r for r in rules if r["kind"] == "modification"):
        tender = mod.get("tender_id")
        if not tender:
            for target in [r for r in requirements if mod.get("target_clause") and r.get("clause") ==
                           mod["target_clause"]][:MAX_LINKS_PER_RULE]:
                add(mod, target, "exception_to", "candidate", "amending document states no tender identifier")
            continue
        implicit = False
        if mod.get("target_clause"):
            targets = by_clause.get((tender, mod["target_clause"]), [])
            if mod.get("criterion"):
                mismatched = [t for t in targets if t.get("criterion") and t["criterion"] != mod["criterion"]]
                for t in mismatched:
                    add(mod, t, "references", "candidate", "subject differs from the referenced clause")
                targets = [t for t in targets if t not in mismatched]
        else:
            if not mod.get("criterion"):
                continue
            targets = [c for c in by_criterion.get((tender, mod["criterion"]), [])
                       if _lots_compatible(c["lots"], mod["lots"]) and c["document_id"] != mod["document_id"]]
            implicit = True
            if len(targets) > 1:
                for t in targets[:MAX_LINKS_PER_RULE]:
                    add(mod, t, "exception_to", "candidate",
                        "no clause reference and several matching requirements; needs review")
                continue
        for target in targets[:MAX_LINKS_PER_RULE]:
            m_meta, t_meta = doc_meta.get(mod["document_id"], {}), doc_meta.get(target["document_id"], {})
            state, reason = "accepted", None
            if m_meta.get("issuer") and t_meta.get("issuer") and key(m_meta["issuer"]) != key(t_meta["issuer"]):
                state, reason = "candidate", "issuing authority differs from the base document"
            elif not _lots_compatible(target["lots"], mod["lots"]):
                state, reason = "candidate", "lot is outside the scope of the referenced requirement"
            narrows = bool(mod["categories"]) or bool(mod["lots"] and set(mod["lots"]) != set(target["lots"])) \
                or mod["data"].get("others_retain")
            relation = "exception_to" if narrows else "amends"
            if state == "accepted" and not mod.get("criterion"):
                mod["criterion"] = target.get("criterion")
                mod["data"]["criterion_from"] = "target_clause"
            add(mod, target, relation, state, reason, implicit=implicit,
                checks=["tender", "clause" if not implicit else "subject", "authority", "lot_scope"])
    # Definitions: link a defined term to rules that use it, within the same tender.
    definitions = [r for r in rules if r["kind"] == "definition"]
    term_tenders = defaultdict(set)
    for d in definitions:
        term_tenders[key(d["term"])].add(d.get("tender_id"))
    for d in definitions:
        keys = {key(d["term"])} | {key(a) for a, _ in d.get("aliases") or []}
        for r in rules:
            if r["kind"] not in ("requirement", "modification") or r["document_id"] == d["document_id"]:
                continue
            if not any(has_phrase(key(r["quote"]), k) for k in keys):
                continue
            if d.get("tender_id") == r.get("tender_id"):
                add(d, r, "defines", "accepted", term=d["term"])
            elif d.get("tender_id") is None and len(term_tenders[key(d["term"])]) == 1:
                add(d, r, "defines", "candidate", "definition does not name a tender", term=d["term"])
    # Generic cross references (clause / annexure) for context expansion and the graph.
    annex_docs = defaultdict(list)
    for doc_id, meta in doc_meta.items():
        if meta.get("role") == "annexure" and meta.get("annex_label"):
            annex_docs[(meta.get("tender_id"), meta["annex_label"])].append(doc_id)
    first_rule_of_doc = {}
    for r in rules:
        first_rule_of_doc.setdefault(r["document_id"], r)
    for ref in (r for r in rules if r["kind"] == "reference"):
        for clause in ref["data"].get("clause_refs", [])[:3]:
            for target in by_clause.get((ref.get("tender_id"), clause), [])[:3]:
                add(ref, target, "references", "accepted", clause=clause)
        for label in ref["data"].get("annex_refs", [])[:3]:
            for doc_id in annex_docs.get((ref.get("tender_id"), label), [])[:2]:
                if doc_id in first_rule_of_doc and doc_id != ref["document_id"]:
                    add(ref, first_rule_of_doc[doc_id], "references", "accepted", annexure=label)
    # Static conflict candidates between modifications of the same requirement (graph/review view).
    by_target = defaultdict(list)
    for link in links:
        if link["relation"] in ("amends", "exception_to") and link["validation_state"] == "accepted":
            by_target[link["target"]].append(link["source"])
    rule_by_key = {r["key"]: r for r in rules}
    for sources in by_target.values():
        for a_key, b_key in itertools.combinations(sorted(set(sources)), 2):
            a, b = rule_by_key[a_key], rule_by_key[b_key]
            if a["value_inr"] == b["value_inr"] or a["effective_date"] != b["effective_date"]:
                continue
            if set(a["lots"]) and set(b["lots"]) and not set(a["lots"]) & set(b["lots"]):
                continue
            if a["categories"] != b["categories"]:
                continue
            am, bm = doc_meta.get(a["document_id"], {}), doc_meta.get(b["document_id"], {})
            if overrides(am, bm, a["document_id"], b["document_id"]) or \
                    overrides(bm, am, b["document_id"], a["document_id"]):
                continue
            add(a, b, "conflicts_with", "unresolved", "same scope and date, different values, no stated precedence")
    return links


def build_lexicon(corpus: list[dict]) -> Lexicon:
    """Pack vocabulary. Used both when deriving rules and when parsing questions, so they always agree."""
    terms, aliases = [], []
    for p in corpus:
        for s, _, _ in split_sentences(p["content"]):
            m = DEF_QUOTED_RE.search(s) or DEF_PLAIN_RE.match(s)
            if m:
                terms.append(m["term"].strip())
            # Aliases such as "Women-Owned Enterprises (WOE)" are often introduced inside a rule, not a definition.
            aliases.extend((a["alias"], a["full"]) for a in ALIAS_RE.finditer(s))
    return Lexicon(terms, aliases)


def relink_pack(store, cx, pack_id: str) -> int:
    """Re-derive document metadata, rules and links for the whole pack inside the caller's transaction."""
    corpus = store.pack_corpus(cx, pack_id)
    by_doc: dict[str, list[dict]] = defaultdict(list)
    for passage in corpus:
        by_doc[passage["document_id"]].append(passage)
    registry = set()
    for passages in by_doc.values():
        for p in passages:
            registry.update(intro_tender_ids(p["content"]))
    id_re = id_pattern(registry)
    lexicon = build_lexicon(corpus)
    doc_meta = {doc_id: analyze_document(passages, id_re) for doc_id, passages in by_doc.items()}
    rules, seen = [], set()
    for doc_id, passages in by_doc.items():
        for index, passage in enumerate(passages):
            nxt = passages[index + 1] if index + 1 < len(passages) else None
            for rule in extract_rules(passage, doc_meta[doc_id], lexicon, id_re, nxt):
                fingerprint = (doc_id, rule["kind"], rule.get("criterion"), rule.get("value_inr"),
                               rule.get("term"), " ".join(rule["quote"].split()))
                if fingerprint in seen:  # overlapping legacy chunks repeat sentences
                    continue
                seen.add(fingerprint)
                rules.append(rule)
    links = link_rules(rules, doc_meta, lexicon)
    return store.replace_derived(cx, pack_id, doc_meta, rules, links, RULES_VERSION)


# ---------------------------------------------------------------------------------------------
# Answering
# ---------------------------------------------------------------------------------------------


@dataclass
class PackContext:
    pack_id: str
    revision: int
    rules: dict[int, dict]
    links: list[dict]
    docs: dict[str, dict]
    lexicon: Lexicon
    registry: list[str]
    tender_docs: Counter
    in_links: dict[int, list[dict]] = field(default_factory=lambda: defaultdict(list))
    out_links: dict[int, list[dict]] = field(default_factory=lambda: defaultdict(list))


def load_context(store, pack_id: str) -> PackContext:
    pack = store.get_pack(pack_id)
    rules = {r["id"]: r for r in store.pack_rules(pack_id)}
    links = store.pack_links(pack_id)
    docs = {m["document_id"]: m for m in store.pack_documents(pack_id) if m["extraction_state"] in ("ready", "partial")}
    with store.read() as cx:
        lexicon = build_lexicon(store.pack_corpus(cx, pack_id))
    registry = sorted({m["tender_id"] for m in docs.values() if m.get("tender_id")} |
                      {r["tender_id"] for r in rules.values() if r.get("tender_id")})
    ctx = PackContext(pack_id, pack["revision"], rules, links, docs, lexicon, registry,
                      Counter(m["tender_id"] for m in docs.values() if m.get("tender_id")))
    for link in links:
        ctx.in_links[link["target_rule_id"]].append(link)
        ctx.out_links[link["source_rule_id"]].append(link)
    return ctx


@dataclass
class Inputs:
    question: str
    criterion: str | None = None
    tender_id: str | None = None
    lot: str | None = None
    category: str | None = None
    as_of: date | None = None
    bidder_value: Amount | None = None
    intent: str = "requirement"
    provenance: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)


COMPLIANCE_RE = re.compile(r"\b(?:do|does|can|will|would|are|is|did)\s+(?:we|i|they|it|our|the\s+bidder|bidder|"
                           r"firm|company|this\s+bidder)\b[^?]*\b(?:meet|qualif\w*|eligib\w*|satisf\w*|pass\w*|"
                           r"compl\w*|enough|sufficient)", re.I)
NEGATION_RE = re.compile(r"\b(?:not|non|no|neither|nor)\s+(?:a\s+|an\s+)?(?:\w+\s+){0,2}$")


def parse_inputs(question: str, form: dict, ctx: PackContext) -> Inputs:
    inp = Inputs(question=question)
    crits = find_criteria(question)
    inp.criterion = crits[0][0] if crits else None
    by_upper = {t.upper(): t for t in ctx.registry}
    id_re = id_pattern(ctx.registry)
    q_match = re.compile(id_re.pattern, re.I).search(question) if id_re else None
    q_tender = by_upper.get(q_match.group(0).upper()) if q_match else None
    lots = QUESTION_LOT_RE.findall(question)
    q_lot = lots[0].upper() if lots else None
    q_cat = None
    k = key(question)
    for cat, pos in ctx.lexicon.find(question):
        before = f" {k} "[:pos + 1]
        q_cat = NONE_CATEGORY if NEGATION_RE.search(before) else cat
        break
    dates = find_dates(question)
    q_date = dates[-1][0] if dates else None
    amounts = find_amounts(question)
    q_value = amounts[0] if amounts else None

    def choose(name, from_question, from_form):
        if from_form not in (None, ""):
            if from_question not in (None, "") and from_question != from_form:
                inp.notes.append(f"The form value for {name} overrides the question text.")
            inp.provenance[name] = "form"
            return from_form
        if from_question not in (None, ""):
            inp.provenance[name] = "question"
        return from_question

    form_cat = None
    raw_cat = (form.get("bidder_category") or "").strip()
    if raw_cat:
        form_cat = NONE_CATEGORY if key(raw_cat) in {"none", "no", "other", "none of these", "general"} else \
            ctx.lexicon.canonical(key(raw_cat))
    form_date = None
    if form.get("as_of"):
        try:
            form_date = date.fromisoformat(str(form["as_of"]))
        except ValueError:
            inp.notes.append("The as-of date in the form is not a valid YYYY-MM-DD date and was ignored.")
    form_value = None
    if form.get("bidder_value"):
        found = find_amounts(str(form["bidder_value"]))
        form_value = found[0] if found else None
    raw_tender = (form.get("tender_id") or "").strip()
    inp.tender_id = choose("tender", q_tender, by_upper.get(raw_tender.upper(), raw_tender) or None)
    inp.lot = choose("lot", q_lot, (form.get("lot") or "").strip().upper().removeprefix("LOT ").strip() or None)
    inp.category = choose("bidder category", q_cat, form_cat)
    inp.as_of = choose("as-of date", q_date, form_date)
    inp.bidder_value = choose("bidder value", q_value, form_value)
    inp.intent = "compliance" if (COMPLIANCE_RE.search(question) or inp.bidder_value) else "requirement"
    return inp


def select_tender(ctx: PackContext, inp: Inputs):
    """Returns (tender, how, other_tenders). Explicit beats the pack's dominant tender; ties need input."""
    if inp.tender_id:
        return inp.tender_id, inp.provenance.get("tender", "question"), []
    with_rule = {r["tender_id"] for r in ctx.rules.values()
                 if r["kind"] == "requirement" and r.get("criterion") == inp.criterion and r.get("tender_id")}
    candidates = with_rule or set(ctx.tender_docs)
    if not candidates:
        return None, "none", []
    ranked = sorted(candidates, key=lambda t: (-ctx.tender_docs.get(t, 0), t))
    if len(ranked) > 1 and ctx.tender_docs.get(ranked[0], 0) == ctx.tender_docs.get(ranked[1], 0):
        return None, "ambiguous", ranked
    return ranked[0], ("only_tender" if len(ranked) == 1 else "dominant_in_pack"), ranked[1:]


def assemble_linkrag(store, ctx: PackContext, inp: Inputs, tender: str | None, budget: int = CONTEXT_BUDGET):
    """Reserve context slots for the discovered evidence chain, then fill with pack-scoped BM25 seeds."""
    seeds = store.search_pack(ctx.pack_id, inp.question, limit=SEED_LIMIT)
    chain: list[int] = []

    def take(chunk_id):
        if chunk_id and chunk_id not in chain:
            chain.append(chunk_id)

    if tender and inp.criterion:
        bases = [r for r in ctx.rules.values() if r["kind"] == "requirement" and r.get("tender_id") == tender
                 and r.get("criterion") == inp.criterion]
        mods = []
        for base in bases:
            take(base["chunk_id"])
            for link in ctx.in_links[base["id"]][:MAX_LINKS_PER_RULE]:
                if link["relation"] in ("amends", "exception_to") and link["validation_state"] == "accepted":
                    mods.append(ctx.rules[link["source_rule_id"]])
        for mod in mods:
            take(mod["chunk_id"])
            evidence = (mod["data"] or {}).get("effective_evidence")
            if evidence:
                take(evidence["chunk_id"])
        for rule in bases + mods:  # hop: definitions of terms used by the chain
            for link in ctx.in_links[rule["id"]]:
                if link["relation"] == "defines" and link["validation_state"] == "accepted":
                    definition = ctx.rules[link["source_rule_id"]]
                    take(definition["chunk_id"])
                    take(definition["data"].get("evidence_chunk_id"))
    reserved = chain[:budget]
    context = list(reserved)
    for seed in seeds:
        if len(context) >= budget:
            break
        if seed["id"] not in context:
            context.append(seed["id"])
    return context, {"system": "linkrag", "budget": budget, "seed_count": len(seeds), "chain_reserved": len(reserved),
                     "chain_truncated": len(chain) > budget}


def assemble_bm25(store, ctx: PackContext, inp: Inputs, budget: int = CONTEXT_BUDGET):
    seeds = store.search_pack(ctx.pack_id, inp.question, limit=budget)
    return [s["id"] for s in seeds], {"system": "bm25", "budget": budget, "seed_count": len(seeds),
                                       "chain_reserved": 0, "chain_truncated": False}


@dataclass
class Evaluation:
    status: str
    base: dict | None = None
    applied: list = field(default_factory=list)
    conflict: list = field(default_factory=list)
    rule: dict | None = None
    outcome: str | None = None
    reason: str | None = None

    def signature(self, compliance: bool):
        if self.status != "supported":
            return (self.status,)
        if compliance and self.outcome in ("meets", "does_not_meet"):
            return (self.status, self.outcome)
        return (self.status, self.rule["value_inr"])


def _effective(rule: dict, docs: dict) -> str | None:
    if rule.get("effective_date"):
        return rule["effective_date"]
    return docs.get(rule["document_id"], {}).get("issue_date")


def _lot_covered(rule_lots, lot) -> bool:
    if not rule_lots or "*" in rule_lots or lot is None:
        return True
    return lot != OTHER_LOT and lot in rule_lots


def doc_facts(ctx: PackContext, document_id: str) -> dict:
    doc = ctx.docs.get(document_id, {})
    return (doc.get("meta") or {}) | {k: doc.get(k) for k in ("issue_date", "amendment_no") if doc.get(k) is not None}


def evaluate(bases, mods, lot, category, as_of, inp, ctx: PackContext) -> Evaluation:
    covering = [b for b in bases if _lot_covered(b["lots"], lot)]
    if not covering:
        return Evaluation("insufficient_evidence", reason=f"no requirement in the evidence covers Lot {lot}")
    if len({b["value_inr"] for b in covering}) > 1:
        return Evaluation("conflicting_evidence", base=covering[0], conflict=covering,
                          reason="equal-authority requirements state different values")
    base = covering[0]
    covering_ids = {b["id"] for b in covering}
    applicable = []
    for mod, target_id in mods:
        if target_id not in covering_ids:
            continue
        if mod["lots"] and not _lot_covered(mod["lots"], lot if lot is not None else OTHER_LOT):
            continue
        match = category_match(category, mod["categories"], ctx.lexicon)
        if match is not True:
            if match == "unknown" and category not in (None,):
                return Evaluation("needs_input", base=base, reason="category_partial", conflict=[mod])
            continue
        eff = _effective(mod, ctx.docs)
        if eff and as_of and as_of.isoformat() < eff:
            continue
        if mod not in applicable:
            applicable.append(mod)
    winners = [m for m in applicable if not any(
        overrides(doc_facts(ctx, o["document_id"]), doc_facts(ctx, m["document_id"]), o["document_id"],
                  m["document_id"]) for o in applicable if o is not m)]
    if len({m["value_inr"] for m in winners}) > 1:
        return Evaluation("conflicting_evidence", base=base, conflict=winners,
                          reason="applicable amendments state different values without stated precedence")
    rule = winners[0] if winners else base
    outcome = None
    if inp.intent == "compliance" and inp.bidder_value and rule.get("comparator") in ("min", "max"):
        ok = inp.bidder_value.inr >= rule["value_inr"] if rule["comparator"] == "min" \
            else inp.bidder_value.inr <= rule["value_inr"]
        outcome = "meets" if ok else "does_not_meet"
    elif inp.intent == "compliance":
        outcome = "requirement_only"
    return Evaluation("supported", base=base, applied=winners, rule=rule, outcome=outcome)


def _fmt_date(d: date | str | None) -> str:
    if not d:
        return "an unstated date"
    d = date.fromisoformat(d) if isinstance(d, str) else d
    return f"{d.day} {d.strftime('%B %Y')}"


def _lots_text(lots) -> str:
    if not lots or "*" in lots:
        return "all lots"
    return " and ".join(f"Lot {x}" for x in lots)


def _doc_label(doc: dict) -> str:
    meta = doc.get("meta") or {}
    if doc.get("doc_role") == "amendment":
        label = f"Amendment No. {doc['amendment_no']}" if doc.get("amendment_no") else "Amendment"
        return label + (f" (Revision {meta['revision']})" if meta.get("revision") else "")
    if doc.get("doc_role") == "annexure":
        return f"Annexure {meta.get('annex_label') or ''}".strip()
    return "the base tender document" if doc.get("doc_role") == "base" else doc.get("display_name", "document")


class Answerer:
    def __init__(self, store):
        self.store = store
        self._cache: dict[str, PackContext] = {}

    def context(self, pack_id: str) -> PackContext:
        pack = self.store.get_pack(pack_id)
        cached = self._cache.get(pack_id)
        if cached and cached.revision == pack["revision"]:
            return cached
        ctx = load_context(self.store, pack_id)
        self._cache[pack_id] = ctx
        return ctx

    def ask(self, pack_id: str, question: str, form: dict, retrieval: str = "linkrag") -> dict:
        started = time.perf_counter()
        ctx = self.context(pack_id)
        inp = parse_inputs(question, form, ctx)
        tender, how, others = select_tender(ctx, inp) if inp.criterion else (None, "none", [])
        if retrieval == "bm25":
            context_ids, retrieval_info = assemble_bm25(self.store, ctx, inp)
        else:
            context_ids, retrieval_info = assemble_linkrag(self.store, ctx, inp, tender)
        payload = self.decide(ctx, inp, tender, how, others, context_ids)
        payload["retrieval"] = retrieval_info | {"context_chunk_ids": context_ids}
        payload["latency_ms"] = round((time.perf_counter() - started) * 1000, 2)
        return payload

    # -- decision ------------------------------------------------------------------------------
    def decide(self, ctx: PackContext, inp: Inputs, tender, how, others, context_ids: list[int]) -> dict:
        allowed = set(context_ids)
        warnings = list(inp.notes)
        out = {"status": None, "mode": "deterministic", "criterion": None, "tender_id": tender,
               "tender_selection": how, "inputs": self._inputs_view(inp), "conclusion": None,
               "required_input": [], "source_chain": [], "links": [], "warnings": warnings,
               "review_required": False,
               "scope_note": "Assesses one qualification criterion only; it is not a full bid-eligibility decision."}
        if not inp.criterion:
            out["status"] = "insufficient_evidence"
            out["conclusion"] = {"text": "Tender mode could not identify a supported criterion in the question "
                                         "(supported: annual turnover, net worth, similar-work value, EMD/bid "
                                         "security). Related passages are listed for manual review.",
                                 "statements": []}
            out["related_passages"] = self._related(ctx, context_ids)
            return out
        label = CRITERIA[inp.criterion][0]
        out["criterion"] = {"key": inp.criterion, "label": label}
        if tender is None:
            if how == "ambiguous":
                out["status"] = "needs_input"
                out["required_input"] = [{"field": "tender_id", "question": "Which tender is this question about?",
                                          "options": others, "why": "The pack holds several tenders with the same "
                                          "number of documents and a requirement for this criterion."}]
                out["conclusion"] = {"text": "Specify the tender: the pack contains several equally likely tenders.",
                                     "statements": []}
            else:
                out["status"] = "insufficient_evidence"
                out["conclusion"] = {"text": f"No {label.lower()} requirement was found in this pack.",
                                     "statements": []}
                out["related_passages"] = self._related(ctx, context_ids)
            return out
        if others:
            warnings.append(f"Tender {tender} was selected because it has the most documents in this pack; "
                            f"rules from {', '.join(others)} were not used. Name a tender to change this.")
        visible = [r for r in ctx.rules.values() if r["chunk_id"] in allowed]
        bases = [r for r in visible if r["kind"] == "requirement" and r.get("tender_id") == tender
                 and r.get("criterion") == inp.criterion]
        mods = []
        for base in bases:
            for link in ctx.in_links[base["id"]]:
                src = ctx.rules[link["source_rule_id"]]
                if link["relation"] not in ("amends", "exception_to") or src["chunk_id"] not in allowed:
                    continue
                if link["validation_state"] == "accepted":
                    mods.append((src, base["id"]))
                else:
                    warnings.append(f"Possible related provision not used ({link['reason']}): "
                                    f"{ctx.docs.get(src['document_id'], {}).get('display_name', 'document')}, "
                                    f"page {src['page_num']}. Review it.")
        self._partial_warnings(ctx, tender, out)
        if not bases:
            out["status"] = "insufficient_evidence"
            out["conclusion"] = {"text": f"The evidence does not contain a {label.lower()} requirement for tender "
                                         f"{tender}.", "statements": []}
            out["related_passages"] = self._related(ctx, context_ids)
            return out
        compliance = inp.intent == "compliance"
        mod_rules = [m for m, _ in mods]
        dims = {}
        if inp.lot is None:
            lots = sorted({x for r in bases + mod_rules for x in r["lots"] if x != "*"})
            if any(not b["lots"] or "*" in b["lots"] for b in bases) and any(m["lots"] for m in mod_rules):
                lots.append(OTHER_LOT)
            dims["lot"] = lots or [None]
        else:
            dims["lot"] = [inp.lot]
        if inp.category is None:
            cats = sorted({c for m in mod_rules for c in m["categories"]})
            dims["category"] = (cats + [NONE_CATEGORY]) if cats else [None]
        else:
            dims["category"] = [inp.category]
        if inp.as_of is None:
            points = sorted({d for m in mod_rules if (d := _effective(m, ctx.docs))})
            values = []
            for p in points:
                pd = date.fromisoformat(p)
                values += [pd - timedelta(days=1), pd]
            dims["as_of"] = sorted(set(values)) or [None]
        else:
            dims["as_of"] = [inp.as_of]
        names = list(dims)
        results = {}
        for combo in itertools.product(*(dims[n] for n in names)):
            scenario = dict(zip(names, combo))
            results[combo] = evaluate(bases, mods, scenario["lot"], scenario["category"], scenario["as_of"], inp, ctx)
        partial = next((r for r in results.values() if r.reason == "category_partial"), None)
        if partial:
            mod = partial.conflict[0]
            return self._needs_input(out, ctx, [{"field": "bidder_category",
                                                 "question": "Does the bidder fall within this category: "
                                                             f"{', '.join(mod['categories'])}?",
                                                 "options": mod["categories"] + ["none of these"],
                                                 "why": "The stated category only partly matches the category "
                                                        "named in the amendment."}],
                                     [partial.base, mod], label)
        signatures = {combo: r.signature(compliance) for combo, r in results.items()}
        matters = []
        for i, name in enumerate(names):
            if len(dims[name]) < 2:
                continue
            groups = defaultdict(set)
            for combo, sig in signatures.items():
                groups[combo[:i] + combo[i + 1:]].add(sig)
            if any(len(s) > 1 for s in groups.values()):
                matters.append(name)
        if matters:
            requests = [self._input_request(name, dims, results, names, ctx, compliance) for name in matters]
            involved = [bases[0]] + [m for m, _ in mods]
            return self._needs_input(out, ctx, requests, involved, label)
        chosen = results[list(results)[-1]]
        if len(results) > 1:
            unknown = [n.replace("_", "-") for n in names if len(dims[n]) > 1]
            warnings.append(f"Not needed for this outcome: {', '.join(unknown)} (the result is the same for "
                            "every value found in the documents).")
        if chosen.status == "conflicting_evidence":
            return self._conflict(out, ctx, chosen, label)
        if chosen.status != "supported":
            out["status"] = chosen.status
            out["conclusion"] = {"text": f"Insufficient evidence: {chosen.reason}.", "statements": []}
            return out
        if compliance and inp.bidder_value is None:
            return self._needs_input(out, ctx, [{"field": "bidder_value",
                                                 "question": f"What is the bidder's {label.lower()} (e.g. ₹3 crore)?",
                                                 "options": [], "why": "Needed to compare against the applicable "
                                                 f"requirement of {chosen.rule['value_display']}."}],
                                     [chosen.base] + chosen.applied, label, applicable=chosen)
        return self._supported(out, ctx, inp, chosen, label, tender, allowed)

    # -- response builders ---------------------------------------------------------------------
    def _inputs_view(self, inp: Inputs) -> dict:
        cat = inp.category
        return {"bidder_category": "none of the listed categories" if cat == NONE_CATEGORY else cat,
                "lot": inp.lot, "as_of": inp.as_of.isoformat() if inp.as_of else None,
                "bidder_value": inp.bidder_value.display if inp.bidder_value else None,
                "bidder_value_inr": inp.bidder_value.inr if inp.bidder_value else None,
                "tender_id": inp.tender_id, "intent": inp.intent, "provenance": inp.provenance}

    def _source(self, ctx: PackContext, chain: list, rule: dict, role: str, relation: str | None = None,
                chunk_id: int | None = None, quote=None, quote_start=None, quote_end=None) -> str:
        chunk_id = chunk_id or rule["chunk_id"]
        for existing in chain:
            if existing["chunk_id"] == chunk_id and existing["role"] == role:
                return existing["source_id"]
        doc = ctx.docs.get(rule["document_id"], {})
        sid = f"S{len(chain) + 1}"
        chain.append({"source_id": sid, "role": role, "relation": relation, "chunk_id": chunk_id,
                      "rule_id": rule.get("id"), "document_id": rule["document_id"],
                      "filename": doc.get("display_name"), "document_label": _doc_label(doc),
                      "tender_id": rule.get("tender_id"), "clause": rule.get("clause") or rule.get("target_clause"),
                      "page": None, "quote": quote if quote is not None else rule["quote"],
                      "quote_start": quote_start if quote_start is not None else rule["quote_start"],
                      "quote_end": quote_end if quote_end is not None else rule["quote_end"],
                      "value_display": rule.get("value_display") if quote is None else None,
                      "lots": rule.get("lots") if quote is None else None,
                      "has_original": doc.get("has_original", False)})
        return sid

    def _finalize_chain(self, ctx: PackContext, out: dict, chain: list):
        chunks = self.store.pack_chunks(ctx.pack_id, [s["chunk_id"] for s in chain])
        problems = []
        for s in chain:
            ch = chunks.get(s["chunk_id"])
            if not ch:
                problems.append(f"{s['source_id']}: passage not in this pack")
                continue
            s["page"] = ch["page_num"]
            s["passage"] = ch["content"]
            s["section"] = ch.get("section")
            base = f"/v1/packs/{ctx.pack_id}"
            s["source_url"] = f"{base}/sources/{s['chunk_id']}"
            s["file_url"] = f"{base}/documents/{s['document_id']}/file" if ch["has_original"] else None
            s["page_url"] = (s["file_url"] + (f"#page={ch['page_num']}" if ch.get("media_type") == "application/pdf"
                                              else "")) if s["file_url"] else None
            if ch["content"][s["quote_start"]:s["quote_end"]] != s["quote"]:
                problems.append(f"{s['source_id']}: quote does not match the stored passage")
            if s.get("value_display") and s["value_display"] not in s["quote"]:
                problems.append(f"{s['source_id']}: value is not inside the quote")
            if s.get("lots") and "*" not in s["lots"] and not find_lots(s["quote"]) >= set(s["lots"]):
                problems.append(f"{s['source_id']}: lot scope is not inside the quote")
        out["source_chain"] = chain
        ids = {s["source_id"] for s in chain}
        for st in (out.get("conclusion") or {}).get("statements", []):
            if not st["source_ids"] or not set(st["source_ids"]) <= ids:
                problems.append("a statement lacks a valid source")
        rule_ids = {s["rule_id"] for s in chain if s.get("rule_id")}
        out["links"] = [{"relation": l["relation"], "validation_state": l["validation_state"], "reason": l["reason"],
                         "source_chunk_id": l["source_chunk_id"], "target_chunk_id": l["target_chunk_id"]}
                        for l in ctx.links if l["source_rule_id"] in rule_ids and l["target_rule_id"] in rule_ids]
        if problems and out["status"] == "supported":
            out["status"] = "insufficient_evidence"
            out["warnings"].append("Citation validation failed, so no supported verdict is released: "
                                   + "; ".join(problems))
        return out

    def _who(self, inp: Inputs, applied: list, lexicon: Lexicon | None = None) -> str:
        if inp.category and inp.category != NONE_CATEGORY:
            return f"a bidder in the category '{lexicon.label(inp.category) if lexicon else inp.category}'"
        if inp.category == NONE_CATEGORY:
            return "a bidder outside the relaxed categories"
        return "the bidder"

    def _supported(self, out, ctx, inp, ev: Evaluation, label, tender, allowed: set):
        chain: list = []
        statements = []
        base = ev.base
        s_base = self._source(ctx, chain, base, "base_rule")
        statements.append({"text": f"Clause {base.get('clause') or '?'} of tender {tender} requires {label.lower()} "
                                   f"of {base['value_display']} for {_lots_text(base['lots'])}.",
                           "source_ids": [s_base]})
        rule_sid = s_base
        for mod in ev.applied:
            doc = ctx.docs.get(mod["document_id"], {})
            relation = next((l["relation"] for l in ctx.in_links[base["id"]] if l["source_rule_id"] == mod["id"]),
                            "amends")
            sid = self._source(ctx, chain, mod, "amendment", relation)
            rule_sid = sid
            eff = _effective(mod, ctx.docs)
            scope = ", ".join(mod["categories"]) if mod["categories"] else "all bidders"
            statements.append({"text": f"{_doc_label(doc)} ({'effective ' + _fmt_date(eff) if eff else 'no date'}) "
                                       f"{'creates an exception to' if relation == 'exception_to' else 'amends'} "
                                       f"clause {base.get('clause') or '?'}: {scope}, {_lots_text(mod['lots'])}, "
                                       f"{mod['value_display']}.", "source_ids": [sid, s_base]})
            evidence = (mod["data"] or {}).get("effective_evidence")
            if evidence and mod["data"].get("effective_source") == "document" and evidence["chunk_id"] in allowed:
                ed = self._source(ctx, chain, {"document_id": mod["document_id"], "tender_id": mod["tender_id"]},
                                  "effective_date", chunk_id=evidence["chunk_id"], quote=evidence["quote"],
                                  quote_start=evidence["quote_start"], quote_end=evidence["quote_end"])
                statements[-1]["source_ids"].append(ed)
            if not mod.get("effective_date") and eff:
                out["warnings"].append(f"{_doc_label(doc)} states no effective date; it is treated as effective "
                                       f"from its issue date ({_fmt_date(eff)}).")
        for rule in [base] + ev.applied:
            for link in ctx.in_links[rule["id"]]:
                if link["relation"] != "defines" or link["validation_state"] != "accepted":
                    continue
                d = ctx.rules[link["source_rule_id"]]
                if d["chunk_id"] not in allowed:  # only cite what the answer generator was given
                    continue
                sid = self._source(ctx, chain, d, "definition", "defines")
                ids = [sid]
                ev_chunk = d["data"].get("evidence_chunk_id")
                if ev_chunk and ev_chunk in allowed:
                    passage = self.store.pack_chunks(ctx.pack_id, [ev_chunk]).get(ev_chunk)
                    if passage:
                        ids.append(self._source(ctx, chain, d, "definition_evidence", "evidence_for",
                                                chunk_id=ev_chunk, quote=passage["content"], quote_start=0,
                                                quote_end=len(passage["content"])))
                statements.append({"text": f"'{d['term']}' and the evidence accepted for it are defined in "
                                           f"{_doc_label(ctx.docs.get(d['document_id'], {}))}.", "source_ids": ids})
        rule = ev.rule
        who = self._who(inp, ev.applied, ctx.lexicon)
        lot_text = f"Lot {inp.lot}" if inp.lot else "the lot"
        when = f"on {_fmt_date(inp.as_of)}" if inp.as_of else "(no as-of date needed for this outcome)"
        provenance = f"clause {base.get('clause') or '?'}" + (
            f" as modified by {', '.join(_doc_label(ctx.docs.get(m['document_id'], {})) for m in ev.applied)}"
            if ev.applied else " (no applicable amendment)")
        if ev.outcome in ("meets", "does_not_meet"):
            verdict = "Yes" if ev.outcome == "meets" else "No"
            sign = "≥" if ev.outcome == "meets" else "<"
            text = (f"{verdict}, for the {label.lower()} criterion only. Under tender {tender}, {provenance}, the "
                    f"requirement for {who} bidding for {lot_text} {when} is {rule['value_display']}. The stated "
                    f"{inp.bidder_value.display} {'meets' if ev.outcome == 'meets' else 'does not meet'} it.")
            statements.append({"text": f"Comparison: {inp.bidder_value.display} {sign} {rule['value_display']} "
                                       f"({'meets' if ev.outcome == 'meets' else 'does not meet'}).",
                               "source_ids": [rule_sid]})
        else:
            text = (f"Under tender {tender}, {provenance}, the {label.lower()} requirement for {who} bidding for "
                    f"{lot_text} {when} is {rule['value_display']}.")
        out["status"] = "supported"
        out["conclusion"] = {"text": text, "outcome": ev.outcome or "requirement", "statements": statements,
                             "applicable_rule": {"value_display": rule["value_display"], "value_inr": rule["value_inr"],
                                                 "comparator": rule.get("comparator"), "lots": rule["lots"],
                                                 "categories": rule.get("categories") or [],
                                                 "effective_date": _effective(rule, ctx.docs)
                                                 if rule is not base else None,
                                                 "source_id": rule_sid}}
        return self._finalize_chain(ctx, out, chain)

    def _conflict(self, out, ctx, ev: Evaluation, label):
        chain: list = []
        if ev.base:
            self._source(ctx, chain, ev.base, "base_rule")
        sids = [self._source(ctx, chain, r, "conflict", "conflicts_with") for r in ev.conflict]
        parts = [f"{_doc_label(ctx.docs.get(r['document_id'], {}))} says {r['value_display']}" for r in ev.conflict]
        out["status"] = "conflicting_evidence"
        out["conclusion"] = {"text": f"Unresolved conflict for the {label.lower()} requirement: " + "; ".join(parts)
                                     + ". The documents do not establish which one prevails (no supersession clause "
                                       "and no later-numbered, later-dated revision). Review both excerpts.",
                             "statements": [{"text": p, "source_ids": [sid]} for p, sid in zip(parts, sids)]}
        return self._finalize_chain(ctx, out, chain)

    def _needs_input(self, out, ctx, requests, involved, label, applicable: Evaluation | None = None):
        chain: list = []
        for rule in involved:
            if rule:
                self._source(ctx, chain, rule, "base_rule" if rule["kind"] == "requirement" else "amendment")
        out["status"] = "needs_input"
        out["required_input"] = requests
        text = "More information is needed because it changes the outcome: " + " ".join(r["question"]
                                                                                      for r in requests)
        if applicable is not None:
            text = (f"The applicable {label.lower()} requirement is {applicable.rule['value_display']}. "
                    + requests[0]["question"])
        out["conclusion"] = {"text": text, "statements": []}
        return self._finalize_chain(ctx, out, chain)

    def _input_request(self, name, dims, results, names, ctx, compliance) -> dict:
        index = names.index(name)
        examples = {}
        for combo, ev in results.items():
            value = combo[index]
            if value in examples:
                continue
            if ev.status == "supported":
                desc = (ev.outcome.replace("_", " ") + f" ({ev.rule['value_display']} applies)") \
                    if compliance and ev.outcome not in (None, "requirement_only") else f"{ev.rule['value_display']} applies"
            else:
                desc = ev.status.replace("_", " ")
            examples[value] = desc
        if name == "category":
            cats = [v for v in dims["category"] if v != NONE_CATEGORY]
            why = "; ".join(f"{'none of these' if v == NONE_CATEGORY else ctx.lexicon.label(v)}: {d}"
                            for v, d in examples.items())
            return {"field": "bidder_category",
                    "question": f"Is the bidder a {' or '.join(ctx.lexicon.label(c) for c in cats)}?",
                    "options": cats + ["none of these"], "why": why}
        if name == "lot":
            lots = [v for v in dims["lot"] if v not in (None, OTHER_LOT)]
            why = "; ".join(f"{'another lot' if v == OTHER_LOT else 'Lot ' + str(v)}: {d}" for v, d in examples.items())
            return {"field": "lot", "question": "Which lot is the bid for?", "options": lots, "why": why}
        points = [v for v in dims["as_of"] if v]
        why = "; ".join(f"{_fmt_date(v)}: {d}" for v, d in examples.items() if v)
        return {"field": "as_of", "question": "On which date should the requirement be assessed?",
                "options": [p.isoformat() for p in points], "why": why}

    def _partial_warnings(self, ctx: PackContext, tender: str, out: dict):
        for doc in ctx.docs.values():
            if doc.get("unreadable_pages") and doc.get("tender_id") in (tender, None):
                out["review_required"] = True
                out["warnings"].append(f"{doc['display_name']}: pages {', '.join(map(str, doc['unreadable_pages']))} "
                                       "have no text layer and could hold controlling evidence. Review them before "
                                       "relying on this answer.")
            if not doc.get("has_original") and doc.get("tender_id") == tender:
                out["warnings"].append(f"{doc['display_name']}: original file not stored; stored text is shown. "
                                       "Re-upload it to enable page viewing.")

    def _related(self, ctx: PackContext, context_ids: list[int]) -> list[dict]:
        chunks = self.store.pack_chunks(ctx.pack_id, context_ids[:CONTEXT_BUDGET])
        return [{"chunk_id": cid, "filename": chunks[cid]["name"], "page": chunks[cid]["page_num"],
                 "text": chunks[cid]["content"][:600], "source_url": f"/v1/packs/{ctx.pack_id}/sources/{cid}"}
                for cid in context_ids[:CONTEXT_BUDGET] if cid in chunks]
