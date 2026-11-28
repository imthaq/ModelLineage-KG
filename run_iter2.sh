#!/usr/bin/env bash
# Iteration 2 pipeline (Linux/macOS). Steps that need an LLM (run_comparison) are not included.
set -e
cd "$(dirname "$0")"
python3 -m unittest discover -s tests -t .
python3 -m kgqa.reasoning.evaluate
python3 -m kgqa.reasoning.predict --audit --export
python3 -m kgqa.reasoning.validate_predicted
python3 -m kgqa.evaluation.run_iter2_queries
python3 -m kgqa.evaluation.dump_contexts
echo "ITERATION 2 STEPS FINISHED"
