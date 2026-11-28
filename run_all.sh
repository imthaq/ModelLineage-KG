#!/usr/bin/env bash
# Rebuild everything and run every check.  Python 3.10+;  pip install rdflib owlrl networkx matplotlib pyshacl pandas
set -e
cd "$(dirname "$0")"
python3 Code/test_prepare.py                 # offline unit test of the Hub-conversion + build normalisation logic
[ "$(python3 Code/expected_stats.py Dataset/first_build_seed_143.csv --legacy | grep -cE '"stored_instance_triples": 2265|"inferred_triples": 922')" = 2 ] || { echo 'regression check failed: expected 2265 and 922'; exit 1; }   # regression: first-build logic must give 2265 stored / 922 inferred
python3 Code/test_fetch_expand.py            # offline unit test of the Hub-API expansion logic (fake Hub)
[ -z "$KG_DATASET" ] && python3 Code/make_seed_csv.py   # writes Dataset/curated_seed_models.csv (skipped when KG_DATASET points to Dataset/expanded_models.csv)
python3 Code/build_kg.py                     # CSV -> stored + inferred graphs, stats.json
python3 Code/expected_stats.py --compare     # independent re-computation must MATCH stats.json
python3 Code/validate_shacl.py | tee Results/shacl_validation.txt   # "SHACL conforms: True"
python3 Code/run_queries.py                  # Results/*.csv + query_results.md
python3 Code/expected_results.py > Results/expected_rows_from_csv.txt   # compare row counts with Results/Q*.csv by eye
python3 Code/inference_examples.py           # "ok - 6 inference examples verified"
python3 Code/make_figures.py                 # Visualization/*.png
echo "ALL STEPS FINISHED"
