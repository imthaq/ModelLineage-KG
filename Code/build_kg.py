"""Build the ModelLineage-KG: CSV -> RDF (stored), then reasoning (inferred).
Usage:  python3 Code/build_kg.py [seed_csv]
Outputs (RDF_Knowledge_Graph/): kg_stored.ttl, kg_inferred.ttl, kg_full.ttl, kg.trig, stats.json
"""
import csv, json, sys, os, collections
import networkx as nx
from rdflib import Graph, Namespace, Literal, URIRef, RDF, RDFS, OWL, XSD, ConjunctiveGraph
import owlrl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kg_common import load_licenses, load_gold_status, edge_source_map, normalise_row, DATASET_CSV

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)
ML  = Namespace("http://modellineage.example.org/ontology#")
R   = "http://modellineage.example.org/resource/"
MODEL, DATASET, LICENSE = Namespace(R+"model/"), Namespace(R+"dataset/"), Namespace(R+"license/")
TASK, LANG, AUTHOR = Namespace(R+"task/"), Namespace(R+"lang/"), Namespace(R+"author/")
FAMILY, SOURCE = Namespace(R+"family/"), Namespace(R+"source/")
G_STORED, G_INFERRED = URIRef(R+"graph/stored"), URIRef(R+"graph/inferred")
slug = lambda hub_id: hub_id.replace("/", "__")
RELCLASS = {"finetune": ML.FineTunedModel, "quantized": ML.QuantizedModel, "adapter": ML.AdapterModel, "merge": ML.MergedModel}

GOLD_STATUS = load_gold_status()
EDGE_SOURCE = edge_source_map()[1]
LINK = Namespace(R+"link/")

def bind(g):
    for p, n in [("ml", ML), ("model", MODEL), ("dataset", DATASET), ("license", LICENSE), ("task", TASK),
                 ("lang", LANG), ("author", AUTHOR), ("family", FAMILY), ("source", SOURCE),
                 ("owl", OWL), ("rdfs", RDFS), ("xsd", XSD)]:
        g.bind(p, n)

def build_stored(csv_path):
    g = Graph(); bind(g); g.bind("link", LINK)
    rows = [normalise_row(r) for r in csv.DictReader(open(csv_path, encoding="utf-8-sig"))]
    lic = load_licenses(rows)          # unseen license strings are normalised by rule instead of raising KeyError
    ids = {r["model_id"] for r in rows}
    dangling = sorted({b for r in rows for b in r["bases"] if b not in ids})
    assert not dangling, f"base models missing from the dataset (add their rows or run prepare_from_hub.py --close): {dangling[:5]}"
    used_other = collections.defaultdict(set)
    for r in rows:
        mid = r["model_id"]; m = MODEL[slug(mid)]
        g.add((m, RDF.type, ML.Model)); g.add((m, RDFS.label, Literal(mid)))
        g.add((m, ML.modelId, Literal(mid)))
        g.add((m, ML.verificationStatus, Literal(GOLD_STATUS.get(mid, "seed-unverified"))))
        org = mid.split("/")[0]
        g.add((m, ML.createdBy, AUTHOR[org])); used_other["author"].add(org)
        src = SOURCE[slug(mid)]
        g.add((m, ML.hasSource, src)); g.add((src, RDF.type, ML.SourceRecord))
        g.add((src, RDFS.label, Literal(f"Model card: {mid}")))
        g.add((src, ML.hubUrl, Literal("https://huggingface.co/" + mid, datatype=XSD.anyURI)))
        L = lic[r["raw_license"]]; g.add((m, ML.hasLicense, LICENSE[L["license_id"]]))
        g.add((m, ML.supportsTask, TASK[r["pipeline_tag"]])); used_other["task"].add(r["pipeline_tag"])
        for b in r["bases"]:
            g.add((m, ML.derivedFrom, MODEL[slug(b)]))
            ln = LINK[slug(mid) + "__" + slug(b)]            # edge-level provenance (BaseLink evidence node)
            g.add((m, ML.hasBaseLink, ln)); g.add((ln, RDF.type, ML.BaseLink)); g.add((ln, ML.linkTarget, MODEL[slug(b)]))
            g.add((ln, ML.baseLinkSource, Literal(r["base_source"] or EDGE_SOURCE(mid))))
        if r["relation"]: g.add((m, RDF.type, RELCLASS[r["relation"]]))
        for d in r["datasets"]: g.add((m, ML.trainedOn, DATASET[slug(d)])); used_other["dataset"].add(d)
        for l in r["languages"]: g.add((m, ML.supportsLanguage, LANG[l])); used_other["lang"].add(l)
        if r["family_root"]:
            g.add((m, ML.belongsToFamily, FAMILY[r["family_root"]])); used_other["family"].add(r["family_root"])
    for raw in {r["raw_license"] for r in rows}:
        L = lic[raw]; l = LICENSE[L["license_id"]]
        g.add((l, RDF.type, ML.License)); g.add((l, RDFS.label, Literal(L["label"])))
        g.add((l, ML.licenseId, Literal(L["license_id"]))); g.add((l, ML.rawLicense, Literal(raw)))
        g.add((l, ML.hasTier, ML[L["tier"]])); g.add((l, ML.commercialUse, Literal(L["commercial_use"])))
    for f in used_other["family"]: g.add((FAMILY[f], RDF.type, ML.ModelFamily)); g.add((FAMILY[f], RDFS.label, Literal(f)))
    for t in used_other["task"]: g.add((TASK[t], RDF.type, ML.Task)); g.add((TASK[t], RDFS.label, Literal(t)))
    for d in used_other["dataset"]:
        g.add((DATASET[slug(d)], RDF.type, ML.Dataset)); g.add((DATASET[slug(d)], RDFS.label, Literal(d)))
        g.add((DATASET[slug(d)], ML.hubUrl, Literal("https://huggingface.co/datasets/" + d, datatype=XSD.anyURI)))
    for l in used_other["lang"]:
        g.add((LANG[l], RDF.type, ML.Language)); g.add((LANG[l], ML.languageCode, Literal(l))); g.add((LANG[l], RDFS.label, Literal(l)))
    for a in used_other["author"]:
        g.add((AUTHOR[a], RDF.type, ML.Author)); g.add((AUTHOR[a], RDFS.label, Literal(a)))
        g.add((AUTHOR[a], ML.hubUrl, Literal("https://huggingface.co/" + a, datatype=XSD.anyURI)))
    return g

KEEP_PRED = {ML.descendsFrom, ML.ancestorOf, ML.hasDerivedModel, ML.belongsToFamily, ML.indirectlyTrainedOn}
KEEP_TYPE = {ML.DerivedModel}

def infer(stored, onto):
    """Returns (inferred_graph, closure_check dict)."""
    work = Graph(); [work.add(t) for t in onto]; [work.add(t) for t in stored]
    before = set(work)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics, axiomatic_triples=False, datatype_axioms=False).expand(work)
    inf = Graph(); bind(inf)
    for s, p, o in set(work) - before:
        if (p in KEEP_PRED) or (p == RDF.type and o in KEEP_TYPE):
            inf.add((s, p, o))
    # SPARQL rules R5 / R4a / R4b over (stored + OWL-inferred)
    base = Graph(); [base.add(t) for t in onto]; [base.add(t) for t in stored]; [base.add(t) for t in inf]
    for rq in ("R5_foundation_model", "R4a_license_conflict", "R4b_effective_tier", "R4c_primary_restriction", "R7_primary_family", "R8_unknown_license_ancestor"):
        res = base.query(open(P("SPARQL_Queries", "rules", rq + ".rq")).read())
        for t in res:
            if t not in stored: inf.add(t); base.add(t)      # rules may re-derive a stored triple (e.g. family:Other); count it once
    # R6 generation (longest chain length to a root) -- computed with networkx, same data
    dg = nx.DiGraph(); [dg.add_edge(s, o) for s, _, o in stored.triples((None, ML.derivedFrom, None))]
    assert nx.is_directed_acyclic_graph(dg), "cycle in lineage!"
    gen = {}
    def depth(n):
        if n not in gen: gen[n] = 1 + max((depth(b) for b in dg.successors(n)), default=-1)
        return gen[n]
    for m in stored.subjects(RDF.type, ML.Model): inf.add((m, ML.generation, Literal(depth(m), datatype=XSD.integer)))
    for m in stored.subjects(RDF.type, ML.Model):
        assert len(list(inf.objects(m, ML.primaryFamily))) == 1, "rule R7 must give every model exactly one primaryFamily"
    # independent check of the OWL transitive closure
    expected = {(s, o) for s in dg for o in nx.descendants(dg, s)}
    got = {(s, o) for s, _, o in inf.triples((None, ML.descendsFrom, None))} | {(s, o) for s, _, o in stored.triples((None, ML.derivedFrom, None))}
    return inf, {"closure_pairs_expected": len(expected), "closure_pairs_in_kg": len(got), "closure_matches_networkx": expected == got,
                 "max_generation": max(gen.values())}

if __name__ == "__main__":
    csv_path = sys.argv[1] if len(sys.argv) > 1 else DATASET_CSV
    onto = Graph().parse(P("Ontology", "modellineage_ontology.ttl"))
    stored = build_stored(csv_path)
    inferred, check = infer(stored, onto)
    out = P("RDF_Knowledge_Graph")
    stored.serialize(os.path.join(out, "kg_stored.ttl"), format="turtle")
    inferred.serialize(os.path.join(out, "kg_inferred.ttl"), format="turtle")
    full = Graph(); bind(full); [full.add(t) for t in onto]; [full.add(t) for t in stored]; [full.add(t) for t in inferred]
    full.serialize(os.path.join(out, "kg_full.ttl"), format="turtle")
    ds = ConjunctiveGraph(); bind(ds)
    for t in stored: ds.get_context(G_STORED).add(t)
    for t in inferred: ds.get_context(G_INFERRED).add(t)
    for t in onto: ds.default_context.add(t)
    ds.serialize(os.path.join(out, "kg.trig"), format="trig")
    stats = {"ontology_triples": len(onto), "stored_instance_triples": len(stored), "inferred_triples": len(inferred),
             "total_triples": len(full), "models": len(list(stored.subjects(RDF.type, ML.Model))), **check}
    json.dump(stats, open(os.path.join(out, "stats.json"), "w"), indent=2)
    print(json.dumps(stats, indent=2))
