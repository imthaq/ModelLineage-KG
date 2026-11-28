"""Scoring helpers: automatic key-fact verdicts, hallucination (ids not in the KG) counts, evidence availability, summary text."""
from kgqa.evaluation.gold import auto_check
from kgqa.qa.guard import model_like_ids


def kg_unknown_ids(text, store, question=""):
    """Model-like ids in `text` that are not in the KG.  Ids the user typed in the question are not counted (a refusal that repeats them is not a hallucination)."""
    known = {k.lower() for k in store.model_ids} | {k.lower() for k in store.dataset_ids}
    asked = {m.lower() for m in model_like_ids(question)}
    return [m for m in model_like_ids(text) if m.lower() not in known and m.lower() not in asked]


def score_item(item, answer_a: str, grounded, store):
    va, da = auto_check(item, answer_a)
    vb, db = auto_check(item, grounded.text)
    cited = grounded.guard.get("cited", []) if grounded.guard else []
    evid_b = "Yes" if (grounded.facts and (cited or grounded.generated_by == "system")) else "No"
    unk_a, unk_b = kg_unknown_ids(answer_a, store, item.question), kg_unknown_ids(grounded.text, store, item.question)
    row = {"gold_id": item.gold_id, "cq": item.cq, "question": item.question, "expected": item.expected,
           "answer_A": answer_a, "answer_B": grounded.text, "status_B": grounded.status,
           "auto_correct_A": va, "auto_correct_B": vb, "manual_correct_A": "", "manual_correct_B": "",
           "correct_A": va, "correct_B": vb, "evidence_A": "No", "evidence_B": evid_b,
           "ids_not_in_kg_A": ";".join(unk_a), "ids_not_in_kg_B": ";".join(unk_b),
           "guard_grounded_B": grounded.guard.get("grounded", "") if grounded.guard else "",
           "retrieved_facts": len(grounded.facts), "detail_A": da, "detail_B": db}
    rec = {"gold_id": item.gold_id, "question": item.question, "answer_A": answer_a, "answer_B": grounded.text,
           "grounded": grounded.to_dict()}
    return row, rec


def final_verdict(row, side):
    m = row.get(f"manual_correct_{side}", "").strip()
    return m if m else row[f"auto_correct_{side}"]


def summarize(rows, llm):
    n = len(rows)
    ca = sum(1 for r in rows if final_verdict(r, "A") == "Yes")
    cb = sum(1 for r in rows if final_verdict(r, "B") == "Yes")
    review = [r["gold_id"] for r in rows if "Review" in (r["auto_correct_A"], r["auto_correct_B"]) and not (r["manual_correct_A"] and r["manual_correct_B"])]
    ha = sum(1 for r in rows if r["ids_not_in_kg_A"]); hb = sum(1 for r in rows if r["ids_not_in_kg_B"])
    helped = [r["gold_id"] for r in rows if final_verdict(r, "A") != "Yes" and final_verdict(r, "B") == "Yes"]
    not_helped = [r["gold_id"] for r in rows if final_verdict(r, "B") != "Yes"]
    return "\n".join([
        f"# Evaluation summary (LLM: {llm.provider} / {llm.model}, temperature {llm.temperature}, max_tokens {llm.max_tokens})",
        "" if llm.provider != "stub" else "**STUB RUN - plumbing test only, do not report these numbers.**",
        f"- Correct, LLM only (A): {ca}/{n}", f"- Correct, LLM + KG (B): {cb}/{n}",
        f"- Answers that mention model/dataset ids that are NOT in the KG: A {ha}/{n}, B {hb}/{n}",
        f"- Evidence available: A 0/{n}; B {sum(1 for r in rows if r['evidence_B'] == 'Yes')}/{n}",
        f"- Grounding helped (A wrong or incomplete, B correct): {helped or 'none'}",
        f"- Grounding did not give a correct answer: {not_helped or 'none'}",
        f"- Verdicts still needing manual review: {review or 'none'}",
        "", "Automatic verdicts come from Dataset/gold_checks.csv (key facts present / forbidden items absent). Confirm them by reading every answer, "
        "write the final decision into manual_correct_A / manual_correct_B in evaluation_table.csv and rerun `python -m kgqa.evaluation.report_tables`.", ""])
