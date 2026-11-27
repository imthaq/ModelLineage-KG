"""Run every SPARQL_Queries/Q*.rq against RDF_Knowledge_Graph/kg_full.ttl; write Results/*.csv and Results/query_results.md"""
import glob, os, csv, sys
from rdflib import Graph
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
g = Graph().parse(os.path.join(ROOT, "RDF_Knowledge_Graph", "kg_full.ttl"))
md = ["# SPARQL query results (executed on kg_full.ttl = ontology + stored + inferred)\n"]
summary = []
for f in sorted(glob.glob(os.path.join(ROOT, "SPARQL_Queries", "Q*.rq"))):
    name = os.path.basename(f)[:-3]; text = open(f).read()
    res = g.query(text)
    md.append(f"\n## {name}\n\n```sparql\n{text.strip()}\n```\n")
    if res.type == "ASK":
        md.append(f"**Result: {bool(res.askAnswer)}**\n"); summary.append((name, 1)); continue
    cols = [str(v) for v in res.vars]
    rows = [[("" if v is None else str(v)) for v in r] for r in res]
    with open(os.path.join(ROOT, "Results", name + ".csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(cols); w.writerows(rows)
    summary.append((name, len(rows)))
    md.append(f"**{len(rows)} row(s)**\n\n| " + " | ".join(cols) + " |\n|" + "---|" * len(cols))
    for r in rows[:25]: md.append("| " + " | ".join(r) + " |")
    if len(rows) > 25: md.append(f"\n_(first 25 of {len(rows)} rows shown; full result in Results/{name}.csv)_")
open(os.path.join(ROOT, "Results", "query_results.md"), "w").write("\n".join(md) + "\n")
for n, c in summary: print(f"{n:32s} {c} rows")
