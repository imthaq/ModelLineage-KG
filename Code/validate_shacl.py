import os, sys
from rdflib import Graph
from pyshacl import validate
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
data = Graph().parse(os.path.join(R, "RDF_Knowledge_Graph", "kg_stored.ttl"))
onto = Graph().parse(os.path.join(R, "Ontology", "modellineage_ontology.ttl"))
shapes = Graph().parse(os.path.join(R, "Ontology", "shapes.ttl"))
data += onto   # tier individuals (ml:PermissiveTier ...) are declared in the ontology file
conforms, _, text = validate(data, shacl_graph=shapes, ont_graph=onto, inference="none")
print("SHACL conforms:", conforms); 
if not conforms: print(text)
sys.exit(0 if conforms else 1)
