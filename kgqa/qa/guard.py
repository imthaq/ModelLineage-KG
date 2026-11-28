"""Post-generation grounding check: the LLM text is verified against the retrieved facts before it is shown as 'grounded'."""
import re
from dataclasses import dataclass, field

from kgqa.qa.entity_linker import ID_RE
from kgqa.qa.textnorm import norm

CITE_RE = re.compile(r"\[F(\d+)\]")
FALSE_POSITIVE_IDS = re.compile(r"^(and/or|w/o|n/a|mit/apache.*|apache/mit.*|\d+/\d+)$", re.I)


@dataclass
class GuardReport:
    cited: list = field(default_factory=list)
    invalid_citations: list = field(default_factory=list)
    ids_not_in_context: list = field(default_factory=list)     # model-like ids in the answer that no retrieved fact mentions
    ids_not_in_kg: list = field(default_factory=list)
    uncited: bool = False
    grounded: bool = False

    def to_dict(self):
        return self.__dict__.copy()


def model_like_ids(text: str):
    out = []
    for m in ID_RE.findall(norm(text)):
        m = m.rstrip(".-,")
        if not FALSE_POSITIVE_IDS.match(m) and m not in out:
            out.append(m)
    return out


def check_answer(answer: str, facts, store, question: str = "") -> GuardReport:
    rep = GuardReport()
    answer = norm(answer)
    valid = {f.fid for f in facts}
    rep.cited = sorted({f"F{n}" for n in CITE_RE.findall(answer)}, key=lambda x: int(x[1:]))
    rep.invalid_citations = [c for c in rep.cited if c not in valid]
    context_text = " ".join(f.text for f in facts).lower() + " " + question.lower()
    known = {k.lower() for k in store.model_ids} | {k.lower() for k in store.dataset_ids}
    for mid in model_like_ids(answer):
        if mid.lower() not in context_text:
            rep.ids_not_in_context.append(mid)
        if mid.lower() not in known:
            rep.ids_not_in_kg.append(mid)
    rep.uncited = not rep.cited
    rep.grounded = not rep.invalid_citations and not rep.ids_not_in_context and not rep.uncited
    return rep
