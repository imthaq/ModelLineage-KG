# Evaluation summary (LLM: openai_compat / openai/gpt-oss-120b, temperature 0.0, max_tokens 1500)

- Correct, LLM only (A): 0/10
- Correct, LLM + KG (B): 9/10
- Answers that mention model/dataset ids that are NOT in the KG: A 2/10, B 0/10
- Evidence available: A 0/10; B 10/10
- Grounding helped (A wrong or incomplete, B correct): ['G01', 'G02', 'G03', 'G04', 'G06', 'G07', 'G08', 'G09', 'G10']
- Grounding did not give a correct answer: ['G05']
- Verdicts still needing manual review: none

Automatic verdicts come from Dataset/gold_checks.csv (key facts present / forbidden items absent). Confirm them by reading every answer, write the final decision into manual_correct_A / manual_correct_B in evaluation_table.csv and rerun `python -m kgqa.evaluation.report_tables`.
