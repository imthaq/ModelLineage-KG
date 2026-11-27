"""Flag base links that look wrong, for a manual check on the Hub.   python Code/check_base_links.py [Dataset/expanded_models.csv]
Heuristics on the model ids (no network):
  size    : the child id names a parameter size (8B, 70B, 0.5B ...) but none of its bases names the same size
  version : the child id names a Llama version (3, 3.1, 3.2, 3.3) but none of its bases names that version
Merges are skipped for the size test (their parents legitimately differ).  Writes Dataset/base_link_review.csv (empty 'hub_says' / 'decision'
columns for you to fill in after opening the pages) and prints the rows."""
import csv, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kg_common import DATASET_CSV, P
SIZE = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s?[bB](?![a-zA-Z])")
VER = re.compile(r"(?:llama|(?<![a-z])l)[-_]?(3(?:[._-]?\d{1,2})?)(?![\d])", re.I)
KNOWN_OK = {"meta-llama/Llama-3.3-70B-Instruct"}      # verified: Llama 3.3 70B Instruct is post-trained from the Llama 3.1 70B base
def sizes(s): return {x for x in SIZE.findall(s.split("/", 1)[-1].replace("_", "-"))}
def vers(s):
    out = set()
    for m in VER.findall(s.split("/", 1)[-1]):
        d = re.sub(r"[^\d]", "", m)                  # "3.3", "33", "3.33" -> 3.3 ; bare "3" is ambiguous and ignored
        if len(d) >= 2: out.add("3." + d[1])
    return out
rows = list(csv.DictReader(open(sys.argv[1] if len(sys.argv) > 1 else DATASET_CSV, encoding="utf-8-sig")))
out = []
for r in rows:
    bases = [b for b in r["base_models"].split(";") if b]
    if not bases or r["model_id"] in KNOWN_OK: continue
    cs, cv = sizes(r["model_id"]), vers(r["model_id"])
    why = []
    if r["relation"] != "merge" and cs and not any(cs & sizes(b) for b in bases) and any(sizes(b) for b in bases): why.append("size: child %s vs bases %s" % (sorted(cs), sorted(set().union(*[sizes(b) for b in bases]))))
    if cv and bases and not any(cv & vers(b) for b in bases) and any(vers(b) for b in bases) and r["relation"] != "merge": why.append("version: child %s vs bases %s" % (sorted(cv), sorted(set().union(*[vers(b) for b in bases]))))
    if why: out.append([r["model_id"], r["relation"], ";".join(bases), " | ".join(why), "https://huggingface.co/" + r["model_id"], "", ""])
with open(P("Dataset", "base_link_review.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["model_id", "relation", "base_models_in_kg", "why_flagged", "hub_page", "hub_says (base model)", "decision (keep / fix / drop)"]); w.writerows(out)
for o in out: print("%-62s %-9s %s\n    %s" % (o[0], o[1], o[2], o[3]))
print("\n%d of %d derived models flagged -> Dataset/base_link_review.csv" % (len(out), sum(1 for r in rows if r["base_models"])))
