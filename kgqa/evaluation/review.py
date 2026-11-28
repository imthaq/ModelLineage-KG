"""Interactive manual review of the automatic verdicts.   python -m kgqa.evaluation.review

Shows, for each gold question, the expected answer and both generated answers, and asks for your verdict
(y = Yes, n = No, p = Partial, Enter = keep the automatic verdict).  Writes manual_correct_A / manual_correct_B into
Results/iteration2/evaluation_table.csv and then rebuilds evaluation_table.md and evaluation_summary.md.
Read the answers carefully: an answer that lists the right models but also claims something the graph does not support is Partial or No.
"""
import csv

from kgqa.paths import RESULTS2

CHOICES = {"y": "Yes", "n": "No", "p": "Partial"}


def review_rows(rows, ask=input, show=print):
    """Fill manual_correct_A/B in place. `ask` and `show` are injectable so the function can be tested."""
    for r in rows:
        show("=" * 78)
        show(f"{r['gold_id']} ({r['cq']}): {r['question']}")
        show(f"EXPECTED: {r['expected']}")
        for side in ("A", "B"):
            show(f"\n--- answer {side} ({'LLM only' if side == 'A' else 'LLM + KG'}); automatic verdict: {r['auto_correct_' + side]} ({r['detail_' + side]})")
            show(r["answer_" + side])
            while True:
                v = ask(f"verdict for {side} [y/n/p, Enter = keep {r['auto_correct_' + side]}]: ").strip().lower()
                if v == "":
                    r["manual_correct_" + side] = r["auto_correct_" + side] if r["auto_correct_" + side] in ("Yes", "No") else ""
                    break
                if v in CHOICES:
                    r["manual_correct_" + side] = CHOICES[v]
                    break
                show("please type y, n, p or just Enter")
    return rows


def main():
    path = RESULTS2 / "evaluation_table.csv"
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    review_rows(rows)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    from kgqa.evaluation import report_tables
    report_tables.main()
    print("Review saved. Open Results/iteration2/evaluation_summary.md for the totals.")


if __name__ == "__main__":
    main()
