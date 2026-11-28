"""Re-score the SAVED answers in evaluation_raw.jsonl with the current scoring rules - no LLM call, the answers are unchanged.

   python -m kgqa.evaluation.rescore

Use after fixing the scorer (e.g. Unicode hyphens). Rewrites the automatic columns of evaluation_table.csv, clears manual_correct_*
(grade again with `python -m kgqa.evaluation.review`; Enter keeps the automatic verdict) and rebuilds the summary files.
"""
import csv
import json
from types import SimpleNamespace

from kgqa.evaluation.gold import load_gold, auto_check
from kgqa.evaluation.scoring import kg_unknown_ids
from kgqa.paths import RESULTS2
from kgqa.qa.guard import check_answer
from kgqa.qa.kg_store import KGStore


def main():
    items = {i.gold_id: i for i in load_gold()}
    store = KGStore()
    with open(RESULTS2 / "evaluation_table.csv", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    raw = {}
    with open(RESULTS2 / "evaluation_raw.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line); raw[r["gold_id"]] = r
    for r in rows:
        it, rec = items[r["gold_id"]], raw[r["gold_id"]]
        r["auto_correct_A"], r["detail_A"] = auto_check(it, r["answer_A"])
        r["auto_correct_B"], r["detail_B"] = auto_check(it, r["answer_B"])
        facts = [SimpleNamespace(fid=f["fid"], text=f["text"]) for f in rec["grounded"]["facts"]]
        if rec["grounded"].get("guard"):
            g = check_answer(r["answer_B"], facts, store, it.question)
            r["guard_grounded_B"] = g.grounded
            cited = bool(g.cited)
        else:
            cited = rec["grounded"].get("generated_by") == "system"
        r["evidence_B"] = "Yes" if (facts and (cited or rec["grounded"].get("generated_by") == "system")) else "No"
        r["ids_not_in_kg_A"] = ";".join(kg_unknown_ids(r["answer_A"], store, it.question))
        r["ids_not_in_kg_B"] = ";".join(kg_unknown_ids(r["answer_B"], store, it.question))
        r["manual_correct_A"] = r["manual_correct_B"] = ""
        r["correct_A"], r["correct_B"] = r["auto_correct_A"], r["auto_correct_B"]
    with open(RESULTS2 / "evaluation_table.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    from kgqa.evaluation import report_tables
    report_tables.main()
    for r in rows:
        print(r["gold_id"], "A:", r["auto_correct_A"], "B:", r["auto_correct_B"], "| ids not in KG A/B:", r["ids_not_in_kg_A"] or "-", "/", r["ids_not_in_kg_B"] or "-", "| grounded B:", r["guard_grounded_B"])


if __name__ == "__main__":
    main()
