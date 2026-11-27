"""rdflib-free expected row counts / key rows for the queries, computed straight from the CSV (cross-check for Results/*.csv)."""
import csv, collections, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kg_common import *
rows=[normalise_row(r) for r in csv.DictReader(open(DATASET_CSV,encoding="utf-8-sig"))]
lic=load_licenses(rows); status,esrc=edge_source_map()
R={r["model_id"]:r for r in rows}; rank={"UnknownTier":0,"PermissiveTier":1,"ConditionalTier":2,"NonCommercialTier":3}
T={m:rank[lic[r["raw_license"]]["tier"]] for m,r in R.items()}; L={m:lic[r["raw_license"]]["license_id"] for m,r in R.items()}
def anc(m,s=None):
    s=set() if s is None else s
    for b in R[m]["bases"]:
        if b not in s: s.add(b); anc(b,s)
    return s
A={m:anc(m) for m in R}
fam={}
for m in R:
    roots=[a for a in A[m]|{m} if not R[a]["bases"]]; fam[m]={R[a]["family_root"] for a in roots}
out={}
out["Q01"]=sorted((m,R[m]["pipeline_tag"]) for m in R if "mistralai/Mistral-7B-v0.1" in A[m] and R[m]["pipeline_tag"]!="text-generation")
restr={m:{a for a in A[m] if T[a]>T[m] and (T[m]>=1 or T[a]>=2)} for m in R}; restr={m:v for m,v in restr.items() if v}
out["Q02"]=sorted((a,"root cause" if not any(b in A[a] for b in restr["deepseek-ai/DeepSeek-R1-Distill-Llama-70B"] if b!=a) else "pass-through") for a in restr["deepseek-ai/DeepSeek-R1-Distill-Llama-70B"])
prim={m:{a for a in v if not any(b in A[a] for b in v if b!=a)} for m,v in restr.items()}
out["Q06"]=sorted((m,L[m],a,L[a]) for m,v in prim.items() for a in v if L[m] in("mit","apache-2.0"))
out["Q15"]=sorted({(m,b,esrc(m)) for m in restr for b in R[m]["bases"]},key=lambda x:(x[2],x[0]))
ch=[]
for m,r in R.items():
    for b in r["bases"]:
        if L[m]!=L[b]: ch.append((m,L[m],b,L[b],"license not stated on one side" if 0 in (T[m],T[b]) else "stricter than parent" if T[m]>T[b] else "more permissive than parent" if T[m]<T[b] else "same tier"))
out["Q16"]=sorted(ch,key=lambda x:(x[4],x[0]))
ds=[m for m in R if "HuggingFaceH4/ultrachat_200k" in R[m]["datasets"] and "Mistral" in fam[m] and "en" in R[m]["languages"]]
out["Q03"]=sorted(ds)
ft=collections.Counter()
for m in R:
    et=max([T[m]]+[T[a] for a in A[m]])
    named=fam[m]&{"Llama","Mistral","Qwen","Gemma"}; pf=next(iter(named)) if len(named)==1 else ("Mixed" if len(named)>1 else "Other")   # rule R7
    ft[(pf,et)]+=1
out["Q05"]=sorted(ft.items())
out["Q09_models"]=sorted((m,R[m]["pipeline_tag"]) for m in R if R[m]["pipeline_tag"] in ("image-text-to-text","feature-extraction","text-ranking","sentence-similarity","text-classification"))
for k,v in out.items():
    print(f"## {k}: {len(v)} row(s)")
    for x in v: print("  ",x)
print("tasks:",sorted({r['pipeline_tag'] for r in rows}))
print("evidence counts:",collections.Counter((r["base_source"] or esrc(r["model_id"])) for r in rows for b in r["bases"]))
