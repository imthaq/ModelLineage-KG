"""Leakage-safe training data for KG embeddings + hold-out split of derivedFrom links.

Only STORED facts are used.  Inferred triples (descendsFrom, belongsToFamily of derived models, effectiveTier ...)
and BaseLink evidence nodes (hasBaseLink / linkTarget) are excluded because they would reveal the hidden links.
"""
import random
from dataclasses import dataclass, field

import numpy as np
from rdflib import Graph, RDF

from kgqa.paths import ML, STORED_TTL

# stored relations used as embedding training signal (name -> predicate)
RELATIONS = {
    "derivedFrom": ML.derivedFrom, "createdBy": ML.createdBy, "hasLicense": ML.hasLicense,
    "supportsTask": ML.supportsTask, "trainedOn": ML.trainedOn, "supportsLanguage": ML.supportsLanguage,
    "belongsToFamily": ML.belongsToFamily,   # stored for lineage roots only
}
TYPE_REL = "hasType"                                   # rdf:type FineTunedModel / QuantizedModel ...
TYPE_CLASSES = {ML.FineTunedModel, ML.QuantizedModel, ML.AdapterModel, ML.MergedModel}
TIER_REL = "hasTier"                                   # license -> tier


@dataclass
class KGData:
    entities: list                      # URI strings
    relations: list                     # relation names
    ent_id: dict
    rel_id: dict
    train: np.ndarray                   # (n,3) int triples incl. derivedFrom train links
    models: list                        # entity ids of ml:Model
    model_label: dict                   # entity id -> Hub id
    val_links: list = field(default_factory=list)    # (child, base) entity ids
    test_links: list = field(default_factory=list)
    train_links: list = field(default_factory=list)
    all_links: list = field(default_factory=list)
    link_source: dict = field(default_factory=dict)  # (child, base) -> evidence level

    def known_bases(self, child):
        """every base of `child` in ALL splits (used for filtered ranking)."""
        return {b for c, b in self.all_links if c == child}


def load_stored(path=STORED_TTL) -> Graph:
    return Graph().parse(str(path), format="turtle")


def build_kgdata(g: Graph | None = None, val_frac=0.10, test_frac=0.15, seed=42) -> KGData:
    g = g if g is not None else load_stored()
    models = sorted(set(g.subjects(RDF.type, ML.Model)), key=str)
    label = {m: str(g.value(m, ML.modelId)) for m in models}
    links = sorted({(s, o) for s, o in g.subject_objects(ML.derivedFrom)}, key=lambda x: (str(x[0]), str(x[1])))
    src = {}
    for m in models:
        for bl in g.objects(m, ML.hasBaseLink):
            tgt = g.value(bl, ML.linkTarget)
            src[(m, tgt)] = str(g.value(bl, ML.baseLinkSource))

    rng = random.Random(seed)
    shuffled = links[:]
    rng.shuffle(shuffled)
    n_test, n_val = round(len(links) * test_frac), round(len(links) * val_frac)
    test, val, train = shuffled[:n_test], shuffled[n_test:n_test + n_val], shuffled[n_test + n_val:]

    triples = []   # (s, relname, o) with URIRef s/o
    for name, pred in RELATIONS.items():
        if name == "derivedFrom":
            continue
        for s, o in g.subject_objects(pred):
            triples.append((s, name, o))
    for m in models:
        for t in g.objects(m, RDF.type):
            if t in TYPE_CLASSES:
                triples.append((m, TYPE_REL, t))
    for lic in g.subjects(RDF.type, ML.License):
        for t in g.objects(lic, ML.hasTier):
            triples.append((lic, TIER_REL, t))
    triples += [(c, "derivedFrom", b) for c, b in train]

    entities = sorted({x for s, _, o in triples for x in (s, o)} | set(models), key=str)
    ent_id = {str(e): i for i, e in enumerate(entities)}
    relations = list(RELATIONS) + [TYPE_REL, TIER_REL]
    rel_id = {r: i for i, r in enumerate(relations)}
    arr = np.array([(ent_id[str(s)], rel_id[r], ent_id[str(o)]) for s, r, o in triples], dtype=np.int64)
    eid = lambda u: ent_id[str(u)]
    conv = lambda ls: [(eid(c), eid(b)) for c, b in ls]
    return KGData(entities=[str(e) for e in entities], relations=relations, ent_id=ent_id, rel_id=rel_id, train=arr,
                  models=[eid(m) for m in models], model_label={eid(m): label[m] for m in models},
                  val_links=conv(val), test_links=conv(test), train_links=conv(train), all_links=conv(links),
                  link_source={(eid(c), eid(b)): v for (c, b), v in src.items()})
