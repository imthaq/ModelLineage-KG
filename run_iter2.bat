@echo off
REM Iteration 2 pipeline for Windows cmd (Python 3.10+, pip install -r requirements.txt). Run from the repository root.
REM Steps that need an LLM (run_comparison) are NOT part of this script: they need config\config.json and an API key / Ollama.
setlocal
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
echo [1/7] unit tests
python -m unittest discover -s tests -t . || goto :fail
echo [2/7] train + evaluate link prediction (TransE, rules, hybrid)
python -m kgqa.reasoning.evaluate || goto :fail
echo [3/7] audit weak links, export predicted graph
python -m kgqa.reasoning.predict --audit --export || goto :fail
echo [4/7] SHACL check of the predicted graph
python -m kgqa.reasoning.validate_predicted || goto :fail
echo [5/7] Iteration 2 SPARQL queries
python -m kgqa.evaluation.run_iter2_queries || goto :fail
echo [6/7] retrieval-only context dump for the 10 gold questions
python -m kgqa.evaluation.dump_contexts || goto :fail
echo [7/7] done. Next: copy config\config.sample.json to config\config.json, then
echo        python -m kgqa.evaluation.run_comparison  and  python -m kgqa.evaluation.explain  and  python -m kgqa.qa.web
echo ITERATION 2 STEPS FINISHED
exit /b 0
:fail
echo FAILED
exit /b 1
