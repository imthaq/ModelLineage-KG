"""Rule-based question router: Linked entities + keywords -> a retrieval plan (which SPARQL modules to run).

The plan is deterministic and visible to the user, so a wrong answer can be traced to a wrong plan or a wrong graph fact,
not to an invisible LLM decision.  If nothing matches, the engine answers 'insufficient evidence' instead of guessing.
"""
import re
from dataclasses import dataclass, field

UP = r"ultimately|ancestor|ancestry|lineage|base model|built from|derived from|derive from|foundation model|root\b|family tree|chain"
DOWN = r"which models?|what models?|list (all )?models|descendants?|children|downstream|fine-?tunes of|models (derived|based|built)"
LICENSE = r"licen[sc]e|commercial|restrict|permissive|non-?commercial|tier|stricter|legal|allowed to use"
DATA = r"dataset|trained on|training data|training set|inherit"
SHARED = r"same root|share a root|shares a root|relatives|siblings|same foundation|common ancestor"
PREDICT = r"likely|predict|probably|guess|might be derived|most plausible|missing (base|link)"
AGG_TIER = r"how many.*(tier|famil)|each family|per family|by family|tier"
AGG_ROOT = r"busiest|most descendants|at least \d+ descendants|foundation models? (have|with)"
AGG_DEPTH = r"how deep|models per generation|generation"
EXIST = r"\b(is|are)\b.*\b(in|part of|present in|included in|contained in)\b.*\b(kg|knowledge graph|graph)\b|\bdoes\b.*\bexist\b|\bis\b.*\ba real\b|\bin the (kg|knowledge graph)\b"


@dataclass
class Plan:
    steps: list = field(default_factory=list)      # [(module name, kwargs)]
    reasons: list = field(default_factory=list)

    def add(self, name, why, **kw):
        if name not in [s for s, _ in self.steps]:
            self.steps.append((name, kw)); self.reasons.append(f"{name}: {why}")


def make_plan(question: str, linked) -> Plan:
    q = question.lower()
    p = Plan()
    models = [(h, u) for h, u in linked.models]
    primary = models[0] if models else None
    # aggregate questions never need an entity
    if re.search(AGG_ROOT, q):
        p.add("busiest_roots", "question asks which foundation models have the most descendants")
    if re.search(AGG_DEPTH, q) and not models and "how deep" in q:
        p.add("generation_profile", "question asks how deep lineage chains are")
    if re.search(AGG_TIER, q) and not models and ("famil" in q):
        p.add("family_tiers", "question asks for counts per family and license tier")
    # existence / coverage
    if re.search(EXIST, q) or linked.unknown_ids:
        for h in linked.unknown_ids:
            p.add("coverage", f"'{h}' looks like a model id; check whether the KG knows it", hub_id=h)
        for h, _ in models:
            if re.search(EXIST, q):
                p.add("coverage", f"existence question about {h}", hub_id=h)
    # dataset + family / language combination
    if linked.datasets and (linked.families or linked.languages) and not models:
        p.add("dataset_family", "dataset combined with family / language constraints",
              dataset=str(linked.datasets[0][1]), family=str(linked.families[0]) if linked.families else None,
              language=str(linked.languages[0]) if linked.languages else None)
    if primary:
        hub, uri = primary
        asks_down = bool(re.search(DOWN, q)) and bool(re.search(r"\b(deriv\w*|descend\w*|built|based|fine-?tun\w*|distill\w*)\b", q)) and not re.search(r"\bultimately\b|\bwhich foundation\b|\bwhat is the full lineage\b|\bancestors? of\b", q)
        asks_conflict = bool(re.search(r"stricter|conflict|more permissive than|declare[sd]?\b.*\b(mit|apache)", q))
        if asks_conflict and asks_down:
            p.add("license_conflicts", f"models below {hub} whose declared license is more permissive than an ancestor's",
                  root=str(uri), license_ids=tuple(linked.license_ids) or ("mit", "apache-2.0"))
        elif asks_down:
            tk = {}
            if linked.tasks:
                tk = {"not_task": str(linked.tasks[0])} if linked.not_task else {"task": str(linked.tasks[0])}
            if linked.tiers:
                tk["tier"] = linked.tiers[0]; tk["tier_scope"] = linked.tier_scope
            p.add("descendants", f"models that descend from {hub}" + (f" (filter: {linked.tiers[0]}, {linked.tier_scope} license)" if linked.tiers else ""), model=str(uri), **tk)
        REL = r"derived from|derive from|descend\w* from|based on|built (on|from)|fine-?tune[sd]? (of|from)|ancestor|child of|parent of|related to"
        if len(models) >= 2 and re.search(REL, q) and not asks_down and not linked.ambiguous:
            p.add("relation", f"are {models[0][0]} and {models[1][0]} related by derivedFrom / descendsFrom?",
                  a=str(models[0][1]), b=str(models[1][1]))
        focused = bool(re.search(LICENSE, q) or re.search(UP, q) or re.search(DATA, q) or re.search(SHARED, q) or re.search(PREDICT, q))
        if not (asks_down or asks_conflict) and not any(n == "relation" for n, _ in p.steps) and not focused:
            p.add("profile", f"basic facts about {hub}", model=str(uri))
        if (re.search(UP, q) and not asks_down) or (any(n == "relation" for n, _ in p.steps)):
            p.add("lineage_up", f"ancestors of {hub}", model=str(uri))
        if re.search(LICENSE, q) and not (asks_conflict and asks_down):
            p.add("license_risk", f"license, tier and restrictions for {hub}", model=str(uri))
            p.add("license_changes", f"license of {hub} compared with its direct parents", model=str(uri))
        if re.search(DATA, q):
            p.add("training_data", f"datasets of {hub} (own and inherited)", model=str(uri))
        if re.search(SHARED, q):
            p.add("shared_root", f"root(s) of {hub} and models with the same root", model=str(uri))
        if re.search(PREDICT, q):
            p.add("predicted_base", f"embedding + rule prediction of the base model of {hub}", hub_id=hub)
        if len(p.steps) == 1 and p.steps[0][0] == "profile":
            p.add("lineage_up", f"default: ancestors of {hub}", model=str(uri))
            p.add("license_risk", f"default: license risk for {hub}", model=str(uri))
    return p


CONSUMERS = {"tiers": {"descendants", "license_risk"}, "tasks": {"descendants", "dataset_family"},
             "languages": {"dataset_family"}, "license_ids": {"license_conflicts", "license_risk"}}


def unused_constraints(linked, plan):
    """Constraints the question states that no planned module actually applies.  Returned as warning strings so the answer
    can say 'PARTIAL' instead of silently ignoring part of the question."""
    kw = {n: k for n, k in plan.steps}
    out = []
    if linked.tiers:
        ok = ("descendants" in kw and "tier" in kw["descendants"]) or "license_risk" in kw and "descendants" not in kw
        if not ok:
            out.append("the license-tier condition in the question was not applied as a filter")
    if linked.tasks and not (("descendants" in kw and ("task" in kw["descendants"] or "not_task" in kw["descendants"])) or "dataset_family" in kw):
        out.append("the task condition in the question was not applied as a filter")
    if linked.languages and "dataset_family" not in kw:
        out.append("the language condition in the question was not applied as a filter")
    return out
