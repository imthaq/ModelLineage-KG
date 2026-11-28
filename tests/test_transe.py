import os
import tempfile
import unittest

import numpy as np

from kgqa.reasoning.transe import TransE


class TransETests(unittest.TestCase):
    def setUp(self):
        # entities 0..5 ; relation 0 maps i -> i+3 (a clean translation pattern)
        self.triples = np.array([[0, 0, 3], [1, 0, 4], [2, 0, 5]])

    def test_training_lowers_loss_and_ranks_true_tail_first(self):
        m = TransE(6, 1, dim=16, margin=1.0, lr=0.05, seed=1)
        hist = m.fit(self.triples, epochs=200, batch=3)
        self.assertLess(hist[-1], hist[0])
        s = m.score_tails(0, 0, np.arange(6))
        self.assertEqual(int(np.argmax(s)), 3)

    def test_score_is_negative_distance(self):
        m = TransE(4, 1, dim=8, seed=0)
        self.assertLessEqual(float(m.score(0, 0, 1)), 0.0)

    def test_save_and_load_roundtrip(self):
        m = TransE(6, 1, dim=8, seed=3); m.fit(self.triples, epochs=5, batch=3)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "m.npz"); m.save(p)
            m2 = TransE.load(p)
        np.testing.assert_allclose(m.E, m2.E)
        np.testing.assert_allclose(m.score_tails(0, 0, np.arange(6)), m2.score_tails(0, 0, np.arange(6)))

    def test_training_is_deterministic(self):
        a, b = TransE(6, 1, 8, seed=5), TransE(6, 1, 8, seed=5)
        a.fit(self.triples, 20, 3); b.fit(self.triples, 20, 3)
        np.testing.assert_allclose(a.E, b.E)


if __name__ == "__main__":
    unittest.main()
