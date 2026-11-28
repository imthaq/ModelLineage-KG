"""Run the Iteration 2 SPARQL queries (SPARQL_Queries/iter2/Q*.rq) -> Results/iteration2/Q*.csv + iter2_query_results.md

Graph = ontology + stored + inferred (+ kg_predicted.ttl when it exists, labelled ml:Predicted).
"""
import csv
import glob
import os

from rdflib import Graph

from kgqa.paths import KG_DIR, SPARQL_ITER2, RESULTS2, ensure_dirs, write_text
from kgqa.qa.kg_store import KGStore


def main():
    ensure_dirs()
    st = KGStore()
    g = st.full
    pred = KG_DIR / "kg_predicted.ttl"
    if pred.exists():
        for t in Graph().parse(str(pred), format="turtle"):
            g.add(t)
    md = ["# Iteration 2 SPARQL results\n"]
    for f in sorted(glob.glob(str(SPARQL_ITER2 / "Q*.rq"))):
        name = os.path.basename(f)[:-3]
        text = open(f, encoding="utf-8").read()
        res = g.query(text)
        cols = [str(v) for v in res.vars]
        rows = [["" if v is None else str(v) for v in r] for r in res]
        with open(RESULTS2 / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n"); w.writerow(cols); w.writerows(rows)
        md.append(f"\n## {name}\n\n```sparql\n{text.strip()}\n```\n\n**{len(rows)} row(s)**\n\n| " + " | ".join(cols) + " |\n|" + "---|" * len(cols))
        md += ["| " + " | ".join(r) + " |" for r in rows[:15]]
        print(f"{name:45s} {len(rows)} rows")
    write_text(RESULTS2 / "iter2_query_results.md", "\n".join(md) + "\n")


if __name__ == "__main__":
    main()
