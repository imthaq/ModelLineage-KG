"""Generate Dataset/curated_seed_models.csv (RAW, un-normalised metadata).

WHY THIS EXISTS: the Hub dataset 'librarian-bots/hub_models_with_base_model_info' could not be
downloaded in the environment where Iteration 1 was prepared (no access to huggingface.co).
This seed holds ~120 well-known models from Llama / Mistral / Qwen / Gemma and their ancestors,
written from public model-card knowledge. EVERY ROW IS 'seed-unverified' until checked against
the live Hub (see Dataset/gold_set_to_verify.csv). To use the real dump instead, run
Code/prepare_from_hub.py, which emits a CSV with these same columns.
Columns: model_id, raw_license, pipeline_tag, base_models, relation, datasets, languages, family_root
(multi-values separated by ';'; family_root only filled for lineage roots)
"""
import csv, os
rows = []
def add(mid, lic, tag="text-generation", base="", rel="", ds="", lang="", fam=""):
    rows.append([mid, lic, tag, base, rel, ds, lang, fam])

L8 = "en;de;fr;it;pt;hi;es;th"
# ---------------- LLAMA ----------------
for s in ("7b", "13b", "70b"):
    add(f"meta-llama/Llama-2-{s}-hf", "llama2", lang="en", fam="Llama")
    add(f"meta-llama/Llama-2-{s}-chat-hf", "llama2", base=f"meta-llama/Llama-2-{s}-hf", rel="finetune", lang="en")
for s in ("7b", "13b"):
    add(f"lmsys/vicuna-{s}-v1.5", "llama2", base=f"meta-llama/Llama-2-{s}-hf", rel="finetune", lang="en")
    add(f"codellama/CodeLlama-{s}-hf", "llama2", base=f"meta-llama/Llama-2-{s}-hf", rel="finetune")
    add(f"codellama/CodeLlama-{s}-Instruct-hf", "llama2", base=f"codellama/CodeLlama-{s}-hf", rel="finetune")
add("codellama/CodeLlama-7b-Python-hf", "llama2", base="codellama/CodeLlama-7b-hf", rel="finetune")
add("NousResearch/Nous-Hermes-llama-2-7b", "mit", base="meta-llama/Llama-2-7b-hf", rel="finetune", lang="en")
add("NousResearch/Nous-Hermes-Llama2-13b", "mit", base="meta-llama/Llama-2-13b-hf", rel="finetune", lang="en")
add("togethercomputer/LLaMA-2-7B-32K", "llama2", base="meta-llama/Llama-2-7b-hf", rel="finetune", lang="en")
add("TheBloke/Llama-2-7B-Chat-GGUF", "llama2", base="meta-llama/Llama-2-7b-chat-hf", rel="quantized", lang="en")
add("TheBloke/CodeLlama-7B-Instruct-GGUF", "llama2", base="codellama/CodeLlama-7b-Instruct-hf", rel="quantized")
for s in ("8B", "70B"):
    add(f"meta-llama/Meta-Llama-3-{s}", "llama3", lang="en", fam="Llama")
    add(f"meta-llama/Meta-Llama-3-{s}-Instruct", "llama3", base=f"meta-llama/Meta-Llama-3-{s}", rel="finetune", lang="en")
for s in ("8B", "70B", "405B"):
    add(f"meta-llama/Llama-3.1-{s}", "llama3.1", lang=L8, fam="Llama")
    add(f"meta-llama/Llama-3.1-{s}-Instruct", "llama3.1", base=f"meta-llama/Llama-3.1-{s}", rel="finetune", lang=L8)
for s in ("1B", "3B"):
    add(f"meta-llama/Llama-3.2-{s}", "llama3.2", lang=L8, fam="Llama")
    add(f"meta-llama/Llama-3.2-{s}-Instruct", "llama3.2", base=f"meta-llama/Llama-3.2-{s}", rel="finetune", lang=L8)
add("meta-llama/Llama-3.3-70B-Instruct", "llama3.3", base="meta-llama/Llama-3.1-70B", rel="finetune", lang=L8)
add("meta-llama/Llama-Guard-3-8B", "llama3.1", base="meta-llama/Llama-3.1-8B", rel="finetune")
add("meta-llama/Llama-Guard-3-1B", "llama3.2", base="meta-llama/Llama-3.2-1B", rel="finetune")
add("nvidia/Llama-3.1-Nemotron-70B-Instruct-HF", "llama3.1", base="meta-llama/Llama-3.1-70B-Instruct", rel="finetune", ds="nvidia/HelpSteer2", lang="en")
add("mlabonne/Meta-Llama-3.1-8B-Instruct-abliterated", "llama3.1", base="meta-llama/Llama-3.1-8B-Instruct", rel="finetune", lang=L8)
add("bartowski/Meta-Llama-3.1-8B-Instruct-GGUF", "llama3.1", base="meta-llama/Llama-3.1-8B-Instruct", rel="quantized", lang=L8)
add("deepseek-ai/DeepSeek-R1-Distill-Llama-8B", "mit", base="meta-llama/Llama-3.1-8B", rel="finetune")
add("deepseek-ai/DeepSeek-R1-Distill-Llama-70B", "mit", base="meta-llama/Llama-3.3-70B-Instruct", rel="finetune")

# ---------------- MISTRAL ----------------
add("mistralai/Mistral-7B-v0.1", "apache-2.0", lang="en", fam="Mistral")
add("mistralai/Mistral-7B-v0.3", "apache-2.0", fam="Mistral")
add("mistralai/Mixtral-8x7B-v0.1", "apache-2.0", lang="en;fr;it;de;es", fam="Mistral")
add("mistralai/Mixtral-8x22B-v0.1", "apache-2.0", lang="en;fr;it;de;es", fam="Mistral")
add("mistralai/Mistral-Nemo-Base-2407", "apache-2.0", lang="en;fr;de;es;it;pt;ru;zh;ja", fam="Mistral")
add("mistralai/Mistral-Small-24B-Base-2501", "apache-2.0", lang="en;fr;de;es;it;pt;zh;ja;ru;ko", fam="Mistral")
add("mistralai/Mistral-7B-Instruct-v0.1", "apache-2.0", base="mistralai/Mistral-7B-v0.1", rel="finetune")
add("mistralai/Mistral-7B-Instruct-v0.3", "apache-2.0", base="mistralai/Mistral-7B-v0.3", rel="finetune")
add("mistralai/Mixtral-8x7B-Instruct-v0.1", "apache-2.0", base="mistralai/Mixtral-8x7B-v0.1", rel="finetune", lang="fr;it;de;es;en")
add("mistralai/Mixtral-8x22B-Instruct-v0.1", "apache-2.0", base="mistralai/Mixtral-8x22B-v0.1", rel="finetune", lang="en;fr;it;de;es")
add("mistralai/Mistral-Nemo-Instruct-2407", "apache-2.0", base="mistralai/Mistral-Nemo-Base-2407", rel="finetune", lang="en;fr;de;es;it;pt;ru;zh;ja")
add("mistralai/Mistral-Small-24B-Instruct-2501", "apache-2.0", base="mistralai/Mistral-Small-24B-Base-2501", rel="finetune", lang="en;fr;de;es;it;pt;zh;ja;ru;ko")
add("mistralai/Mathstral-7B-v0.1", "apache-2.0", base="mistralai/Mistral-7B-v0.1", rel="finetune")
add("nvidia/Mistral-NeMo-Minitron-8B-Base", "other:nvidia-open-model-license", base="mistralai/Mistral-Nemo-Base-2407", rel="finetune", lang="en")
add("HuggingFaceH4/mistral-7b-sft-beta", "mit", base="mistralai/Mistral-7B-v0.1", rel="finetune", ds="HuggingFaceH4/ultrachat_200k", lang="en")
add("HuggingFaceH4/zephyr-7b-beta", "mit", base="mistralai/Mistral-7B-v0.1", rel="finetune", ds="HuggingFaceH4/ultrachat_200k;HuggingFaceH4/ultrafeedback_binarized", lang="en")
add("HuggingFaceH4/zephyr-7b-alpha", "mit", base="mistralai/Mistral-7B-v0.1", rel="finetune", ds="stingning/ultrachat;openbmb/UltraFeedback", lang="en")
add("TheBloke/zephyr-7B-beta-GGUF", "mit", base="HuggingFaceH4/zephyr-7b-beta", rel="quantized", lang="en")
add("teknium/OpenHermes-2.5-Mistral-7B", "apache-2.0", base="mistralai/Mistral-7B-v0.1", rel="finetune", ds="teknium/OpenHermes-2.5", lang="en")
add("NousResearch/Nous-Hermes-2-Mistral-7B-DPO", "apache-2.0", base="mistralai/Mistral-7B-v0.1", rel="finetune", lang="en")
add("openchat/openchat-3.5-0106", "apache-2.0", base="mistralai/Mistral-7B-v0.1", rel="finetune")
add("Intel/neural-chat-7b-v3-1", "apache-2.0", base="mistralai/Mistral-7B-v0.1", rel="finetune", ds="Open-Orca/SlimOrca", lang="en")
add("TheBloke/Mistral-7B-Instruct-v0.1-GGUF", "apache-2.0", base="mistralai/Mistral-7B-Instruct-v0.1", rel="quantized", lang="en")

# ---------------- QWEN ----------------
Q2 = {"0.5B": "apache-2.0", "1.5B": "apache-2.0", "3B": "other:qwen-research", "7B": "apache-2.0",
      "14B": "apache-2.0", "32B": "apache-2.0", "72B": "other:qwen"}
for s, lic in Q2.items():
    add(f"Qwen/Qwen2.5-{s}", lic, lang="en", fam="Qwen")
    add(f"Qwen/Qwen2.5-{s}-Instruct", lic, base=f"Qwen/Qwen2.5-{s}", rel="finetune", lang="en")
add("Qwen/Qwen2-7B", "apache-2.0", fam="Qwen")
add("Qwen/Qwen2-7B-Instruct", "apache-2.0", base="Qwen/Qwen2-7B", rel="finetune")
add("Qwen/Qwen2-72B", "other:qwen", fam="Qwen")
add("Qwen/Qwen2-72B-Instruct", "other:qwen", base="Qwen/Qwen2-72B", rel="finetune")
for s in ("1.5B", "7B"):
    add(f"Qwen/Qwen2.5-Math-{s}", "apache-2.0", base=f"Qwen/Qwen2.5-{s}", rel="finetune", lang="en;zh")
    add(f"Qwen/Qwen2.5-Math-{s}-Instruct", "apache-2.0", base=f"Qwen/Qwen2.5-Math-{s}", rel="finetune", lang="en;zh")
for s in ("1.5B", "7B", "14B", "32B"):
    add(f"Qwen/Qwen2.5-Coder-{s}", "apache-2.0", base=f"Qwen/Qwen2.5-{s}", rel="finetune", lang="en")
    add(f"Qwen/Qwen2.5-Coder-{s}-Instruct", "apache-2.0", base=f"Qwen/Qwen2.5-Coder-{s}", rel="finetune", lang="en")
add("Qwen/Qwen2.5-7B-Instruct-GGUF", "apache-2.0", base="Qwen/Qwen2.5-7B-Instruct", rel="quantized", lang="en")
add("Qwen/Qwen2.5-7B-Instruct-AWQ", "apache-2.0", base="Qwen/Qwen2.5-7B-Instruct", rel="quantized", lang="en")
add("Qwen/Qwen2.5-Coder-7B-Instruct-GGUF", "apache-2.0", base="Qwen/Qwen2.5-Coder-7B-Instruct", rel="quantized", lang="en")
for s in ("0.6B", "4B", "8B", "14B"):
    add(f"Qwen/Qwen3-{s}-Base", "apache-2.0", fam="Qwen")
for s in ("0.6B", "4B", "8B", "14B"):
    add(f"Qwen/Qwen3-{s}", "apache-2.0", base=f"Qwen/Qwen3-{s}-Base", rel="finetune")
for s in ("0.6B", "4B", "8B"):
    add(f"Qwen/Qwen3-Embedding-{s}", "apache-2.0", tag="feature-extraction", base=f"Qwen/Qwen3-{s}-Base", rel="finetune")
add("Qwen/Qwen3-Reranker-0.6B", "apache-2.0", tag="text-ranking", base="Qwen/Qwen3-0.6B-Base", rel="finetune")
add("Qwen/QwQ-32B", "apache-2.0", base="Qwen/Qwen2.5-32B", rel="finetune", lang="en")
add("deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B", "mit", base="Qwen/Qwen2.5-Math-1.5B", rel="finetune")
add("deepseek-ai/DeepSeek-R1-Distill-Qwen-7B", "mit", base="Qwen/Qwen2.5-Math-7B", rel="finetune")
add("deepseek-ai/DeepSeek-R1-Distill-Qwen-14B", "mit", base="Qwen/Qwen2.5-14B", rel="finetune")
add("deepseek-ai/DeepSeek-R1-Distill-Qwen-32B", "mit", base="Qwen/Qwen2.5-32B", rel="finetune")
add("open-thoughts/OpenThinker-7B", "apache-2.0", base="Qwen/Qwen2.5-7B-Instruct", rel="finetune", ds="open-thoughts/OpenThoughts-114k", lang="en")
add("open-thoughts/OpenThinker-32B", "apache-2.0", base="Qwen/Qwen2.5-32B-Instruct", rel="finetune", ds="open-thoughts/OpenThoughts-114k", lang="en")

# ---------------- GEMMA ----------------
for s in ("2b", "7b"):
    add(f"google/gemma-{s}", "gemma", fam="Gemma")
    add(f"google/gemma-{s}-it", "gemma", base=f"google/gemma-{s}", rel="finetune")
    add(f"google/gemma-1.1-{s}-it", "gemma", base=f"google/gemma-{s}", rel="finetune")
for s in ("2b", "9b", "27b"):
    add(f"google/gemma-2-{s}", "gemma", fam="Gemma")
    add(f"google/gemma-2-{s}-it", "gemma", base=f"google/gemma-2-{s}", rel="finetune")
add("google/shieldgemma-2b", "gemma", base="google/gemma-2-2b", rel="finetune")
add("google/shieldgemma-9b", "gemma", base="google/gemma-2-9b", rel="finetune")
add("google/shieldgemma-27b", "gemma", base="google/gemma-2-27b", rel="finetune")
for s in ("1b", "4b", "12b", "27b"):
    tag = "text-generation" if s == "1b" else "image-text-to-text"
    add(f"google/gemma-3-{s}-pt", "gemma", tag=tag, fam="Gemma")
    add(f"google/gemma-3-{s}-it", "gemma", tag=tag, base=f"google/gemma-3-{s}-pt", rel="finetune")
add("google/medgemma-4b-pt", "other:health-ai-developer-foundations", tag="image-text-to-text", base="google/gemma-3-4b-pt", rel="finetune")
add("google/medgemma-4b-it", "other:health-ai-developer-foundations", tag="image-text-to-text", base="google/medgemma-4b-pt", rel="finetune")
add("ggml-org/gemma-3-4b-it-GGUF", "gemma", tag="image-text-to-text", base="google/gemma-3-4b-it", rel="quantized")
add("bartowski/gemma-2-9b-it-GGUF", "gemma", base="google/gemma-2-9b-it", rel="quantized", lang="en")
add("HuggingFaceH4/zephyr-7b-gemma-sft-v0.1", "gemma", base="google/gemma-7b", rel="finetune", ds="HuggingFaceH4/deita-10k-v0-sft", lang="en")
add("HuggingFaceH4/zephyr-7b-gemma-v0.1", "gemma", base="HuggingFaceH4/zephyr-7b-gemma-sft-v0.1", rel="finetune", ds="HuggingFaceH4/ultrachat_200k;HuggingFaceH4/ultrafeedback_binarized", lang="en")

# ---------------- ADDED IN THE REVISION (task variety, multi-parent model, tier-3 license, Gemma-derived model with a different license) ----------------
# All rows below are written from public model-card knowledge and stay 'seed-unverified' until checked on the live Hub.
add("meta-llama/Llama-3.2-11B-Vision", "llama3.2", tag="image-text-to-text", lang=L8, fam="Llama")
add("meta-llama/Llama-3.2-11B-Vision-Instruct", "llama3.2", tag="image-text-to-text", base="meta-llama/Llama-3.2-11B-Vision", rel="finetune", lang=L8)
add("llava-hf/llava-1.5-7b-hf", "llama2", tag="image-text-to-text", base="lmsys/vicuna-7b-v1.5", rel="finetune", lang="en")
add("intfloat/e5-mistral-7b-instruct", "mit", tag="feature-extraction", base="mistralai/Mistral-7B-v0.1", rel="finetune", lang="en")
add("Salesforce/SFR-Embedding-Mistral", "cc-by-nc-4.0", tag="feature-extraction", base="intfloat/e5-mistral-7b-instruct;mistralai/Mistral-7B-v0.1", rel="finetune", lang="en")   # two parents
add("Open-Orca/Mistral-7B-OpenOrca", "apache-2.0", base="mistralai/Mistral-7B-v0.1", rel="finetune", ds="Open-Orca/OpenOrca", lang="en")
add("Alibaba-NLP/gte-Qwen2-7B-instruct", "apache-2.0", tag="sentence-similarity", base="Qwen/Qwen2-7B", rel="finetune", lang="en")
add("BAAI/bge-multilingual-gemma2", "gemma", tag="feature-extraction", base="google/gemma-2-9b", rel="finetune", lang="en")
add("BAAI/bge-reranker-v2-gemma", "apache-2.0", tag="text-classification", base="google/gemma-2b", rel="finetune", lang="en")

out = os.path.join(os.path.dirname(__file__), "..", "Dataset", "curated_seed_models.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["model_id","raw_license","pipeline_tag","base_models","relation","datasets","languages","family_root"])
    w.writerows(rows)
ids = [r[0] for r in rows]
assert len(ids) == len(set(ids)), "duplicate ids"
bases = {b for r in rows for b in r[3].split(";") if b}
missing = bases - set(ids)
assert not missing, missing
print(len(rows), "models written")
