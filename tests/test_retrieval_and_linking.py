import re
import unittest

from kgqa.evaluation.gold import load_gold
from kgqa.qa.engine import QAEngine
from kgqa.qa.kg_store import KGStore
from kgqa.qa.retriever import Retriever, Retrieval

STORE = KGStore()
ENGINE = QAEngine(store=STORE)


class LinkerTests(unittest.TestCase):
    def test_full_id_and_short_name(self):
        l = ENGINE.linker.link("Is meta-llama/Llama-3.1-8B related to zephyr-7b-beta?")
        self.assertEqual([h for h, _ in l.models], ["meta-llama/Llama-3.1-8B", "HuggingFaceH4/zephyr-7b-beta"])

    def test_longest_alias_wins(self):
        l = ENGINE.linker.link("tell me about Llama-3.1-8B-Instruct")
        self.assertEqual([h for h, _ in l.models], ["meta-llama/Llama-3.1-8B-Instruct"])

    def test_unknown_id(self):
        l = ENGINE.linker.link("Is meta-llama/Llama-3-70B-Super-Instruct in the KG?")
        self.assertEqual(l.unknown_ids, ["meta-llama/Llama-3-70B-Super-Instruct"])
        self.assertEqual(l.models, [])

    def test_task_negation_and_license_words(self):
        l = ENGINE.linker.link("Which models from mistralai/Mistral-7B-v0.1 are built for a task other than text generation?")
        self.assertTrue(l.not_task)
        self.assertIn("mit", ENGINE.linker.link("Which MIT/Apache-declared models ...").license_ids)

    def test_family_keyword_needs_family_context(self):
        self.assertEqual(ENGINE.linker.link("models in the Mistral family").families[0].rsplit("/", 1)[-1], "Mistral")
        self.assertEqual(ENGINE.linker.link("tell me about meta-llama/Llama-3.1-8B").families, [])


class RetrievalTests(unittest.TestCase):
    def test_every_fact_is_explicit_or_inferred_never_unclassified_in_construct_modules(self):
        r = Retriever(STORE); ret = Retrieval()
        m = STORE.model_uri("deepseek-ai/DeepSeek-R1-Distill-Llama-70B")
        for fn in (r.profile, r.lineage_up, r.license_risk, r.training_data, r.shared_root, r.license_changes):
            fn(m, ret)
        self.assertTrue(ret.facts)
        self.assertEqual({f.kind for f in ret.facts if not f.text.startswith("NO MATCH")} - {"explicit", "inferred"}, set())

    def test_no_duplicate_triples_across_modules(self):
        r = Retriever(STORE); ret = Retrieval()
        m = STORE.model_uri("deepseek-ai/DeepSeek-R1-Distill-Llama-70B")
        r.profile(m, ret); r.lineage_up(m, ret); r.license_risk(m, ret)
        triples = [f.triple for f in ret.facts if f.triple]
        self.assertEqual(len(triples), len(set(triples)))

    def test_root_cause_is_inferred_fact(self):
        ans = ENGINE.ask("Can DeepSeek-R1-Distill-Llama-70B be used commercially, and which ancestor causes any restriction?")
        hit = [f for f in ans.facts if "root-cause restricting ancestor" in f.text]
        self.assertEqual(len(hit), 1); self.assertEqual(hit[0].kind, "inferred"); self.assertIn("Llama-3.1-70B", hit[0].text)

    def test_reasoning_path_is_multi_hop(self):
        ans = ENGINE.ask("What is the full lineage of TheBloke/CodeLlama-7B-Instruct-GGUF?")
        self.assertTrue(any(p.count("->") == 3 for p in ans.paths), ans.paths)


class GoldRetrievalRecall(unittest.TestCase):
    """The knowledge graph side must contain every key fact of the verified gold answers BEFORE any LLM is involved."""

    def test_gold_facts_are_retrieved(self):
        import re as _re
        for it in load_gold():
            ans = ENGINE.ask(it.question)
            if it.gold_id == "G08":
                self.assertEqual(ans.status, "not_in_kg"); continue
            blob = " ".join(f.text for f in ans.facts)
            if it.gold_id == "G09":
                self.assertIn("cc-by-nc-4.0", blob); continue
            if it.gold_id == "G02":
                self.assertIn("Llama-3.1-70B", blob); self.assertIn("root-cause", blob); continue
            for pat in it.include:
                self.assertTrue(_re.search(pat, blob, _re.I), f"{it.gold_id}: {pat} not retrieved")

    def test_zero_context_questions_do_not_reach_the_llm(self):
        class Boom:
            provider = "boom"
            def complete(self, *a): raise AssertionError("LLM must not be called")
        e = QAEngine(store=STORE, llm=Boom())
        self.assertEqual(e.ask("Is meta-llama/Llama-3-70B-Super-Instruct in the KG?").status, "not_in_kg")
        self.assertEqual(e.ask("What is the weather in Paris?").status, "insufficient")


if __name__ == "__main__":
    unittest.main()
