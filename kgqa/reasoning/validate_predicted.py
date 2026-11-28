"""SHACL check of RDF_Knowledge_Graph/kg_predicted.ttl: every prediction must be labelled ml:Predicted.   python -m kgqa.reasoning.validate_predicted"""
import sys

from pyshacl import validate
from rdflib import Graph

from kgqa.paths import KG_DIR, ROOT, ONTOLOGY, STORED_TTL


def main():
    data = Graph().parse(str(KG_DIR / "kg_predicted.ttl"), format="turtle")
    onto = Graph().parse(str(ONTOLOGY), format="turtle")
    onto.parse(str(ROOT / "Ontology" / "modellineage_iter2_extension.ttl"), format="turtle")
    data += onto
    data += Graph().parse(str(STORED_TTL), format="turtle")      # so that sh:class ml:Model can be checked
    shapes = Graph().parse(str(ROOT / "Ontology" / "shapes_iter2.ttl"), format="turtle")
    ok, _, text = validate(data, shacl_graph=shapes, ont_graph=onto, inference="none")
    print("SHACL conforms (predicted graph):", ok)
    if not ok:
        print(text)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
