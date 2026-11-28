import json
import os
import tempfile
import unittest
from unittest import mock

from kgqa.evaluation.gold import GoldItem, auto_check
from kgqa.qa.engine import QAEngine
from kgqa.qa.facts import Fact
from kgqa.qa.guard import check_answer
from kgqa.qa.kg_store import KGStore
from kgqa.qa.llm import LLMError, OpenAICompatClient, get_client, load_config, LLMResult

STORE = KGStore()
FACTS = [Fact("F1", "meta-llama/Llama-3.1-8B declares license llama3.1", "explicit", "m"),
         Fact("F2", "x/y is directly derived from meta-llama/Llama-3.1-8B", "explicit", "m")]


class GuardTests(unittest.TestCase):
    def test_grounded_answer_passes(self):
        r = check_answer("meta-llama/Llama-3.1-8B uses llama3.1 [F1].", FACTS, STORE)
        self.assertTrue(r.grounded)

    def test_invalid_citation_and_invented_id_fail(self):
        r = check_answer("meta-llama/Llama-9-999B is great [F7].", FACTS, STORE)
        self.assertFalse(r.grounded); self.assertEqual(r.invalid_citations, ["F7"]); self.assertIn("meta-llama/Llama-9-999B", r.ids_not_in_context)

    def test_uncited_answer_is_not_grounded(self):
        self.assertFalse(check_answer("It uses llama3.1.", FACTS, STORE).grounded)


class FakeLLM:
    provider, model, temperature, max_tokens = "fake", "fake-1", 0.0, 100
    def __init__(self): self.calls = []
    def complete(self, system, user):
        self.calls.append((system, user))
        return LLMResult("The base model is meta-llama/Llama-2-7b-hf [F1].", "fake", "fake-1", 0.0, {})


class EngineWithFakeLLM(unittest.TestCase):
    def test_context_reaches_prompt_and_guard_runs(self):
        llm = FakeLLM(); e = QAEngine(store=STORE, llm=llm)
        a = e.ask("What is the full lineage of TheBloke/CodeLlama-7B-Instruct-GGUF?")
        self.assertEqual(a.status, "answered"); self.assertEqual(len(llm.calls), 1)
        self.assertIn("[F1|", llm.calls[0][1]); self.assertIn("CONTEXT", llm.calls[0][1])
        self.assertIn("guard", a.to_dict()); self.assertEqual(a.llm["provider"], "fake")

    def test_plain_baseline_sends_no_context(self):
        llm = FakeLLM(); QAEngine(store=STORE, llm=llm).ask_plain("What is Llama?")
        self.assertNotIn("CONTEXT", llm.calls[0][1])


class LLMClientTests(unittest.TestCase):
    def test_openai_compat_request_and_parse(self):
        cfg = {"provider": "openai_compat", "base_url": "http://x/v1", "api_key_env": "KGQA_TEST_KEY", "model": "m", "temperature": 0.0}
        resp = mock.Mock(status_code=200); resp.json.return_value = {"choices": [{"message": {"content": " hi "}}], "usage": {"total_tokens": 3}}
        with mock.patch.dict(os.environ, {"KGQA_TEST_KEY": "secret"}), mock.patch("requests.post", return_value=resp) as post:
            out = OpenAICompatClient(cfg).complete("sys", "usr")
        self.assertEqual(out.text, "hi")
        url, kw = post.call_args[0][0], post.call_args[1]
        self.assertEqual(url, "http://x/v1/chat/completions"); self.assertEqual(kw["headers"]["Authorization"], "Bearer secret")
        self.assertEqual(kw["json"]["temperature"], 0.0)

    def test_missing_key_is_a_clear_error(self):
        cfg = {"base_url": "http://x/v1", "api_key_env": "KGQA_NOT_SET_XYZ", "model": "m"}
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("KGQA_NOT_SET_XYZ", None)
            with self.assertRaises(LLMError):
                OpenAICompatClient(cfg).complete("s", "u")

    def test_config_loading_and_unknown_provider(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "c.json")
            with open(p, "w") as fh:
                json.dump({"provider": "stub", "model": "s"}, fh)
            self.assertEqual(get_client(load_config(p)).provider, "stub")
            with self.assertRaises(LLMError): get_client({"provider": "nope", "model": "x"})
            with self.assertRaises(LLMError): load_config(os.path.join(d, "missing.json"))

    def test_sample_config_has_no_secret(self):
        from kgqa.paths import ROOT
        with open(ROOT / "config" / "config.sample.json", encoding="utf-8") as fh:
            txt = fh.read()
        self.assertNotRegex(txt, r"(sk-|gsk_|AIza)[A-Za-z0-9_\-]{10,}")


class ReviewTests(unittest.TestCase):
    def test_review_fills_manual_columns(self):
        from kgqa.evaluation.review import review_rows
        rows = [{"gold_id": "G01", "cq": "CQ1", "question": "q", "expected": "e", "answer_A": "a", "answer_B": "b",
                 "auto_correct_A": "No", "auto_correct_B": "Review", "detail_A": "d", "detail_B": "d",
                 "manual_correct_A": "", "manual_correct_B": ""}]
        answers = iter(["", "x", "p"])            # A: keep automatic (No); B: invalid input, then Partial
        review_rows(rows, ask=lambda _: next(answers), show=lambda *_: None)
        self.assertEqual((rows[0]["manual_correct_A"], rows[0]["manual_correct_B"]), ("No", "Partial"))


class ScoringTests(unittest.TestCase):
    def test_ids_typed_in_the_question_are_not_hallucinations(self):
        from kgqa.evaluation.scoring import kg_unknown_ids
        q = "Is meta-llama/Llama-3-70B-Super-Instruct in the KG?"
        self.assertEqual(kg_unknown_ids("meta-llama/Llama-3-70B-Super-Instruct is not in the graph", STORE, q), [])
        self.assertEqual(kg_unknown_ids("It is based on made-up/Model-1", STORE, q), ["made-up/Model-1"])

    def test_auto_check(self):
        it = GoldItem("G", "CQ", "q", "e", ["abc", r"\bMIT\b"], ["bad"], "")
        self.assertEqual(auto_check(it, "ABC is MIT")[0], "Yes")
        self.assertEqual(auto_check(it, "abc only")[0], "No")
        self.assertEqual(auto_check(it, "abc MIT but bad")[0], "Review")


if __name__ == "__main__":
    unittest.main()
