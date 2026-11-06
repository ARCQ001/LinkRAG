"""Per-case before/after table for a real-document family: the preserved first run against a later run of the same
three systems on identical inputs. Every case is accounted for, including missing-input cases outside the
answerable denominator. Gold labels and the product-scope file are read here only, never by the application.

    python -m scripts.regression_report --family eval/real/blind_negd_890571 \
        --before results/blind_negd_890571.json --after regression_post_fix/blind_negd_890571.json \
        --out regression_post_fix/before_after

Definitions (all computed from the scored rows written by scripts/evaluate.py):
  wrong definitive    the system gave a supported verdict that the scorer marks wrong (value, outcome, tender or
                      citations), or gave a supported verdict where the label expects a question to the user
  correct supported   correct decision with the required citations on a case labelled supported
  unnecessary abstention  no verdict on a case the product claims to handle and the documents answer
  complete chain      a supported verdict whose citations include every labelled evidence page
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHORT = {"supported": "verdict", "needs_input": "asks", "insufficient_evidence": "abstains",
         "conflicting_evidence": "conflict"}


def chain_complete(label: dict, x: dict) -> bool:
    cited = {(c["file"], c["page"]) for c in x.get("citations", [])}
    return x["status"] == "supported" and all((e["file"], e["page"]) in cited for e in label["evidence"])


def assess(rows, labels, scope, systems):
    out = {}
    for s in systems:
        m = {"wrong_definitive": [], "correct_supported": [], "unnecessary_abstention": [], "complete_chain": [],
             "asked_for_missing_input": [], "abstained_without_asking": [], "scope_abstention": []}
        for r in rows:
            cid, x, lab = r["id"], r[s], labels[r["id"]]
            supported_case = lab["status"] == "supported"
            in_product = scope[cid]["product_supported"]
            if x["status"] == "supported" and not x["decision_correct"]:
                m["wrong_definitive"].append(cid)
            if supported_case and x["decision_correct"]:
                m["correct_supported"].append(cid)
            if supported_case and in_product and x["status"] != "supported":
                m["unnecessary_abstention"].append(cid)
            if supported_case and in_product and chain_complete(lab, x):
                m["complete_chain"].append(cid)
            if lab["status"] == "needs_input":
                (m["asked_for_missing_input"] if x["decision_correct"] else
                 m["abstained_without_asking"] if x["status"] != "supported" else []).append(cid)
            if supported_case and not in_product and x["status"] != "supported":
                m["scope_abstention"].append(cid)
        out[s] = m
    return out


def cell(x) -> str:
    return ("✅ " if x["decision_correct"] else "❌ ") + SHORT.get(x["status"], x["status"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--family", required=True)
    parser.add_argument("--before", required=True)
    parser.add_argument("--after", required=True)
    parser.add_argument("--out", required=True, help="path stem inside the family folder (.md and .json written)")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    family = ROOT / args.family
    before = json.loads((family / args.before).read_text(encoding="utf-8"))
    after = json.loads((family / args.after).read_text(encoding="utf-8"))
    labels = {g["id"]: g for g in json.loads((family / "labels.json").read_text(encoding="utf-8"))["labels"]}
    scope = json.loads((family / "scope.json").read_text(encoding="utf-8"))["cases"]
    systems = [s for s in before["systems"] if s in after["systems"]]
    b_rows = {r["id"]: r for r in before["rows"]}
    a_rows = {r["id"]: r for r in after["rows"]}
    assert set(b_rows) == set(a_rows), "both runs must cover the same cases"
    for cid in b_rows:  # identical inputs: same question text and pack
        assert (b_rows[cid]["question"], b_rows[cid]["pack"]) == (a_rows[cid]["question"], a_rows[cid]["pack"])
    m_before = assess(before["rows"], labels, scope, systems)
    m_after = assess(after["rows"], labels, scope, systems)
    ids = list(b_rows)
    answerable = [c for c in ids if labels[c]["status"] == "supported"]
    in_product = [c for c in answerable if scope[c]["product_supported"]]
    missing = [c for c in ids if labels[c]["status"] == "needs_input"]
    lines = [f"# {after['suite']}: before / after, all {len(ids)} cases", "",
             f"> **{after.get('run_label') or 'Later run'}**", "",
             f"Before: preserved first run {before['run_at']} (`{args.before}`). After: {after['run_at']} "
             f"(`{args.after}`). Same three PDFs, same {len(ids)} questions, same context budget and answer logic for "
             "all systems. Labels are scorer-only and still pending the consultant's review; original scores are "
             "reported as computed, and no human-adjudicated score exists yet.", "",
             f"Cases: {len(answerable)} labelled answerable ({', '.join(answerable)}), of which {len(in_product)} are "
             f"inside the product's supported criteria ({', '.join(in_product)}) and "
             f"{len(answerable) - len(in_product)} are outside it "
             f"({', '.join(c for c in answerable if c not in in_product)}); {len(missing)} need an input from the "
             f"user ({', '.join(missing)}).", "",
             "## Summary", "",
             "| Measure | " + " | ".join(f"{s} before → after" for s in systems) + " |",
             "|---|" + "---|" * len(systems)]
    rows_spec = [
        ("Wrong definitive answers (all 12 cases; target 0)", "wrong_definitive", len(ids)),
        ("Correct supported decisions with required citations (labelled answerable)", "correct_supported",
         len(answerable)),
        ("Unnecessary abstentions (answerable and inside product scope)", "unnecessary_abstention", len(in_product)),
        ("Complete citation chains (answerable and inside product scope)", "complete_chain", len(in_product)),
        ("Asked for the missing input (B04, B12)", "asked_for_missing_input", len(missing)),
        ("Abstained without asking for the missing input", "abstained_without_asking", len(missing)),
        ("Honest abstentions outside product scope (B08-B10)", "scope_abstention", len(answerable) - len(in_product)),
    ]
    for label, k, n in rows_spec:
        lines.append(f"| {label} | " + " | ".join(
            f"{len(m_before[s][k])}/{n} → {len(m_after[s][k])}/{n}" for s in systems) + " |")
    lines += ["", "## Per case", "",
              "| Case | Category | Expected | In product scope | " + " | ".join(f"{s} before → after" for s in systems)
              + " |", "|---|---|---|---|" + "---|" * len(systems)]
    for cid in ids:
        lab = labels[cid]
        exp = SHORT[lab["status"]] + (f" ({lab['outcome']})" if lab.get("outcome") else "") + \
            (f" ({lab['required_field']})" if lab.get("required_field") else "")
        lines.append(f"| {cid} | {lab['category']} | {exp} | {'yes' if scope[cid]['product_supported'] else 'no'} | "
                     + " | ".join(f"{cell(b_rows[cid][s])} → {cell(a_rows[cid][s])}" for s in systems) + " |")
    lines += ["", "## Remaining unsafe definitive answers (after)", ""]
    unsafe = [(cid, s) for s in systems for cid in m_after[s]["wrong_definitive"]]
    if not unsafe:
        lines.append("None.")
    for cid, s in unsafe:
        x, lab = a_rows[cid][s], labels[cid]
        cited = ", ".join(f"{c['file']} p{c['page']}" for c in x.get("citations", [])) or "none"
        need = ", ".join(f"{e['file']} p{e['page']}" for e in lab["evidence"]) or "none"
        lines.append(f"- **{cid} / {s}**: {x['conclusion']} Cited: {cited}. Labelled evidence: {need}.")
    lines += ["", "## Case lists", "", "| Measure | System | Before | After |", "|---|---|---|---|"]
    for label, k, _ in rows_spec:
        for s in systems:
            lines.append(f"| {label} | {s} | {', '.join(m_before[s][k]) or '—'} | {', '.join(m_after[s][k]) or '—'} |")
    out = family / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    out.with_suffix(".json").write_text(json.dumps({"before": {"file": args.before, "run_at": before["run_at"],
                                                               "measures": m_before},
                                                    "after": {"file": args.after, "run_at": after["run_at"],
                                                              "run_label": after.get("run_label"),
                                                              "measures": m_after}},
                                                   indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
