"""Command line interface.

  python -m kgqa.qa.cli "Which foundation model is DeepSeek-R1-Distill-Qwen-7B ultimately built from?"
  python -m kgqa.qa.cli --no-llm "..."        # retrieval only (prints the context that would be sent to the LLM)
  python -m kgqa.qa.cli --plain "..."         # LLM only, no knowledge graph (baseline)
  python -m kgqa.qa.cli                        # interactive
"""
import argparse
import sys

from kgqa.qa.engine import QAEngine
from kgqa.qa.llm import get_client, load_config


def render(ans, show_sparql=False):
    print("=" * 78)
    print("QUESTION :", ans.question)
    print("STATUS   :", ans.status, f"(answer written by: {ans.generated_by})")
    print("LINKED   :", ans.linked)
    print("PLAN     :", *ans.plan, sep="\n   - ")
    print("\nRETRIEVED FACTS (explicit = stored, inferred = rules, computed = aggregate, predicted = hypothesis):")
    for f in ans.facts:
        print(f"  [{f.fid}|{f.kind}] {f.text}" + (f"  (evidence: {f.evidence})" if f.evidence else ""))
    if ans.paths:
        print("\nREASONING PATHS (explicit derivedFrom hops):", *ans.paths, sep="\n   * ")
    if show_sparql:
        for q in ans.queries:
            print(f"\n--- SPARQL {q['module']} ---\n{q['sparql']}")
    for w in ans.warnings:
        print("WARNING  :", w)
    print("\nGENERATED ANSWER:\n" + ans.text)
    if ans.guard:
        print("\nGROUNDING CHECK:", ans.guard)
    if ans.sources:
        print("SOURCES  :", *ans.sources, sep="\n   ")
    for n in ans.notes:
        print("NOTE     :", n)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("question", nargs="*")
    ap.add_argument("--no-llm", action="store_true"); ap.add_argument("--plain", action="store_true")
    ap.add_argument("--sparql", action="store_true"); ap.add_argument("--config")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    llm = None if a.no_llm else get_client(load_config(a.config))
    eng = QAEngine(llm=llm)
    qs = [" ".join(a.question)] if a.question else None
    while True:
        q = qs.pop() if qs else (input("\nquestion> ").strip() if qs is None else "")
        if not q:
            break
        if a.plain:
            r = eng.ask_plain(q)
            print("LLM-ONLY ANSWER (no knowledge graph):\n" + r.text)
        else:
            render(eng.ask(q), a.sparql)
        if a.question:
            break


if __name__ == "__main__":
    main()
