"""Offline unit test of prepare_from_hub.build_rows on a mock table + the build-side normalisation (no network, no rdflib).
Run: python3 Code/test_prepare.py"""
import sys, os, csv, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, numpy as np
import prepare_from_hub as ph, expected_stats as es
df = pd.DataFrame([
 dict(modelId="meta-llama/Llama-3.1-8B", tags=["license:llama3.1", "en", "de", "pytorch", "pt"], pipeline_tag="text-generation", downloads=900, base_model=None, base_model_relation=None),
 dict(modelId="foo/llama-chat", tags=["license:cc-by-nc-4.0", "dataset:foo/data", "en"], pipeline_tag=None, downloads=500, base_model="meta-llama/Llama-3.1-8B", base_model_relation="finetune"),
 dict(modelId="bar/llama-chat-gguf", tags=["license:weird-custom-license"], pipeline_tag="text-generation", downloads=300, base_model="['foo/llama-chat']", base_model_relation="quantized"),
 dict(modelId="baz/mistral-merge", tags=[], pipeline_tag="text-generation", downloads=800, base_model=np.array(["mistralai/Mistral-7B-v0.1", "gone/deleted-model"]), base_model_relation="merge"),
 dict(modelId="mistralai/Mistral-7B-v0.1", tags=["license:apache-2.0"], pipeline_tag="text-generation", downloads=5000, base_model=None, base_model_relation=None),
 dict(modelId="orphan/qwen-ft", tags=["license:mit"], pipeline_tag="text-generation", downloads=100, base_model="not/in-dump", base_model_relation="finetune"),
 dict(modelId="cyc/gemma-a", tags=[], pipeline_tag="text-generation", downloads=1, base_model="cyc/gemma-b", base_model_relation=""),
 dict(modelId="cyc/gemma-b", tags=[], pipeline_tag="text-generation", downloads=1, base_model="cyc/gemma-a", base_model_relation=""),
 dict(modelId="other/resnet", tags=["license:apache-2.0"], pipeline_tag="image-classification", downloads=10**6, base_model=None, base_model_relation=None)])
cols = ph.detect_columns(df); rows, dropped = ph.build_rows(df, cols, max_models=50)
ids = {r["model_id"]: r for r in rows}
assert set(ids) == {"meta-llama/Llama-3.1-8B", "foo/llama-chat", "bar/llama-chat-gguf", "baz/mistral-merge", "mistralai/Mistral-7B-v0.1"}, set(ids)
assert ids["baz/mistral-merge"]["base_models"] == "mistralai/Mistral-7B-v0.1"            # dangling base dropped, valid one kept
assert ids["bar/llama-chat-gguf"]["base_models"] == "foo/llama-chat"                      # string-encoded list parsed
assert ids["meta-llama/Llama-3.1-8B"]["languages"] == "en;de;pt" and ids["meta-llama/Llama-3.1-8B"]["family_root"] == "Llama"   # only real ISO 639-1 tags kept; "pytorch" ignored
assert ids["foo/llama-chat"]["pipeline_tag"] == "text-generation"                         # missing task defaulted
assert "orphan/qwen-ft" not in ids and "cyc/gemma-a" not in ids and "cyc/gemma-b" not in ids   # false roots / cycles removed
assert {d[0] for d in dropped} >= {"baz/mistral-merge", "orphan/qwen-ft"}
tmp = os.path.join(tempfile.mkdtemp(), "mock.csv")
with open(tmp, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=ph.COLS_OUT); w.writeheader(); w.writerows(rows)
res = es.compute(tmp)                      # build-side path: unseen license string, untyped relation, no family on roots -> must not crash
assert res["models"] == 5 and res["roots"] == 2 and res["max_generation"] == 2, res
print("test_prepare OK:", res)
