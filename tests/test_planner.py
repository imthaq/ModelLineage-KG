import unittest

from kgqa.evaluation.gold import load_gold
from kgqa.qa.engine import QAEngine

E = QAEngine()
EXPECTED = {  # gold id -> modules that must be in the plan
    "G01": {"descendants"}, "G02": {"license_risk", "lineage_up"}, "G03": {"dataset_family"}, "G04": {"lineage_up"},
    "G05": {"lineage_up", "license_risk"}, "G06": {"license_conflicts"}, "G07": {"training_data"}, "G08": {"coverage"},
    "G09": {"license_risk", "license_changes"}, "G10": {"descendants"},
}


class PlannerTests(unittest.TestCase):
    def test_gold_questions_route_to_expected_modules(self):
        for it in load_gold():
            _, plan, _ = E.retrieve(it.question)
            names = {s for s, _ in plan.steps}
            self.assertTrue(EXPECTED[it.gold_id] <= names, f"{it.gold_id}: {names}")

    def test_descendant_filters(self):
        _, plan, _ = E.retrieve("Which models derive from meta-llama/Llama-3.1-8B and are built for summarization?")
        kw = dict(plan.steps)["descendants"]
        self.assertIn("summarization", kw["task"])
        _, plan, _ = E.retrieve("Which models derive from mistralai/Mistral-7B-v0.1 for a task other than text generation?")
        self.assertIn("not_task", dict(plan.steps)["descendants"])

    def test_aggregates_need_no_entity(self):
        _, plan, ret = E.retrieve("Which foundation models have the most descendants?")
        self.assertIn("busiest_roots", [s for s, _ in plan.steps]); self.assertTrue(ret.facts)

    def test_default_plan_for_bare_model_question(self):
        _, plan, _ = E.retrieve("Tell me about mistralai/Mistral-7B-v0.1")
        self.assertEqual([s for s, _ in plan.steps][:3], ["profile", "lineage_up", "license_risk"])


if __name__ == "__main__":
    unittest.main()
