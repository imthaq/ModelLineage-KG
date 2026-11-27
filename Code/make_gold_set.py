"""Create Dataset/gold_set_to_verify.csv: 40 facts the team must check by hand on the live Hub page (license + base model)."""
import csv, os, random
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(R, "Dataset", "gold_set_to_verify.csv")
if os.path.exists(OUT) and "--force" not in __import__("sys").argv:
    raise SystemExit("gold_set_to_verify.csv already exists and holds the hand-checked results; refusing to overwrite (use --force only for a fresh gold set).")
rows = list(csv.DictReader(open(os.path.join(R, "Dataset", "curated_seed_models.csv"))))
random.seed(7)
must = ["deepseek-ai/DeepSeek-R1-Distill-Llama-70B","deepseek-ai/DeepSeek-R1-Distill-Llama-8B","NousResearch/Nous-Hermes-Llama2-13b","NousResearch/Nous-Hermes-llama-2-7b","Qwen/Qwen2.5-3B","Qwen/Qwen2.5-72B","google/medgemma-4b-it","nvidia/Mistral-NeMo-Minitron-8B-Base","Qwen/Qwen2.5-Math-7B","deepseek-ai/DeepSeek-R1-Distill-Qwen-7B","HuggingFaceH4/zephyr-7b-beta","TheBloke/CodeLlama-7B-Instruct-GGUF"]
pick = [r for r in rows if r["model_id"] in must] + random.sample([r for r in rows if r["model_id"] not in must], 28)
with open(os.path.join(R, "Dataset", "gold_set_to_verify.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["model_id","hub_url","kg_license_raw","kg_base_models","verified_license","verified_base_model","correct? (Y/N)","verified_by","date"])
    for r in pick: w.writerow([r["model_id"], "https://huggingface.co/" + r["model_id"], r["raw_license"], r["base_models"], "", "", "", "", ""])
print(len(pick), "gold rows")
