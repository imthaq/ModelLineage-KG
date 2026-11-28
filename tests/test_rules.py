import unittest

from kgqa.reasoning.rules import LineageIndex, hard_filter, soft_features, name_tokens, size_tokens


class RuleTests(unittest.TestCase):
    def setUp(self):
        self.labels = {0: "meta-llama/Llama-2-7b-hf", 1: "lmsys/vicuna-7b-v1.5", 2: "Qwen/Qwen2.5-7B", 3: "someone/Llama-2-chat-13b",
                       4: "TheBloke/vicuna-7B-v1.5-GGUF"}
        links = [(1, 0)]                                    # vicuna <- llama2
        self.idx = LineageIndex(self.labels, links, {0: {"Llama"}, 2: {"Qwen"}})

    def test_h1_self_and_cycle(self):
        self.assertFalse(hard_filter(0, 0, self.idx, set())[0])
        self.assertFalse(hard_filter(0, 1, self.idx, self.idx.descendants(0))[0])    # vicuna is a descendant of llama2

    def test_h2_family_by_name(self):
        ok, why = hard_filter(3, 2, self.idx, set())                                  # child says Llama, candidate is Qwen
        self.assertFalse(ok); self.assertIn("H2", why)
        self.assertTrue(hard_filter(3, 0, self.idx, set())[0])

    def test_family_is_inherited_through_known_links(self):
        self.assertEqual(self.idx.families(1), {"Llama"})

    def test_soft_features(self):
        f = soft_features(4, 1, self.labels)                                          # GGUF copy of vicuna-7b
        self.assertEqual(f["size"], 1.0); self.assertGreater(f["name"], 0.5); self.assertEqual(f["author"], 0.0)
        self.assertEqual(soft_features(3, 0, self.labels)["size"], -1.0)               # 13b vs 7b

    def test_tokens(self):
        self.assertEqual(size_tokens("x/Llama-3.1-8B-Instruct"), {"8"})
        self.assertNotIn("gguf", name_tokens("TheBloke/vicuna-7B-v1.5-GGUF"))


if __name__ == "__main__":
    unittest.main()
