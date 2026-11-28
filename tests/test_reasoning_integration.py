"""Trains the real model once (~3 s) and checks the properties the report relies on."""
import unittest

from kgqa.reasoning.dataset import build_kgdata, load_stored
from kgqa.reasoning.evaluate import evaluate_links, metrics, root_families
from kgqa.reasoning.hybrid import Ranker, Weights
from kgqa.reasoning.rules import LineageIndex, hard_filter
from kgqa.reasoning.transe import TransE


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        g = load_stored(); cls.d = build_kgdata(g, seed=42)
        cls.m = TransE(len(cls.d.entities), len(cls.d.relations), 50, 1.0, 0.05, 42); cls.m.fit(cls.d.train, 300)
        cls.idx = LineageIndex(cls.d.model_label, cls.d.train_links, root_families(g, cls.d))
        cls.r = Ranker(cls.d, cls.m, cls.idx)

    def test_embedding_beats_popularity_and_hybrid_beats_embedding(self):
        w = Weights(1.0, 1.0, 2.0, 0.0)
        mrr = {k: metrics(evaluate_links(self.r, self.d, self.d.test_links, w, k))["MRR"] for k in ("popularity", "embedding", "hybrid")}
        self.assertGreater(mrr["embedding"], mrr["popularity"])
        self.assertGreater(mrr["hybrid"], mrr["embedding"])

    def test_hard_rules_never_prune_a_true_test_link(self):
        for c, b in self.d.test_links + self.d.val_links:
            self.assertTrue(hard_filter(c, b, self.idx, self.idx.descendants(c))[0], (self.d.model_label[c], self.d.model_label[b]))


if __name__ == "__main__":
    unittest.main()
