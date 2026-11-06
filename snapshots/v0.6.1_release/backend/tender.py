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

RULES_VERSION = 6  # bump whenever extraction/linking changes so stored packs are re-derived on startup
CONTEXT_BUDGET = 10
REVISION_RELATIONS = ("amends", "exception_to", "exempts", "deletes")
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
# "Existing date: 29-10-2026", "Revised date: 22-10-2026", "Bid submission end date: …": a date the document talks
# about (a column of a date-change table, a schedule entry), never the date the document itself was issued.
QUALIFIED_DATE_CUE_RE = re.compile(r"\b(?:existing|revised|new|old|original|extended|closing|opening|due|last|start|"
                                   r"end|submission|meeting|expiry|validity|bid)\b[^|:;\n]{0,25}\bdate\b\s*"
                                   r"(?:/\s*time\s*)?(?:in\s+(?:the\s+)?\w+\s*)?[:\-]?\s*$", re.I)
# A CPPP "Tender ID" table cell whose underscores were laid out after the digits ("2026 DIT 929273 1 _ _ _"). The ID is
# rebuilt only from that field, with the four parts in CPPP order and exactly one underscore per separator.
SPLIT_CPPP_ID_RE = re.compile(r"\bTender\s+ID\s*[|:]\s*(20\d{2}) ([A-Z]{2,12}) (\d{4,8}) (\d{1,3}) _ _ _(?=\s*(?:\||$))")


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
# Central Public Procurement Portal IDs (e.g. 2025_DIT_885957_1) are distinctive enough to register anywhere.
CPPP_ID_RE = re.compile(r"(?<![\w/])(?P<y>20\d{2})[ _](?P<org>[A-Z]{2,12})[ _](?P<num>\d{4,8})_(?P<n>\d{1,3})(?![\w/])")


def normalize_tender_id(text: str) -> str:
    m = CPPP_ID_RE.fullmatch(text.strip())
    return f"{m['y']}_{m['org']}_{m['num']}_{m['n']}" if m else text.strip()


def intro_tender_ids(text: str) -> list[str]:
    found = [(m.start(), m["id"]) for m in TENDER_INTRO_RE.finditer(text) if any(ch.isdigit() for ch in m["id"])]
    found += [(m.start(), normalize_tender_id(m.group(0))) for m in CPPP_ID_RE.finditer(text)]
    return [tender for _, tender in sorted(found)]


def id_pattern(registry) -> re.Pattern | None:
    if not registry:
        return None
    parts = []
    for x in sorted(registry, key=len, reverse=True):
        m = CPPP_ID_RE.fullmatch(x)
        parts.append(rf"{m['y']}[ _]{m['org']}[ _]{m['num']}_{m['n']}" if m else re.escape(x))
    return re.compile(rf"(?<![A-Za-z0-9/-])(?:{'|'.join(parts)})(?![A-Za-z0-9/-])")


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
    r"|request\s+for\s+empanelment|expression\s+of\s+interest|request\s+for\s+qualification"
    r"|bid\s+document|tender\s+notice|nit)\b)")
AMEND_NO_RE = re.compile(r"(?i:amendment|corrigendum|addendum)\s*(?i:no\.?|number|#)?\s*[-:–—]?\s*(\d{1,3})\b")
REVISION_RE = re.compile(r"\b(?i:revision|rev\.)\s*([A-Z0-9]{1,3})\b")
SUPERSEDE_RE = re.compile(r"(?i:supersed\w*|in\s+supersession\s+of|replaces|withdraws?)\s+(?i:the\s+)?(?i:earlier\s+)?"
                          r"(?P<what>(?i:all\s+(?:previous|earlier)\s+(?:amendments|corrigenda|addenda))"
                          r"|(?i:amendment|corrigendum|addendum)s?\s*(?i:no\.?\s*)?(?P<num>\d{1,3}))")
ISSUER_RE = re.compile(r"\b(?i:issued\s+by|issuing\s+(?:authority|office)|tender\s+inviting\s+authority)\s*[:\-]\s*"
                       r"(?P<v>[^\n.;]{3,90})")
# A date inside a sentence that points at another document ("vide 2025_DIT_885957_1, dated 18.11.2025") is not
# this document's own date.
REFERENCING_RE = re.compile(r"\b(?:vide|reference|ref\.|refer(?:red)?|floated|in\s+respect\s+of|pursuant\s+to)\b", re.I)
REF_NO_RE = re.compile(r"\b(?:F\.?\s*No\.?|File\s+No\.?|Ref\.?\s*No\.?)|\b[A-Z]{1,6}[-/]\d{1,6}[-/]\d{2,4}\b")
SENTENCE_END_RE = re.compile(r"(?<=[.;!?])\s+(?=[A-Z(\"\u201c\u20b9])")


def split_sentences(text: str) -> list[tuple[str, int, int]]:
    spans, start = [], 0
    for m in SENTENCE_END_RE.finditer(text):
        spans.append((start, m.start()))
        start = m.end()
    spans.append((start, len(text)))
    return [(text[s:e], s, e) for s, e in spans if text[s:e].strip()]


# Table rows are stored as "Header: value; Header: value". In corrigenda and pre-bid response tables the header says
# who is speaking: only issuer cells (revised provision, response) and neutral cells may create rules. Restated
# existing text and bidder queries or suggestions never do.
CELL_RE = re.compile(r"(?:^|(?<=; ))(?P<header>[^:;\n]{1,90}?): ")
ISSUER_HEADER_RE = re.compile(r"\b(?:response|reply|revised|clarification\s+by|amended|modified|new\s+provision|"
                              r"decision|ruling)\b", re.I)
RESTATED_HEADER_RE = re.compile(r"\b(?:existing|statement\s+as\s+per|as\s+per\s+(?:rfe|rfp|tender|nit|bid\s+document)|"
                                r"original\s+(?:clause|provision|text)|present\s+provision|old\s+(?:clause|provision)|"
                                r"(?:relevant\s+)?(?:content|text|provision|wording)s?\s+(?:from|of|in)\s+(?:the\s+)?"
                                r"(?:rfe|rfp|rfq|eoi|nit|tender|bid\s+document)|"
                                r"reference\s+clauses?\s+(?:from|of|in)\s+(?:the\s+)?(?:rfe|rfp|rfq|eoi|nit|tender))\b", re.I)
BIDDER_HEADER_RE = re.compile(r"\b(?:quer(?:y|ies)|suggestions?|suggested|request(?:ed)?\s+by|clarification\s+sought|"
                              r"bidder'?s?\s+(?:request|suggestion|comments?|remarks?))\b", re.I)
EXEMPT_RE = re.compile(r"\b(?:are|is|shall\s+be|will\s+be|stands?)\s+exempt(?:ed)?\s+(?:from|for)\b|\bexempt(?:ed)?\s+from\s+"
                       r"(?:this|the|such)\b|\b(?:shall|will)\s+not\s+apply\s+to\b|\bis\s+not\s+applicable\s+to\b", re.I)
DELETE_RE = re.compile(r"\b(?:this|the|said)\s+(?:clause|condition|criterion|requirement|point|provision)\s+(?:is|stands|"
                       r"shall\s+stand|has\s+been)\s+(?:hereby\s+)?(?:removed|deleted|omitted|withdrawn|dropped)\b|"
                       r"\b(?:clauses?|points?)\s+[\d.,\s]+(?:and\s+[\d.]+\s+)?(?:is|are|stands?)\s+(?:hereby\s+)?"
                       r"(?:removed|deleted|omitted|withdrawn)\b", re.I)
REQUIREMENT_CUE_RE = re.compile(r"\b(?:shall|should|must)\s+(?:(?:also|additionally|further|necessarily|mandatorily|"
                                r"compulsorily|invariably|essentially)\s+){0,2}(?:have|possess|maintain|show|"
                                r"demonstrate)\b", re.I)
# Wording related to a criterion that is not one of its terms ("Previous Similar Experience" for similar-work value).
# A passage using it means the documents may address the criterion, so its absence cannot be confirmed lexically.
RELATED_TERMS = {
    "turnover": re.compile(r"\b(?:turnover|revenue)\b", re.I),
    "net_worth": re.compile(r"\bnet[\s-]*worth\b", re.I),
    "similar_work": re.compile(r"\bsimilar\s+(?:experience|projects?|assignments?|nature|works?|services)\b|"
                               r"\bcompleted\s+(?:projects?|works?|assignments?)\b|\bwork\s+experience\b", re.I),
    "emd": re.compile(r"\bearnest\b|\bbid\s+secur\w+|\bEMD\b"),
}
# "minimum ₹120 crore: 10 marks": a band that earns marks is a scoring slab even when it says "minimum".
MARKS_RE = re.compile(r"\b\d+(?:\.\d+)?\s*marks?\b|\badditional\s+marks?\b", re.I)
# "In lieu of the Earnest Money Deposit (EMD), the bidder must submit a Bid Securing Declaration": the declaration
# replaces the deposit. Without a bidder category it applies to every bidder; with one it exempts that category.
IN_LIEU_EMD_RE = re.compile(r"\b(?:in\s+lieu\s+of|instead\s+of|in\s+place\s+of)\s+(?:the\s+|an?\s+)?(?:earnest\s+money"
                            r"(?:\s+deposit)?|emd|bid\s+security)\b|\b(?:earnest\s+money(?:\s+deposit)?|emd|bid\s+"
                            r"security)\b[^.]{0,60}\b(?:replaced|substituted)\s+(?:by|with)\b", re.I)
DECLARATION_RE = re.compile(r"\bbid[\s-]+secur(?:ing|ity)[\s-]+declaration\b", re.I)
CONDITION_RE = re.compile(r"\b(?:if|where|provided\s+that|in\s+case|subject\s+to|only\s+(?:for|to|if)|applicable\s+"
                          r"(?:to|for|only))\b[^.;]*", re.I)
# Technical-evaluation bands ("INR >100 Crore AAT: 15 Marks") score a bid; they are not qualification thresholds.
SCORING_RE = re.compile(r"\b\d+\s*marks?\b|\bmarks?\s*[:=]|\b(?:scor(?:e|es|ing)|points?)\b", re.I)
THRESHOLD_CUE_RE = re.compile(r"\b(?:at\s+least|minimum|not\s+less\s+than|shall|must|should|required)\b", re.I)
NON_MONETARY = {"net_worth": re.compile(r"\bpositive\s+net\s*worth\b", re.I)}

# What an issuer response cell rules, when it is not a provision of its own. Only the whole cell is classified:
# "Ok, however installation ..." is the issuer's own text and is read like any other issuer cell.
ACCEPT_RE = re.compile(r"^(?:ok(?:ay)?|yes|agreed|accepted|confirmed|yes,?\s+(?:confirmed|agreed|accepted)|"
                       r"(?:the\s+)?request\s+is\s+accepted)[\s.!]*$", re.I)
AS_PER_BASE_RE = re.compile(r"^(?:(?:to\s+be\s+followed\s+)?as\s+per\s+(?:the\s+)?(?:rfe|rfp|rfq|eoi|nit|bid\s+document|"
                            r"tender(?:\s+document)?)(?:\s+(?:terms|conditions|provisions?))?|unchanged|not\s+accepted|"
                            r"remains?\s+(?:the\s+)?(?:same|unchanged)|"
                            # "There is no change in the RFE document [as it is already provided]."
                            r"(?:there\s+is\s+)?no\s+change(?:\s+in\s+the\s+(?:rfe|rfp|rfq|eoi|nit|tender|bid)"
                            r"(?:\s+document)?)?(?:\s*,?\s+(?:as|since|because)\b[^.]*)?)[\s.!]*$", re.I)
ROW_REF_RE = re.compile(r"^(?:as\s+per|please\s+refer(?:\s+to)?|refer(?:\s+to)?|same\s+as|see)\s+(?:the\s+)?"
                        r"(?:(?:response|reply|clarification)\s+(?:at|to|in|of|against)\s+)?"
                        r"(?:s\.?\s*no|sl\.?\s*no|sr\.?\s*no|serial\s+no|query\s+no)\.?\s*(?P<n>\d{1,3})[\s.!]*$", re.I)
SERIAL_HEADER_KEYS = {"sr no", "sl no", "s no", "sno", "srno", "slno", "serial no", "serial number", "sn", "s n"}
MAX_ROW_REF_DEPTH = 3
# Propositions a bare "ok" can accept. A request for information ("please clarify ...") is not one.
_CLAUSE_TEXT = r"(?:[^.?]|(?<=\b[Rr]s)\.|(?<=\b[Nn]o)\.|\.(?=\d))+"  # up to the sentence end; "Rs. 25" does not end it
PROPOSITION_RES = (
    re.compile(r"\bwe\s+understand\s+that\s+(?P<p>[^?]+?)\s*[.,;]?\s*(?:please|kindly|request\s+you\s+to)\s+confirm\b", re.I),
    re.compile(r"\b(?:please|kindly|request\s+you\s+to)\s+confirm\s+that\s+(?P<p>" + _CLAUSE_TEXT + ")", re.I),
    re.compile(r"\b(?:request|suggest|propose)(?:\s+(?:you|negd|the\s+(?:authority|department|purchaser)))?"
               r"(?:\s+(?:to|for))?(?:\s+kindly)?\s+(?P<p>" + _CLAUSE_TEXT + ")", re.I),
)
INFO_REQUEST_RE = re.compile(r"^(?:to\s+)?(?:confirm|clarify|elaborate|explain|provide|share|specify|inform|advise|"
                             r"let\s+us\s+know|tell)\b", re.I)


def header_authority(header: str | None) -> str:
    if not header:
        return "neutral"
    if ISSUER_HEADER_RE.search(header):
        return "issuer"
    if RESTATED_HEADER_RE.search(header):
        return "restated"
    if BIDDER_HEADER_RE.search(header):
        return "bidder"
    return "neutral"


def table_cells(text: str) -> list[tuple[str, int, int, int]] | None:
    """(header, cell_start, value_start, cell_end) when a passage was rendered from a table row, else None."""
    matches = list(CELL_RE.finditer(text))
    if not matches or matches[0].start() != 0:
        return None
    return [(m["header"], m.start(), m.end(),
             matches[i + 1].start() - 2 if i + 1 < len(matches) else len(text)) for i, m in enumerate(matches)]


def row_cells(passage: dict) -> list[tuple[str, int, int, int]] | None:
    """Cells of a passage that IS a table row. Since v0.4 table rows carry provenance and prose does not, so
    "In NIT W-204, clause 5.1 stands modified for Lot 2: bidders …" stays prose. Passages stored without provenance
    (older databases) count as rows only with at least two cells."""
    cells = table_cells(passage["content"])
    if not cells:
        return None
    prov = passage.get("provenance")
    if prov:
        return cells if prov.get("kind") == "table_row" else None
    return cells if len(cells) >= 2 else None


def classify_ruling(value: str) -> tuple[str, int | None]:
    """accept ('ok') / as_per_base ('As per RFE') / row_ref ('As per Sl. No. 1', with N) / text (anything else)."""
    value = " ".join(value.split())
    if ACCEPT_RE.match(value):
        return "accept", None
    if AS_PER_BASE_RE.match(value):
        return "as_per_base", None
    m = ROW_REF_RE.match(value)
    return ("row_ref", int(m["n"])) if m else ("text", None)


def accepted_propositions(text: str, cells) -> list[tuple[int, int]]:
    """Passage spans of the propositions in a row's bidder cells that a bare 'ok' could be accepting.

    'We understand that X. Please confirm.' -> X; 'We request to consider X' -> X. Overlapping matches count once.
    A request for information ('please clarify ...') is not a proposition."""
    spans = []
    for header, _, value_start, end in cells:
        if header_authority(header) != "bidder":
            continue
        value = text[value_start:end]
        for pattern in PROPOSITION_RES:
            for m in pattern.finditer(value):
                raw = m["p"]
                prop = raw.strip(" ,;:")
                if len(prop) < 8 or INFO_REQUEST_RE.match(prop):
                    continue
                start = value_start + m.start("p") + (len(raw) - len(raw.lstrip(" ,;:")))
                spans.append((start, start + len(prop)))
    merged: list[tuple[int, int]] = []
    for start, end in sorted(spans):
        if merged and start < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


class RowIndex:
    """Logical table rows of one document, keyed by serial number, so 'As per Sl. No. 1' resolves to that row.

    A long row stored as several passages shares one provenance record and is kept together."""

    def __init__(self, passages: list[dict]):
        self.groups: list[list[dict]] = []
        by_row: dict[tuple, int] = {}
        for p in passages:
            prov = p.get("provenance")
            parent = (prov or {}).get("continues")
            parent_key = (parent["page"], parent["table"], tuple(parent["rows"])) if parent else None
            if self.groups and prov and self.groups[-1][-1].get("provenance") == prov:
                index = len(self.groups) - 1  # a long row stored as several passages
            elif parent_key in by_row:
                index = by_row[parent_key]  # the row runs on from the previous page: same logical row
            else:
                self.groups.append([])
                index = len(self.groups) - 1
            self.groups[index].append(p)
            if prov and prov.get("kind") == "table_row":
                by_row[(prov["page"], prov["table"], tuple(prov["rows"]))] = index
        self.group_of = {p["chunk_id"]: i for i, g in enumerate(self.groups) for p in g}
        self.by_number: dict[int, list[int]] = defaultdict(list)
        for i, group in enumerate(self.groups):
            cells = row_cells(group[0])
            if cells and key(cells[0][0]) in SERIAL_HEADER_KEYS:
                value = group[0]["content"][cells[0][2]:cells[0][3]].strip().rstrip(".")
                if value.isdigit():
                    self.by_number[int(value)].append(i)

    def serial(self, i: int) -> int | None:
        return next((n for n, rows in self.by_number.items() if i in rows), None)

    def response(self, i: int):
        """(passage, cell) of the issuer response in row i, else None. A response that runs on from one page to the
        next is one response; two responses in one row are ambiguous."""
        found = [(p, c) for p in self.groups[i] for c in row_cells(p) or []
                 if header_authority(c[0]) == "issuer"]
        continued = len({id(p) for p, _ in found}) == len(found) and \
            all((p.get("provenance") or {}).get("continues") for p, _ in found[1:])
        return found[0] if found and (len(found) == 1 or continued) else None

    def resolve(self, i: int):
        """Follow 'As per Sl. No. N' from row i: (final ruling kind, final row, serial numbers followed, reason)."""
        path, seen, current = [], {i}, i
        for _ in range(MAX_ROW_REF_DEPTH + 1):
            found = self.response(current)
            if found is None:
                return "unresolved", current, path, "the referenced row has no single issuer response"
            passage, cell = found
            kind, n = classify_ruling(passage["content"][cell[2]:cell[3]])
            if kind != "row_ref":
                return kind, current, path, None
            targets = self.by_number.get(n, [])
            if len(targets) != 1:
                return "unresolved", current, path + [n], (f"no row numbered {n} in this document" if not targets
                                                           else f"several rows are numbered {n} in this document")
            if targets[0] in seen:
                return "unresolved", current, path + [n], "the row references form a loop"
            seen.add(targets[0])
            path.append(n)
            current = targets[0]
        return "unresolved", current, path, f"more than {MAX_ROW_REF_DEPTH} nested row references"


def row_subject(text: str, cells) -> tuple[str | None, float | None]:
    """Criterion a ruling row is about and the value its restated text quotes. The restated base text is the most
    reliable subject, then the bidder's query, then the neutral columns (section names)."""
    for wanted in ("restated", "bidder", "neutral"):
        for header, _, value_start, end in cells:
            if header_authority(header) != wanted:
                continue
            found = find_criteria(text[value_start:end])
            if found:
                amounts = find_amounts(text[value_start:end]) if wanted == "restated" else []
                return found[0][0], (amounts[0].inr if amounts else None)
    return None, None


# Words that name any party to the tender. "Applicants (hereinafter referred to as 'Bidders')" defines who bids, not
# a category of bidder, so a term made only of these words never scopes a rule.
GENERIC_PARTY_TOKENS = {"bidder", "applicant", "agency", "tenderer", "vendor", "consultant", "contractor", "supplier",
                        "firm", "company", "entity", "party", "participant", "respondent", "organization",
                        "organisation", "service", "provider", "selected", "successful", "prospective", "empanelled",
                        "the", "a", "an", "of", "and"}


def is_category_term(term: str) -> bool:
    tokens = set(key(term).split())
    return bool(tokens & CATEGORY_HEADS) and not tokens <= GENERIC_PARTY_TOKENS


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


def _validated(field: dict) -> bool:
    return (field.get("check") or {}).get("status") == "validated"


def analyze_document(passages: list[dict], id_re: re.Pattern | None, inputs: dict | None = None) -> dict:
    """What a document says about itself: role, stated tender IDs, number, dates, issuer, supersessions.

    The role comes from the document's own heading lines, including an OCR'd scanned cover page; an ID or date read
    by OCR is used only when it was confirmed against the page image. Which tender the document belongs to is decided
    afterwards, for the whole pack, by backend.identity.associate."""
    from backend.identity import classify_role  # imported here: backend.identity imports this module
    ocr_pages = (inputs or {}).get("ocr") or []
    first_page = min((p["page_num"] for p in passages), default=None)
    first_passages = [p for p in passages if p["page_num"] == first_page]
    title = "\n".join(p["content"] for p in first_passages)[:700]
    lead_ocr = [pg for pg in ocr_pages if first_page is None or pg["page_num"] < first_page]
    ocr_lines = [ln["text"] for pg in lead_ocr for ln in pg["lines"]]
    role, heading, number = classify_role(ocr_lines + [p["content"] for p in first_passages])
    if role is None:
        role_match = ROLE_RE.search(title)
        role = "other"
        if role_match:
            role = "amendment" if role_match["amend"] else "annexure" if role_match["annex"] else "base"
    if not title and lead_ocr:
        title = lead_ocr[0]["text"][:700]
    meta: dict = {"role": role, "title": title.split("\n")[0][:160],
                  "role_evidence": {"line": heading, "source": "ocr" if heading in ocr_lines else "text"}
                  if heading else None}
    if role == "amendment":
        m = AMEND_NO_RE.search(heading or title)
        meta["amendment_no"] = number if number is not None else (int(m.group(1)) if m else None)
        rev = REVISION_RE.search(title)
        meta["revision"] = rev.group(1) if rev else None
    if role == "annexure":
        m = ANNEX_REF_RE.search(heading or title)
        meta["annex_label"] = m["label"] if m else None
    stated = []
    intro = intro_tender_ids(title)
    if intro:
        stated.append({"tender": intro[0], "source": "text", "page": first_page, "quote": intro[0]})
    elif id_re:
        counts = Counter(normalize_tender_id(m.group(0)) for p in passages for m in id_re.finditer(p["content"]))
        if counts:
            stated.append({"tender": counts.most_common(1)[0][0], "source": "text", "page": None,
                           "quote": counts.most_common(1)[0][0]})
    if not stated:
        split = next(((p, m) for p in passages for m in SPLIT_CPPP_ID_RE.finditer(p["content"])), None)
        if split:
            p, m = split
            stated.append({"tender": "_".join(m.groups()), "source": "text", "page": p["page_num"],
                           "quote": m.group(0), "reconstructed": "CPPP Tender ID cell with its underscores laid out "
                                                                 "after the digits"})
    for pg in ocr_pages:
        for f in pg["fields"]:
            if f["kind"] == "tender_id" and _validated(f) and f["value"] not in {x["tender"] for x in stated}:
                stated.append({"tender": f["value"], "source": "ocr", "page": pg["page_num"], "quote": f["raw"]})
    meta["stated_ids"] = stated
    meta["tender_id"] = stated[0]["tender"] if stated else None
    meta["ocr_unresolved"] = [{"page": pg["page_num"], "kind": f["kind"], "value": f["value"], "raw": f["raw"],
                               "line": f.get("line_text"), "why": (f.get("check") or {}).get("why")}
                              for pg in ocr_pages for f in pg["fields"]
                              if f["kind"] in ("tender_id", "file_no", "own_date", "cited_date", "date", "amount")
                              and not _validated(f)]
    supersedes: list = []
    # Issuer and issue date describe THIS document, so they come from its first page only: a 200-page response
    # table mentions "certificate issued by CA" and "RFE dated 18.11.2025" about other documents.
    for p in first_passages:
        m = ISSUER_RE.search(p["content"])
        if m and "issuer" not in meta:
            meta["issuer"] = m["v"].strip()
    offset = 0
    for p in first_passages[:4]:  # letter header: "N/52/2025-NeGD  16.12.2025" or a date on its own line
        if offset > 200:
            break
        dates = find_dates(p["content"])
        if dates:
            d, s, e = dates[0]
            rest = re.sub(r"(?i)\bdated?\b|[\s:,.-]", "", p["content"][:s] + p["content"][e:])
            if len(rest) <= 3 or REF_NO_RE.search(p["content"]):
                meta["issue_date"] = d.isoformat()
                meta["issue_date_evidence"] = {"chunk_id": p["chunk_id"], "quote": p["content"][s:e],
                                               "quote_start": s, "quote_end": e, "page": p["page_num"]}
                break
        offset += len(p["content"]) + 2
    for p in passages:
        text = p["content"]
        for field_name, cue in (("issue_date", ISSUE_CUE_RE), ("effective_date", EFFECTIVE_CUE_RE)):
            if field_name in meta or (field_name == "issue_date" and p["page_num"] != first_page):
                continue
            found = [f for f in cued_dates(text, cue)
                     if not REFERENCING_RE.search(_sentence_around(text, f[1], f[2])[0])
                     and not (field_name == "issue_date" and QUALIFIED_DATE_CUE_RE.search(text[max(0, f[1] - 60):f[1]]))]
            if found:
                d, s, e = found[0]
                quote, qs, qe = _sentence_around(text, s, e)
                meta[field_name] = d.isoformat()
                meta[field_name + "_evidence"] = {"chunk_id": p["chunk_id"], "quote": quote,
                                                  "quote_start": qs, "quote_end": qe, "page": p["page_num"]}
        for m in SUPERSEDE_RE.finditer(text):
            supersedes.append("all" if m["num"] is None else int(m["num"]))
    if "issue_date" not in meta:  # a scanned cover: the date OCR read and the image confirmed
        for pg in lead_ocr or ocr_pages[:1]:
            own = next((f for f in pg["fields"] if f["kind"] == "own_date" and _validated(f)), None)
            if own:
                meta["issue_date"] = own["value"]
                meta["issue_date_evidence"] = {"source": "ocr", "page": pg["page_num"], "quote": own["raw"],
                                               "line": own.get("line_text"), "check": "validated"}
                break
    meta["supersedes"] = supersedes
    return meta


def _rule_base(passage: dict, kind: str, quote_start: int, quote_end: int, tender: str | None) -> dict:
    text = passage["content"]
    return {"key": f"{passage['chunk_id']}:{quote_start}:{kind}", "document_id": passage["document_id"],
            "chunk_id": passage["chunk_id"], "kind": kind, "tender_id": tender,
            "quote": text[quote_start:quote_end], "quote_start": quote_start, "quote_end": quote_end,
            "data": {}}


def _continuation(text: str, cells, candidates: list[dict]) -> dict | None:
    """A cell that ends mid-sentence at the foot of a page continues in the same column on the next page."""
    tail = text.rstrip()
    if not tail or tail[-1] in ".!?:" or not candidates:
        return None
    header = cells[-1][0] if cells else None
    for cand in candidates:
        ccells = row_cells(cand)
        if header is not None and (not ccells or ccells[0][0] != header):
            continue
        start, value_start, end = (ccells[0][1], ccells[0][2], ccells[0][3]) if ccells else (0, 0, len(cand["content"]))
        stop = re.search(r"[.!?](?=\s|$)", cand["content"][value_start:end])
        end = value_start + stop.end() if stop else end
        return {"chunk_id": cand["chunk_id"], "page": cand["page_num"], "quote_start": start, "quote_end": end,
                "quote": cand["content"][start:end]}
    return None


def _ruling_rules(passage: dict, cells, meta: dict, rows: RowIndex | None):
    """What an issuer response rules when it is not a provision of its own.

    'As per RFE' confirms the base requirement the row quotes. 'As per Sl. No. N' is followed to row N. A bare
    'ok' accepts the bidder's proposition when the row states exactly one; that proposition is returned so the
    caller reads it as issuer text. Otherwise the ruling is recorded as unresolved, so answers on that criterion
    show the row and abstain. Returns (rules, accepted proposition or None)."""
    text = passage["content"]
    issuer = [c for c in cells if header_authority(c[0]) == "issuer"]
    if len(issuer) != 1:
        return [], None
    header, cell_start, value_start, end = issuer[0]
    response = " ".join(text[value_start:end].split())
    kind, _ = classify_ruling(response)
    if kind == "text":
        return [], None
    bidder = [c for c in cells if header_authority(c[0]) == "bidder"]
    quote_start = bidder[0][2] if bidder else cell_start
    criterion, restated_value = row_subject(text, cells)
    group = rows.group_of.get(passage["chunk_id"]) if rows else None
    data = {"ruling": kind, "response": response, "row_serial": rows.serial(group) if group is not None else None,
            "request": " ".join(text[c[2]:c[3]] for c in bidder) or None, "via_rows": [], "reason": None}
    if kind == "accept":
        props = accepted_propositions(text, cells)
        if len(props) == 1:
            return [], {"start": props[0][0], "end": props[0][1], "header": header, "response": response,
                        "response_end": end, "row_serial": data["row_serial"]}
        kind = "unresolved"
        data["reason"] = ("the bidder's text states no proposition that this answer could accept" if not props
                          else f"the bidder's text states {len(props)} different propositions, so it is not clear "
                               "which one was accepted")
    elif kind == "row_ref":
        if group is None:
            kind, data["reason"] = "unresolved", "the referenced row cannot be looked up"
        else:
            final, row, path, reason = rows.resolve(group)
            data["via_rows"] = path
            found = rows.response(row) if path else None
            if found:
                target, tcell = found
                data.update(resolved_chunk_id=target["chunk_id"], resolved_quote_start=tcell[1],
                            resolved_quote_end=tcell[3], resolved_response=" ".join(
                                target["content"][tcell[2]:tcell[3]].split()))
                if final == "accept":
                    props = accepted_propositions(target["content"], row_cells(target) or [])
                    final, reason = ("refers", None) if len(props) == 1 else (
                        "unresolved", f"the referenced Sr. No. {path[-1]} answers '{data['resolved_response']}' "
                                      "without one clear proposition")
                elif final == "text":
                    final = "refers"
            elif final != "unresolved":
                final, reason = "unresolved", "the referenced row cannot be read"
            kind, data["reason"] = final, reason
    tender = meta.get("tender_id")
    if kind == "refers":
        rule = _rule_base(passage, "reference", quote_start, end, tender)
        data["row_ref"] = data["via_rows"][0]
        rule["data"].update(data)
        return [rule], None
    if not criterion:  # a ruling on something no supported criterion covers (bank details, notice period, ...)
        return [], None
    rule = _rule_base(passage, "confirmation" if kind == "as_per_base" else "unresolved_ruling", quote_start, end,
                      tender)
    rule.update(clause=passage.get("clause"), criterion=criterion, categories=[], lots=[])
    rule["data"].update(data, restated_value_inr=restated_value)
    return [rule], None


def extract_rules(passage: dict, meta: dict, lexicon: Lexicon, id_re, next_passage: dict | None,
                  next_page: list[dict] | None = None, rows: RowIndex | None = None) -> list[dict]:
    text = passage["content"]
    cells = row_cells(passage)
    spans = [(0, len(text), None)]
    row_criterion = None
    rules: list[dict] = []
    accepted = None
    # Scoring bands ("INR >100 Crore AAT: 15 Marks") award marks; they are never qualification thresholds.
    scoring_table = (passage.get("provenance") or {}).get("table_kind") == "scoring"
    if cells:
        # Only cell values are read for rules: a header is a label, and a header taken from broken layout can hold
        # stray text ("of value more than Rs. 1 Crore, …") that is not a value of this row.
        spans = [(value_start, end, header) for header, _, value_start, end in cells
                 if header_authority(header) in ("issuer", "neutral")]
        neutral = " ".join(text[s:e] for header, s, _, e in cells if header_authority(header) == "neutral")
        found = find_criteria(neutral)
        row_criterion = found[0][0] if found else None
        ruling_rules, accepted = _ruling_rules(passage, cells, meta, rows)
        rules.extend(ruling_rules)
        if accepted:  # the bidder's proposition, accepted by a bare "ok", is read as the issuer's own text
            spans = sorted(spans + [(accepted["start"], accepted["end"], accepted["header"])])
    sentences = []
    for span_start, span_end, header in spans:
        header_found = find_criteria(header) if header else []
        for s, a, b in split_sentences(text[span_start:span_end]):
            ids = [normalize_tender_id(m.group(0)) for m in id_re.finditer(s)] if id_re else []
            sentences.append({"text": s, "start": span_start + a, "end": span_start + b, "cell": header,
                              "amounts": find_amounts(s), "lots": find_lots(s), "cats": lexicon.categories(s),
                              "eff": cued_dates(s, EFFECTIVE_CUE_RE), "retain": bool(RETAIN_RE.search(s)),
                              "refs": clause_refs(s), "annex": [m["label"] for m in ANNEX_REF_RE.finditer(s)],
                              "ids": ids, "fallback_criterion": header_found[0][0] if header_found else row_criterion})
    scope = [s for s in sentences if not s["amounts"]]
    others_retain = any(s["retain"] for s in sentences)
    is_amendment = meta.get("role") == "amendment"

    def effective(s, is_mod):
        if s["eff"]:
            return s["eff"][0][0], "sentence", None, []
        for o in scope:
            if o["eff"]:
                return o["eff"][0][0], "passage", None, [o]
        if is_mod and meta.get("effective_date"):
            return date.fromisoformat(meta["effective_date"]), "document", meta.get("effective_date_evidence"), []
        return None, None, None, []

    for s in sentences:
        sentence = s["text"]
        tender = s["ids"][0] if s["ids"] else meta.get("tender_id")
        declaration = DECLARATION_RE.search(sentence)
        if IN_LIEU_EMD_RE.search(sentence) and declaration:
            condition = CONDITION_RE.search(sentence)
            if s["cats"]:
                rule = _rule_base(passage, "exemption", s["start"], s["end"], tender)
                # Without a clause reference the exemption is to the deposit of its own clause ("EMD of Rs. 5 lakh.
                # MSEs may submit a Bid Securing Declaration in lieu of EMD.").
                rule.update(clause=passage.get("clause"),
                            target_clause=s["refs"][0] if s["refs"] else passage.get("clause"),
                            criterion="emd", categories=list(s["cats"]), lots=sorted(s["lots"]))
            else:
                rule = _rule_base(passage, "requirement", s["start"], s["end"], tender)
                rule.update(clause=passage.get("clause"), criterion="emd", value_inr=None, comparator="substitute",
                            value_display=declaration.group(0), lots=sorted(s["lots"]), categories=[])
            rule["data"].update(substitute=declaration.group(0),
                                conditions=" ".join(condition.group(0).split()) if condition else None)
            rules.append(rule)
            continue
        if EXEMPT_RE.search(sentence) and s["cats"]:
            criterion = nearest_criterion(find_criteria(sentence), 0) or s["fallback_criterion"]
            evidence = [o for o in sentences if o["start"] > s["start"] and o["cell"] == s["cell"]
                        and re.search(r"\bexempt", o["text"], re.I)]
            used = [s] + evidence
            eff, eff_source, eff_evidence, extra = effective(s, True)
            rule = _rule_base(passage, "exemption", min(x["start"] for x in used + extra),
                              max(x["end"] for x in used + extra), tender)
            rule.update(clause=passage.get("clause"), target_clause=s["refs"][0] if s["refs"] else None,
                        criterion=criterion, categories=list(s["cats"]), lots=sorted(s["lots"]),
                        effective_date=eff.isoformat() if eff else None)
            rule["data"].update(effective_source=eff_source, effective_evidence=eff_evidence,
                                evidence_text=" ".join(o["text"] for o in evidence) or None)
            if (evidence[-1] if evidence else s) is sentences[-1]:
                rule["data"]["continuation"] = _continuation(text, cells, next_page or [])
            rules.append(rule)
            continue
        if DELETE_RE.search(sentence):
            criterion = nearest_criterion(find_criteria(sentence), 0) or s["fallback_criterion"]
            eff, eff_source, eff_evidence, extra = effective(s, True)
            rule = _rule_base(passage, "deletion", s["start"], s["end"], tender)
            rule.update(clause=passage.get("clause"), target_clause=s["refs"][0] if s["refs"] else None,
                        criterion=criterion, categories=[], lots=[], effective_date=eff.isoformat() if eff else None)
            rule["data"].update(effective_source=eff_source, effective_evidence=eff_evidence)
            rules.append(rule)
            continue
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
            if scoring_table or MARKS_RE.search(sentence) or (SCORING_RE.search(sentence)
                                                              and not THRESHOLD_CUE_RE.search(sentence)):
                continue
            new = select_new_amount(sentence, s["amounts"])
            if new is None:
                continue
            found = find_criteria(sentence)
            criterion = nearest_criterion(found, new.start) or s["fallback_criterion"]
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
                for o in scope:  # an exemption sentence names who is exempt, not who the new value is for
                    if o["cats"] and not DEF_QUOTED_RE.search(o["text"]) and not re.search(r"\bexempt", o["text"], re.I):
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
            continue
        criterion = nearest_criterion(find_criteria(sentence), 0) or s["fallback_criterion"]
        pattern = NON_MONETARY.get(criterion)
        phrase = pattern.search(sentence) if pattern else None
        if phrase and not s["amounts"] and REQUIREMENT_CUE_RE.search(sentence):
            is_mod = bool(MOD_CUE_RE.search(sentence)) or is_amendment
            eff, eff_source, eff_evidence, extra = effective(s, is_mod)
            rule = _rule_base(passage, "modification" if is_mod else "requirement", s["start"], s["end"], tender)
            rule.update(clause=passage.get("clause"), target_clause=s["refs"][0] if (is_mod and s["refs"]) else None,
                        criterion=criterion, value_inr=None, value_display=phrase.group(0), comparator="positive",
                        lots=sorted(s["lots"]), categories=[], effective_date=eff.isoformat() if eff and is_mod else None)
            rule["data"].update(others_retain=others_retain, effective_source=eff_source if is_mod else None,
                                effective_evidence=eff_evidence if is_mod else None)
            rules.append(rule)
        elif s["refs"] or s["annex"]:
            rule = _rule_base(passage, "reference", s["start"], s["end"], tender)
            rule["data"].update(clause_refs=s["refs"], annex_refs=s["annex"])
            rules.append(rule)
    if accepted:  # cite the proposition together with the response that accepted it
        for rule in rules:
            if accepted["start"] <= rule["quote_start"] < accepted["end"]:
                rule["quote_end"] = max(rule["quote_end"], accepted["response_end"])
                rule["quote"] = text[rule["quote_start"]:rule["quote_end"]]
                rule["data"]["accepted_by_issuer"] = {"proposition": text[accepted["start"]:accepted["end"]],
                                                      "response": accepted["response"],
                                                      "row_serial": accepted["row_serial"]}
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
    # A document whose tender is still in question may revise the requirement of any of its candidate tenders. Such
    # links stay candidates, so an answer that depends on them asks a reviewer instead of applying or ignoring them.
    for mod in (r for r in rules if r["kind"] in ("modification", "exemption", "deletion")
                and r["data"].get("candidate_tenders")):
        for tender in mod["data"]["candidate_tenders"]:
            pool = [t for t in requirements if t.get("criterion") == mod.get("criterion") and t["document_id"] !=
                    mod["document_id"] and (t.get("tender_id") == tender or tender in
                                            (t["data"].get("candidate_tenders") or []))]
            for target in pool[:MAX_LINKS_PER_RULE]:
                add(mod, target, {"exemption": "exempts", "deletion": "deletes"}.get(mod["kind"], "amends"),
                    "candidate", "the revising document's tender is not established; a reviewer must confirm it",
                    association=mod["data"].get("association_status"), candidate_tender=tender)
    for mod in (r for r in rules if r["kind"] in ("modification", "exemption", "deletion")):
        tender = mod.get("tender_id")
        if not tender and mod["data"].get("candidate_tenders"):
            continue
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
            # The same requirement restated elsewhere in the base (same value and comparator) is one target, not
            # an ambiguity; different values without a clause reference stay review candidates.
            if len(targets) > 1 and len({(t.get("value_inr"), t.get("comparator")) for t in targets}) > 1:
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
            relation = {"exemption": "exempts", "deletion": "deletes"}.get(
                mod["kind"], "exception_to" if narrows else "amends")
            if state == "accepted" and not mod.get("criterion"):
                mod["criterion"] = target.get("criterion")
                mod["data"]["criterion_from"] = "target_clause"
            add(mod, target, relation, state, reason, implicit=implicit,
                checks=["tender", "clause" if not implicit else "subject", "authority", "lot_scope"])
    # Issuer rulings that keep a requirement ('As per RFE') or leave it open (an 'ok' whose proposition cannot be
    # established). Both point at the requirement the row is about; a confirmation must quote the same value.
    for ruling in (r for r in rules if r["kind"] in ("confirmation", "unresolved_ruling")):
        tender, criterion = ruling.get("tender_id"), ruling.get("criterion")
        if not tender or not criterion:
            continue
        targets = [t for t in by_criterion.get((tender, criterion), []) if t["document_id"] != ruling["document_id"]]
        value = ruling["data"].get("restated_value_inr")
        if ruling["kind"] == "confirmation" and value is not None:
            same = [t for t in targets if t.get("value_inr") is not None and abs(t["value_inr"] - value) < 1]
            if not same:
                for t in targets[:MAX_LINKS_PER_RULE]:
                    add(ruling, t, "references", "candidate", "the row quotes a different value than the requirement")
                continue
            targets = same
        relation, state = (("confirms", "accepted") if ruling["kind"] == "confirmation"
                           else ("unresolved_ruling_on", "unresolved"))
        for t in targets[:MAX_LINKS_PER_RULE]:
            add(ruling, t, relation, state, ruling["data"].get("reason"))
    # 'As per Sl. No. N': the referencing row repeats the ruling of row N.
    by_chunk = defaultdict(list)
    for r in rules:
        by_chunk[r["chunk_id"]].append(r)
    for ref in (r for r in rules if r["kind"] == "reference" and r["data"].get("row_ref") is not None):
        for target in by_chunk.get(ref["data"].get("resolved_chunk_id"), []):
            if target is not ref and target["kind"] in ("modification", "exemption", "deletion", "confirmation"):
                add(ref, target, "references", "accepted", row_ref=ref["data"]["row_ref"],
                    via_rows=ref["data"]["via_rows"])
    # Definitions: link a defined term to rules that use it, within the same tender.
    definitions = [r for r in rules if r["kind"] == "definition"]
    term_tenders = defaultdict(set)
    for d in definitions:
        term_tenders[key(d["term"])].add(d.get("tender_id"))
    for d in definitions:
        keys = {key(d["term"])} | {key(a) for a, _ in d.get("aliases") or []}
        for r in rules:
            if r["kind"] not in ("requirement", "modification", "exemption") or r["document_id"] == d["document_id"]:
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
            if a["kind"] != "modification" or b["kind"] != "modification":
                continue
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


QUOTE_MIN_WORDS = 12


def _word_grams(words: list[str], n: int = QUOTE_MIN_WORDS) -> set[tuple]:
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def relink_pack(store, cx, pack_id: str) -> int:
    """Re-derive document metadata, rules and links for the whole pack inside the caller's transaction."""
    from backend.identity import associate  # imported here: backend.identity imports this module
    corpus = store.pack_corpus(cx, pack_id)
    inputs = store.pack_identity_inputs(cx, pack_id)
    by_doc: dict[str, list[dict]] = defaultdict(list)
    for passage in corpus:
        by_doc[passage["document_id"]].append(passage)
    for doc_id in inputs:  # a fully scanned document has no passages but can have an OCR'd identity page
        by_doc.setdefault(doc_id, [])
    registry = set()
    for passages in by_doc.values():
        for p in passages:
            registry.update(intro_tender_ids(p["content"]))
    for item in inputs.values():
        registry.update(f["value"] for pg in item["ocr"] for f in pg["fields"]
                        if f["kind"] == "tender_id" and _validated(f))
    id_re = id_pattern(registry)
    lexicon = build_lexicon(corpus)
    doc_meta = {doc_id: analyze_document(passages, id_re, inputs.get(doc_id)) for doc_id, passages in by_doc.items()}
    associate(by_doc, doc_meta, inputs, store.association_decisions(cx, pack_id))
    rules, seen = [], set()
    for doc_id, passages in by_doc.items():
        page_starts = defaultdict(list)
        for p in passages:
            if len(page_starts[p["page_num"]]) < 4:
                page_starts[p["page_num"]].append(p)
        rows = RowIndex(passages)
        for index, passage in enumerate(passages):
            nxt = passages[index + 1] if index + 1 < len(passages) else None
            for rule in extract_rules(passage, doc_meta[doc_id], lexicon, id_re, nxt,
                                      page_starts.get(passage["page_num"] + 1), rows):
                if doc_meta[doc_id].get("candidate_tenders"):  # the document's tender is still in question
                    rule["data"]["candidate_tenders"] = doc_meta[doc_id]["candidate_tenders"]
                    rule["data"]["association_status"] = doc_meta[doc_id]["association"]["status"]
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
    corpus: list = field(default_factory=list)
    _boilerplate: set | None = None

    @property
    def boilerplate(self) -> set[int]:
        if self._boilerplate is None:  # computed once per pack revision, only when the baseline asks for it
            self._boilerplate = boilerplate_ids(self.corpus)
        return self._boilerplate


def load_context(store, pack_id: str) -> PackContext:
    pack = store.get_pack(pack_id)
    rules = {r["id"]: r for r in store.pack_rules(pack_id)}
    links = store.pack_links(pack_id)
    docs = {m["document_id"]: m for m in store.pack_documents(pack_id) if m["extraction_state"] in ("ready", "partial")}
    with store.read() as cx:
        corpus = store.pack_corpus(cx, pack_id)
    lexicon = build_lexicon(corpus)
    registry = sorted({m["tender_id"] for m in docs.values() if m.get("tender_id")} |
                      {r["tender_id"] for r in rules.values() if r.get("tender_id")})
    ctx = PackContext(pack_id, pack["revision"], rules, links, docs, lexicon, registry,
                      Counter(m["tender_id"] for m in docs.values() if m.get("tender_id")), corpus=corpus)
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
                           r"compl\w*|enough|sufficient)|"
                           r"\b(?:do|does|will|would)\s+(?:we|i|they|our\s+\w+|the\s+bidder)\s+(?:have|need)\s+to\b|"
                           r"\b(?:are|is)\s+(?:we|i|our\s+\w+)\s+(?:required|liable|obliged)\s+to\b", re.I)
NEGATION_RE = re.compile(r"\b(?:not|non|no|neither|nor)\s+(?:a\s+|an\s+)?(?:\w+\s+){0,2}$")
# "Can a CA certificate be submitted instead of ...?" asks whether a document is acceptable proof. Tender mode decides
# requirement values and exemptions, not evidence acceptance, so such questions get no verdict.
EVIDENCE_QUESTION_RE = re.compile(
    r"\b(?:can|could|may|is|are|will|would|shall)\b[^?]*\b(?:certificate|document|proof|statement|affidavit|report)s?\b"
    r"[^?]*\b(?:instead\s+of|in\s+place\s+of|in\s+lieu\s+of|as\s+an?\s+alternative|accepted|acceptable|allowed|"
    r"permitted|valid|suffice|sufficient)\b|"
    r"\b(?:instead\s+of|in\s+place\s+of|in\s+lieu\s+of)\b[^?]*\b(?:certificate|document|proof|statement|report)s?\b",
    re.I)
# "What threshold applies?" asks for the requirement even when the question also states a figure.
REQUIREMENT_Q_RE = re.compile(r"\b(?:what|which|how\s+much)\b[^?]*?\b(?:threshold|requirements?|minimum|maximum|limit|"
                              r"criteri(?:on|a)|amount|emd|earnest|deposit|bid\s+security|turnover|net\s*worth)\b", re.I)
# A figure someone asked for is not the bidder's own figure: "bidders requested ₹25 crore" vs "our turnover is ₹25 crore".
PROPOSAL_CUE_RE = re.compile(r"\b(?:ask(?:ed|s|ing)?|request(?:ed|s|ing)?|propos(?:e|ed|es|al|ing)|"
                             r"suggest(?:ed|s|ion|ing)?|sought|seek(?:s|ing)?|demand(?:ed|s)?|reduc(?:e|ed|es|ing|tion)|"
                             r"lower(?:ed|ing)?|relax(?:ed|es|ing|ation)?|revis(?:e|ed|es|ing|ion)|"
                             r"decreas(?:e|ed|es|ing))\b", re.I)
OWNER_CUE_RE = re.compile(r"\b(?:our|my|we\s+(?:have|had|hold|show|achieved|recorded|reported)|we've|i\s+have|"
                          r"(?:qualify|meet\s+it|eligible)\s+with|(?:has|have)\s+an?\s+(?:average\s+)?(?:annual\s+)?"
                          r"turnover\s+of)\b", re.I)
QUESTION_SENTENCE_RE = re.compile(r"(?<!\bRs)(?<!\bNo)[.;!?](?=\s|$)")


def bidder_amount(question: str, amounts: list[Amount]) -> tuple[Amount | None, list[Amount]]:
    """The bidder's own figure, and the figures read as proposals. Within the sentence before a figure, the last
    cue decides: an ownership cue ('our turnover is') makes it the bidder's, a proposal cue ('requested',
    'reduce to') makes it a proposal. With no cue it is the bidder's, as before."""
    own, proposed = [], []
    for a in amounts:
        starts = [m.end() for m in QUESTION_SENTENCE_RE.finditer(question, 0, a.start)]
        prefix = question[starts[-1] if starts else 0:a.start]
        cues = [(m.end(), "own") for m in OWNER_CUE_RE.finditer(prefix)] + \
               [(m.end(), "proposal") for m in PROPOSAL_CUE_RE.finditer(prefix)]
        (proposed if cues and max(cues)[1] == "proposal" else own).append(a)
    return (own[0] if own else None), proposed


def parse_inputs(question: str, form: dict, ctx: PackContext) -> Inputs:
    inp = Inputs(question=question)
    crits = find_criteria(question)
    inp.criterion = crits[0][0] if crits else None
    by_upper = {t.upper(): t for t in ctx.registry}
    id_re = id_pattern(ctx.registry)
    q_match = re.compile(id_re.pattern, re.I).search(question) if id_re else None
    q_tender = by_upper.get(normalize_tender_id(q_match.group(0)).upper()) if q_match else None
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
    q_value, proposed = bidder_amount(question, find_amounts(question))
    for a in proposed:
        inp.notes.append(f"{a.display} in the question is read as a figure someone requested or proposed, "
                         "not the bidder's own figure.")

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
    if COMPLIANCE_RE.search(question) or inp.provenance.get("bidder value") == "form":
        inp.intent = "compliance"
    elif REQUIREMENT_Q_RE.search(question):
        inp.intent = "requirement"
        if inp.bidder_value:
            inp.notes.append(f"The question asks which requirement applies, so the stated {inp.bidder_value.display} "
                             "was not compared against it.")
    else:
        inp.intent = "compliance" if inp.bidder_value else "requirement"
    return inp


def pending_requirements(ctx: PackContext, criterion: str | None, tender: str | None = None) -> list[dict]:
    """Requirements in documents whose tender is not established (optionally: one that could be `tender`)."""
    return [r for r in ctx.rules.values() if r["kind"] == "requirement" and r.get("criterion") == criterion
            and r["data"].get("candidate_tenders") and (tender is None or tender in r["data"]["candidate_tenders"])]


def select_tender(ctx: PackContext, inp: Inputs):
    """Returns (tender, how, other_tenders). Explicit beats the pack's dominant tender; ties need input."""
    if inp.tender_id:
        return inp.tender_id, inp.provenance.get("tender", "question"), []
    with_rule = {r["tender_id"] for r in ctx.rules.values()
                 if r["kind"] == "requirement" and r.get("criterion") == inp.criterion and r.get("tender_id")}
    candidates = with_rule or set(ctx.tender_docs)
    if not candidates:
        pending = sorted({t for r in pending_requirements(ctx, inp.criterion) for t in r["data"]["candidate_tenders"]})
        return (None, "association_pending", pending) if pending else (None, "none", [])
    ranked = sorted(candidates, key=lambda t: (-ctx.tender_docs.get(t, 0), t))
    if len(ranked) > 1 and ctx.tender_docs.get(ranked[0], 0) == ctx.tender_docs.get(ranked[1], 0):
        return None, "ambiguous", ranked
    return ranked[0], ("only_tender" if len(ranked) == 1 else "dominant_in_pack"), ranked[1:]


def rulings_on(ctx: PackContext, rules: list[dict], relation: str) -> list[dict]:
    """Source rules of links with this relation into any of the given rules (each once, in link order)."""
    out, seen = [], set()
    for rule in rules:
        for link in ctx.in_links[rule["id"]]:
            if link["relation"] != relation or link["validation_state"] == "candidate":
                continue
            if relation == "references" and link["data"].get("row_ref") is None:
                continue
            src = ctx.rules[link["source_rule_id"]]
            if src["id"] not in seen:
                seen.add(src["id"])
                out.append(src)
    return out


def association_basis(ctx: PackContext, payload: dict) -> dict:
    """How the cited documents got their tender: automatically, through a human reviewer, or through a simulated
    review (an agent's or a test's decision). A simulated review never counts as human-confirmed."""
    kinds = {}
    for s in payload.get("source_chain") or []:
        assoc = ((ctx.docs.get(s.get("document_id")) or {}).get("meta") or {}).get("association") or {}
        if assoc.get("depends_on_review"):
            kinds[s["document_id"]] = assoc.get("review_kind") or "human"
    basis = "simulated_review" if "simulation" in kinds.values() else "human_review" if kinds else "automatic"
    return {"basis": basis, "reviewed_documents": sorted(
        ctx.docs[d]["display_name"] for d in kinds if d in ctx.docs)}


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
                if link["relation"] in REVISION_RELATIONS and link["validation_state"] == "accepted":
                    mods.append(ctx.rules[link["source_rule_id"]])
        for mod in mods:
            take(mod["chunk_id"])
            evidence = (mod["data"] or {}).get("effective_evidence")
            if evidence:
                take(evidence["chunk_id"])
            take(((mod["data"] or {}).get("continuation") or {}).get("chunk_id"))
        for ruling in rulings_on(ctx, bases, "unresolved_ruling_on"):  # must be seen: they block a verdict
            take(ruling["chunk_id"])
        for pending in pending_requirements(ctx, inp.criterion, tender):  # they block a verdict until reviewed
            take(pending["chunk_id"])
        for rule in bases + mods:  # hop: definitions of terms used by the chain
            for link in ctx.in_links[rule["id"]]:
                if link["relation"] == "defines" and link["validation_state"] == "accepted":
                    definition = ctx.rules[link["source_rule_id"]]
                    take(definition["chunk_id"])
                    take(definition["data"].get("evidence_chunk_id"))
        for ruling in rulings_on(ctx, bases, "confirms") + rulings_on(ctx, mods, "references"):
            take(ruling["chunk_id"])
            take(ruling["data"].get("resolved_chunk_id"))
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


# ---- boilerplate suppression (a stronger lexical baseline) ---------------------------------------
BOILERPLATE_MIN_CHARS = 30
BOILERPLATE_JACCARD = 0.6
BOILERPLATE_CLUSTER = 3
_MINHASH_SEEDS = [f"{i}:".encode() for i in range(16)]


def _shingles(text: str, k: int = 3) -> set[str]:
    """Word trigrams with digits masked, so 'GCC 1.2 … Lot 1' and 'GCC 4.2 … Lot 2' count as the same template."""
    words = re.sub(r"\d+", "0", key(text)).split()
    return {" ".join(words[i:i + k]) for i in range(len(words) - k + 1)} if len(words) >= k else {" ".join(words)}


def boilerplate_ids(corpus: list[dict]) -> set[int]:
    """Passages that are page furniture or part of a near-duplicate cluster of at least 3 passages.

    Near duplicates: Jaccard >= 0.6 on digit-masked word trigrams. Candidate pairs come from MinHash banding
    (8 bands of 2 deterministic crc32 hashes); every candidate is confirmed with the exact Jaccard.
    """
    import zlib
    tiny = {p["chunk_id"] for p in corpus if len(key(p["content"])) < BOILERPLATE_MIN_CHARS}
    items = [(p["chunk_id"], _shingles(p["content"])) for p in corpus if p["chunk_id"] not in tiny]
    buckets = defaultdict(list)
    for cid, sh in items:
        sig = [min(zlib.crc32(seed + s.encode()) for s in sh) for seed in _MINHASH_SEEDS]
        for band in range(8):
            buckets[(band, tuple(sig[band * 2:(band + 1) * 2]))].append(cid)
    shingles = dict(items)
    parent = {cid: cid for cid, _ in items}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for members in buckets.values():
        for a, b in itertools.combinations(members[:50], 2):
            sa, sb = shingles[a], shingles[b]
            if len(sa & sb) / len(sa | sb) >= BOILERPLATE_JACCARD:
                parent[find(a)] = find(b)
    sizes = Counter(find(cid) for cid, _ in items)
    return tiny | {cid for cid, _ in items if sizes[find(cid)] >= BOILERPLATE_CLUSTER}


def assemble_bm25_suppressed(store, ctx: PackContext, inp: Inputs, budget: int = CONTEXT_BUDGET):
    seeds = store.search_pack(ctx.pack_id, inp.question, limit=budget * 6)
    kept = [s["id"] for s in seeds if s["id"] not in ctx.boilerplate][:budget]
    return kept, {"system": "bm25_suppressed", "budget": budget, "seed_count": len(seeds), "chain_reserved": 0,
                  "chain_truncated": False, "suppressed_in_pool": len(seeds) - len([s for s in seeds
                                                                                   if s["id"] not in ctx.boilerplate])}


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
        if self.outcome in ("exempt", "not_required"):
            return (self.status, self.outcome)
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
    # Within one document a provision scoped to the bidder's category is more specific than a general one
    # (e.g. "INR 25 crore. MSMEs and Startups are exempted from this Criterion.").
    scoped = {m["document_id"] for m in winners if m["categories"]}
    winners = [m for m in winners if m["categories"] or m["document_id"] not in scoped]
    deletions = [m for m in winners if m["kind"] == "deletion"]
    if deletions:
        return Evaluation("supported", base=base, applied=deletions, rule=deletions[0], outcome="not_required")
    exemptions = [m for m in winners if m["kind"] == "exemption"]
    if exemptions:
        return Evaluation("supported", base=base, applied=exemptions, rule=exemptions[0], outcome="exempt")
    if len({m["value_inr"] for m in winners}) > 1:
        return Evaluation("conflicting_evidence", base=base, conflict=winners,
                          reason="applicable amendments state different values without stated precedence")
    rule = winners[0] if winners else base
    if rule.get("comparator") == "substitute":  # a declaration replaces the deposit: no amount is required
        return Evaluation("supported", base=base, applied=winners, rule=rule, outcome="not_required")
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
        elif retrieval == "bm25_suppressed":
            context_ids, retrieval_info = assemble_bm25_suppressed(self.store, ctx, inp)
        else:
            context_ids, retrieval_info = assemble_linkrag(self.store, ctx, inp, tender)
        payload = self.decide(ctx, inp, tender, how, others, context_ids)
        payload["retrieval"] = retrieval_info | {"context_chunk_ids": context_ids}
        payload["association_basis"] = association_basis(ctx, payload)
        payload["pack_revision"] = ctx.revision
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
        if EVIDENCE_QUESTION_RE.search(inp.question):
            out["status"] = "insufficient_evidence"
            out["conclusion"] = {"text": f"This asks whether a document is accepted as proof for the {label.lower()} "
                                         "criterion. Tender mode decides requirement values and exemptions, not "
                                         "evidence acceptance, so no verdict is given. Related passages are listed "
                                         "for manual review.", "statements": []}
            out["related_passages"] = self._related(ctx, context_ids)
            return out
        if tender is None and how == "association_pending":
            pending = [r for r in pending_requirements(ctx, inp.criterion) if r["chunk_id"] in allowed]
            return self._association_request(out, ctx, pending or pending_requirements(ctx, inp.criterion)[:3],
                                             label, others)
        if tender is None:
            if how == "ambiguous":
                out["status"] = "needs_input"
                out["required_input"] = [{"field": "tender_id", "question": "Which tender is this question about?",
                                          "options": others, "why": "The pack holds several tenders with the same "
                                          "number of documents and a requirement for this criterion."}]
                out["conclusion"] = {"text": "Specify the tender: the pack contains several equally likely tenders.",
                                     "statements": []}
            else:
                return self._absence(out, ctx, inp.criterion, label, None, context_ids)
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
                if link["relation"] not in REVISION_RELATIONS or src["chunk_id"] not in allowed:
                    continue
                if link["validation_state"] == "accepted":
                    mods.append((src, base["id"]))
                else:
                    warnings.append(f"Possible related provision not used ({link['reason']}): "
                                    f"{ctx.docs.get(src['document_id'], {}).get('display_name', 'document')}, "
                                    f"page {src['page_num']}. Review it.")
        self._partial_warnings(ctx, tender, out)
        pending_bases = [r for r in pending_requirements(ctx, inp.criterion, tender) if r["chunk_id"] in allowed]
        pending_mods = []
        for base in bases + pending_bases:
            for link in ctx.in_links[base["id"]]:
                src = ctx.rules[link["source_rule_id"]]
                if link["relation"] in REVISION_RELATIONS and link["data"].get("candidate_tender") == tender \
                        and src["chunk_id"] in allowed and src not in pending_mods:
                    pending_mods.append(src)
        if pending_bases or pending_mods:
            reference = (bases or pending_bases)[0]
            differ = [r for r in pending_bases if (r.get("value_inr"), r.get("value_display")) !=
                      (reference.get("value_inr"), reference.get("value_display"))]
            changes = [m for m in pending_mods if m["kind"] in ("exemption", "deletion")
                       or m.get("value_inr") != reference.get("value_inr")]
            if not bases or differ or changes:
                return self._association_request(out, ctx, bases[:1] + pending_bases + pending_mods, label,
                                                 sorted({tender} | {t for r in pending_bases + pending_mods
                                                                    for t in r["data"]["candidate_tenders"]}))
            warnings.append("Documents whose tender is not established state the same requirement; the answer does "
                            "not depend on them: " + ", ".join(sorted({ctx.docs.get(r["document_id"], {}).get(
                                "display_name", "document") for r in pending_bases + pending_mods})) + ".")
        if not bases:
            return self._absence(out, ctx, inp.criterion, label, tender, context_ids)
        unresolved = [r for r in rulings_on(ctx, bases, "unresolved_ruling_on") if r["chunk_id"] in allowed]
        if unresolved:
            return self._unresolved(out, ctx, bases[0], unresolved, label)
        def could_apply(mod):  # scope known from the rule index: lot, category, effective date
            if inp.lot and mod["lots"] and not _lot_covered(mod["lots"], inp.lot):
                return False
            if inp.category and mod["categories"] and category_match(inp.category, mod["categories"],
                                                                     ctx.lexicon) is False:
                return False
            eff = _effective(mod, ctx.docs)
            return not (inp.as_of and eff and inp.as_of.isoformat() < eff)

        unseen = [ctx.rules[link["source_rule_id"]] for base in bases for link in ctx.in_links[base["id"]]
                  if link["relation"] in REVISION_RELATIONS and link["validation_state"] == "accepted"
                  and ctx.rules[link["source_rule_id"]]["chunk_id"] not in allowed
                  and could_apply(ctx.rules[link["source_rule_id"]])]
        if unseen:  # never state a base rule as current while an accepted change to it was not retrieved
            return self._absence(out, ctx, inp.criterion, label, tender, context_ids, unseen_changes=unseen)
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
            # A provision in the base document itself takes effect with it, so its date never changes the outcome.
            base_docs = {b["document_id"] for b in bases}
            points = sorted({d for m in mod_rules if m["document_id"] not in base_docs and (d := _effective(m, ctx.docs))})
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
            if compliance and inp.bidder_value is None and any(
                    r.status == "supported" and r.outcome not in ("exempt", "not_required")
                    and r.rule.get("comparator") in ("min", "max") for r in results.values()):
                # a compliance question also needs the bidder's figure, whichever scenario applies
                requests.append({"field": "bidder_value", "question": f"What is the bidder's {label.lower()}?",
                                 "options": [], "why": "Needed to compare against the applicable requirement."})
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
        changed = [m for m in chosen.applied if m["kind"] == "modification"]
        kept = [c for c in rulings_on(ctx, [chosen.base], "confirms") if c["chunk_id"] in allowed
                and any(c["document_id"] == m["document_id"] for m in changed)]
        if kept:  # one response table both keeps the requirement and accepts a change to it
            return self._conflict(out, ctx, Evaluation(
                "conflicting_evidence", base=chosen.base, conflict=changed + kept,
                reason="the same document both keeps the requirement and accepts a change to it"), label)
        if compliance and inp.bidder_value is None and chosen.outcome not in ("exempt", "not_required") \
                and chosen.rule.get("comparator") in ("min", "max"):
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
            s["provenance"] = ch.get("provenance")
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
        what = (f"{label.lower()} of {base['value_display']}" if base.get("value_inr") is not None
                else f"a {base['value_display']}")
        statements.append({"text": f"Clause {base.get('clause') or '?'} of tender {tender} requires {what} for "
                                   f"{_lots_text(base['lots'])}.", "source_ids": [s_base]})
        rule_sid = s_base
        evidence_parts = []
        for mod in ev.applied:
            doc = ctx.docs.get(mod["document_id"], {})
            relation = next((l["relation"] for l in ctx.in_links[base["id"]] if l["source_rule_id"] == mod["id"]),
                            "amends")
            sid = self._source(ctx, chain, mod, "amendment", relation)
            rule_sid = sid
            eff = _effective(mod, ctx.docs)
            when_text = "effective " + _fmt_date(eff) if eff else "no effective date stated"
            scope = ", ".join(ctx.lexicon.label(c) for c in mod["categories"]) if mod["categories"] else "all bidders"
            if relation == "exempts":
                text_ = (f"{_doc_label(doc)} ({when_text}) exempts {scope} from the {label.lower()} criterion "
                         f"(clause {base.get('clause') or '?'}).")
            elif relation == "deletes":
                text_ = f"{_doc_label(doc)} ({when_text}) removes the {label.lower()} requirement of clause " \
                        f"{base.get('clause') or '?'}."
            else:
                text_ = (f"{_doc_label(doc)} ({when_text}) "
                         f"{'creates an exception to' if relation == 'exception_to' else 'amends'} "
                         f"clause {base.get('clause') or '?'}: {scope}, {_lots_text(mod['lots'])}, "
                         f"{mod['value_display']}.")
            accepted = mod["data"].get("accepted_by_issuer")
            if accepted:
                row = f" (Sr. No. {accepted['row_serial']})" if accepted.get("row_serial") else ""
                text_ = (f"{_doc_label(doc)}{row} answers '{accepted['response']}' to the bidder's statement "
                         f"\"{accepted['proposition']}\"; read as the issuer's ruling: " + text_)
            statements.append({"text": text_, "source_ids": [sid, s_base]})
            if mod["data"].get("evidence_text"):
                evidence_parts.append(mod["data"]["evidence_text"])
            cont = mod["data"].get("continuation")
            if cont and cont["chunk_id"] in allowed:
                cid = self._source(ctx, chain, {"document_id": mod["document_id"], "tender_id": mod["tender_id"]},
                                   "evidence_continuation", "continues_on_next_page", chunk_id=cont["chunk_id"],
                                   quote=cont["quote"], quote_start=cont["quote_start"], quote_end=cont["quote_end"])
                statements[-1]["source_ids"].append(cid)
                value_start = cont["quote"].find(": ") + 2 if ": " in cont["quote"][:95] else 0
                evidence_parts.append(cont["quote"][value_start:])
            evidence = (mod["data"] or {}).get("effective_evidence")
            if evidence and mod["data"].get("effective_source") == "document" and evidence["chunk_id"] in allowed:
                ed = self._source(ctx, chain, {"document_id": mod["document_id"], "tender_id": mod["tender_id"]},
                                  "effective_date", chunk_id=evidence["chunk_id"], quote=evidence["quote"],
                                  quote_start=evidence["quote_start"], quote_end=evidence["quote_end"])
                statements[-1]["source_ids"].append(ed)
            if not mod.get("effective_date") and eff:
                out["warnings"].append(f"{_doc_label(doc)} states no effective date; it is treated as effective "
                                       f"from its issue date ({_fmt_date(eff)}).")
        for ref in rulings_on(ctx, ev.applied, "references"):  # 'As per Sl. No. N' rows repeating that ruling
            if ref["chunk_id"] not in allowed:
                continue
            row = f" (Sr. No. {ref['data']['row_serial']})" if ref["data"].get("row_serial") else ""
            sid = self._source(ctx, chain, ref, "repeated_ruling", "references")
            statements.append({"text": f"{_doc_label(ctx.docs.get(ref['document_id'], {}))}{row} answers a similar "
                                       f"request with '{ref['data'].get('response')}', the same ruling.",
                               "source_ids": [sid, rule_sid]})
        if not ev.applied and ev.outcome not in ("exempt", "not_required"):
            for conf in rulings_on(ctx, [base], "confirms"):  # requests to change it that the issuer declined
                if conf["chunk_id"] not in allowed:
                    continue
                ids = [self._source(ctx, chain, conf, "issuer_confirmation", "confirms")]
                via = conf["data"].get("via_rows") or []
                if via and conf["data"].get("resolved_chunk_id") in allowed:
                    ids.append(self._row_source(ctx, chain, conf))
                row = f" (Sr. No. {conf['data']['row_serial']})" if conf["data"].get("row_serial") else ""
                through = f", through Sr. No. {' → '.join(map(str, via))}" if via else ""
                statements.append({"text": f"{_doc_label(ctx.docs.get(conf['document_id'], {}))}{row} answers a "
                                           f"bidder request on this requirement with '{conf['data'].get('response')}'"
                                           f"{through}: the requirement is kept.",
                                   "source_ids": [i for i in ids if i] + [s_base]})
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
        doc_names = ", ".join(_doc_label(ctx.docs.get(m["document_id"], {})) for m in ev.applied)
        if ev.outcome == "exempt":
            evidence = " ".join(" ".join(evidence_parts).split())
            text = (f"Exempt, for the {label.lower()} criterion only. Under tender {tender}, {doc_names} exempts "
                    f"{', '.join(ctx.lexicon.label(c) for c in rule['categories'])} from this criterion, so no "
                    f"{label.lower()} threshold applies to {who} {when}."
                    + (f" Evidence the document asks for: \"{evidence}\"" if evidence else
                       " The documents do not state what evidence proves the category.")
                    + (f" Instead of the deposit, the document requires a {rule['data']['substitute']}."
                       if rule["data"].get("substitute") else ""))
        elif ev.outcome == "not_required" and rule.get("comparator") == "substitute":
            condition = rule["data"].get("conditions")
            text = (f"Not required as a deposit. Under tender {tender}, clause {rule.get('clause') or '?'} of "
                    f"{_doc_label(ctx.docs.get(rule['document_id'], {}))} requires a "
                    f"{rule['data'].get('substitute')} in lieu of the {label.lower()}, for {who} {when}."
                    + (f" The document states a condition: \"{condition}\"." if condition else ""))
        elif ev.outcome == "not_required":
            text = (f"Not required. Under tender {tender}, the {label.lower()} requirement of clause "
                    f"{base.get('clause') or '?'} was removed by {doc_names}; it no longer applies {when}.")
        elif ev.outcome in ("meets", "does_not_meet"):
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
        shown = {"exempt": "exempt", "not_required": "not required"}.get(ev.outcome, rule.get("value_display"))
        out["conclusion"] = {"text": text, "outcome": ev.outcome or "requirement", "statements": statements,
                             "applicable_rule": {"value_display": shown,
                                                 "value_inr": None if ev.outcome in ("exempt", "not_required")
                                                 else rule.get("value_inr"),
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
        parts = [f"{_doc_label(ctx.docs.get(r['document_id'], {}))} "
                 + (f"says {r['value_display']}" if r["kind"] != "confirmation" else
                    f"answers a request on it with '{r['data'].get('response')}' (requirement kept)")
                 for r in ev.conflict]
        why = (f"The documents do not establish which one prevails: {ev.reason}." if ev.reason and "same document" in
               ev.reason else "The documents do not establish which one prevails (no supersession clause and no "
                              "later-numbered, later-dated revision).")
        out["status"] = "conflicting_evidence"
        out["conclusion"] = {"text": f"Unresolved conflict for the {label.lower()} requirement: " + "; ".join(parts)
                                     + f". {why} Review both excerpts.",
                             "statements": [{"text": p, "source_ids": [sid]} for p, sid in zip(parts, sids)]}
        return self._finalize_chain(ctx, out, chain)

    def _absence(self, out, ctx: PackContext, criterion: str, label: str, tender: str | None, context_ids: list[int],
                 unseen_changes: list[dict] | None = None):
        """No requirement in the evidence: name the actual blocker instead of claiming the documents lack one.

        Kinds, checked in this order: awaiting_association (a requirement sits in a document whose tender is not
        established), not_retrieved (the pack has the requirement but the retrieved evidence does not), not_interpreted
        (a passage mentions the criterion but no rule could be read from it), unreadable (pages without a text layer
        were not searched), confirmed_absence (none of these: no readable passage of the pack mentions it)."""
        pending = pending_requirements(ctx, criterion, tender)
        if pending:
            return self._association_request(out, ctx, pending[:3], label, sorted(
                {t for r in pending for t in r["data"]["candidate_tenders"]}))
        allowed = set(context_ids)
        relevant = {d for d, doc in ctx.docs.items() if tender is None or doc.get("tender_id") in (tender, None)}
        page = {c["chunk_id"]: c for c in ctx.corpus}

        def where(chunk_id, why):
            c = page.get(chunk_id) or {}
            return {"chunk_id": chunk_id, "filename": c.get("display_name"), "page": c.get("page_num"), "why": why,
                    "text": (c.get("content") or "")[:400], "source_url": f"/v1/packs/{ctx.pack_id}/sources/{chunk_id}",
                    "page_url": f"/v1/packs/{ctx.pack_id}/documents/{c.get('document_id')}/file#page={c.get('page_num')}"}

        existing = [r for r in ctx.rules.values() if r["kind"] == "requirement" and r.get("criterion") == criterion
                    and r.get("tender_id") and (tender is None or r["tender_id"] == tender)]
        with_rule = {r["chunk_id"] for r in ctx.rules.values() if r.get("criterion") == criterion}
        searched = [c for c in ctx.corpus if c["document_id"] in relevant]
        related = RELATED_TERMS.get(criterion)
        mentions = [(c, "uses the criterion's terms" if any(f[0] == criterion for f in find_criteria(c["content"]))
                     else "uses related wording") for c in searched if c["chunk_id"] not in with_rule
                    and (any(f[0] == criterion for f in find_criteria(c["content"]))
                         or (related and related.search(c["content"])))]
        table_warnings = sorted({doc["display_name"] for d, doc in ctx.docs.items() if d in relevant
                                 and any("table" in w and "ambiguous" in w for w in doc.get("warnings") or [])})
        unreadable = [(doc["display_name"], doc["unreadable_pages"]) for d, doc in ctx.docs.items()
                      if d in relevant and doc.get("unreadable_pages")]
        subject = f"{label.lower()} requirement" + (f" for tender {tender}" if tender else "")
        orphans = [r for r in ctx.rules.values() if r["kind"] == "requirement" and r.get("criterion") == criterion
                   and not r.get("tender_id") and not r["data"].get("candidate_tenders")]
        if unseen_changes:
            kind, pages = "not_retrieved", [where(r["chunk_id"], "changes the requirement") for r in unseen_changes[:3]]
            text = (f"No answer for the {subject}: the retrieved evidence holds the requirement, but the pack also "
                    "holds an accepted change to it that was not retrieved (pages listed). Stating the requirement "
                    "without that change could be wrong, so no answer is given.")
        elif orphans and not (existing and any(r["chunk_id"] in allowed for r in existing)):
            kind, pages = "unassociated", [where(r["chunk_id"], "holds a requirement in a document with no tender")
                                           for r in orphans[:3]]
            text = (f"No {subject} can be given: the pages listed hold a {label.lower()} requirement, but their "
                    "document is associated with no tender (no identifier, or every candidate was rejected in "
                    "review). Associate the document to use it. This is not a finding that the documents lack it.")
        elif existing and not any(r["chunk_id"] in allowed for r in existing):
            kind, pages = "not_retrieved", [where(r["chunk_id"], "holds the requirement") for r in existing[:3]]
            text = (f"No supporting passage was retrieved for the {subject}, but the pack holds one (see the pages "
                    "listed). No answer is given from evidence that was not retrieved.")
        elif mentions:
            kind, pages = "not_interpreted", [where(c["chunk_id"], why) for c, why in mentions[:5]]
            text = (f"No {subject} could be read from the documents, but the pages listed use its terms or related "
                    "wording. The documents may address it in a form this version does not interpret; check those "
                    "pages. This is not a finding that the documents lack it.")
        elif unreadable:
            kind, pages = "unreadable", []
            text = (f"No {subject} was found in the readable text, but these pages have no text layer and were not "
                    "searched: " + "; ".join(f"{n} pages {', '.join(map(str, p))}" for n, p in unreadable) + ".")
        else:
            n = len(relevant)
            kind, pages = "confirmed_absence", []
            text = (f"No {subject} was found: no stored passage of the {n} document{'s' if n != 1 else ''} searched "
                    f"uses the {label.lower()} terms or the related wording this version matches, and every page of "
                    "them has a text layer. This is a lexical check of the extracted text, not a reading of each page."
                    + (" Tables in " + ", ".join(table_warnings) + " were flagged as ambiguous during extraction; "
                       "review them before relying on this." if table_warnings else ""))
        out["status"] = "insufficient_evidence"
        out["review_required"] = kind != "confirmed_absence" or bool(table_warnings)
        out["absence"] = {
            "kind": kind, "pages": pages,
            "searched_documents": sorted(ctx.docs[d]["display_name"] for d in relevant),
            # How coverage was established, so the claim can be checked: what was searched and with what.
            "coverage": {"method": "lexical match over every stored passage of the searched documents (documents "
                                   "of this tender and documents with no tender); not semantic",
                         "terms": sorted(alias for alias, ck in _CRIT_ALIASES if ck == criterion),
                         "related_wording": related.pattern if related else None,
                         "passages_searched": len(searched),
                         "pages_without_text_layer": sum(len(p) for _, p in unreadable),
                         "documents_with_ambiguous_tables": table_warnings},
            # The listed pages come from the pack's rule/link index or this scan, not from the retrieved evidence;
            # they are not citations and no verdict is drawn from them.
            "pages_provenance": "pack rule and link index or pack-wide text scan; not retrieved evidence, not citations"}
        out["conclusion"] = {"text": text, "statements": []}
        out["related_passages"] = self._related(ctx, context_ids)
        return out

    def _unresolved(self, out, ctx, base, rulings, label):
        """An issuer response on this requirement cannot be read with certainty: show it, give no verdict."""
        chain: list = []
        s_base = self._source(ctx, chain, base, "base_rule")
        statements = [{"text": f"The base requirement is {base['value_display']}.", "source_ids": [s_base]}]
        for r in rulings:
            row = f" (Sr. No. {r['data']['row_serial']})" if r["data"].get("row_serial") else ""
            sid = self._source(ctx, chain, r, "unresolved_ruling", "unresolved_ruling_on")
            statements.append({"text": f"{_doc_label(ctx.docs.get(r['document_id'], {}))}{row} answers a bidder "
                                       f"query on this requirement with '{r['data'].get('response')}', but "
                                       f"{r['data'].get('reason')}.", "source_ids": [sid, s_base]})
        out["status"] = "insufficient_evidence"
        out["review_required"] = True
        out["conclusion"] = {"text": f"Not decided. An issuer response on the {label.lower()} requirement cannot be "
                                     "read with certainty, so the evidence is shown for review instead of a verdict. "
                                     + " ".join(s["text"] for s in statements), "statements": statements}
        return self._finalize_chain(ctx, out, chain)

    def _association_request(self, out, ctx, involved: list[dict], label: str, options: list[str]):
        """The rule depends on documents whose tender is not established: show them and ask a reviewer."""
        chain: list = []
        docs: dict[str, dict] = {}
        for r in involved:
            pending = bool(r["data"].get("candidate_tenders"))
            role = ("base_rule" if r["kind"] == "requirement" else "amendment") + ("_tender_unconfirmed" if pending else "")
            self._source(ctx, chain, r, role)
            if pending:
                docs[r["document_id"]] = ctx.docs.get(r["document_id"], {})
        listed = []
        for doc_id, doc in docs.items():
            assoc = (doc.get("meta") or {}).get("association") or {}
            evidence = [e for c in assoc.get("candidates", []) for e in c["evidence"]][:4]
            listed.append({"document_id": doc_id, "display_name": doc.get("display_name"), "status": assoc.get("status"),
                           "candidates": assoc.get("conflicts") or [c["tender_id"] for c in assoc.get("candidates", [])],
                           "evidence": evidence})
        sentences = []
        for item in listed:
            kinds = ", ".join(sorted({f"{e['type'].replace('_', ' ')} → {e['tender']}" for e in item["evidence"]}))
            sentences.append(f"{item['display_name']} could belong to {' or '.join(item['candidates']) or 'an unknown tender'}"
                             + (f" ({kinds})" if kinds else "") + ".")
        out["status"] = "needs_input"
        out["review_required"] = True
        out["required_input"] = [{"field": "document_association", "options": options, "documents": listed,
                                  "question": "Which tender does each listed document belong to? Confirm or reject it "
                                              "in the document associations list.",
                                  "why": f"The {label.lower()} rule depends on these documents, and their tender is not "
                                         "established automatically (conflicting or missing identifiers)."}]
        out["conclusion"] = {"text": f"Review needed before answering: the {label.lower()} rule depends on documents "
                                     "whose tender is not established automatically. " + " ".join(sentences),
                             "statements": []}
        return self._finalize_chain(ctx, out, chain)

    def _row_source(self, ctx, chain, rule) -> str | None:
        """Source for the row an 'As per Sl. No. N' response points to (its response cell)."""
        chunk_id = rule["data"].get("resolved_chunk_id")
        for existing in chain:
            if existing["chunk_id"] == chunk_id:
                return existing["source_id"]
        passage = self.store.pack_chunks(ctx.pack_id, [chunk_id]).get(chunk_id)
        if not passage:
            return None
        qs, qe = rule["data"]["resolved_quote_start"], rule["data"]["resolved_quote_end"]
        return self._source(ctx, chain, {"document_id": rule["document_id"], "tender_id": rule.get("tender_id")},
                            "referenced_row", "references", chunk_id=chunk_id, quote=passage["content"][qs:qe],
                            quote_start=qs, quote_end=qe)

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
