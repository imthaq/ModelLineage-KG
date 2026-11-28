"""Rebuild evaluation_table.md and evaluation_summary.md from evaluation_table.csv after manual_correct_A / manual_correct_B were filled in."""
import csv
import json

from kgqa.evaluation.scoring import final_verdict, summarize
from kgqa.paths import RESULTS2, write_text
from kgqa.qa.llm import LLMResult  # noqa: F401  (import check only)


class _Meta:
    def __init__(self, d):
        self.provider, self.model = d.get("provider", "?"), d.get("model", "?")
        self.temperature, self.max_tokens = d.get("temperature", "?"), d.get("max_tokens", "?")


def main():
    with open(RESULTS2 / "evaluation_table.csv", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    with open(RESULTS2 / "evaluation_raw.jsonl", encoding="utf-8") as fh:
        first = json.loads(fh.readline())
    for r in rows:
        r["correct_A"], r["correct_B"] = final_verdict(r, "A"), final_verdict(r, "B")
    clip = lambda s, n=260: (s.replace("\n", " ").replace("|", "/")[:n] + ("..." if len(s) > n else ""))
    md = ["| CQ / gold | Expected answer | LLM only (A) | KG-grounded (B) | Correct? A / B | Evidence available? A / B |", "|---|---|---|---|---|---|"]
    md += [f"| {r['cq']} ({r['gold_id']}) | {clip(r['expected'])} | {clip(r['answer_A'])} | {clip(r['answer_B'])} | {r['correct_A']} / {r['correct_B']} | {r['evidence_A']} / {r['evidence_B']} |" for r in rows]
    write_text(RESULTS2 / "evaluation_table.md", "\n".join(md) + "\n")
    write_text(RESULTS2 / "evaluation_summary.md", summarize(rows, _Meta(first["llm"])))
    print("rewritten: evaluation_table.md, evaluation_summary.md")


if __name__ == "__main__":
    main()
