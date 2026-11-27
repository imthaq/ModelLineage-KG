"""Convert the REAL Hub metadata dumps into Dataset/<out>.csv in the same format as curated_seed_models.csv.

    pip install datasets pandas
    python3 Code/prepare_from_hub.py Dataset/hub_subset.csv [--max 280] [--cards]
    python3 Code/build_kg.py Dataset/hub_subset.csv
    python3 Code/expected_stats.py Dataset/hub_subset.csv      # independent check of the counts

What it does (all steps are plain functions in this file and are unit-tested offline on a mock table, see Code/test_prepare.py):
  1. loads librarian-bots/hub_models_with_base_model_info and detects the column names (prints them; stops with a clear message if a
     required column is missing -- adjust COLUMN_ALIASES);  --cards also loads librarian-bots/model_cards_with_metadata to fill missing
     license / pipeline_tag from its tags
  2. keeps models whose id matches Llama / Mistral / Qwen / Gemma, preferring derived models with many downloads
  3. closes the set under ancestors (every base model that exists in the dump is added); a base that is NOT in the dump is dropped from the
     edge list and logged to <out>_dropped_links.csv; a model that loses ALL its bases is dropped (it would otherwise look like a false root)
  4. license = the 'license:*' tag (unknown strings are normalised later by Code/kg_common.py, nothing crashes); languages = tags that are
     real ISO 639-1 codes only; datasets = 'dataset:*' tags; base_source = 'hub-metadata' (the edge comes from the Hub base_model field)
STATUS: written against the documented dataset schema; the Hub was not reachable when this was prepared, so the dataset-loading part
(main) has NOT been run against the real dump. The selection/cleaning logic below HAS been tested on a mock table.
"""
import sys, re, ast, csv, os
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kg_common import ISO639_1, guess_family

COLUMN_ALIASES = dict(id=["modelId", "id", "model_id"], tags=["tags"], pipe=["pipeline_tag"], downloads=["downloads"],
                      base=["base_model", "base_models"], rel=["base_model_relation", "relation"])
REL_OK = {"finetune", "adapter", "merge", "quantized"}

def detect_columns(df):
    cols, missing = {}, []
    for k, names in COLUMN_ALIASES.items():
        hit = next((n for n in names if n in df.columns), None)
        if hit: cols[k] = hit
        elif k in ("id", "tags", "base"): missing.append(k)
    if missing: raise SystemExit(f"required column(s) {missing} not found; columns are {list(df.columns)} -- edit COLUMN_ALIASES")
    return cols

def as_list(v):
    """base_model can be None, NaN, 'a/b', ['a/b','c/d'], ndarray or the string \"['a/b', 'c/d']\"."""
    if v is None or (isinstance(v, float) and pd.isna(v)): return []
    if isinstance(v, str):
        v = v.strip()
        if v.startswith("["):
            try: v = ast.literal_eval(v)
            except Exception: v = [v.strip("[]'\" ")]
        else: v = [v]
    try: items = list(v)
    except TypeError: return []
    return [str(x).strip() for x in items if str(x).strip() and str(x).strip().lower() != "none"]

def tags_of(r, cols):
    t = r.get(cols["tags"]); return [str(x) for x in t] if t is not None and not (isinstance(t, float) and pd.isna(t)) else []

def license_of(tags): return next((t.split(":", 1)[1] for t in tags if t.startswith("license:")), "")
def datasets_of(tags): return [t.split(":", 1)[1] for t in tags if t.startswith("dataset:")]
def languages_of(tags): return [t for t in tags if t in ISO639_1]

def build_rows(df, cols, max_models=280, extra=None):
    """Returns (rows, dropped_links).  `extra` optionally maps model_id -> (license, pipeline_tag) from the model-cards dump."""
    extra = extra or {}
    recs = {}
    for _, r in df.iterrows():
        mid = str(r[cols["id"]]);  tg = tags_of(r, cols)
        lic, pipe = license_of(tg), r.get(cols["pipe"]) if "pipe" in cols else None
        if (not lic or not isinstance(pipe, str) or not pipe) and mid in extra:
            lic = lic or extra[mid][0]; pipe = pipe if isinstance(pipe, str) and pipe else extra[mid][1]
        rel = str(r.get(cols["rel"]) or "").strip().lower() if "rel" in cols else ""
        dl = r.get(cols["downloads"]) if "downloads" in cols else 0
        recs[mid] = dict(model_id=mid, raw_license=lic, pipeline_tag=pipe if isinstance(pipe, str) and pipe else "text-generation",
                         bases=as_list(r[cols["base"]]), relation=rel if rel in REL_OK else "", datasets=datasets_of(tg),
                         languages=languages_of(tg), downloads=0 if dl is None or (isinstance(dl, float) and pd.isna(dl)) else dl)
    dropped, valid = [], {}
    def resolve(m, stack=()):
        """True if m can be kept: no bases, or at least one base that is in the dump and itself resolvable (cycle-safe)."""
        if m in valid: return valid[m]
        if m in stack: return False
        rec = recs[m]
        if not rec["bases"]: valid[m] = True; return True
        ok = [b for b in rec["bases"] if b in recs and b != m and resolve(b, stack + (m,))]
        for b in rec["bases"]:
            if b not in ok: dropped.append((m, b, "base not in dump / unresolvable / cycle"))
        rec["bases"] = ok; valid[m] = bool(ok)
        return valid[m]
    for m in list(recs): resolve(m)
    cand = [m for m in recs if valid.get(m) and guess_family(m) and recs[m]["bases"]]
    cand.sort(key=lambda m: -recs[m]["downloads"])
    chosen = set()
    def closure(m):
        out, todo = set(), [m]
        while todo:
            x = todo.pop()
            if x in out: continue
            out.add(x); todo.extend(recs[x]["bases"])
        return out
    for m in cand:
        if len(chosen) >= max_models: break
        chosen |= closure(m)
    rows = []
    for m in sorted(chosen):
        r = recs[m]
        rows.append(dict(model_id=m, raw_license=r["raw_license"], pipeline_tag=r["pipeline_tag"], base_models=";".join(r["bases"]),
                         relation=(r["relation"] or "finetune") if r["bases"] else "", datasets=";".join(r["datasets"]),
                         languages=";".join(r["languages"]), family_root=(guess_family(m) or "Other") if not r["bases"] else "",
                         base_source="hub-metadata" if r["bases"] else ""))
    return rows, dropped

COLS_OUT = ["model_id", "raw_license", "pipeline_tag", "base_models", "relation", "datasets", "languages", "family_root", "base_source"]

def main():
    from datasets import load_dataset
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args: raise SystemExit(__doc__)
    out = args[0]; mx = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 280
    df = load_dataset("librarian-bots/hub_models_with_base_model_info", split="train").to_pandas()
    print("columns:", df.columns.tolist()); cols = detect_columns(df)
    extra = {}
    if "--cards" in sys.argv:
        cd = load_dataset("librarian-bots/model_cards_with_metadata", split="train").to_pandas()
        c2 = detect_columns(cd.assign(base_model=None)) if "base_model" not in cd.columns else detect_columns(cd)
        for _, r in cd.iterrows():
            tg = tags_of(r, c2); p = r.get(c2["pipe"]) if "pipe" in c2 else None
            extra[str(r[c2["id"]])] = (license_of(tg), p if isinstance(p, str) else "")
    rows, dropped = build_rows(df, cols, mx, extra)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS_OUT); w.writeheader(); w.writerows(rows)
    with open(out.replace(".csv", "_dropped_links.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["model_id", "base", "reason"]); w.writerows(dropped)
    print(len(rows), "models ->", out, "|", len(dropped), "unresolvable base links logged | roots:", sum(1 for r in rows if not r["base_models"]))

if __name__ == "__main__": main()
