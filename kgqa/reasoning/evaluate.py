"""Evaluate link prediction on held-out derivedFrom links.   python -m kgqa.reasoning.evaluate

Writes Results/iteration2/link_prediction_metrics.{csv,md}, link_prediction_test_details.csv and Models/transe_model.npz
"""
import argparse
import csv
import itertools
import json

import numpy as np
from rdflib import URIRef

from kgqa.paths import ML, RESULTS2, MODELS_DIR, ensure_dirs, write_text
from kgqa.reasoning.dataset import build_kgdata, load_stored
from kgqa.reasoning.hybrid import Ranker, Weights, rank_of
from kgqa.reasoning.rules import LineageIndex, hard_filter
from kgqa.reasoning.transe import TransE


def root_families(g, data):
    out = {}
    for m in data.models:
        fams = {str(f).rsplit("/", 1)[-1] for f in g.objects(URIRef(data.entities[m]), ML.belongsToFamily)}
        if fams:
            out[m] = fams
    return out


def metrics(ranks):
    r = np.array(ranks, dtype=float)
    return {"n": len(r), "MRR": float((1 / r).mean()), "Hits@1": float((r <= 1).mean()), "Hits@3": float((r <= 3).mean()),
            "Hits@10": float((r <= 10).mean()), "MeanRank": float(r.mean()), "MedianRank": float(np.median(r))}


def evaluate_links(ranker, data, links, w, mode):
    ranks = []
    for c, b in links:
        excl = data.known_bases(c) - {b}
        fn = {"popularity": ranker.rank_popularity, "embedding": ranker.rank_embedding}.get(mode)
        s = fn(c, excl) if fn else (ranker.rank_rules(c, excl, w) if mode == "rules" else ranker.rank_hybrid(c, excl, w))
        ranks.append(rank_of(s, ranker.cand, b))
    return ranks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dim", type=int, default=50)
    ap.add_argument("--epochs", type=int, default=300)
    ap.add_argument("--margin", type=float, default=1.0)
    ap.add_argument("--lr", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    ensure_dirs()
    g = load_stored()
    data = build_kgdata(g, seed=a.seed)
    print(f"entities={len(data.entities)} train_triples={len(data.train)} links: train={len(data.train_links)} "
          f"val={len(data.val_links)} test={len(data.test_links)}")
    model = TransE(len(data.entities), len(data.relations), a.dim, a.margin, a.lr, a.seed)
    hist = model.fit(data.train, a.epochs)
    print(f"TransE trained: loss {hist[0]:.3f} -> {hist[-1]:.3f}")
    model.save(MODELS_DIR / "transe_model.npz")
    index = LineageIndex(data.model_label, data.train_links, root_families(g, data))   # held-out links stay hidden
    ranker = Ranker(data, model, index)

    # tune soft-rule weights on the VALIDATION links only
    best, best_mrr = Weights(), -1
    for ws, wn, wa in itertools.product([0, 0.5, 1.0], [0, 0.5, 1.0, 2.0], [0, 0.3, 0.6]):
        w = Weights(1.0, ws, wn, wa)
        mrr = metrics(evaluate_links(ranker, data, data.val_links, w, "hybrid"))["MRR"]
        if mrr > best_mrr:
            best, best_mrr = w, mrr
    print(f"best weights on validation: {best}  (val MRR {best_mrr:.3f})")

    rows = []
    for mode in ["popularity", "embedding", "rules", "hybrid"]:
        m = metrics(evaluate_links(ranker, data, data.test_links, best, mode))
        rows.append({"method": mode, **m})
        print(f"{mode:11s} " + "  ".join(f"{k}={v:.3f}" if isinstance(v, float) else f"{k}={v}" for k, v in m.items()))

    # rule errors: held-out links whose TRUE base is pruned by a hard rule
    forb_err = []
    for c, b in data.test_links:
        ok, why = hard_filter(c, b, index, index.descendants(c))
        if not ok:
            forb_err.append((data.model_label[c], data.model_label[b], why))
    print(f"hard rules wrongly pruned {len(forb_err)} of {len(data.test_links)} true test links")

    with open(RESULTS2 / "link_prediction_metrics.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    details = []
    for c, b in data.test_links:
        excl = data.known_bases(c) - {b}
        sc = ranker.rank_hybrid(c, excl, best)
        top = np.argsort(-sc)[:3]
        details.append({"child": data.model_label[c], "true_base": data.model_label[b], "evidence": data.link_source.get((c, b), ""),
                        "rank_embedding": rank_of(ranker.rank_embedding(c, excl), ranker.cand, b),
                        "rank_hybrid": rank_of(sc, ranker.cand, b),
                        "hybrid_top3": " | ".join(data.model_label[int(ranker.cand[i])] for i in top)})
    with open(RESULTS2 / "link_prediction_test_details.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(details[0]), lineterminator="\n"); w.writeheader(); w.writerows(details)
    md = ["# Link prediction on held-out derivedFrom links\n",
          f"Split (seed {a.seed}): {len(data.train_links)} train / {len(data.val_links)} validation / {len(data.test_links)} test links. "
          f"TransE dim={a.dim}, margin={a.margin}, lr={a.lr}, epochs={a.epochs}. Soft-rule weights tuned on validation: {best}.\n",
          "| method | n | MRR | Hits@1 | Hits@3 | Hits@10 | mean rank | median rank |", "|---|---|---|---|---|---|---|---|"]
    md += [f"| {r['method']} | {r['n']} | {r['MRR']:.3f} | {r['Hits@1']:.3f} | {r['Hits@3']:.3f} | {r['Hits@10']:.3f} | {r['MeanRank']:.1f} | {r['MedianRank']:.1f} |" for r in rows]
    md.append(f"\nHard rules wrongly pruned {len(forb_err)} of {len(data.test_links)} true test links:\n")
    md += [f"- {c} <- {b}: {why}" for c, b, why in forb_err] or ["- none"]
    md.append("\nAll numbers are PREDICTION quality, measured against links that exist in the KG but were hidden from training. "
              "Predicted links are never added to the stored or inferred graphs.\n")
    write_text(RESULTS2 / "link_prediction_metrics.md", "\n".join(md))
    with open(MODELS_DIR / "hybrid_weights.json", "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"weights": best.__dict__, "args": vars(a)}, fh, indent=2)


if __name__ == "__main__":
    main()
