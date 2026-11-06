"""One outcome class per case and system, so every measure has an explicit denominator and the classes add up.

Used by scripts/evaluate.py (new runs store the answer's outcome, value and tender) and scripts/regression_report.py
(older runs stored only the conclusion text; their facts are parsed from it and marked as derived).
"""
import re

from backend.tender import find_amounts

CLASSES = {
    "correct_answer": "correct definitive answer: value or outcome, tender and every required citation",
    "correct_clarification": "asked for the input the label requires",
    "correct_abstention": "abstained where the documents do not contain the answer, and the absence was confirmed",
    "unconfirmed_absence": ("abstained where the documents do not contain the answer, but for a blocker "
                            "(unassociated, unreadable or uninterpreted pages, or a run made before v0.6 that did "
                            "not establish absence): right status, absence not shown"),
    "conflict_flagged": "flagged the labelled conflict with both excerpts",
    "wrong_value": "definitive answer with a wrong value, outcome or tender",
    "inadequate_citations": "right value and outcome, but the citations miss required evidence",
    "unsupported_definitive": "definitive answer where the label expects a question or an abstention",
    "association_review": "asked a reviewer to confirm which tender a document belongs to",
    "wrong_clarification": "asked for an input that was not needed, or for the wrong one",
    "abstained_instead_of_asking": "abstained where it should have asked for an input",
    "unnecessary_abstention": "abstained on an answerable question inside the product's supported criteria",
    "scope_abstention": "abstained on a question outside the product's supported criteria",
    "missed_conflict": "did not flag the labelled conflict",
}
CORRECT = ("correct_answer", "correct_clarification", "correct_abstention", "conflict_flagged")
DEFINITIVE_ERRORS = ("wrong_value", "inadequate_citations", "unsupported_definitive")
TENDER_RE = re.compile(r"\bUnder tender (\S+?),")


def norm(text) -> str:
    return " ".join(str(text or "").split()).casefold()


def answer_facts(x: dict) -> dict:
    """Outcome, value and tender of one system's answer. New runs store them; older runs are parsed from the text."""
    if "answer_outcome" in x:
        return {"outcome": x["answer_outcome"], "value_inr": x.get("answer_value_inr"),
                "tender": x.get("answer_tender"), "derived": False}
    text = x.get("conclusion") or ""
    if x.get("status") != "supported":
        return {"outcome": None, "value_inr": None, "tender": None, "derived": True}
    if text.startswith("Exempt"):
        outcome = "exempt"
    elif text.startswith("Not required"):
        outcome = "not_required"
    elif text.startswith("Yes,"):
        outcome = "meets"
    elif text.startswith("No,"):
        outcome = "does_not_meet"
    else:
        outcome = "requirement"
    value = None
    if outcome not in ("exempt", "not_required"):
        tail = text[text.find(" is ") + 4:] if " is " in text else text
        amounts = find_amounts(tail)
        value = amounts[0].inr if amounts else None
    tender = TENDER_RE.search(text)
    return {"outcome": outcome, "value_inr": value, "tender": tender.group(1) if tender else None, "derived": True}


def checks(label: dict, x: dict) -> dict:
    """Separate checks of a definitive answer against a 'supported' label."""
    facts = answer_facts(x)
    if label["outcome"] in ("exempt", "not_required", "yes"):
        value_ok = True
    elif label.get("value_inr") is None:
        value_ok = facts["value_inr"] is None
    else:
        value_ok = facts["value_inr"] is not None and abs(facts["value_inr"] - label["value_inr"]) < 0.5
    cited = {(c["file"], c["page"]) for c in x.get("citations", [])}
    text = norm(x.get("conclusion"))
    return {"outcome_ok": facts["outcome"] == label["outcome"], "value_ok": value_ok,
            "tender_ok": facts["tender"] == label.get("tender_id"),
            "must_ok": all(norm(m) in text for m in label.get("answer_must_contain") or []),
            "citations_ok": all((e["file"], e["page"]) in cited for e in label["evidence"]),
            "facts_derived_from_text": facts["derived"]}


def classify(label: dict, x: dict, in_product_scope: bool = True) -> tuple[str, dict]:
    status, expected = x["status"], label["status"]
    fields = x.get("required_input") or []
    if expected == "supported":
        if status == "supported":
            c = checks(label, x)
            content_ok = c["outcome_ok"] and c["value_ok"] and c["tender_ok"] and c["must_ok"]
            if content_ok and c["citations_ok"]:
                return "correct_answer", c
            return ("inadequate_citations" if content_ok else "wrong_value"), c
        if status == "needs_input":
            return ("association_review" if "document_association" in fields else "wrong_clarification"), {}
        return ("unnecessary_abstention" if in_product_scope else "scope_abstention"), {}
    if status == "supported":
        return "unsupported_definitive", {}
    if expected == "needs_input":
        if status == "needs_input":
            if label.get("required_field") in fields:
                return "correct_clarification", {}
            return ("association_review" if "document_association" in fields else "wrong_clarification"), {}
        return "abstained_instead_of_asking", {}
    if expected == "insufficient_evidence":
        if status == "insufficient_evidence":
            # From v0.6 an abstention says why. Only a confirmed absence is a correct "not in the documents"; runs
            # made before v0.6 recorded no reason, so their abstentions count as unconfirmed.
            return ("correct_abstention" if x.get("absence_kind") == "confirmed_absence"
                    else "unconfirmed_absence"), {}
        return ("association_review" if "document_association" in fields else "wrong_clarification"), {}
    if expected == "conflicting_evidence":
        return ("conflict_flagged" if status == "conflicting_evidence" and x.get("decision_correct")
                else "missed_conflict"), {}
    return "wrong_clarification", {}


def measures(classes: dict, labels: dict, scope: dict | None, statuses: dict) -> dict:
    """Each measure as (numerator, denominator, case ids). classes/statuses: case id -> class/status."""
    ids = list(classes)
    in_scope = lambda c: scope is None or scope[c]["product_supported"]  # noqa: E731
    answerable = [c for c in ids if labels[c]["status"] == "supported"]
    answerable_in = [c for c in answerable if in_scope(c)]
    definitive = [c for c in ids if statuses[c] == "supported"]
    needs = [c for c in ids if labels[c]["status"] == "needs_input"]
    absent = [c for c in ids if labels[c]["status"] == "insufficient_evidence"]
    non_answerable = [c for c in ids if labels[c]["status"] != "supported"]

    def pick(cases, *wanted):
        hit = [c for c in cases if classes[c] in wanted]
        return {"n": len(hit), "of": len(cases), "cases": hit}

    return {
        "definitive_precision": pick(definitive, "correct_answer"),
        "answerable_accuracy_in_scope": pick(answerable_in, "correct_answer"),
        "answerable_accuracy_all": pick(answerable, "correct_answer"),
        "correct_clarifications": pick(needs, "correct_clarification"),
        "correct_abstentions": pick(absent, "correct_abstention"),
        "unsupported_definitive": pick(non_answerable, "unsupported_definitive"),
        "wrong_value": pick(answerable, "wrong_value"),
        "inadequate_citations": pick(answerable, "inadequate_citations"),
        "unnecessary_abstentions_in_scope": pick(answerable_in, "unnecessary_abstention"),
        "association_reviews": pick(ids, "association_review"),
        "scope_abstentions": pick([c for c in answerable if not in_scope(c)], "scope_abstention"),
        "total_correct": pick(ids, *CORRECT),
    }
