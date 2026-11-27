"""Expand the 153-model seed to 200-300 models with REAL Hub metadata (run on a machine that can reach huggingface.co).

    pip install huggingface_hub pandas
    export HF_TOKEN=hf_xxx            # optional, avoids rate limits; gated repos still need access
    python3 Code/fetch_hub_expand.py                    # default: target 260 models
    python3 Code/fetch_hub_expand.py --target 280 --per-root 4
    KG_DATASET=Dataset/expanded_models.csv ./run_all.sh # rebuild + re-check everything on the expanded data

What it does
  1. keeps every row of Dataset/curated_seed_models.csv unchanged (so existing verification statuses stay valid)
  2. for each lineage root of the seed (Llama / Mistral / Qwen / Gemma ...), asks the Hub for its most-downloaded
     fine-tunes / quantized / adapter / merged children  (filter=base_model:<relation>:<root>)  -> new derived models
  3. adds extra TASKS (summarization, translation, question-answering, token-classification, text-classification,
     fill-mask ...) by searching the four family names with pipeline_tag=<task>; only models whose lineage ends in one of
     the four families are kept (so unrelated T5 / BERT summarisers are rejected)
  4. closes the set under ancestors (every base model is fetched with model_info and added, up to --max-depth levels);
     a candidate with an unreachable / gated / deleted ancestor is rejected, so no dangling or false-root models appear
  5. converts each Hub record to the seed CSV format (license from the license tag, 'other' -> other:<license_name>,
     base models + relation from the base_model:<relation>:<id> tags, datasets from dataset:* tags, ISO-639-1 languages)
  6. writes Dataset/expanded_models.csv, appends the new rows to Dataset/gold_set_to_verify.csv (verified_by = auto-hf-api,
     correct = Y: the facts come straight from the Hub API, so every new base link has evidence level hub-metadata) and logs
     rejected candidates to Dataset/expanded_rejected.csv

Every function takes the API object as an argument, so the logic is unit-tested offline on a fake Hub (Code/test_fetch_expand.py).
"""
import csv, os, sys, time, datetime, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kg_common import ISO639_1, guess_family, P

REL_OK = {"finetune", "adapter", "merge", "quantized"}
LICENSE_ALIASES = {"other:tongyi-qianwen": "other:qwen", "other:tongyi-qianwen-license-agreement": "other:qwen",
                   "other:gemma-terms-of-use": "gemma", "other:gemma": "gemma",
                   "other:llama2": "llama2", "other:llama3": "llama3", "other:llama3.1": "llama3.1",
                   "other:llama3.2": "llama3.2", "other:llama3.3": "llama3.3"}
EXTRA_TASKS = ["summarization", "translation", "question-answering", "token-classification", "text-classification",
               "fill-mask", "text2text-generation", "feature-extraction"]
HEAD = ["model_id", "raw_license", "pipeline_tag", "base_models", "relation", "datasets", "languages", "family_root"]
GOLD_HEAD = ["model_id", "hub_url", "kg_license_raw", "kg_base_models", "verified_license", "verified_base_model",
             "correct? (Y/N)", "verified_by", "date", "note"]

def tag_bases(tags):
    """base_model:<relation>:<org/name> tags -> ({base ids}, relation).  The bare 'base_model:<id>' tag is ignored when the
    typed one exists (the Hub emits both)."""
    typed, bare, rel = [], [], ""
    for t in tags or []:
        if not t.startswith("base_model:"): continue
        parts = t.split(":", 2)
        if len(parts) == 3 and parts[1] in REL_OK:
            typed.append(parts[2]); rel = rel or parts[1]
        elif len(parts) == 2 or (len(parts) == 3 and parts[1] not in REL_OK):
            bare.append(t.split(":", 1)[1])
    return sorted(set(typed or bare)), rel

def info_to_row(info):
    """huggingface_hub ModelInfo (or any object with the same attributes) -> CSV row dict."""
    tags = list(getattr(info, "tags", None) or [])
    cd = getattr(info, "card_data", None)
    lic = next((t.split(":", 1)[1] for t in tags if t.startswith("license:")), "")
    if not lic and cd is not None:
        l = getattr(cd, "license", None); lic = (l[0] if isinstance(l, list) and l else l) or ""
    lic = str(lic).lower()
    if lic == "other":
        name = getattr(cd, "license_name", None) if cd is not None else None
        lic = ("other:" + str(name).lower()) if name else "other"
    lic = LICENSE_ALIASES.get(lic, lic)
    bases, rel = tag_bases(tags)
    mid = getattr(info, "id", None) or getattr(info, "modelId")
    return dict(model_id=mid, raw_license=lic, pipeline_tag=getattr(info, "pipeline_tag", None) or "text-generation",
                base_models=";".join(bases), relation=(rel or "finetune") if bases else "",
                datasets=";".join(t.split(":", 1)[1] for t in tags if t.startswith("dataset:")),
                languages=";".join(t for t in tags if t in ISO639_1), family_root="")

def lineage_roots(rows_by_id, mid, seen=()):
    """Set of root ids reachable from mid inside rows_by_id (None if some base is missing)."""
    r = rows_by_id[mid]
    if not r["base_models"]: return {mid}
    out = set()
    for b in r["base_models"].split(";"):
        if b not in rows_by_id or b in seen or b == mid: return None
        sub = lineage_roots(rows_by_id, b, seen + (mid,))
        if sub is None: return None
        out |= sub
    return out

def close_candidate(api, cand_id, rows_by_id, rejected, max_depth=4, sleep=0.0):
    """Fetch cand_id and all its ancestors that are not yet known.  Returns dict id->row of NEW rows, or None if rejected."""
    new, todo = {}, [(cand_id, 0)]
    while todo:
        mid, depth = todo.pop()
        if mid in rows_by_id or mid in new: continue
        if depth > max_depth: rejected.append((cand_id, mid, "lineage deeper than --max-depth")); return None
        try:
            info = api.model_info(mid)
        except Exception as e:                       # gated, private, deleted, rate limit ...
            rejected.append((cand_id, mid, "model_info failed: %s" % str(e)[:80])); return None
        if sleep: time.sleep(sleep)
        row = info_to_row(info); new[mid] = row
        for b in row["base_models"].split(";"):
            if b: todo.append((b, depth + 1))
    merged = dict(rows_by_id); merged.update(new)
    roots = lineage_roots(merged, cand_id)
    if roots is None: rejected.append((cand_id, "", "cycle or dangling base")); return None
    if not any(guess_family(r) for r in roots):
        rejected.append((cand_id, ",".join(sorted(roots)), "lineage does not end in Llama/Mistral/Qwen/Gemma")); return None
    for r in new.values():
        if not r["base_models"]: r["family_root"] = guess_family(r["model_id"]) or "Other"
    return new

ERRORS = []

def _list(api, **kw):
    """api.list_models that survives huggingface_hub version differences (older: direction=-1 needed; newer: argument removed)
    and records errors instead of hiding them."""
    kw.setdefault("sort", "downloads")
    for extra in ({"direction": -1}, {}):
        try:
            return list(api.list_models(**kw, **extra))
        except TypeError:
            continue                                  # unknown keyword in this version -> retry without it
        except Exception as e:
            ERRORS.append("%s -> %s: %s" % (kw, type(e).__name__, str(e)[:150])); return []
    return []

def candidates(api, roots, per_root, per_task, rel_kinds=("finetune", "quantized", "adapter", "merge")):
    """Yield candidate model ids: children of each root (by relation kind) and family models for each extra task."""
    for root in roots:
        for rel in rel_kinds:
            for m in _list(api, filter="base_model:%s:%s" % (rel, root), limit=per_root):
                yield m.id
    for task in EXTRA_TASKS:
        for fam in ("llama", "mistral", "qwen", "gemma"):
            for m in _list(api, search=fam, pipeline_tag=task, limit=per_task):
                yield m.id

def expand(api, seed_rows, target=260, per_root=3, per_task=3, max_depth=4, sleep=0.0, log=print):
    rows_by_id = {r["model_id"]: r for r in seed_rows}
    roots = [r["model_id"] for r in seed_rows if not r["base_models"]]
    added, rejected, tried = [], [], set(rows_by_id)
    for cid in candidates(api, roots, per_root, per_task):
        if len(rows_by_id) >= target: break
        if cid in tried: continue
        tried.add(cid)
        new = close_candidate(api, cid, rows_by_id, rejected, max_depth, sleep)
        if new:
            rows_by_id.update(new); added.extend(new.values())
            log("+%d  %s  (total %d)" % (len(new), cid, len(rows_by_id)))
    return added, rejected

TASK_PASS = ["summarization", "translation", "question-answering", "text-classification", "token-classification",
             "text2text-generation", "feature-extraction", "sentence-similarity", "text-ranking", "fill-mask"]

def expand_tasks(api, base_rows, tasks=TASK_PASS, per_cell=2, cap_per_task=6, require_license=True, max_depth=4, sleep=0.0, log=print):
    """Task-diversity pass: for every lineage root x task ask the Hub for children with that pipeline_tag
    (filter=base_model:<rel>:<root>, pipeline_tag=<task>).  At most `cap_per_task` new models per task, so no task floods the data;
    models without a stated license are skipped (they would become 'unknown' tier-2 and create unverifiable restrictions)."""
    rows_by_id = {r["model_id"]: r for r in base_rows}
    roots = [r["model_id"] for r in base_rows if not r["base_models"]]
    added, rejected, tried, per_task = [], [], set(rows_by_id), {t: 0 for t in tasks}
    for task in tasks:
        for root in roots:
            if per_task[task] >= cap_per_task: break
            for rel in ("finetune", "adapter", "merge"):
                if per_task[task] >= cap_per_task: break
                for m in _list(api, filter="base_model:%s:%s" % (rel, root), pipeline_tag=task, limit=per_cell):
                    cid = m.id
                    if cid in tried or per_task[task] >= cap_per_task: continue
                    tried.add(cid)
                    new = close_candidate(api, cid, rows_by_id, rejected, max_depth, sleep)
                    if not new: continue
                    if require_license and not new[cid]["raw_license"]:
                        rejected.append((cid, "", "no license stated")); continue
                    new[cid]["pipeline_tag"] = new[cid]["pipeline_tag"] or task
                    rows_by_id.update(new); added.extend(new.values()); per_task[task] += 1
                    log("[%s] +%d  %s  (total %d)" % (task, len(new), cid, len(rows_by_id)))
    return added, rejected, per_task

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", default=P("Dataset", "curated_seed_models.csv"))
    ap.add_argument("--out", default=P("Dataset", "expanded_models.csv"))
    ap.add_argument("--target", type=int, default=260); ap.add_argument("--per-root", type=int, default=3)
    ap.add_argument("--per-task", type=int, default=3); ap.add_argument("--max-depth", type=int, default=4)
    ap.add_argument("--tasks-only", action="store_true", help="start from --base (e.g. Dataset/expanded_models.csv) and only add models for other tasks")
    ap.add_argument("--base", default=P("Dataset", "expanded_models.csv"))
    ap.add_argument("--cap-per-task", type=int, default=6)
    a = ap.parse_args()
    from huggingface_hub import HfApi
    api = HfApi(token=os.environ.get("HF_TOKEN"))
    if a.tasks_only:
        import shutil
        seed = list(csv.DictReader(open(a.base, encoding="utf-8-sig"))); a.out = a.base; shutil.copy(a.base, a.base + ".bak")
        added, rejected, per_task = expand_tasks(api, seed, cap_per_task=a.cap_per_task, max_depth=a.max_depth, sleep=0.1)
        print("new models per task:", per_task)
    else:
        seed = list(csv.DictReader(open(a.seed, encoding="utf-8-sig")))
        added, rejected = expand(api, seed, a.target, a.per_root, a.per_task, a.max_depth, sleep=0.1)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=HEAD); w.writeheader()
        for r in seed: w.writerow({k: r.get(k, "") for k in HEAD})
        for r in added: w.writerow({k: r.get(k, "") for k in HEAD})
    gold = P("Dataset", "gold_set_to_verify.csv"); today = datetime.date.today().isoformat()
    have = {r["model_id"] for r in csv.DictReader(open(gold, encoding="utf-8-sig"))} if os.path.exists(gold) else set()
    with open(gold, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=GOLD_HEAD)
        if not have: w.writeheader()
        for r in added:
            if r["model_id"] in have: continue
            w.writerow({"model_id": r["model_id"], "hub_url": "https://huggingface.co/" + r["model_id"], "kg_license_raw": r["raw_license"],
                        "kg_base_models": r["base_models"], "verified_license": r["raw_license"], "verified_base_model": r["base_models"],
                        "correct? (Y/N)": "Y", "verified_by": "auto-hf-api", "date": today,
                        "note": "fetched directly from the Hub API (fetch_hub_expand.py)"})
    with open(a.out.replace(".csv", "_rejected.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["candidate", "problem_model", "reason"]); w.writerows(rejected)
    tasks = {}
    for r in seed + added: tasks[r["pipeline_tag"]] = tasks.get(r["pipeline_tag"], 0) + 1
    print("seed %d + new %d = %d models -> %s | rejected %d | tasks %s" % (len(seed), len(added), len(seed) + len(added), a.out, len(rejected), tasks))
    if ERRORS:
        print("\n%d Hub call(s) failed, first errors:" % len(ERRORS)); [print("  ", e) for e in ERRORS[:5]]
        if not added: print("Nothing was added: check your internet / HF_TOKEN / huggingface_hub version (pip install -U huggingface_hub).")
    print("next (cmd):        set KG_DATASET=Dataset/expanded_models.csv  &&  powershell -ExecutionPolicy Bypass -File run_all.ps1")

if __name__ == "__main__": main()