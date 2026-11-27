import os
from rdflib import Graph, Namespace
from pyshacl import validate

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ML = Namespace("http://modellineage.example.org/ontology#")
M = Namespace("http://modellineage.example.org/resource/model/")

sh = Graph().parse(os.path.join(ROOT, "Ontology", "shapes.ttl"))
o = Graph().parse(os.path.join(ROOT, "Ontology", "modellineage_ontology.ttl"))
d = Graph().parse(os.path.join(ROOT, "RDF_Knowledge_Graph", "kg_stored.ttl"))
d += o

print("clean graph conforms:", validate(d, shacl_graph=sh, ont_graph=o, inference="none")[0])

# temporary two-model cycle, kept in memory only
d.add((M["meta-llama__Llama-2-7b-hf"], ML.derivedFrom, M["meta-llama__Llama-3.1-8B"]))
d.add((M["meta-llama__Llama-3.1-8B"], ML.derivedFrom, M["meta-llama__Llama-2-7b-hf"]))
print("graph with cycle conforms:", validate(d, shacl_graph=sh, ont_graph=o, inference="none")[0])