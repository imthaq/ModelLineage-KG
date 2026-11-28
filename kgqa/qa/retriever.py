"""KG retrieval: runs the SPARQL modules in SPARQL_Queries/iter2/ and turns the result into labelled Facts.

Every module returns triples (CONSTRUCT) or rows (SELECT); each triple is classified as explicit (stored) or inferred
by looking it up in the two graphs - the LLM never decides what counts as a fact.
"""
from dataclasses import dataclass, field

from rdflib import URIRef, RDF

from kgqa.paths import SPARQL_ITER2, ML, TASK, LANG, FAMILY, DATASET, slug
from kgqa.qa.facts import Fact, verbalize

PREFIXES_END = "CONSTRUCT"          # templates start with PREFIX lines


@dataclass
class Retrieval:
    facts: list = field(default_factory=list)
    queries: list = field(default_factory=list)     # (module, sparql text actually executed)
    notes: list = field(default_factory=list)       # e.g. "truncated"
    seen: set = field(default_factory=set)          # triples already turned into facts (no duplicates across modules)

    def add_query(self, name, text):
        self.queries.append({"module": name, "sparql": text})


MAX_FACTS_PER_MODULE = 45


def _tpl(name):
    return (SPARQL_ITER2 / name).read_text(encoding="utf-8")


def _order(kind, p):
    """facts of one module are listed: schema-ish first, then explicit, then inferred."""
    return ({"explicit": 0, "inferred": 1, "computed": 2, "predicted": 3}.get(kind, 4), str(p))


class Retriever:
    def __init__(self, store):
        self.store = store
        self._n = 0

    def _fid(self):
        self._n += 1
        return f"F{self._n}"

    def reset(self):
        self._n = 0

    # ---------- generic runners ----------
    def run_construct(self, module, sparql, ret: Retrieval, limit=MAX_FACTS_PER_MODULE, skip_preds=()):
        ret.add_query(module, sparql)
        res = self.store.query(sparql)
        seen, cand = set(), []
        for s, p, o in res:
            if (s, p, o) in seen or p in skip_preds:
                continue
            seen.add((s, p, o))
            if (str(s), str(p), str(o)) in ret.seen:
                continue
            text, ev = verbalize(self.store, s, p, o)
            if text is None:
                continue
            kind = self.store.kind((s, p, o))
            if kind == "schema":
                continue
            cand.append((kind, p, s, o, text, ev))
        cand.sort(key=lambda c: (self.store.label(c[2]), str(c[1]), c[4]))   # grouped by subject so lists stay readable
        if not cand:      # never leave an empty result silent: the answering step must be told that nothing matched
            ret.facts.append(Fact(self._fid(), f"NO MATCH: module {module} returned 0 rows for this question and its filters, so the graph has no record that satisfies them (this is not proof that none exist elsewhere).", "computed", module, evidence="0 rows"))
        shown = cand[:limit]
        for kind, p, s, o, text, ev in shown:
            ret.seen.add((str(s), str(p), str(o)))
            ret.facts.append(Fact(self._fid(), text, kind, module, (self.store.label(s), self.store.label(p), self.store.label(o)), ev))
        if len(cand) > limit:
            ret.notes.append(f"{module}: {len(cand) - limit} more facts were found but not shown (list is partial).")
            ret.facts.append(Fact(self._fid(), f"NOTE: the list above is partial - {len(cand) - limit} more matching facts exist in the graph.", "computed", module))
        return len(cand)

    def run_select(self, module, sparql, ret: Retrieval, row_text):
        ret.add_query(module, sparql)
        n = 0
        for row in self.store.query(sparql):
            ret.facts.append(Fact(self._fid(), row_text(row), "computed", module))
            n += 1
        return n

    # ---------- modules ----------
    def _m(self, name, model_uri, extra=None):
        t = _tpl(name).replace("__MODEL__", f"<{model_uri}>")
        for k, v in (extra or {}).items():
            t = t.replace(k, v)
        return t

    def profile(self, model, ret):
        self.run_construct("M01_profile", self._m("M01_profile.rq", model), ret)

    def lineage_up(self, model, ret):
        self.run_construct("M02_lineage_up", self._m("M02_lineage_up.rq", model), ret, limit=60)

    def descendants(self, model, ret, task=None, not_task=None, license_ids=None, tier=None, tier_scope="declared"):
        flt = []
        if tier:
            flt.append(f"?d ml:effectiveTier <{ML[tier]}> ." if tier_scope == "effective" else f"?l ml:hasTier <{ML[tier]}> .")
        if task:
            flt.append(f"FILTER (?t = <{task}>)")
        if not_task:
            flt.append(f"FILTER (?t != <{not_task}>)")
        if license_ids:
            ids = ", ".join(f'"{i}"' for i in license_ids)
            flt.append(f"?l ml:licenseId ?lid . FILTER (?lid IN ({ids}))")
        self.run_construct("M03_descendants", self._m("M03_descendants.rq", model, {"__FILTERS__": "\n  ".join(flt)}), ret, limit=60)

    def license_risk(self, model, ret):
        self.run_construct("M04_license_risk", self._m("M04_license_risk.rq", model), ret)

    def training_data(self, model, ret):
        self.run_construct("M05_training_data", self._m("M05_training_data.rq", model), ret)

    def shared_root(self, model, ret):
        self.run_construct("M06_shared_root", self._m("M06_shared_root.rq", model), ret, limit=60)

    def license_changes(self, model, ret):
        self.run_construct("M12_license_changes", self._m("M12_license_changes.rq", model), ret)

    def license_conflicts(self, ret, root=None, license_ids=("mit", "apache-2.0")):
        flt = []
        if license_ids:
            flt.append("FILTER (?lid IN (" + ", ".join(f'"{i}"' for i in license_ids) + "))")
        root_match = f"FILTER (?root = <{root}>)" if root else ""
        if root:
            flt.append("FILTER BOUND(?root)")
        q = _tpl("M07_license_conflicts.rq").replace("__ROOT_MATCH__", root_match).replace("__FILTERS__", "\n  ".join(flt))
        self.run_construct("M07_license_conflicts", q, ret, limit=80, skip_preds=(ML.descendsFrom,))

    def dataset_family(self, ret, dataset=None, family=None, language=None):
        pats = []
        if dataset:
            pats.append(f"?x ml:trainedOn ?d . FILTER (?d = <{dataset}>) .")
        if family:
            pats.append(f"?x ml:belongsToFamily ?f . FILTER (?f = <{family}>) .")
        if language:
            pats.append(f"?x ml:supportsLanguage ?lg . FILTER (?lg = <{language}>) .")
        q = _tpl("M08_dataset_family.rq").replace("__CONSTRAINTS__", "\n  ".join(pats))
        self.run_construct("M08_dataset_family", q, ret, limit=60)

    def family_tiers(self, ret):
        self.run_select("M09_family_tiers", _tpl("M09_family_tiers.rq"), ret,
                        lambda r: f"[aggregate] family {r.family}, effective license tier '{r.tier}': {int(r.models)} models")

    def busiest_roots(self, ret):
        self.run_select("M10_busiest_roots", _tpl("M10_busiest_roots.rq"), ret,
                        lambda r: f"[aggregate] foundation model {r.rootId} (family {r.family}) has {int(r.descendants)} descendants")

    def generation_profile(self, ret):
        self.run_select("M11_generation_profile", _tpl("M11_generation_profile.rq"), ret,
                        lambda r: f"[aggregate] family {r.family}, generation {int(r.generation)}: {int(r.models)} models")

    def coverage(self, hub_id, ret):
        """CQ12: three-way status.  Never says a model 'does not exist'."""
        found = self.store.has_model(hub_id)
        q = f'ASK {{ ?m <{ML.modelId}> "{hub_id}" }}'
        ret.add_query("coverage", q)
        text = (f"'{hub_id}' IS in the knowledge graph." if found else
                f"'{hub_id}' is NOT in the knowledge graph (status: unknown - the graph has no record; this does not prove the model does not exist).")
        ret.facts.append(Fact(self._fid(), text, "computed", "coverage", evidence="ASK over ml:modelId"))
        return found

    def relation(self, a_uri, b_uri, ret):
        """Is A derived from / a descendant of B?  Checks both directions in the stored and inferred graphs (ASK) and reports
        the result as facts. A negative result means 'no record in the graph', never 'no relationship exists'."""
        a, b = self.store.label(a_uri), self.store.label(b_uri)
        for x, y, xl, yl in ((a_uri, b_uri, a, b), (b_uri, a_uri, b, a)):
            for prop, word in ((ML.derivedFrom, "directly derived from"), (ML.descendsFrom, "a (direct or indirect) descendant of")):
                q = f"ASK {{ <{x}> <{prop}> <{y}> }}"
                ret.add_query("relation", q)
                hit = bool(self.store.query(q).askAnswer)
                if hit:
                    kind = self.store.kind((x, prop, y))
                    ret.facts.append(Fact(self._fid(), f"{xl} is {word} {yl}", kind, "relation", (xl, self.store.label(prop), yl),
                                          "ASK over " + ("stored" if kind == "explicit" else "inferred") + " triples"))
                elif (x, y) == (a_uri, b_uri):
                    ret.facts.append(Fact(self._fid(), f"no triple states that {xl} is {word} {yl} (the graph has no such record; this does not prove that no relationship exists)",
                                          "computed", "relation", evidence="ASK returned false"))
