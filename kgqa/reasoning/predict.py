"""Use the trained hybrid reasoner: predict base models, audit weak links, find similar models, export the predicted graph.

  python -m kgqa.reasoning.predict --model "TheBloke/zephyr-7B-beta-GGUF" -k 5
  python -m kgqa.reasoning.predict --audit            # plausibility of every card-text / unverified base link
  python -m kgqa.reasoning.predict --similar "mistralai/Mistral-7B-v0.1"
  python -m kgqa.reasoning.predict --export           # RDF_Knowledge_Graph/kg_predicted.ttl (separate graph, label: PREDICTED)

PREDICTED links are hypotheses with a score; they are never written to kg_stored.ttl / kg_inferred.ttl.
"""
import argparse
import csv
import json

import numpy as np
from rdflib import Graph, Literal, URIRef, RDF, RDFS, XSD

from kgqa.paths import ML, MODELS_DIR, KG_DIR, RESULTS2, RES, ensure_dirs, slug
from kgqa.reasoning.dataset import build_kgdata, load_stored
from kgqa.reasoning.evaluate import root_families
from kgqa.reasoning.hybrid import Ranker, Weights, rank_of
from kgqa.reasoning.rules import LineageIndex
from kgqa.reasoning.transe import TransE


class Predictor:
    def __init__(self, seed=42):
        g = load_stored()
        self.g = g
        self.d = build_kgdata(g, seed=seed)
        self.model = TransE.load(MODELS_DIR / "transe_model.npz")
        with open(MODELS_DIR / "hybrid_weights.json", encoding="utf-8") as fh:
            w = json.load(fh)["weights"]
        self.w = Weights(**w)
        self.index = LineageIndex(self.d.model_label, self.d.train_links, root_families(g, self.d))
        self.ranker = Ranker(self.d, self.model, self.index)
        self.by_label = {v: k for k, v in self.d.model_label.items()}
        self.test = set(self.d.test_links)

    def predict(self, hub_id, k=5):
        """Top-k hybrid candidates for the base model of `hub_id`. Each dict says whether the link is already stored."""
        c = self.by_label[hub_id]
        sc = self.ranker.rank_hybrid(c, frozenset(), self.w)
        stored = self.d.known_bases(c)
        out = []
        for i in np.argsort(-sc)[:k]:
            cand = int(self.ranker.cand[i])
            e = self.ranker.explain(c, cand, self.w)
            e.update(rank=len(out) + 1, in_kg_as_link=cand in stored, held_out_test_link=(c, cand) in self.test)
            out.append(e)
        return out

    def similar(self, hub_id, k=5):
        """Cosine nearest neighbours in the TransE entity space (semantic similarity of models)."""
        c = self.by_label[hub_id]
        E = self.model.E[self.ranker.cand]
        sims = E @ self.model.E[c] / (np.linalg.norm(E, axis=1) * np.linalg.norm(self.model.E[c]) + 1e-9)
        order = [i for i in np.argsort(-sims) if int(self.ranker.cand[i]) != c][:k]
        return [{"model": self.d.model_label[int(self.ranker.cand[i])], "cosine": float(sims[i])} for i in order]

    def audit(self):
        """Rank of every stored card-text / unverified base link when that link is hidden from the rules (embedding may have seen it)."""
        rows = []
        for (c, b), src in sorted(self.d.link_source.items(), key=lambda x: (self.d.model_label[x[0][0]])):
            if src == "hub-metadata":
                continue
            vis = [l for l in self.d.all_links if l != (c, b)]
            idx = LineageIndex(self.d.model_label, vis, root_families(self.g, self.d))
            rk = Ranker(self.d, self.model, idx)
            excl = self.d.known_bases(c) - {b}
            r_h = rank_of(rk.rank_hybrid(c, excl, self.w), rk.cand, b)
            r_e = rank_of(rk.rank_embedding(c, excl), rk.cand, b)
            rows.append({"child": self.d.model_label[c], "stored_base": self.d.model_label[b], "evidence": src,
                         "rank_hybrid": r_h, "rank_embedding": r_e, "link_seen_in_embedding_training": (c, b) in set(self.d.train_links)})
        return rows

    def export_graph(self, path=None, k=3):
        """kg_predicted.ttl : top-k hybrid predictions for every held-out test child (hypotheses, label ml:Predicted)."""
        out = Graph()
        out.bind("ml", ML)
        n = 0
        for c, b in sorted(self.test, key=lambda x: self.d.model_label[x[0]]):
            for e in self.predict(self.d.model_label[c], k):
                node = URIRef(f"{RES}prediction/{slug(self.d.model_label[c])}__{e['rank']}")
                out.add((node, RDF.type, ML.LinkPrediction))
                out.add((node, ML.predictionFor, URIRef(RES + "model/" + slug(self.d.model_label[c]))))
                out.add((node, ML.predictedBase, URIRef(RES + "model/" + slug(e["candidate"]))))
                out.add((node, ML.predictionScore, Literal(round(e["hybrid_score"], 4), datatype=XSD.decimal)))
                out.add((node, ML.predictionRank, Literal(e["rank"], datatype=XSD.integer)))
                out.add((node, ML.predictionMethod, Literal("TransE + symbolic rules (hybrid)")))
                out.add((node, ML.hasFactType, ML.Predicted))
                out.add((node, ML.confirmedByStoredLink, Literal(bool(e["in_kg_as_link"]), datatype=XSD.boolean)))
                n += 1
        path = path or (KG_DIR / "kg_predicted.ttl")
        out.serialize(str(path), format="turtle")
        return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model"); ap.add_argument("--similar"); ap.add_argument("-k", type=int, default=5)
    ap.add_argument("--audit", action="store_true"); ap.add_argument("--export", action="store_true")
    a = ap.parse_args()
    ensure_dirs()
    p = Predictor()
    if a.model:
        print(f"PREDICTED base candidates for {a.model} (hypotheses, not facts):")
        for e in p.predict(a.model, a.k):
            print(f"  #{e['rank']} {e['candidate']}  hybrid={e['hybrid_score']:.2f}  transe_z={e['transe_z']:.2f}  "
                  f"size={e['soft_size']:+.0f} name={e['soft_name']:.2f} author={e['soft_author']:.0f}  stored_link={e['in_kg_as_link']}")
    if a.similar:
        for r in p.similar(a.similar, a.k):
            print(f"  {r['model']}  cosine={r['cosine']:.3f}")
    if a.audit:
        rows = p.audit()
        with open(RESULTS2 / "link_audit.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
        top3 = sum(r["rank_hybrid"] <= 3 for r in rows)
        unseen = [r for r in rows if not r["link_seen_in_embedding_training"]]
        top3u = sum(r["rank_hybrid"] <= 3 for r in unseen)
        print(f"audited {len(rows)} weak base links; stored base in hybrid top-3 for {top3} of {len(rows)} "
              f"(only {top3u} of {len(unseen)} links that the embedding had NOT seen in training - the fair number) -> Results/iteration2/link_audit.csv")
    if a.export:
        print("predicted triples written:", p.export_graph())


if __name__ == "__main__":
    main()
