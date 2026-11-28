"""End-to-end pipeline:  question -> entity linking -> plan -> SPARQL retrieval -> context -> LLM -> guard -> answer + evidence.

                       +--> not in KG / no facts  -> deterministic 'insufficient evidence' answer (no LLM call, nothing invented)
 question -> retrieval +
                       +--> facts found           -> LLM answers from the numbered facts only -> grounding check
"""
from dataclasses import dataclass, field

from kgqa.paths import ML
from kgqa.qa.entity_linker import EntityLinker
from kgqa.qa.facts import Fact
from kgqa.qa.guard import check_answer
from kgqa.qa.kg_store import KGStore
from kgqa.qa.planner import make_plan, unused_constraints
from kgqa.qa import text2sparql
from kgqa.qa.prompts import SYSTEM_GROUNDED, SYSTEM_PLAIN, build_user_prompt, build_plain_prompt
from kgqa.qa.retriever import Retriever, Retrieval

KIND_LABEL = {"explicit": "explicit", "inferred": "inferred", "computed": "computed", "predicted": "predicted"}


@dataclass
class Answer:
    question: str
    status: str                       # answered | not_in_kg | insufficient
    text: str                         # the answer shown to the user
    generated_by: str                 # llm | system
    linked: dict = field(default_factory=dict)
    plan: list = field(default_factory=list)
    facts: list = field(default_factory=list)
    queries: list = field(default_factory=list)
    paths: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    guard: dict = field(default_factory=dict)
    llm: dict = field(default_factory=dict)
    sources: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    tier: str = "1-template"          # 1-template (keyword planner + fixed SPARQL modules) | 2-generated-sparql

    def to_dict(self):
        d = self.__dict__.copy()
        d["facts"] = [f.to_dict() if hasattr(f, "to_dict") else f for f in self.facts]
        return d


HELP_TEXT = ("I can answer questions about the models in the knowledge graph: lineage (ancestors / descendants), licenses and "
             "possible restrictions, training datasets, tasks, families, and aggregate statistics. Mention a model by its Hub id, "
             "for example meta-llama/Llama-3.1-8B.")


class QAEngine:
    def __init__(self, store=None, llm=None, predictor_factory=None):
        self.store = store or KGStore()
        self.linker = EntityLinker(self.store)
        self.retriever = Retriever(self.store)
        self.llm = llm
        self._predictor_factory = predictor_factory
        self._predictor = None

    # ---------- prediction module (embedding + rules) ----------
    def _predict(self, hub_id, ret):
        if self._predictor is None:
            try:
                if self._predictor_factory:
                    self._predictor = self._predictor_factory()
                else:
                    from kgqa.reasoning.predict import Predictor
                    self._predictor = Predictor()
            except Exception as e:            # model file missing etc.
                ret.notes.append(f"prediction unavailable ({e}); run: python -m kgqa.reasoning.evaluate")
                return
        if hub_id not in self._predictor.by_label:
            ret.notes.append(f"prediction unavailable: {hub_id} is not in the embedding vocabulary")
            return
        ret.add_query("predicted_base", f"hybrid ranking (TransE + symbolic rules) of candidate base models for {hub_id}")
        for e in self._predictor.predict(hub_id, 5):
            conf = "this link is ALSO stored in the KG as an explicit fact" if e["in_kg_as_link"] else "no such link is stored in the KG"
            text = (f"PREDICTION #{e['rank']}: {e['candidate']} is a candidate base model of {hub_id} (hybrid score {e['hybrid_score']:.2f}; "
                    f"embedding z={e['transe_z']:.2f}; size rule {e['soft_size']:+.0f}; name overlap {e['soft_name']:.2f}); {conf}. "
                    f"This is a hypothesis, not a confirmed fact.")
            ret.facts.append(Fact(self.retriever._fid(), text, "predicted", "predicted_base", evidence="TransE+rules"))

    # ---------- retrieval ----------
    def retrieve(self, question):
        self.retriever.reset()
        linked = self.linker.link(question)
        plan = make_plan(question, linked)
        ret = Retrieval()
        R = self.retriever
        for name, kw in plan.steps:
            from rdflib import URIRef
            uri = lambda k: URIRef(kw[k]) if k in kw else None
            if name == "profile": R.profile(uri("model"), ret)
            elif name == "lineage_up": R.lineage_up(uri("model"), ret)
            elif name == "descendants": R.descendants(uri("model"), ret, task=kw.get("task"), not_task=kw.get("not_task"), tier=kw.get("tier"), tier_scope=kw.get("tier_scope", "declared"))
            elif name == "relation": R.relation(uri("a"), uri("b"), ret)
            elif name == "license_risk": R.license_risk(uri("model"), ret)
            elif name == "license_changes": R.license_changes(uri("model"), ret)
            elif name == "training_data": R.training_data(uri("model"), ret)
            elif name == "shared_root": R.shared_root(uri("model"), ret)
            elif name == "license_conflicts": R.license_conflicts(ret, root=kw.get("root"), license_ids=kw.get("license_ids"))
            elif name == "dataset_family": R.dataset_family(ret, kw.get("dataset"), kw.get("family"), kw.get("language"))
            elif name == "family_tiers": R.family_tiers(ret)
            elif name == "busiest_roots": R.busiest_roots(ret)
            elif name == "generation_profile": R.generation_profile(ret)
            elif name == "coverage": R.coverage(kw["hub_id"], ret)
            elif name == "predicted_base": self._predict(kw["hub_id"], ret)
        return linked, plan, ret

    # ---------- reasoning paths (multi-hop) ----------
    def reasoning_paths(self, linked, ret, limit=6):
        """Explicit derivedFrom chains from the first linked model up to the roots, annotated with fact ids when retrieved."""
        if not linked.models:
            return []
        fid_by_triple = {f.triple: f.fid for f in ret.facts if f.triple}
        dlabel = self.store.label(ML.derivedFrom)
        start = linked.models[0][1]
        paths, stack = [], [(start, [start])]
        while stack and len(paths) < limit:
            node, path = stack.pop()
            parents = list(self.store.stored.objects(node, ML.derivedFrom))
            if not parents:
                if len(path) > 1:
                    paths.append(path)
                continue
            for p in parents:
                stack.append((p, path + [p]))
        out = []
        for path in paths:
            hops = []
            for a, b in zip(path, path[1:]):
                fid = fid_by_triple.get((self.store.label(a), dlabel, self.store.label(b)))
                hops.append(f"{self.store.label(a)} -> {self.store.label(b)}" + (f" [{fid}]" if fid else ""))
            out.append(" ; ".join(hops))
        return out

    # ---------- answering ----------
    def ask(self, question: str) -> Answer:
        linked, plan, ret = self.retrieve(question)
        non_cov = [f for f in ret.facts if f.module != "coverage"]
        ans = Answer(question=question, status="answered", text="", generated_by="llm", linked=linked.summary(),
                     plan=plan.reasons, facts=ret.facts, queries=ret.queries, notes=ret.notes)
        ans.paths = self.reasoning_paths(linked, ret) if any(s in ("lineage_up", "license_risk") for s, _ in plan.steps) else []
        ans.sources = sorted({self.store.hub_url(u) for _, u in linked.models if self.store.hub_url(u)})
        if linked.unknown_ids and not non_cov:
            ans.status, ans.generated_by = "not_in_kg", "system"
            ids = ", ".join(f"'{h}'" for h in linked.unknown_ids)
            ans.text = (f"{ids} is not in the knowledge graph, so I cannot say anything about it. This does not prove that the model is non-existent: "
                        f"the graph only covers {len(self.store.model_ids)} models. Please check the Hugging Face Hub directly. [{ret.facts[0].fid}]")
            return ans
        if not ret.facts and self.llm is not None and not linked.unknown_ids:
            # Tier 2: keyword planner found nothing -> let the LLM write a SPARQL query, validate and run it
            if text2sparql.run(self.store, self.llm, question, ret, self.retriever._fid):
                ans.tier = "2-generated-sparql"
                ans.facts, ans.queries, ans.notes = ret.facts, ret.queries, ret.notes
                ans.warnings.append("TIER 2: no template matched, so the SPARQL query was WRITTEN BY THE LLM (shown below); only the rows the graph returned are used.")
            else:
                ans.queries, ans.notes = ret.queries, ret.notes
        if not ret.facts:
            ans.status, ans.generated_by = "insufficient", "system"
            ans.text = ("The knowledge graph has no facts that match this question (a missing fact means the graph has no record, not that "
                        "the answer is 'no'). " + HELP_TEXT)
            return ans
        for w in unused_constraints(linked, plan):
            ans.warnings.append("PARTIAL ANSWER: " + w + "; the facts below may include items that do not satisfy it.")
        if self.llm is None:
            ans.status, ans.generated_by, ans.text = "answered", "none", "(retrieval only - no LLM configured)"
            return ans
        warn_ctx = [f"[WARNING] {w}  Say so in your answer and do not claim the listed items satisfy it." for w in ans.warnings if w.startswith("PARTIAL")]
        ctx = warn_ctx + [f"[{f.fid}|{KIND_LABEL[f.kind]}] {f.text}" + (f" (evidence: {f.evidence})" if f.evidence else "") for f in ret.facts]
        res = self.llm.complete(SYSTEM_GROUNDED, build_user_prompt(question, ctx))
        ans.text = res.text
        ans.llm = {"provider": res.provider, "model": res.model, "seconds": round(res.seconds, 2)}
        ans.guard = check_answer(res.text, ret.facts, self.store, question).to_dict()
        return ans

    def ask_plain(self, question: str):
        """Condition A of the evaluation: same LLM, same settings, NO knowledge graph."""
        if self.llm is None:
            raise RuntimeError("no LLM configured")
        return self.llm.complete(SYSTEM_PLAIN, build_plain_prompt(question))
