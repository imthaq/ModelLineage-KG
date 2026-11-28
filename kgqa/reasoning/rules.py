"""Symbolic part of the hybrid reasoner.  Everything here is deterministic and explainable.

HARD rules (prune impossible candidates)
  H1 acyclic     a model cannot be derived from itself or from one of its own descendants (lineage must stay a DAG,
                 same constraint as ml:NoCycleShape in Ontology/shapes.ttl).
  H2 family-name if the child's repo name names a family (llama / mistral / qwen / gemma, the same regex used when the
                 KG was built) and the candidate's family is known, the candidate must belong to that family.
SOFT rules (evidence that raises or lowers a candidate's score)
  S1 size        parameter-size tokens (7b, 13b, 70b ...) in both names: equal = +1, different = -1
  S2 name-stem   Jaccard overlap of the name tokens after removing packaging words (gguf, awq, instruct ...)
  S3 same-author both repositories belong to the same organisation / user
"""
import re
from collections import defaultdict

from kgqa.paths import ML  # noqa: F401  (kept for symmetry with other modules)
from kg_common import guess_family  # Code/kg_common.py (Iteration 1)

NOISE = {"gguf", "awq", "gptq", "hf", "instruct", "chat", "base", "it", "lora", "qlora", "adapter", "merged", "merge",
         "ft", "sft", "dpo", "bnb", "4bit", "8bit", "fp16", "bf16", "gptq", "exl2", "mlx", "model", "v0", "preview"}
SIZE_RE = re.compile(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)b(?![a-z])")


def repo_name(model_id: str) -> str:
    return model_id.split("/", 1)[-1]


def author_of(model_id: str) -> str:
    return model_id.split("/", 1)[0].lower()


def name_tokens(model_id: str) -> set:
    toks = re.split(r"[^a-z0-9.]+", repo_name(model_id).lower())
    return {t for t in toks if t and t not in NOISE}


def size_tokens(model_id: str) -> set:
    return set(SIZE_RE.findall(repo_name(model_id).lower()))


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


class LineageIndex:
    """Parent / child / family information computed from a SET OF LINKS (so the held-out links stay hidden)."""

    def __init__(self, labels: dict, links, root_family: dict):
        """labels: model id (int) -> Hub id; links: iterable of (child, base); root_family: model id -> {family names}."""
        self.labels = labels
        self.parents, self.children = defaultdict(set), defaultdict(set)
        for c, b in links:
            self.parents[c].add(b)
            self.children[b].add(c)
        self.in_degree = {m: len(self.children[m]) for m in labels}
        self._fam = {}
        self._root_family = root_family

    def descendants(self, m):
        seen, stack = set(), [m]
        while stack:
            for c in self.children[stack.pop()]:
                if c not in seen:
                    seen.add(c); stack.append(c)
        return seen

    def ancestors(self, m):
        seen, stack = set(), [m]
        while stack:
            for p in self.parents[stack.pop()]:
                if p not in seen:
                    seen.add(p); stack.append(p)
        return seen

    def families(self, m):
        """families reachable through known links (a root contributes its stored family). Empty set = unknown."""
        if m not in self._fam:
            if m in self._root_family and not self.parents[m]:
                self._fam[m] = set(self._root_family[m])
            else:
                s = set()
                for p in self.parents[m]:
                    s |= self.families(p)
                self._fam[m] = s
        return self._fam[m]


def hard_filter(child, cand, index: LineageIndex, forbidden_desc):
    """Return (ok, reason).  forbidden_desc = descendants of child in the visible graph."""
    if cand == child:
        return False, "H1: a model cannot derive from itself"
    if cand in forbidden_desc:
        return False, "H1: candidate is a descendant of the child (cycle)"
    fam = guess_family(index.labels[child])
    if fam:
        cf = index.families(cand)
        if cf and fam not in cf:
            return False, f"H2: child name says {fam}, candidate family is {sorted(cf)}"
    return True, ""


def soft_features(child, cand, labels):
    c, b = labels[child], labels[cand]
    cs, bs = size_tokens(c), size_tokens(b)
    size = 0.0 if not cs or not bs else (1.0 if cs & bs else -1.0)
    return {"size": size, "name": jaccard(name_tokens(c), name_tokens(b)),
            "author": 1.0 if author_of(c) == author_of(b) else 0.0}
