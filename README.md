# AI-3001 — ModelLineage-KG (team krr-39-modellineage_kg)

Knowledge graph of Hugging Face model lineage, licenses, tasks and training data.
**Iteration 1** built the ontology, RDF graph, SHACL shapes, SPARQL queries and rules (documented in the second half of this file).
**Iteration 2** adds (1) a hybrid *rules + embeddings* reasoner (Option D) and (2) a knowledge-graph-grounded question-answering application with an LLM, plus a measured comparison against the same LLM without the graph.

## Iteration 2 at a glance
    question ──► entity linking ──► plan ──► SPARQL retrieval modules ──► numbered facts ──► LLM ──► grounding check ──► answer + evidence
                  (kgqa/qa)        (rules)   (SPARQL_Queries/iter2)     explicit | inferred      (same LLM as the     (ids and citations
                                                                         | computed | predicted   baseline)            verified)
    if the graph has no facts (unknown model, empty result) the system answers "not in the knowledge graph" WITHOUT calling the LLM.

| Part | Where | What it does |
|---|---|---|
| Hybrid reasoning (Option D) | `kgqa/reasoning/` | TransE embeddings (numpy) trained on stored triples only + symbolic rules (H1 acyclic, H2 family-by-name, S1 size, S2 name stem, S3 same author - tuned weight 0, i.e. inactive in the final model). Predicts the base model of a model whose link is hidden. |
| Predictions are not facts | `RDF_Knowledge_Graph/kg_predicted.ttl`, `Ontology/modellineage_iter2_extension.ttl`, `Ontology/shapes_iter2.ttl` | Reified `ml:LinkPrediction` nodes labelled `ml:Predicted`; never merged into `kg_stored.ttl` / `kg_inferred.ttl`. |
| QA application | `kgqa/qa/` | CLI (`python -m kgqa.qa.cli`) and web UI (`python -m kgqa.qa.web`); provenance badges explicit / inferred / computed / predicted; SPARQL and reasoning paths are shown. |
| Retrieval modules | `SPARQL_Queries/iter2/M01..M12` | CONSTRUCT / SELECT templates run on ontology + stored + inferred graph. |
| New queries | `SPARQL_Queries/iter2/Q18..Q21` | multi-hop queries (inferred chain, explicit 3-hop path, predictions versus stored links). |
| Evaluation | `kgqa/evaluation/`, `Dataset/gold_qa_verified.csv`, `Dataset/gold_checks.csv` | LLM only (A) versus LLM + KG (B) on the 10 verified gold questions, same model and settings. |
| Tests | `tests/` | 52 unit / integration tests (`python -m unittest discover -s tests -t .`). |

### Quick start (Windows cmd, Python 3.10+)
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    run_iter2.bat                      (tests, training, link-prediction evaluation, predicted graph, SPARQL, retrieval dump)
    copy config\config.sample.json config\config.json      (edit: choose ONE LLM; put the API key in an environment variable)
    set GROQ_API_KEY=...               (name depends on the provider you chose in config.json)
    python -m kgqa.qa.cli "Can I use Salesforce/SFR-Embedding-Mistral commercially?"
    python -m kgqa.qa.web              (open http://127.0.0.1:5000)
    python -m kgqa.evaluation.run_comparison
    python -m kgqa.evaluation.explain G02 G07 G08 G04
`python -m kgqa.qa.cli --no-llm "..."` shows only the retrieved context (no key needed); `--plain` asks the LLM without the graph.
`config/config.json` is git-ignored; never commit an API key. Any OpenAI-compatible endpoint (Ollama, Groq, Gemini, OpenRouter, OpenAI) or Anthropic works.

### Reasoning result (Option D, held-out `derivedFrom` links, seed 42; `Results/iteration2/link_prediction_metrics.md`)
236 train / 31 validation / 47 test links. The embedding never sees inferred triples or `BaseLink` evidence nodes (they would leak the answer).

| method | MRR | Hits@1 | Hits@3 | Hits@10 |
|---|---|---|---|---|
| popularity baseline | 0.212 | 0.085 | 0.319 | 0.468 |
| TransE only | 0.302 | 0.149 | 0.362 | 0.617 |
| rules only | 0.555 | 0.426 | 0.638 | 0.766 |
| hybrid (rules prune, TransE + soft rules rank) | 0.602 | 0.447 | 0.745 | 0.809 |

The hard rules removed none of the 47 true links. Be ready to say that most of the gain over TransE comes from the name-stem and size rules, and that the
hybrid adds only a small improvement over the rules alone; 47 test links is a small sample. The audit of the 41 card-text / unverified links
(`python -m kgqa.reasoning.predict --audit`) is only meaningful for the 7 links the embedding had not seen in training.

### Evaluation of the QA system
`python -m kgqa.evaluation.run_comparison` writes `Results/iteration2/evaluation_raw.jsonl` (every answer, context and guard report),
`evaluation_table.csv/.md` and `evaluation_summary.md`. The automatic verdicts (key facts present, forbidden items absent) are a first pass:
read every answer, write the final decision in `manual_correct_A` / `manual_correct_B`, then run `python -m kgqa.evaluation.report_tables`.
Without the LLM, `python -m kgqa.evaluation.dump_contexts` shows that the retrieved graph context already contains every key fact of the gold answers (`retrieval_recall.csv`).

### Known limits of Iteration 2
- The entity linker and the planner are rule-based: an unusual phrasing, or a model named only by a nickname, can end in "insufficient evidence" (a safe failure, not a wrong answer).
- The graph has 312 models; a model that is missing is reported as *not in the KG*, never as *non-existent*.
- Predictions are hypotheses (hybrid score, not a probability) and are evaluated only on hidden links of this graph.
- The LLM is trusted only through the grounding check (citations and model ids are verified); wording and the legal caveat remain the LLM's. License output is advisory, not legal advice.

### Added folders
| Folder / file | Content |
|---|---|
| kgqa/ | Python package: `reasoning/`, `qa/`, `evaluation/` |
| tests/ | unit and integration tests (stdlib `unittest`) |
| config/ | `config.sample.json` (copy to `config.json`) |
| Models/ | `transe_model.npz`, `hybrid_weights.json` (trained by `kgqa.reasoning.evaluate`) |
| SPARQL_Queries/iter2/ | retrieval modules M01–M12, queries Q18–Q21 |
| Results/iteration2/ | generated metrics, audit, query results, retrieval dump (and, after your LLM run, the evaluation files) |
| Ontology/ | `modellineage_iter2_extension.ttl`, `shapes_iter2.ttl` (Iteration 1 files untouched) |
| run_iter2.bat / run_iter2.sh | Iteration 2 pipeline |

---

# Iteration 1 documentation (unchanged KG, still valid in Iteration 2)

Knowledge graph of Hugging Face model lineage, licenses and tasks: OWL ontology, SHACL shapes, RDF (Turtle + TriG), SPARQL queries and rule-based inference.
`./run_all.sh` (Linux/macOS) or `.\run_all.ps1` (Windows PowerShell) rebuilds everything (Python 3.10+, `pip install rdflib owlrl networkx matplotlib pyshacl pandas huggingface_hub`)
and fails loudly if the independent check (`expected_stats.py --compare`) disagrees with the build.
`RDF_Knowledge_Graph/` and `Results/` hold the output of the last run; `Visualization/` holds the figures and the GraphDB / Protégé screenshots.

## Data status (be honest about this in the viva)
The dataset has two parts, both in `Dataset/expanded_models.csv` (312 models):
1. **153 seed models** (`Dataset/curated_seed_models.csv`), written from public model-card knowledge because the Hub dumps were not reachable at first. All were checked against the live Hub on 14 Nov 2026
   (`Code/verify_against_hub.py`); the 30 mismatches were reviewed by hand (`Dataset/hub_check_review.csv`) and the results are in `Dataset/gold_set_to_verify.csv`:
   113 `gold-verified`, 28 `base-link-from-card-text`, 12 `seed-unverified`. After the expansion the whole set has 272 `gold-verified`, 28 card-text and 12 unverified.
2. **108 models added on 21 Nov 2026 and 51 task-diversity models added on 22 Nov 2026** (`--tasks-only`: summarization, translation, QA, classification, token-classification, feature-extraction, sentence-similarity, ranking, fill-mask; at most 6 per task, models without a stated license skipped) by `Code/fetch_hub_expand.py`, which queries the Hugging Face Hub API (children of each lineage root, plus every ancestor so no base link is missing).
   Their license and base-model facts come straight from the Hub tags, so their base links have evidence level `hub-metadata`; they are recorded in the gold file with `verified_by = auto-hf-api`
   (source and check are the same API, so this is NOT an independent manual verification). Rejected candidates are logged in `Dataset/expanded_models_rejected.csv`.
Evidence is stored **per base link** (`ml:BaseLink`, `ml:baseLinkSource` = hub-metadata / card-text / unverified).
Rule R7 (`ml:primaryFamily`) gives every model exactly one family (single named family, else `Mixed`/`Other`), so Q05 counts add up to the number of models (312); `belongsToFamily` stays multi-valued for merged models.
Licenses: 27 models have no stated license (`other` / empty). They get the separate `ml:UnknownTier` (rank 0), not tier 2: an unknown license never counts as a restriction (R4a), a model with an unknown own license is flagged only by conditional / non-commercial ancestors, and rule R8 (`ml:unknownLicenseAncestor`) records models whose lineage contains a license that could not be confirmed. Q08 excludes such models; Q16 labels them `license not stated on one side`.
Known limits: 76% of models are `text-generation`; the rest cover 11 other tasks, but with only 3–12 models each; some roots fall outside the four families and get family `Other`;
`Code/prepare_from_hub.py` (converter for the librarian-bots dumps) is only mock-tested and was not used for the final data.
`Dataset/gold_qa_verified.csv` holds the 10 gold question/answer pairs used in Iteration 2; each answer was checked by hand against the Hub pages listed in the file (the earlier draft file was replaced by this verified one).

## Folders
| Folder | Content |
|---|---|
| Dataset | expanded_models.csv (312 models, used for the final build), curated_seed_models.csv (153-model seed), expanded_models_rejected.csv, license_normalization.csv, gold_set_to_verify.csv (Hub-verified; `make_gold_set.py` refuses to overwrite it), hub_check_review.csv, gold_qa_verified.csv (10 verified Q&A pairs), gold_checks.csv (Iteration 2 key-fact checks) |
| Ontology | modellineage_ontology.ttl (T-Box, 17 classes / 20 object / 10 datatype properties), shapes.ttl (SHACL) |
| RDF_Knowledge_Graph | generated by `build_kg.py`: kg_stored.ttl, kg_inferred.ttl, kg_full.ttl, kg.trig, stats.json |
| SPARQL_Queries | Q01–Q17 (Q12a/b/c; Q17 = data-quality extra), rules/ (R4a, R4b, R4c, R5 CONSTRUCT rules) |
| Results | generated: query_results.md, one CSV per query, inference_examples.md, shacl_validation.txt, expected_rows_from_csv.txt |
| Visualization | generated figures (regenerated for 312 models) + GraphDB / Protégé screenshots (see note below) |
| Report | AI3001_Iteration1_report.docx, CQ_to_KG_mapping.csv (15 CQs) |
| Code | build_kg.py, kg_common.py, expected_stats.py, expected_results.py, fetch_hub_expand.py, test_fetch_expand.py, prepare_from_hub.py, test_prepare.py, run_queries.py, inference_examples.py, validate_shacl.py, make_figures.py, make_seed_csv.py, make_gold_set.py, verify_against_hub.py, test_cycle_shape.py |

## Reproduce
Final (312-model) build — Windows `cmd`:

    set "KG_DATASET=Dataset/expanded_models.csv"
    powershell -ExecutionPolicy Bypass -File run_all.ps1

Linux/macOS: `KG_DATASET=Dataset/expanded_models.csv ./run_all.sh`. Without `KG_DATASET` the pipeline rebuilds the original 153-model seed.
To re-fetch from the Hub (needs internet; optional `HF_TOKEN`): `python Code/fetch_hub_expand.py --target 260` (appends to the gold file, run it once).

Expected result of the final build (from the independent calculator; `stats.json` must match):
312 models, 52 roots (foundation models), 260 derived models, 368 ancestor pairs, max generation 4, 60 restricted models (99 restriction pairs);
2,888 inferred + 7,180 stored instance triples; ontology 250 triples → **total 10,318**. Base-link evidence: 273 hub-metadata, 29 card-text, 12 unverified (314 links).
`validate_shacl.py` prints "SHACL conforms: True" (also written to `Results/shacl_validation.txt`); `test_cycle_shape.py` shows that a lineage cycle is rejected;
`inference_examples.py` prints "ok - 6 inference examples verified"; `run_queries.py` prints 19 query lines.
Expected row counts: Q01 2, Q02 2, Q03 2, Q04 3, Q05 15, Q06 36, Q07 19, Q08 32, Q09 47, Q10 13, Q11 19, Q12a 1, Q12b 1, Q12c 2, Q13 1, Q14 75, Q15 100, Q16 131, Q17 26
(`Results/expected_rows_from_csv.txt`).

## Note on screenshots and the report
The GraphDB screenshots in `Visualization/screenshot_gdb_*` and the numbers in the report were taken on the **first 153-model build (4,151 triples)** and have not been retaken.
The README and the generated Results/Visualization figures describe the 312-model build (10,318 triples). The Protégé screenshots remain valid (the ontology did not change).

## Protégé
1. Ontology only: open `Ontology/modellineage_ontology.ttl` → Reasoner → HermiT → Start (should stay consistent).
2. Ontology + data: do NOT open `kg_stored.ttl` alone (unknown properties become annotations). Build one file:
   `python3 -c "from rdflib import Graph; g=Graph(); g.parse('Ontology/modellineage_ontology.ttl'); g.parse('RDF_Knowledge_Graph/kg_stored.ttl'); g.serialize('demo_tbox_plus_stored.ttl', format='turtle')"`
   then HermiT → Entities → Individuals → a model with "Show Inferences" ticked. Do not save changes to the submission ontology.

## GraphDB
1. Create repository, ruleset **OWL2-RL**. 2. Import `RDF_Knowledge_Graph/kg.trig`. 3. Visual graph from `model:deepseek-ai__DeepSeek-R1-Distill-Llama-70B`.
4. Sanity check: `SELECT (COUNT(*) AS ?n) FROM <http://www.ontotext.com/explicit> WHERE {?s ?p ?o}` must equal `total_triples` in stats.json (10,318 for the final build).
5. Live-inference demo: second OWL2-RL repository with only the ontology + `kg_stored.ttl` (7,430 explicit triples); ask
   `model:TheBloke__CodeLlama-7B-Instruct-GGUF ml:descendsFrom ?x` (3 ancestors, never stored); R4a gives 99 restriction pairs. OWL2-RL infers lineage, family, indirect training
   data and DerivedModel; rules R4a/R4b/R4c/R5/R7/R8 and `generation` are SPARQL/code rules that exist only in `kg_inferred.ttl` (materialised snapshot: rerun `build_kg.py` after changing data).

## Iteration 2 - QA fixes (patch notes)
- **License-tier filter:** "descendants with a non-commercial license" now filters M03 by declared (or, with "effective/ancestor/ultimately", effective) tier.
- **PARTIAL ANSWER warnings:** if a constraint in the question (tier, task, language) is not applied by any module, the answer and UI say so instead of silently ignoring it.
- **Two-model relation check (`relation`):** "Is A derived from B?" runs ASK queries over stored and inferred triples, both directions; a negative result means "no record", not "no relationship".
- **Focused plans:** license/lineage questions no longer pull in an unrelated profile block.
- **Tier-2 text-to-SPARQL fallback (`kgqa/qa/text2sparql.py`):** when no template matches and an LLM is configured, the LLM writes a SELECT/ASK query; it is validated (read-only, no SERVICE, forced LIMIT), executed on the KG, and only the returned rows are used. Answers are marked `tier 2` with a warning. Tests: `tests/test_qa_fixes.py`.
