import unittest

from kgqa.reasoning.dataset import build_kgdata, RELATIONS


class SplitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = build_kgdata(seed=42)

    def test_splits_are_disjoint_and_complete(self):
        tr, va, te = set(self.d.train_links), set(self.d.val_links), set(self.d.test_links)
        self.assertFalse(tr & va or tr & te or va & te)
        self.assertEqual(tr | va | te, set(self.d.all_links))
        self.assertEqual(len(self.d.all_links), 314)

    def test_no_leakage_of_heldout_links(self):
        di = self.d.rel_id["derivedFrom"]
        in_train = {(int(h), int(t)) for h, r, t in self.d.train if r == di}
        self.assertEqual(in_train, set(self.d.train_links))
        for link in self.d.val_links + self.d.test_links:
            self.assertNotIn(link, in_train)

    def test_only_stored_relations_are_used(self):
        self.assertTrue(set(self.d.relations) <= set(RELATIONS) | {"hasType", "hasTier"})
        for leaked in ("descendsFrom", "hasBaseLink", "linkTarget", "indirectlyTrainedOn", "potentiallyRestrictedBy"):
            self.assertNotIn(leaked, self.d.relations)

    def test_split_is_reproducible(self):
        d2 = build_kgdata(seed=42)
        self.assertEqual(d2.test_links, self.d.test_links)
        self.assertNotEqual(build_kgdata(seed=7).test_links, self.d.test_links)


if __name__ == "__main__":
    unittest.main()
