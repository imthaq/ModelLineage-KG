"""Offline unit test of fetch_hub_expand.py on a fake Hub (no network).  Run: python3 Code/test_fetch_expand.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from types import SimpleNamespace as NS
import fetch_hub_expand as fh

def info(mid, tags=(), pipe="text-generation", lic_name=None):
    return NS(id=mid, tags=list(tags), pipeline_tag=pipe, card_data=NS(license_name=lic_name) if lic_name else None)

HUB = {
 "acme/llama-chat":   info("acme/llama-chat", ["license:apache-2.0", "base_model:meta-llama/Llama-3.1-8B", "base_model:finetune:meta-llama/Llama-3.1-8B", "dataset:acme/d1", "en", "pytorch"]),
 "acme/llama-chat-gguf": info("acme/llama-chat-gguf", ["license:other", "base_model:quantized:acme/llama-chat"], lic_name="Tongyi-Qianwen"),
 "acme/llama-summ":   info("acme/llama-summ", ["license:mit", "base_model:finetune:acme/llama-chat"], pipe="summarization"),
 "t5/summ":           info("t5/summ", ["license:mit", "base_model:finetune:google-t5/t5-small"], pipe="summarization"),
 "google-t5/t5-small": info("google-t5/t5-small", ["license:apache-2.0"], pipe="text2text-generation"),
 "gated/ft":          info("gated/ft", ["license:mit", "base_model:finetune:gated/base"]),
 "deep/ft0": info("deep/ft0", ["base_model:finetune:deep/ft1"]), "deep/ft1": info("deep/ft1", ["base_model:finetune:deep/ft2"]),
 "deep/ft2": info("deep/ft2", ["base_model:finetune:deep/ft3"]), "deep/ft3": info("deep/ft3", ["base_model:finetune:deep/ft4"]),
 "deep/ft4": info("deep/ft4", ["base_model:finetune:deep/ft5"]), "deep/ft5": info("deep/ft5", ["base_model:finetune:meta-llama/Llama-3.1-8B"]),
}
class FakeApi:
    def model_info(self, mid):
        if mid == "gated/base": raise PermissionError("401 gated")
        if mid == "meta-llama/Llama-3.1-8B": return info(mid, ["license:llama3.1"])
        return HUB[mid]
    def list_models(self, filter=None, search=None, pipeline_tag=None, **kw):
        if filter == "base_model:finetune:meta-llama/Llama-3.1-8B": return [NS(id="acme/llama-chat"), NS(id="gated/ft"), NS(id="deep/ft0")]
        if filter == "base_model:quantized:meta-llama/Llama-3.1-8B": return [NS(id="acme/llama-chat-gguf")]
        if pipeline_tag == "summarization" and search == "llama": return [NS(id="acme/llama-summ"), NS(id="t5/summ")]
        return []

class NewApi(FakeApi):                                  # huggingface_hub >= 1.0 style: no 'direction' argument
    def list_models(self, **kw):
        if "direction" in kw: raise TypeError("unexpected keyword argument 'direction'")
        return FakeApi.list_models(self, **kw)
a3, _ = fh.expand(NewApi(), [dict(model_id="meta-llama/Llama-3.1-8B", raw_license="llama3.1", pipeline_tag="text-generation", base_models="", relation="", datasets="", languages="en", family_root="Llama")], target=50, max_depth=3, log=lambda *a: None)
assert len(a3) == 3, a3
class BrokenApi(FakeApi):
    def list_models(self, **kw): raise ConnectionError("offline")
fh.ERRORS.clear(); a4, _ = fh.expand(BrokenApi(), [dict(model_id="meta-llama/Llama-3.1-8B", raw_license="llama3.1", pipeline_tag="text-generation", base_models="", relation="", datasets="", languages="en", family_root="Llama")], target=50, log=lambda *a: None)
assert a4 == [] and fh.ERRORS and "offline" in fh.ERRORS[0]            # failures are recorded, not hidden
fh.ERRORS.clear()

# tag parsing
assert fh.tag_bases(["base_model:finetune:a/b", "base_model:a/b"]) == (["a/b"], "finetune")
assert fh.tag_bases(["base_model:a/b"]) == (["a/b"], "")
assert fh.tag_bases(["base_model:merge:a/b", "base_model:merge:c/d"])[0] == ["a/b", "c/d"]
r = fh.info_to_row(HUB["acme/llama-chat"]); assert r["languages"] == "en" and r["datasets"] == "acme/d1" and r["base_models"] == "meta-llama/Llama-3.1-8B" and r["relation"] == "finetune", r
r = fh.info_to_row(HUB["acme/llama-chat-gguf"]); assert r["raw_license"] == "other:qwen" and r["relation"] == "quantized", r   # alias applied (Tongyi-Qianwen)

seed = [dict(model_id="meta-llama/Llama-3.1-8B", raw_license="llama3.1", pipeline_tag="text-generation", base_models="", relation="", datasets="", languages="en", family_root="Llama")]
added, rejected = fh.expand(FakeApi(), seed, target=50, max_depth=3, log=lambda *a: None)
ids = {r["model_id"] for r in added}
assert ids == {"acme/llama-chat", "acme/llama-chat-gguf", "acme/llama-summ"}, ids
reasons = {c: why for c, _, why in rejected}
assert "model_info failed" in reasons["gated/ft"]                     # gated ancestor -> candidate rejected
assert "does not end in" in reasons["t5/summ"]                        # non-family lineage rejected
assert "deeper" in reasons["deep/ft0"]                                # depth limit
assert {r["pipeline_tag"] for r in added} >= {"summarization"}
# target stops the search
added2, _ = fh.expand(FakeApi(), seed, target=2, max_depth=3, log=lambda *a: None)
assert len(added2) == 1, added2
# ---- task-diversity pass
class TaskApi(FakeApi):
    def list_models(self, filter=None, pipeline_tag=None, **kw):
        if filter == "base_model:finetune:meta-llama/Llama-3.1-8B" and pipeline_tag == "summarization": return [NS(id="acme/llama-summ"), NS(id="acme/summ-nolic"), NS(id="acme/summ-b"), NS(id="acme/summ-c")]
        if filter == "base_model:finetune:meta-llama/Llama-3.1-8B" and pipeline_tag == "translation": return [NS(id="acme/llama-trans")]
        return []
HUB["acme/llama-summ"] = info("acme/llama-summ", ["license:mit", "base_model:finetune:meta-llama/Llama-3.1-8B"], pipe="summarization")
HUB["acme/summ-nolic"] = info("acme/summ-nolic", ["base_model:finetune:meta-llama/Llama-3.1-8B"], pipe="summarization")
HUB["acme/summ-b"] = info("acme/summ-b", ["license:mit", "base_model:finetune:meta-llama/Llama-3.1-8B"], pipe="summarization")
HUB["acme/summ-c"] = info("acme/summ-c", ["license:mit", "base_model:finetune:meta-llama/Llama-3.1-8B"], pipe="summarization")
HUB["acme/llama-trans"] = info("acme/llama-trans", ["license:apache-2.0", "base_model:finetune:meta-llama/Llama-3.1-8B"], pipe="translation")
ta, tr, per = fh.expand_tasks(TaskApi(), seed, tasks=["summarization", "translation"], per_cell=5, cap_per_task=2, log=lambda *a: None)
assert {r["model_id"] for r in ta} == {"acme/llama-summ", "acme/summ-b", "acme/llama-trans"}, [r["model_id"] for r in ta]   # no-license skipped, cap of 2 per task
assert per == {"summarization": 2, "translation": 1} and any("no license" in why for _, _, why in tr), (per, tr)
print("test_fetch_expand OK:", sorted(ids))