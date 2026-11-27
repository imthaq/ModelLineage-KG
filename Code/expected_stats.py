"""Independent, rdflib-free re-implementation of the ModelLineage-KG build logic.

PURPOSE: a second, separate calculation of every count the build reports (stored / inferred / total triples,
roots, ancestor pairs, license conflicts ...).  After `python3 Code/build_kg.py` the numbers in
RDF_Knowledge_Graph/stats.json must equal the numbers printed here:

    python3 Code/expected_stats.py --compare

Use  --legacy  to reproduce the Iteration-1 *first submission* logic (no BaseLink evidence nodes, no rule R4c);
that mode returned 2,265 stored / 922 inferred triples on the original 143-model seed (regression check).
"""
import csv, json, os, re, sys, collections
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kg_common import load_licenses, edge_source_map, normalise_row, FAMILIES, DATASET_CSV  # shared, rdflib-free helpers

def compute(csv_path=None, legacy=False):
    csv_path = csv_path or DATASET_CSV
    rows = [normalise_row(r, legacy) for r in csv.DictReader(open(csv_path, encoding="utf-8-sig"))]
    lic = load_licenses(rows)
    status, esrc = edge_source_map()
    ids = [r["model_id"] for r in rows]; idset = set(ids)
    base = {r["model_id"]: r["bases"] for r in rows}
    for m, bs in base.items():
        for b in bs: assert b in idset, f"dangling base {b} of {m}"
    T = set()                                   # stored triples (string tuples; set semantics like rdflib)
    slug = lambda s: s.replace("/", "__")
    for r in rows:
        mid = r["model_id"]; m = ("model", slug(mid))
        T |= {(m, "type", "Model"), (m, "label", mid), (m, "modelId", mid),
              (m, "verificationStatus", status.get(mid, "seed-unverified")),
              (m, "createdBy", ("author", mid.split("/")[0])), (m, "hasSource", ("source", slug(mid))),
              (("source", slug(mid)), "type", "SourceRecord"), (("source", slug(mid)), "label", "Model card: " + mid),
              (("source", slug(mid)), "hubUrl", "https://huggingface.co/" + mid),
              (m, "hasLicense", ("license", lic[r["raw_license"]]["license_id"])),
              (m, "supportsTask", ("task", r["pipeline_tag"]))}
        for b in r["bases"]:
            T.add((m, "derivedFrom", ("model", slug(b))))
            if not legacy:
                ln = ("link", slug(mid) + "__" + slug(b))
                src = r["base_source"] or esrc(mid)
                T |= {(m, "hasBaseLink", ln), (ln, "type", "BaseLink"), (ln, "linkTarget", ("model", slug(b))),
                      (ln, "baseLinkSource", src)}
        if r["relation"]: T.add((m, "type", r["relation"]))
        for d in r["datasets"]: T.add((m, "trainedOn", ("dataset", slug(d))))
        for l in r["languages"]: T.add((m, "supportsLanguage", ("lang", l)))
        if r["family_root"]: T.add((m, "belongsToFamily", ("family", r["family_root"])))
    for raw in {r["raw_license"] for r in rows}:
        L = lic[raw]; l = ("license", L["license_id"])
        T |= {(l, "type", "License"), (l, "label", L["label"]), (l, "licenseId", L["license_id"]), (l, "rawLicense", raw),
              (l, "hasTier", L["tier"]), (l, "commercialUse", L["commercial_use"])}
    for f in {r["family_root"] for r in rows if r["family_root"]}: T |= {(("family", f), "type", "ModelFamily"), (("family", f), "label", f)}
    for t in {r["pipeline_tag"] for r in rows}: T |= {(("task", t), "type", "Task"), (("task", t), "label", t)}
    for d in {d for r in rows for d in r["datasets"]}:
        x = ("dataset", slug(d)); T |= {(x, "type", "Dataset"), (x, "label", d), (x, "hubUrl", "https://huggingface.co/datasets/" + d)}
    for l in {l for r in rows for l in r["languages"]}:
        x = ("lang", l); T |= {(x, "type", "Language"), (x, "languageCode", l), (x, "label", l)}
    for a in {i.split("/")[0] for i in ids}:
        x = ("author", a); T |= {(x, "type", "Author"), (x, "label", a), (x, "hubUrl", "https://huggingface.co/" + a)}
    # ---------------- inference ----------------
    rank = {"UnknownTier": 0, "PermissiveTier": 1, "ConditionalTier": 2, "NonCommercialTier": 3}
    trank = {mid: rank[lic[r["raw_license"]]["tier"]] for r in rows for mid in [r["model_id"]]}
    lid = {r["model_id"]: lic[r["raw_license"]]["license_id"] for r in rows}
    memo = {}
    def anc(m):
        if m not in memo:
            s = set()
            for b in base[m]: s |= {b} | anc(b)
            memo[m] = s
        return memo[m]
    A = {m: anc(m) for m in ids}
    I = set()
    for m in ids:
        for a in A[m]: I |= {(("model", slug(m)), "descendsFrom", ("model", slug(a))), (("model", slug(a)), "ancestorOf", ("model", slug(m)))}
        for b in base[m]: I.add((("model", slug(b)), "hasDerivedModel", ("model", slug(m))))
        if base[m]: I.add((("model", slug(m)), "type", "DerivedModel"))
    famroot = {r["model_id"]: r["family_root"] for r in rows}
    for m in ids:
        if base[m]:
            for a in A[m]:
                if famroot[a] and not base[a]: I.add((("model", slug(m)), "belongsToFamily", ("family", famroot[a])))
    NAMED = {"Llama", "Mistral", "Qwen", "Gemma"}                      # R7 primary family
    def fams(m): return {famroot[a] for a in A[m] | {m} if not base[a] and famroot[a]}
    for m in ([] if legacy else ids):                                   # R7 did not exist in the first build (--legacy)
        named = fams(m) & NAMED
        pf = next(iter(named)) if len(named) == 1 else ("Mixed" if len(named) > 1 else "Other")
        I.add((("model", slug(m)), "primaryFamily", ("family", pf)))
        if pf in ("Mixed", "Other"): I |= {(("family", pf), "type", "ModelFamily"), (("family", pf), "label", pf)}
    ds = {r["model_id"]: r["datasets"] for r in rows}
    for m in ids:
        for a in A[m]:
            for d in ds[a]: I.add((("model", slug(m)), "indirectlyTrainedOn", ("dataset", slug(d))))
    for m in ids:
        if not base[m]: I.add((("model", slug(m)), "type", "FoundationModel"))
    restricted = collections.defaultdict(set)
    for m in ids:
        for a in A[m]:
            if trank[a] > trank[m] and (trank[m] >= 1 or trank[a] >= 2):
                restricted[m].add(a)
                I |= {(("model", slug(m)), "potentiallyRestrictedBy", ("model", slug(a))),
                      (("model", slug(m)), "restrictionLicense", ("license", lid[a]))}
    if not legacy:     # R4c: root-cause restricting ancestors (no restricting ancestor of their own above them)
        for m, rs in restricted.items():
            for a in rs:
                if not any(b in A[a] for b in rs if b != a): I.add((("model", slug(m)), "primaryRestriction", ("model", slug(a))))
    for m in ids:                                                      # R8
        for a in A[m]:
            if trank[a] == 0: I.add((("model", slug(m)), "unknownLicenseAncestor", ("model", slug(a))))
    tname = {0: "UnknownTier", 1: "PermissiveTier", 2: "ConditionalTier", 3: "NonCommercialTier"}
    for m in ids:
        I.add((("model", slug(m)), "effectiveTier", tname[max([trank[m]] + [trank[a] for a in A[m]])]))
    depth = {}
    def dep(n):
        if n not in depth: depth[n] = 1 + max((dep(b) for b in base[n]), default=-1)
        return depth[n]
    for m in ids: I.add((("model", slug(m)), "generation", dep(m)))
    I -= T
    pairs = sum(len(v) for v in A.values())
    return {"models": len(ids), "stored_instance_triples": len(T), "inferred_triples": len(I),
            "closure_pairs_expected": pairs, "max_generation": max(depth.values()),
            "roots": sum(1 for m in ids if not base[m]), "restricted_models": len(restricted),
            "restriction_pairs": sum(len(v) for v in restricted.values())}

if __name__ == "__main__":
    legacy = "--legacy" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    res = compute(args[0] if args else None, legacy)
    print(json.dumps(res, indent=2))
    if "--compare" in sys.argv:
        got = json.load(open(P("RDF_Knowledge_Graph", "stats.json")))
        bad = {k: (res[k], got.get(k)) for k in ("models", "stored_instance_triples", "inferred_triples", "closure_pairs_expected", "max_generation") if res[k] != got.get(k)}
        print("MATCH with stats.json" if not bad else f"MISMATCH (expected, got): {bad}"); sys.exit(1 if bad else 0)
