"""Import a consultant's filled reviewer CSVs, validate them, and score the systems against the HUMAN answers.

    python -m scripts.review_import --kit eval/real/blind_negd_890571/review \
        --results eval/real/blind_negd_890571/results/blind_negd_890571.json \
        --key eval/real/blind_negd_890571/results/blind_negd_890571_reviewer_key.json

Writes `human_adjudicated.json` and `.md` into the kit folder. These scores are reported separately; the original,
agent-labelled scores are never changed. Nothing is scored until every required field is filled.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend.tender import find_amounts  # noqa: E402

ANSWERABLE = {"yes", "partly", "no"}
ANSWER_TYPES = {"threshold_applies", "meets", "does_not_meet", "exempt", "not_required", "must_ask",
                "not_in_documents", "other"}
SUPPORT = {"yes", "partly", "no", "na"}
AGREE = {"yes", "partly", "no"}


def _col(row: dict, prefix: str) -> str:
    """Columns carry their allowed values in the header, e.g. 'citations_support_decision (yes/partly/no/na)'."""
    for name, value in row.items():
        if name and name.split(" (")[0] == prefix:
            return (value or "").strip()
    return ""


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def validate(kit: Path, case_ids: list[str], slots: list[str]) -> tuple[dict, list[str]]:
    """Returns the parsed verdicts and a list of problems (missing, duplicate or invalid entries)."""
    problems = []
    a_rows, b_rows, c_rows = (read_csv(kit / n) for n in
                              ("part_A_determine.csv", "part_B_citations.csv", "part_C_draft.csv"))
    parsed = {"A": {}, "B": {}, "C": {}}
    for part, rows, keyf in (("A", a_rows, lambda r: r["case_id"]), ("C", c_rows, lambda r: r["case_id"]),
                             ("B", b_rows, lambda r: (r["case_id"], r["output_slot"]))):
        seen = {}
        for r in rows:
            k = keyf(r)
            if k in seen:
                problems.append(f"Part {part}: duplicate row {k}")
            seen[k] = r
        expected = [(c, s) for c in case_ids for s in slots] if part == "B" else case_ids
        for k in expected:
            if k not in seen:
                problems.append(f"Part {part}: missing row {k}")
        extra = set(seen) - set(expected)
        if extra:
            problems.append(f"Part {part}: unexpected rows {sorted(extra)}")
        parsed[part] = seen
    for cid, r in parsed["A"].items():
        ans, typ = _col(r, "answerable_from_documents").lower(), _col(r, "answer_type").lower()
        if ans not in ANSWERABLE:
            problems.append(f"Part A {cid}: answerable_from_documents must be one of {sorted(ANSWERABLE)}")
        if typ not in ANSWER_TYPES:
            problems.append(f"Part A {cid}: answer_type must be one of {sorted(ANSWER_TYPES)}")
        if ans in ("yes", "partly") and not _col(r, "physical_pages"):
            problems.append(f"Part A {cid}: physical_pages is required when the documents answer the question")
    for k, r in parsed["B"].items():
        if _col(r, "citations_support_decision").lower() not in SUPPORT:
            problems.append(f"Part B {k[0]} {k[1]}: citations_support_decision must be one of {sorted(SUPPORT)}")
    for cid, r in parsed["C"].items():
        if _col(r, "agrees_with_your_part_A").lower() not in AGREE:
            problems.append(f"Part C {cid}: agrees_with_your_part_A must be one of {sorted(AGREE)}")
    return parsed, problems


def system_decision(x: dict) -> tuple[str, float | None]:
    """Map one system output onto the reviewer's answer types."""
    if x["status"] == "needs_input":
        return "must_ask", None
    if x["status"] != "supported":
        return "abstained", None
    conclusion = (x.get("conclusion") or "")
    text = conclusion.casefold()
    if text.startswith("exempt"):
        return "exempt", None
    if text.startswith("not required"):
        return "not_required", None
    if text.startswith("yes,"):
        kind = "meets"
    elif text.startswith("no,"):
        kind = "does_not_meet"
    else:
        kind = "threshold_applies"
    amounts = find_amounts(conclusion.split(" is ")[-1] if kind == "threshold_applies" else conclusion)
    return kind, (amounts[0].inr if amounts else None)


def score(parsed: dict, results: dict, key: dict) -> dict:
    rows = {r["id"]: r for r in results["rows"]}
    systems = results["systems"]
    out = {s: {"correct": 0, "wrong_definitive": 0, "abstained_when_answerable": 0, "cases": 0,
               "citations": {"yes": 0, "partly": 0, "no": 0, "na": 0}} for s in systems}
    per_case = {}
    for cid, a in parsed["A"].items():
        human_type = _col(a, "answer_type").lower()
        human_value = find_amounts(_col(a, "value"))
        human_value = human_value[0].inr if human_value else None
        answerable = _col(a, "answerable_from_documents").lower()
        per_case[cid] = {"human": {"answerable": answerable, "type": human_type, "value_inr": human_value}}
        for s in systems:
            kind, value = system_decision(rows[cid][s])
            ok = kind == human_type and (human_value is None or value is None or abs(value - human_value) < 0.5)
            out[s]["cases"] += 1
            out[s]["correct"] += ok
            out[s]["wrong_definitive"] += (kind not in ("abstained", "must_ask") and not ok)
            out[s]["abstained_when_answerable"] += (kind == "abstained" and answerable == "yes")
            per_case[cid][s] = {"decision": kind, "value_inr": value, "agrees_with_human": ok}
    for (cid, slot), r in parsed["B"].items():
        system = key[cid][slot]
        out[system]["citations"][_col(r, "citations_support_decision").lower()] += 1
    agree = {"yes": 0, "partly": 0, "no": 0}
    for r in parsed["C"].values():
        agree[_col(r, "agrees_with_your_part_A").lower()] += 1
    return {"systems": out, "per_case": per_case, "draft_agreement": agree}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--kit", required=True)
    parser.add_argument("--results", required=True)
    parser.add_argument("--key", required=True)
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    kit = ROOT / args.kit
    results = json.loads((ROOT / args.results).read_text(encoding="utf-8"))
    key = json.loads((ROOT / args.key).read_text(encoding="utf-8"))["mapping"]
    case_ids = [r["id"] for r in results["rows"]]
    slots = sorted({s for m in key.values() for s in m})
    parsed, problems = validate(kit, case_ids, slots)
    if problems:
        print("Not scored: the worksheet is incomplete or invalid.")
        print("\n".join(f"- {p}" for p in problems[:40]))
        raise SystemExit(1)
    result = score(parsed, results, key)
    (kit / "human_adjudicated.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    lines = ["# Human-adjudicated scores (separate from the original agent-labelled scores)", "",
             "| System | Agrees with consultant | Wrong definitive | Abstained on a document-answerable case | "
             "Citations support (yes / partly / no / n/a) |", "|---|---|---|---|---|"]
    for s, m in result["systems"].items():
        c = m["citations"]
        lines.append(f"| {s} | {m['correct']}/{m['cases']} | {m['wrong_definitive']} | {m['abstained_when_answerable']} | "
                     f"{c['yes']} / {c['partly']} / {c['no']} / {c['na']} |")
    d = result["draft_agreement"]
    lines += ["", f"Coding agent's drafts vs the consultant: {d['yes']} agree, {d['partly']} partly, {d['no']} disagree."]
    (kit / "human_adjudicated.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
