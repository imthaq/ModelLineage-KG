import unittest

import numpy as np

from kgqa.reasoning.hybrid import rank_of


class RankOfTests(unittest.TestCase):
    def test_rank_of(self):
        cand = np.array([10, 11, 12, 13])
        self.assertEqual(rank_of(np.array([0.1, 0.9, 0.5, 0.2]), cand, 12), 2)
        self.assertEqual(rank_of(np.array([0.1, -np.inf, 0.5, 0.2]), cand, 11), 4)    # pruned by a hard rule -> worst rank

    def test_ties_share_the_middle_rank(self):
        cand = np.array([1, 2, 3])
        self.assertEqual(rank_of(np.array([0.5, 0.5, 0.1]), cand, 1), 1)


if __name__ == "__main__":
    unittest.main()
