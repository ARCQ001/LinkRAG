"""Per-case report for a real-document family: one run, or a preserved run against a later run of the same three
systems on identical inputs. Every case is counted exactly once per system (scripts/outcomes.py), so the outcome
classes add up to the number of cases and every measure states its own denominator. Gold labels and the
product-scope file are read here only, never by the application.

    python -m scripts.regression_report --family eval/real/blind_negd_890571 \
        --before results/blind_negd_890571.json --after regression_post_fix/blind_negd_890571.json \
        --out regression_post_fix/before_after
    python -m scripts.regression_report --family eval/real/fresh_negd_786826 --after results/fresh_negd_786826.json \
        --out results/per_case

Runs made before v0.5 stored only the conclusion text; their outcome, value and tender are parsed from it and the
report says so.
"""
import argparse
import json
import sys
from pathlib import Path

from scripts.evaluate import MEASURE_LABELS
from scripts.outcomes import CLASSES, CORRECT, DEFINITIVE_ERRORS, classify, measures

ROOT = Path(__file__).resolve().parent.parent
SHORT = {"supported": "verdict", "needs_input": "asks", "insufficient_evidence": "abstains",
         "conflicting_evidence": "conflict"}
MARK = {cls: ("✅" if cls in CORRECT else "⚠️" if cls in DEFINITIVE_ERRORS else "·") for cls in CLASSES}


def assess(run: dict, labels: dict, scope: dict, systems: list[str]) -> dict:
    out = {}
    for s in systems:
        classes, statuses, checks, derived = {}, {}, {}, False
        for r in run["rows"]:
            cls, chk = classify(labels[r["id"]], r[s], scope[r["id"]]["product_supported"])
            classes[r["id"]], statuses[r["id"]], checks[r["id"]] = cls, r[s]["status"], chk
            derived = derived or chk.get("facts_derived_from_text", False)
        out[s] = {"classes": classes, "checks": checks, "derived": derived,
                  "measures": measures(classes, labels, scope, statuses)}
    return out


def frac(m: dict) -> str:
    return f"{m['n']}/{m['of']}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--family", required=True)
    parser.add_argument("--before", default=None, help="omit for a family that has had a single run")
    parser.add_argument("--after", required=True)
    parser.add_argument("--out", required=True, help="path stem inside the family folder (.md and .json written)")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    family = ROOT / args.family
    after = json.loads((family / args.after).read_text(encoding="utf-8"))
    single = args.before is None
    before = after if single else json.loads((family / args.before).read_text(encoding="utf-8"))
    labels = {g["id"]: g for g in json.loads((family / "labels.json").read_text(encoding="utf-8"))["labels"]}
    scope = json.loads((family / "scope.json").read_text(encoding="utf-8"))["cases"]
    systems = [s for s in before["systems"] if s in after["systems"]]
    b_rows = {r["id"]: r for r in before["rows"]}
    a_rows = {r["id"]: r for r in after["rows"]}
    assert set(b_rows) == set(a_rows), "both runs must cover the same cases"
    for cid in b_rows:  # identical inputs: same question text and pack
        assert (b_rows[cid]["question"], b_rows[cid]["pack"]) == (a_rows[cid]["question"], a_rows[cid]["pack"])
    m_before, m_after = assess(before, labels, scope, systems), assess(after, labels, scope, systems)
    ids = list(b_rows)
    answerable = [c for c in ids if labels[c]["status"] == "supported"]
    in_product = [c for c in answerable if scope[c]["product_supported"]]
    outside = [c for c in answerable if c not in in_product]
    needs = [c for c in ids if labels[c]["status"] == "needs_input"]
    absent = [c for c in ids if labels[c]["status"] == "insufficient_evidence"]
    head = "{s}" if single else "{s} before → after"

    def pair(get) -> list[str]:
        return [get(m_after[s]) if single else f"{get(m_before[s])} → {get(m_after[s])}" for s in systems]

    lines = [f"# {after['suite']}: {'single run' if single else 'before / after'}, all {len(ids)} cases", "",
             f"> **{after.get('run_label') or 'Later run'}**", ""]
    if single:
        lines += [f"Run: {after['run_at']} (`{args.after}`). Labels are scorer-only and still pending the consultant's "
                  "review; scores are as computed, and no human-adjudicated score exists yet.", ""]
    else:
        lines += [f"Before: preserved first run {before['run_at']} (`{args.before}`). After: {after['run_at']} "
                  f"(`{args.after}`). Same documents, same {len(ids)} questions, same context budget and answer logic "
                  "for all systems. Labels are scorer-only and still pending the consultant's review; original scores "
                  "are as computed, and no human-adjudicated score exists yet.", ""]
    if any(m_before[s]["derived"] or m_after[s]["derived"] for s in systems):
        lines += ["Runs made before v0.5 stored only each answer's text: their outcome, value and tender are parsed "
                  "from it (`scripts/outcomes.py`, `answer_facts`). Citation checks use the stored file and page.", ""]
    lines += [f"Cases: {len(answerable)} labelled answerable ({', '.join(answerable)}): {len(in_product)} inside the "
              f"product's supported criteria ({', '.join(in_product)}), {len(outside)} outside it "
              f"({', '.join(outside) or 'none'}). {len(needs)} need an input from the user ({', '.join(needs) or 'none'}). "
              f"{len(absent)} are not answered by the documents ({', '.join(absent) or 'none'}).", "",
              "## Reconciled outcomes (each case counted once per system)", "",
              "| Outcome | " + " | ".join(head.format(s=s) for s in systems) + " |", "|---|" + "---|" * len(systems)]
    for cls, meaning in CLASSES.items():
        cells = pair(lambda m: str(sum(1 for v in m["classes"].values() if v == cls)))
        if any(c not in ("0", "0 → 0") for c in cells):
            lines.append(f"| {MARK[cls]} {cls}: {meaning} | " + " | ".join(cells) + " |")
    lines.append("| **total** | " + " | ".join(pair(lambda m: str(len(m["classes"])))) + " |")
    lines += ["", "## Measures, each with its own denominator", "",
              "| Measure | " + " | ".join(head.format(s=s) for s in systems) + " |", "|---|" + "---|" * len(systems)]
    for key, label in MEASURE_LABELS:
        lines.append(f"| {label} | " + " | ".join(pair(lambda m: frac(m["measures"][key]))) + " |")
    lines += ["", "## Per case", "",
              "| Case | Category | Expected | In product scope | " + " | ".join(head.format(s=s) for s in systems)
              + " |", "|---|---|---|---|" + "---|" * len(systems)]
    for cid in ids:
        lab = labels[cid]
        exp = SHORT[lab["status"]] + (f" ({lab['outcome']})" if lab.get("outcome") else "") + \
            (f" ({lab['required_field']})" if lab.get("required_field") else "")
        cells = [(f"{MARK[m_after[s]['classes'][cid]]} {m_after[s]['classes'][cid]}" if single else
                  f"{MARK[m_before[s]['classes'][cid]]} {m_before[s]['classes'][cid]} → "
                  f"{MARK[m_after[s]['classes'][cid]]} {m_after[s]['classes'][cid]}") for s in systems]
        lines.append(f"| {cid} | {lab['category']} | {exp} | {'yes' if scope[cid]['product_supported'] else 'no'} | "
                     + " | ".join(cells) + " |")
    lines += ["", f"## Remaining unsafe definitive answers{'' if single else ' (after)'}", ""]
    unsafe = [(cid, s) for s in systems for cid in ids if m_after[s]["classes"][cid] in DEFINITIVE_ERRORS]
    if not unsafe:
        lines.append("None.")
    for cid, s in unsafe:
        x, lab, cls = a_rows[cid][s], labels[cid], m_after[s]["classes"][cid]
        chk = m_after[s]["checks"][cid]
        failed = ", ".join(k.removesuffix("_ok") for k, v in chk.items() if k.endswith("_ok") and not v) or "-"
        cited = ", ".join(f"{c['file']} p{c['page']}" for c in x.get("citations", [])) or "none"
        need = ", ".join(f"{e['file']} p{e['page']}" for e in lab["evidence"]) or "none"
        lines.append(f"- **{cid} / {s}: {cls}** (failed checks: {failed}). {x['conclusion']} Cited: {cited}. "
                     f"Labelled evidence: {need}.")
    out = family / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    strip = lambda m: {s: {"classes": m[s]["classes"], "measures": m[s]["measures"]} for s in systems}  # noqa: E731
    record = ({"run": {"file": args.after, "run_at": after["run_at"], "run_label": after.get("run_label"),
                       "per_system": strip(m_after)}} if single else
              {"before": {"file": args.before, "run_at": before["run_at"], "per_system": strip(m_before)},
               "after": {"file": args.after, "run_at": after["run_at"], "run_label": after.get("run_label"),
                         "per_system": strip(m_after)}})
    out.with_suffix(".json").write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
