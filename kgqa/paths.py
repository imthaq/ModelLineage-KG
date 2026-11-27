"""Shared paths and RDF namespaces for the Iteration 2 code (run everything from the repository root)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KG_DIR = ROOT / "RDF_Knowledge_Graph"
ONTOLOGY = ROOT / "Ontology" / "modellineage_ontology.ttl"
STORED_TTL = KG_DIR / "kg_stored.ttl"
INFERRED_TTL = KG_DIR / "kg_inferred.ttl"
FULL_TTL = KG_DIR / "kg_full.ttl"
SPARQL_ITER2 = ROOT / "SPARQL_Queries" / "iter2"
RESULTS2 = ROOT / "Results" / "iteration2"
MODELS_DIR = ROOT / "Models"
GOLD_QA = ROOT / "Dataset" / "gold_qa_verified.csv"

# Iteration 1 helpers (guess_family, ISO list ...) live in Code/kg_common.py
sys.path.insert(0, str(ROOT / "Code"))

from rdflib import Namespace  # noqa: E402

ML = Namespace("http://modellineage.example.org/ontology#")
RES = "http://modellineage.example.org/resource/"
MODEL = Namespace(RES + "model/")
DATASET = Namespace(RES + "dataset/")
LICENSE = Namespace(RES + "license/")
TASK = Namespace(RES + "task/")
LANG = Namespace(RES + "lang/")
AUTHOR = Namespace(RES + "author/")
FAMILY = Namespace(RES + "family/")
G_PREDICTED = RES + "graph/predicted"


def slug(hub_id: str) -> str:
    """Hub id -> URI local name (same rule as Code/build_kg.py)."""
    return hub_id.replace("/", "__")


def ensure_dirs():
    RESULTS2.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)


def write_text(path, text):
    """UTF-8 with LF line endings on every OS, so regenerated files do not show up as modified in git on Windows."""
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
