"""Retrieval-only dump for the 10 gold questions (no LLM involved): shows exactly which graph context would be sent to the LLM.

   python -m kgqa.evaluation.dump_contexts      ->  Results/iteration2/retrieval_contexts.md  and  retrieval_recall.csv
recall = share of the gold key facts (Dataset/gold_checks.csv) that already appear in the retrieved facts.
"""
import csv
import re

from kgqa.evaluation.gold import load_gold
from kgqa.paths import RESULTS2, ensure_dirs, write_text
from kgqa.qa.engine import QAEngine


def main():
    ensure_dirs()
    eng = QAEngine()
    md, rows = ["# Retrieved graph context for the 10 gold questions (retrieval only, no LLM)\n"], []
    for it in load_gold():
        a = eng.ask(it.question)
        blob = " ".join(f.text for f in a.facts)
        hits = [bool(re.search(p, blob, re.I)) for p in it.include]
        rows.append({"gold_id": it.gold_id, "status": a.status, "modules": ";".join(s.split(":")[0] for s in a.plan),
                     "facts": len(a.facts), "key_facts_found": sum(hits), "key_facts_total": len(hits)})
        md += [f"\n## {it.gold_id}  {it.question}\n", f"status `{a.status}`; plan: " + "; ".join(a.plan) + "\n"]
        md += [f"- [{f.fid}|{f.kind}] {f.text}" for f in a.facts[:60]]
        if len(a.facts) > 60:
            md.append(f"- ... {len(a.facts) - 60} more facts")
    write_text(RESULTS2 / "retrieval_contexts.md", "\n".join(md) + "\n")
    with open(RESULTS2 / "retrieval_recall.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
