"""Gold questions (Dataset/gold_qa_verified.csv, verified by hand against the Hub) + automatic key-fact checks (Dataset/gold_checks.csv)."""
import csv
import re
from dataclasses import dataclass

from kgqa.paths import GOLD_QA, ROOT
from kgqa.qa.textnorm import norm


@dataclass
class GoldItem:
    gold_id: str
    cq: str
    question: str
    expected: str
    include: list
    exclude: list
    note: str


def load_gold(qa_path=GOLD_QA, checks_path=ROOT / "Dataset" / "gold_checks.csv"):
    with open(checks_path, encoding="utf-8-sig", newline="") as fh:
        checks = {r["gold_id"]: r for r in csv.DictReader(fh)}
    with open(qa_path, encoding="utf-8-sig", newline="") as fh:
        qa_rows = list(csv.DictReader(fh))
    items = []
    for r in qa_rows:
        c = checks[r["gold_id"]]
        items.append(GoldItem(r["gold_id"], r["cq"], r["question"], r["expected_answer"],
                              [x for x in c["must_include_regex"].split(";;") if x],
                              [x for x in c["must_not_regex"].split(";;") if x], c.get("note", "")))
    return items


def auto_check(item: GoldItem, answer: str):
    """Returns (verdict, detail).  verdict: 'Yes' / 'No' / 'Review' (a must-not pattern matched: the answer may only mention it as an exclusion)."""
    answer = norm(answer)
    missing = [p for p in item.include if not re.search(p, answer, re.I)]
    hit_bad = [p for p in item.exclude if re.search(p, answer, re.I)]
    if missing:
        return "No", f"missing: {missing}"
    if hit_bad:
        return "Review", f"mentions forbidden item(s): {hit_bad} - read the answer"
    return "Yes", "all key facts present"
