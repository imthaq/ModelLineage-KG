"""Loads the knowledge graph for the application and classifies every triple as explicit / inferred.

stored graph   = RDF_Knowledge_Graph/kg_stored.ttl    -> facts written from Hub metadata   (EXPLICIT)
inferred graph = RDF_Knowledge_Graph/kg_inferred.ttl  -> facts derived by OWL 2 RL / SPARQL rules (INFERRED)
SPARQL runs on the union (ontology + stored + inferred), exactly like Results/ in Iteration 1.
"""
from rdflib import Graph, URIRef, RDFS

from kgqa.paths import ML, MODEL, ONTOLOGY, STORED_TTL, INFERRED_TTL, slug


class KGStore:
    def __init__(self, stored_path=STORED_TTL, inferred_path=INFERRED_TTL, onto_path=ONTOLOGY):
        self.onto = Graph().parse(str(onto_path), format="turtle")
        self.stored = Graph().parse(str(stored_path), format="turtle")
        self.inferred = Graph().parse(str(inferred_path), format="turtle")
        self.full = Graph()
        for g in (self.onto, self.stored, self.inferred):
            for t in g:
                self.full.add(t)
        for p, n in self.stored.namespaces():
            self.full.bind(p, n)
        self._label = {}
        self.model_ids = {str(self.stored.value(m, ML.modelId)): m for m in self.stored.subjects(ML.modelId, None)}
        self.dataset_ids = {str(l): d for d, l in self.stored.subject_objects(RDFS.label)
                            if "/dataset/" in str(d)}

    # ---------- lookups ----------
    def model_uri(self, hub_id: str):
        return self.model_ids.get(hub_id) or (MODEL[slug(hub_id)] if (MODEL[slug(hub_id)], ML.modelId, None) in self.stored else None)

    def has_model(self, hub_id: str) -> bool:
        return hub_id in self.model_ids

    def label(self, node) -> str:
        key = str(node)
        if key not in self._label:
            u = URIRef(key) if key.startswith("http") else None
            val = None
            if u is not None:
                for p in (ML.modelId, ML.licenseId, RDFS.label):
                    v = self.full.value(u, p)
                    if v is not None:
                        val = str(v); break
            self._label[key] = val or key.rsplit("/", 1)[-1].rsplit("#", 1)[-1]
        return self._label[key]

    def kind(self, triple) -> str:
        """explicit | inferred | schema | computed"""
        if triple in self.stored:
            return "explicit"
        if triple in self.inferred:
            return "inferred"
        if triple in self.onto:
            return "schema"
        return "computed"

    def link_info(self, link_node):
        """BaseLink evidence node -> (child model, base model)."""
        child = next(iter(self.stored.subjects(ML.hasBaseLink, link_node)), None)
        base = self.stored.value(link_node, ML.linkTarget)
        return child, base

    def hub_url(self, model_uri):
        src = self.stored.value(model_uri, ML.hasSource)
        return str(self.stored.value(src, ML.hubUrl)) if src is not None else None

    def query(self, sparql: str):
        return self.full.query(sparql)
