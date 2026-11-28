"""Regression tests for: license-tier filter, PARTIAL-answer warnings, two-model relation check, Tier-2 text-to-SPARQL guard rails.
The fake LLM below only exercises the plumbing (validation, execution, labelling); it is never used for evaluation results."""
import unittest

from kgqa.qa import text2sparql
from kgqa.qa.engine import QAEngine
from kgqa.qa.llm import LLMResult


class FakeLLM:
    def __init__(self, text): self.text = text
    def complete(self, system, user): return LLMResult(self.text, "fake", "fake", 0.0, {})


E = QAEngine()


class QAFixes(unittest.TestCase):
    def test_nc_filter_applied(self):
        a = E.ask("Which models derived from meta-llama/Llama-3.1-8B have a non-commercial license?")
        self.assertFalse(a.warnings)
        decl = [f.text for f in a.facts if f.module == "M03_descendants" and "declares license" in f.text]
        self.assertTrue(decl and all("-nc" in t for t in decl), decl)

    def test_partial_warning_for_ignored_language(self):
        a = E.ask("Which models derived from Qwen/Qwen2.5-7B are for French?")
        self.assertTrue(any(w.startswith("PARTIAL ANSWER") for w in a.warnings))

    def test_two_model_relation(self):
        a = E.ask("Is Salesforce/SFR-Embedding-Mistral derived from mistralai/Mistral-7B-v0.1?")
        self.assertIn("relation", [s for s, _ in E.retrieve("Is Salesforce/SFR-Embedding-Mistral derived from mistralai/Mistral-7B-v0.1?")[1].steps])
        self.assertTrue(any(f.module == "relation" and f.kind == "explicit" for f in a.facts))

    def test_license_question_is_focused(self):
        _, plan, _ = E.retrieve("Is Qwen/Qwen2.5-7B ultimately restricted by a non-commercial license?")
        self.assertNotIn("profile", [s for s, _ in plan.steps])

    def test_tier2_rejects_updates(self):
        for bad in ("DELETE WHERE { ?s ?p ?o }", "SELECT * WHERE { SERVICE <http://x> { ?s ?p ?o } }", "INSERT DATA { <a> <b> <c> }"):
            self.assertFalse(text2sparql.validate(bad)[0], bad)

    def test_tier2_adds_limit_and_prefixes(self):
        ok, _, q = text2sparql.validate("SELECT ?m WHERE { ?m a ml:Model }")
        self.assertTrue(ok and "LIMIT" in q and "PREFIX ml:" in q)

    def test_tier2_runs_and_is_labelled(self):
        q = "```sparql\nSELECT ?id WHERE { ?m a ml:FoundationModel ; ml:modelId ?id } LIMIT 3\n```"
        eng = QAEngine(llm=FakeLLM(q))
        a = eng.ask("zzz which items are basic?")
        self.assertEqual(a.tier, "2-generated-sparql")
        self.assertTrue(a.warnings and any(f.module == "tier2_generated" for f in a.facts))

    def test_tier2_cannot_answer_gives_insufficient(self):
        a = QAEngine(llm=FakeLLM("CANNOT_ANSWER")).ask("What is the best pizza topping?")
        self.assertEqual(a.status, "insufficient"); self.assertEqual(a.generated_by, "system")


if __name__ == "__main__":
    unittest.main()


class UnicodeNormalisation(unittest.TestCase):
    def test_nonbreaking_hyphen_ids_and_gold_checks(self):
        from kgqa.evaluation.gold import load_gold, auto_check
        from kgqa.qa.guard import model_like_ids
        self.assertEqual(model_like_ids("meta‑llama/Llama‑3.1‑8B"), ["meta-llama/Llama-3.1-8B"])
        g = {i.gold_id: i for i in load_gold()}["G09"]
        self.assertEqual(auto_check(g, "No. It declares cc‑by‑nc‑4.0, a non‑commercial license (tier 3)")[0], "Yes")
