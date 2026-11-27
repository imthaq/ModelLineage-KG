"""Check every unverified model against the live Hub (license + base model).
  clean matches  -> appended to Dataset/gold_set_to_verify.csv (verified_by = auto-hf-api)
  everything else -> Dataset/hub_check_review.csv  (decide by hand, never auto-labelled)
Usage: python Code/verify_against_hub.py [seed_csv]      optional env var HF_TOKEN
"""
import csv, os, sys, shutil, time, datetime
from huggingface_hub import HfApi
from huggingface_hub.utils import RepositoryNotFoundError
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
seed = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "Dataset", "curated_seed_models.csv")
gold = os.path.join(ROOT, "Dataset", "gold_set_to_verify.csv")
review = os.path.join(ROOT, "Dataset", "hub_check_review.csv")
HEAD = ["model_id","hub_url","kg_license_raw","kg_base_models","verified_license","verified_base_model",
        "correct? (Y/N)","verified_by","date","note"]
api = HfApi(token=os.environ.get("HF_TOKEN"))

done = set()
if os.path.exists(gold):
    shutil.copy(gold, gold + ".bak")
    done = {r["model_id"].strip() for r in csv.DictReader(open(gold, encoding="utf-8-sig"))}

def facts(mid):
    info = api.model_info(mid); cd = info.card_data
    lic = (getattr(cd, "license", None) or "") if cd else ""
    if isinstance(lic, list): lic = lic[0] if lic else ""
    if lic == "other" and cd is not None and getattr(cd, "license_name", None): lic = "other:" + str(cd.license_name)
    bases = sorted({(t.split(":", 2)[2] if t.count(":") >= 2 else t.split(":", 1)[1])
                    for t in (info.tags or []) if t.startswith("base_model:")})
    return str(lic).lower(), bases

new_gold, new_review = [], []
rows = list(csv.DictReader(open(seed, encoding="utf-8-sig")))
for i, r in enumerate(rows):
    mid = r["model_id"]
    if mid in done: continue
    kg_lic = r["raw_license"].lower(); kg_bases = sorted(b for b in r["base_models"].split(";") if b)
    row = {"model_id": mid, "hub_url": "https://huggingface.co/" + mid, "kg_license_raw": r["raw_license"],
           "kg_base_models": r["base_models"], "verified_by": "auto-hf-api",
           "date": datetime.date.today().isoformat(), "verified_license": "", "verified_base_model": "",
           "correct? (Y/N)": "", "note": ""}
    try:
        lic, bases = facts(mid)
        row["verified_license"], row["verified_base_model"] = lic, ";".join(bases)
        if lic == kg_lic and bases == kg_bases:
            row["correct? (Y/N)"] = "Y"; new_gold.append(row)
        else:
            if lic != kg_lic: row["note"] += "LICENSE differs (hub: %s). " % (lic or "none")
            if bases != kg_bases: row["note"] += "BASE differs (hub: %s). " % (";".join(bases) or "none")
            new_review.append(row)
    except RepositoryNotFoundError:
        row["verified_license"] = "404"; row["note"] = "404 on Hub - remove model"; new_review.append(row)
    except Exception as e:
        row["note"] = "ERROR %s" % e; new_review.append(row)
    time.sleep(0.2)
    if i % 20 == 0: print(i, "/", len(rows))

if new_gold:
    exists = os.path.exists(gold)
    with open(gold, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=HEAD)
        if not exists: w.writeheader()
        for r in new_gold: w.writerow(r)
with open(review, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=HEAD); w.writeheader()
    for r in new_review: w.writerow(r)
print("auto-verified:", len(new_gold), "| need a human decision:", len(new_review))