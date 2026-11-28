"""Hybrid ranker: TransE score + symbolic rules.   Three rankers are exposed so the report can compare them:

  popularity : rank candidates by how many children they have in the visible graph (naive baseline)
  embedding  : TransE only
  rules      : hard rules + soft rules only (no embedding)
  hybrid     : hard rules prune, then  z(TransE) + w_size*S1 + w_name*S2 + w_author*S3
"""
from dataclasses import dataclass

import numpy as np

from kgqa.reasoning.rules import LineageIndex, hard_filter, soft_features


@dataclass
class Weights:
    emb: float = 1.0
    size: float = 0.5
    name: float = 1.0
    author: float = 0.3


class Ranker:
    def __init__(self, data, model, index: LineageIndex):
        self.d, self.m, self.index = data, model, index
        self.cand = np.array(data.models)
        self.rel = data.rel_id["derivedFrom"]

    def _mask_known(self, child, scores, exclude):
        mask = np.isin(self.cand, list(exclude | {child}))
        return np.where(mask, -np.inf, scores)

    def rank_popularity(self, child, exclude=frozenset()):
        s = np.array([self.index.in_degree[c] for c in self.cand], dtype=float)
        return self._mask_known(child, s, set(exclude))

    def rank_embedding(self, child, exclude=frozenset()):
        return self._mask_known(child, self.m.score_tails(child, self.rel, self.cand), set(exclude))

    def rank_rules(self, child, exclude=frozenset(), w=Weights()):
        forb = self.index.descendants(child)
        out = np.full(len(self.cand), -np.inf)
        pop = np.array([self.index.in_degree[c] for c in self.cand], dtype=float)
        for i, c in enumerate(self.cand):
            if c in exclude:
                continue
            ok, _ = hard_filter(child, c, self.index, forb)
            if not ok:
                continue
            f = soft_features(child, c, self.d.model_label)
            out[i] = w.size * f["size"] + w.name * f["name"] + w.author * f["author"] + 1e-3 * pop[i]
        return out

    def rank_hybrid(self, child, exclude=frozenset(), w=Weights()):
        emb = self.m.score_tails(child, self.rel, self.cand)
        z = (emb - emb.mean()) / (emb.std() + 1e-9)
        forb = self.index.descendants(child)
        out = np.full(len(self.cand), -np.inf)
        for i, c in enumerate(self.cand):
            if c in exclude:
                continue
            ok, _ = hard_filter(child, c, self.index, forb)
            if not ok:
                continue
            f = soft_features(child, c, self.d.model_label)
            out[i] = w.emb * z[i] + w.size * f["size"] + w.name * f["name"] + w.author * f["author"]
        return out

    def explain(self, child, cand, w=Weights()):
        """Per-component breakdown for one (child, candidate) pair - used in the report and the app."""
        emb = self.m.score_tails(child, self.rel, self.cand)
        z = (emb - emb.mean()) / (emb.std() + 1e-9)
        i = int(np.where(self.cand == cand)[0][0])
        ok, why = hard_filter(child, cand, self.index, self.index.descendants(child))
        f = soft_features(child, cand, self.d.model_label)
        return {"candidate": self.d.model_label[cand], "transe_score": float(emb[i]), "transe_z": float(z[i]),
                "hard_rules_pass": ok, "hard_rule_reason": why, **{f"soft_{k}": v for k, v in f.items()},
                "hybrid_score": float(w.emb * z[i] + w.size * f["size"] + w.name * f["name"] + w.author * f["author"]) if ok else None}


def rank_of(scores, cand, true_entity):
    """1-based rank of true_entity (ties counted pessimistically half-way would be overkill: strict greater only + ties)."""
    i = int(np.where(cand == true_entity)[0][0])
    if not np.isfinite(scores[i]):
        return len(cand)   # pruned by a hard rule -> worst rank, and it is reported as a rule error
    better = int((scores > scores[i]).sum())
    ties = int((scores == scores[i]).sum()) - 1
    return 1 + better + ties // 2
