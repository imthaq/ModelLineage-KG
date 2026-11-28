"""Tier-2 fallback for questions the keyword planner cannot route: the LLM WRITES a SPARQL query, we validate it (read-only,
no SERVICE, LIMIT forced), run it on the knowledge graph and hand the rows to the answering step as 'computed' facts.

Nothing the LLM says is trusted: only rows returned by the graph are used, and the query text is shown to the user.
"""
import re

from rdflib import RDFS

from kgqa.paths import SPARQL_ITER2, ML
from kgqa.qa.facts import Fact

FORBIDDEN = re.compile(r"\b(insert|delete|load|clear|drop|create|move|copy|add|service|construct|describe)\b", re.I)
PREFIX_BLOCK = """PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>
"""
ROW_LIMIT = 40


def schema_summary(store):
    """Properties and classes of the ontology as compact text for the prompt (built from the ontology file, not hand-typed)."""
    lines = []
    for p in sorted(set(store.onto.subjects(None, None)), key=str):
        s = str(p)
        if not s.startswith(str(ML)):
            continue
        name = s.split("#", 1)[1]
        label = store.onto.value(p, RDFS.label)
        dom, rng = store.onto.value(p, RDFS.domain), store.onto.value(p, RDFS.range)
        extra = f" ({store.label(dom)} -> {store.label(rng)})" if dom is not None and rng is not None else ""
        lines.append(f"ml:{name}{extra}  - {label or ''}")
    return "\n".join(lines)


def examples():
    out = []
    for name in ("M03_descendants.rq", "M09_family_tiers.rq", "M10_busiest_roots.rq"):
        out.append(f"# {name}\n" + (SPARQL_ITER2 / name).read_text(encoding="utf-8"))
    return "\n".join(out)


SYSTEM_SPARQL = """You translate a question about Hugging Face model lineage into ONE read-only SPARQL 1.1 SELECT query for the schema below.
Models are identified by ml:modelId (a string such as "meta-llama/Llama-3.1-8B"). Use only classes and properties listed in SCHEMA.
Always include ?modelId style columns so results are readable. Output ONLY the query inside a ```sparql code block, no explanation.
If the question cannot be answered from this schema, output exactly: CANNOT_ANSWER"""


def extract_query(text):
    m = re.search(r"```(?:sparql)?\s*(.*?)```", text or "", re.S | re.I)
    q = (m.group(1) if m else (text or "")).strip()
    return None if not q or "CANNOT_ANSWER" in q else q


def validate(q):
    """Return (ok, reason, query_with_prefixes_and_limit)."""
    body = re.sub(r"(?im)^\s*PREFIX\s.*$", "", q)
    if not re.match(r"\s*(SELECT|ASK)\b", body, re.I):
        return False, "only SELECT/ASK queries are allowed", None
    if FORBIDDEN.search(re.sub(r'"[^"]*"', '""', body)):
        return False, "query contains a forbidden keyword", None
    if re.match(r"\s*SELECT", body, re.I) and not re.search(r"\bLIMIT\s+\d+", body, re.I):
        q = q.rstrip().rstrip(";") + f"\nLIMIT {ROW_LIMIT}"
    if "PREFIX ml:" not in q:
        q = PREFIX_BLOCK + q
    return True, "", q


def run(engine_store, llm, question, ret, fid):
    """Try to answer by generated SPARQL. Adds facts/queries/notes to `ret`; returns True when rows were found."""
    user = f"SCHEMA:\n{schema_summary(engine_store)}\n\nEXAMPLE QUERIES:\n{examples()}\n\nQUESTION: {question}"
    try:
        text = llm.complete(SYSTEM_SPARQL, user).text
    except Exception as e:
        ret.notes.append(f"Tier-2 text-to-SPARQL unavailable: {e}")
        return False
    q = extract_query(text)
    if q is None:
        ret.notes.append("Tier-2: the LLM said the schema cannot answer this question.")
        return False
    ok, why, q = validate(q)
    if not ok:
        ret.notes.append(f"Tier-2: generated query rejected ({why}).")
        return False
    ret.add_query("tier2_generated", q)
    try:
        res = engine_store.query(q)
        if getattr(res, "type", "") == "ASK":
            ret.facts.append(Fact(fid(), f"generated ASK query returned {bool(res.askAnswer)}", "computed", "tier2_generated", evidence="LLM-written SPARQL, executed on the KG"))
            return True
        n = 0
        for row in res:
            cells = ", ".join(f"{k}={engine_store.label(v) if str(v).startswith('http') else v}" for k, v in row.asdict().items())
            ret.facts.append(Fact(fid(), f"result row: {cells}", "computed", "tier2_generated", evidence="LLM-written SPARQL, executed on the KG"))
            n += 1
        if n >= ROW_LIMIT:
            ret.notes.append("Tier-2: row limit reached, result list is partial.")
        return n > 0
    except Exception as e:
        ret.notes.append(f"Tier-2: generated query failed to run ({type(e).__name__}).")
        return False
