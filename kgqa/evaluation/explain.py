"""Explainability / provenance write-up for selected answers.   python -m kgqa.evaluation.explain [G02 G07 G08 ...]

Reads Results/iteration2/evaluation_raw.jsonl (written by run_comparison) and writes Results/iteration2/explainability_examples.md.
For each answer: question -> retrieved facts split into EXPLICIT / INFERRED / PREDICTED / COMPUTED -> reasoning paths -> generated text -> evidence URLs.
"""
import json
import sys

from kgqa.paths import RESULTS2, write_text

HEAD = {"explicit": "Explicit knowledge (stored in the graph)", "inferred": "Inferred knowledge (schema / rules)",
        "predicted": "Predicted (embedding + rules, NOT confirmed)", "computed": "Computed (aggregate / lookup)"}


def render(rec):
    g = rec["grounded"]
    out = [f"## {rec['gold_id']}: {rec['question']}\n", f"**Plan:** " + "; ".join(g["plan"]) + "\n"]
    for kind in ("explicit", "inferred", "predicted", "computed"):
        fs = [f for f in g["facts"] if f["kind"] == kind]
        if fs:
            out.append(f"**{HEAD[kind]}**\n")
            out += [f"- [{f['fid']}] {f['text']}" + (f" _(evidence: {f['evidence']})_" if f["evidence"] else "") for f in fs[:25]]
            if len(fs) > 25:
                out.append(f"- ... {len(fs) - 25} more")
            out.append("")
    if g["paths"]:
        out += ["**Reasoning path (multi-hop, explicit derivedFrom edges)**\n"] + [f"- {p}" for p in g["paths"]] + [""]
    out += [f"**Generated text** (status `{g['status']}`, written by `{g['generated_by']}`)\n", "> " + rec["answer_B"].replace("\n", "\n> "), ""]
    if g.get("guard"):
        out += [f"**Grounding check:** {g['guard']}\n"]
    if g["sources"]:
        out += ["**Supporting Hub pages:** " + ", ".join(g["sources"]) + "\n"]
    return "\n".join(out)


def main():
    want = set(sys.argv[1:]) or {"G02", "G07", "G08", "G04"}
    with open(RESULTS2 / "evaluation_raw.jsonl", encoding="utf-8") as fh:
        recs = [json.loads(l) for l in fh]
    chosen = [r for r in recs if r["gold_id"] in want]
    md = ["# Explainability and provenance examples\n"] + [render(r) for r in chosen]
    write_text(RESULTS2 / "explainability_examples.md", "\n".join(md))
    print(f"wrote {len(chosen)} examples to Results/iteration2/explainability_examples.md")


if __name__ == "__main__":
    main()
