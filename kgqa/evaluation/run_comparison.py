"""LLM-only (A) versus LLM + knowledge graph (B) on the 10 gold competency questions.

  python -m kgqa.evaluation.run_comparison                # needs config/config.json with a real LLM
  python -m kgqa.evaluation.run_comparison --allow-stub   # plumbing test only: results are marked STUB and must not be reported

Same LLM, same temperature and max_tokens in both conditions; only the context differs.
Outputs (Results/iteration2/): evaluation_raw.jsonl, evaluation_table.csv, evaluation_table.md, evaluation_summary.md
"""
import argparse
import csv
import json

from kgqa.evaluation.gold import load_gold
from kgqa.evaluation.scoring import score_item, summarize
from kgqa.paths import RESULTS2, ensure_dirs, write_text
from kgqa.qa.engine import QAEngine
from kgqa.qa.llm import get_client, load_config


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config"); ap.add_argument("--allow-stub", action="store_true")
    a = ap.parse_args()
    ensure_dirs()
    llm = get_client(load_config(a.config))
    if llm.provider == "stub" and not a.allow_stub:
        raise SystemExit("Refusing to run the evaluation with the stub LLM (use a real model, or --allow-stub for a plumbing test).")
    eng = QAEngine(llm=llm)
    items = load_gold()
    raw, rows = [], []
    for it in items:
        print(f"{it.gold_id}: {it.question[:80]}...")
        plain = eng.ask_plain(it.question)
        grounded = eng.ask(it.question)
        row, rec = score_item(it, plain.text, grounded, eng.store)
        rec["llm"] = {"provider": llm.provider, "model": llm.model, "temperature": llm.temperature, "max_tokens": llm.max_tokens}
        rec["stub"] = llm.provider == "stub"
        raw.append(rec); rows.append(row)
    with open(RESULTS2 / "evaluation_raw.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for r in raw:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    cols = list(rows[0])
    with open(RESULTS2 / "evaluation_table.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n"); w.writeheader(); w.writerows(rows)
    md = ["| CQ / gold | Expected answer | LLM only (A) | KG-grounded (B) | Correct? A / B | Evidence available? A / B |", "|---|---|---|---|---|---|"]
    clip = lambda s, n=260: (s.replace("\n", " ").replace("|", "/")[:n] + ("..." if len(s) > n else ""))
    for r in rows:
        md.append(f"| {r['cq']} ({r['gold_id']}) | {clip(r['expected'])} | {clip(r['answer_A'])} | {clip(r['answer_B'])} | {r['correct_A']} / {r['correct_B']} | {r['evidence_A']} / {r['evidence_B']} |")
    write_text(RESULTS2 / "evaluation_table.md", ("**STUB RUN - NOT A RESULT**\n\n" if llm.provider == "stub" else "") + "\n".join(md) + "\n")
    write_text(RESULTS2 / "evaluation_summary.md", summarize(rows, llm))
    print(summarize(rows, llm))
    print("Now READ every answer in evaluation_table.csv and fill manual_correct_A / manual_correct_B where the automatic verdict is 'Review' or wrong.")


if __name__ == "__main__":
    main()
