# SPARQL query results (executed on kg_full.ttl = ontology + stored + inferred)


## Q01_descendants_by_task

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ1  Which models derive (directly or via intermediates) from Mistral-7B-v0.1 and are designed for a task other than text generation (e.g. embeddings)?
# Techniques: property path (derivedFrom+), FILTER on task, multi-hop traversal over STORED links only. (Task filter now discriminates: the old
# text-generation filter kept ~90% of all models.) A derived model always has a relation class (build_kg defaults to FineTunedModel).
SELECT ?modelId ?task ?relation ?license WHERE {
  ?m ml:derivedFrom+ model:mistralai__Mistral-7B-v0.1 ;
     ml:modelId ?modelId ; ml:supportsTask ?t ;
     ml:hasLicense/ml:licenseId ?license ; a ?rc .
  ?t rdfs:label ?task .
  FILTER (?t != task:text-generation)
  FILTER (?rc IN (ml:FineTunedModel, ml:QuantizedModel, ml:AdapterModel, ml:MergedModel))
  BIND (STRAFTER(STR(?rc), "#") AS ?relation)
} ORDER BY ?modelId
```

**2 row(s)**

| modelId | task | relation | license |
|---|---|---|---|
| Salesforce/SFR-Embedding-Mistral | feature-extraction | FineTunedModel | cc-by-nc-4.0 |
| intfloat/e5-mistral-7b-instruct | feature-extraction | FineTunedModel | mit |

## Q02_commercial_use_advisory

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ2  Which license applies to DeepSeek-R1-Distill-Llama-70B and is commercial use potentially restricted by an ancestor license? Which ancestor is the ROOT CAUSE?
# Techniques: inference-dependent (rules R4a, R4b, R4c), multi-hop, OPTIONAL. ?role separates the root-cause ancestor from pass-through ancestors
# (a pass-through ancestor, e.g. Llama-3.3-70B-Instruct, only inherits the terms of the root cause Llama-3.1-70B).
SELECT ?modelId ?declaredLicense ?effectiveTier ?ancestorId ?ancestorLicense ?ancestorCommercialUse ?role WHERE {
  VALUES ?m { model:deepseek-ai__DeepSeek-R1-Distill-Llama-70B }
  ?m ml:modelId ?modelId ; ml:hasLicense/ml:licenseId ?declaredLicense ; ml:effectiveTier/rdfs:label ?effectiveTier .
  OPTIONAL { ?m ml:potentiallyRestrictedBy ?a . ?a ml:modelId ?ancestorId ; ml:hasLicense ?al .
             ?al ml:licenseId ?ancestorLicense ; ml:commercialUse ?ancestorCommercialUse .
             BIND (IF(EXISTS { ?m ml:primaryRestriction ?a }, "root cause", "pass-through") AS ?role) }
} ORDER BY ?ancestorId
```

**2 row(s)**

| modelId | declaredLicense | effectiveTier | ancestorId | ancestorLicense | ancestorCommercialUse | role |
|---|---|---|---|---|---|---|
| deepseek-ai/DeepSeek-R1-Distill-Llama-70B | mit | Conditional / community-custom (tier 2) | meta-llama/Llama-3.1-70B | llama3.1 | conditional (acceptable use policy; special terms above 700M MAU) | root cause |
| deepseek-ai/DeepSeek-R1-Distill-Llama-70B | mit | Conditional / community-custom (tier 2) | meta-llama/Llama-3.3-70B-Instruct | llama3.3 | conditional (acceptable use policy; special terms above 700M MAU) | pass-through |

## Q03_dataset_family_language

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ3  Which models were trained on ultrachat_200k, belong to the Mistral family and support English?
# Techniques: basic graph pattern + inferred belongsToFamily (property chain) -- inference-dependent
SELECT ?modelId ?license WHERE {
  ?m ml:trainedOn dataset:HuggingFaceH4__ultrachat_200k ;
     ml:belongsToFamily family:Mistral ; ml:supportsLanguage lang:en ;
     ml:modelId ?modelId ; ml:hasLicense/ml:licenseId ?license .
} ORDER BY ?modelId
```

**2 row(s)**

| modelId | license |
|---|---|
| HuggingFaceH4/mistral-7b-sft-beta | mit |
| HuggingFaceH4/zephyr-7b-beta | mit |

## Q04_full_lineage

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ4  What is the full lineage (all ancestors) of TheBloke/CodeLlama-7B-Instruct-GGUF, oldest first?
# Techniques: multi-hop via inferred transitive descendsFrom, ordering by inferred generation
SELECT ?ancestorId ?generation ?license WHERE {
  model:TheBloke__CodeLlama-7B-Instruct-GGUF ml:descendsFrom ?a .
  ?a ml:modelId ?ancestorId ; ml:generation ?generation ; ml:hasLicense/ml:licenseId ?license .
} ORDER BY ?generation
```

**3 row(s)**

| ancestorId | generation | license |
|---|---|---|
| meta-llama/Llama-2-7b-hf | 0 | llama2 |
| codellama/CodeLlama-7b-hf | 1 | llama2 |
| codellama/CodeLlama-7b-Instruct-hf | 2 | llama2 |

## Q05_family_tier_counts

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ5  How many models of each family fall into each effective license tier?
# Techniques: aggregation (COUNT, GROUP BY) over inferred primaryFamily (rule R7: exactly one family per model, so the counts add up to the number of models) and effectiveTier
SELECT ?family ?effectiveTier (COUNT(?m) AS ?models) WHERE {
  ?m ml:primaryFamily/rdfs:label ?family ; ml:effectiveTier/rdfs:label ?effectiveTier .
} GROUP BY ?family ?effectiveTier ORDER BY ?family ?effectiveTier
```

**15 row(s)**

| family | effectiveTier | models |
|---|---|---|
| Gemma | Conditional / community-custom (tier 2) | 32 |
| Llama | Conditional / community-custom (tier 2) | 175 |
| Llama | Non-commercial (tier 3) | 5 |
| Llama | Permissive (tier 1) | 1 |
| Llama | Unknown (license not stated) | 3 |
| Mistral | Conditional / community-custom (tier 2) | 1 |
| Mistral | Non-commercial (tier 3) | 1 |
| Mistral | Permissive (tier 1) | 25 |
| Other | Conditional / community-custom (tier 2) | 1 |
| Other | Non-commercial (tier 3) | 1 |
| Other | Permissive (tier 1) | 2 |
| Other | Unknown (license not stated) | 2 |
| Qwen | Conditional / community-custom (tier 2) | 4 |
| Qwen | Non-commercial (tier 3) | 3 |
| Qwen | Permissive (tier 1) | 56 |

## Q06_license_conflicts

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ6  Which models declare a more permissive license (MIT / Apache-2.0) than an ancestor, and which ancestor is the root cause?
# Techniques: inference-dependent (rules R4a + R4c), FILTER, multi-hop. One row per root-cause ancestor (pass-through ancestors are not repeated).
SELECT ?modelId ?declared ?ancestorId ?ancestorLicense WHERE {
  ?m ml:primaryRestriction ?a ; ml:modelId ?modelId ; ml:hasLicense/ml:licenseId ?declared .
  ?a ml:modelId ?ancestorId ; ml:hasLicense/ml:licenseId ?ancestorLicense .
  FILTER (?declared IN ("mit","apache-2.0"))
} ORDER BY ?modelId ?ancestorId
```

**36 row(s)**

| modelId | declared | ancestorId | ancestorLicense |
|---|---|---|---|
| 3adel25/Llama-3.1-8B-Customer-service-question-and-answer | apache-2.0 | meta-llama/Llama-3.1-8B | llama3.1 |
| AjayMukundS/Llama-2-7b-LTS-finetuned-v3 | mit | meta-llama/Llama-2-7b-hf | llama2 |
| BAAI/bge-reranker-v2-gemma | apache-2.0 | google/gemma-2b | gemma |
| BidirLM/BidirLM-1B-Base | apache-2.0 | google/gemma-3-1b-pt | gemma |
| BramVanroy/llama2-13b-ft-mc4_nl_cleaned_tiny | apache-2.0 | meta-llama/Llama-2-13b-hf | llama2 |
| LM-Lexicon/LM-Lexicon-8B-Dense-3D-EX | mit | meta-llama/Meta-Llama-3-8B | llama3 |
| McGill-NLP/LLM2Vec-Gen-Llama31-8B | mit | meta-llama/Llama-3.1-8B | llama3.1 |
| McGill-NLP/LLM2Vec-Gen-Llama32-1B | mit | meta-llama/Llama-3.2-1B | llama3.2 |
| McGill-NLP/LLM2Vec-Gen-Llama32-3B | mit | meta-llama/Llama-3.2-3B | llama3.2 |
| NiuTrans/LaMaTE | mit | meta-llama/Meta-Llama-3-8B | llama3 |
| NousResearch/Nous-Hermes-Llama2-13b | mit | meta-llama/Llama-2-13b-hf | llama2 |
| NousResearch/Nous-Hermes-llama-2-7b | mit | meta-llama/Llama-2-7b-hf | llama2 |
| OpenGVLab/InternVL-Chat-V1-1 | mit | meta-llama/Llama-2-13b-hf | llama2 |
| PolynomeAI/Llama-3.1-8B-kkru | apache-2.0 | meta-llama/Llama-3.1-8B | llama3.1 |
| Youliang/llama3-70b-lora-derta | apache-2.0 | meta-llama/Meta-Llama-3-70B | llama3 |
| abdoelsayed/llama2-13b-rankllama-teacher | mit | meta-llama/Llama-2-13b-hf | llama2 |
| aorogat/question-to-tagged-question-llama3-lora | apache-2.0 | meta-llama/Meta-Llama-3-8B | llama3 |
| damerajee/Llamoe-test | apache-2.0 | meta-llama/Llama-2-7b-hf | llama2 |
| damerajee/Llamoe-test | apache-2.0 | syzymon/long_llama_code_7b_instruct | llama2 |
| deepseek-ai/DeepSeek-R1-Distill-Llama-70B | mit | meta-llama/Llama-3.1-70B | llama3.1 |
| deepseek-ai/DeepSeek-R1-Distill-Llama-8B | mit | meta-llama/Llama-3.1-8B | llama3.1 |
| dhirajpatra/Llama-3.1-1B-Instruct-Mental-Health-Classification | mit | meta-llama/Llama-3.2-1B | llama3.2 |
| ericflo/Llama-3.1-8B-ContinuedTraining | apache-2.0 | meta-llama/Llama-3.1-8B | llama3.1 |
| ernlavr/Llama-2-7b-hf-IDMGSP | mit | meta-llama/Llama-2-7b-hf | llama2 |
| gasolsun/DynamicRAG-7B | apache-2.0 | meta-llama/Llama-2-7b-hf | llama2 |

_(first 25 of 36 rows shown; full result in Results/Q06_license_conflicts.csv)_

## Q07_busiest_roots

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ7  Which foundation models have the most descendants (at least 4)?
# Techniques: aggregation with HAVING; uses inferred FoundationModel (R5) and descendsFrom (transitive)
SELECT ?rootId ?family (COUNT(DISTINCT ?d) AS ?descendants) WHERE {
  ?d ml:descendsFrom ?root .
  ?root a ml:FoundationModel ; ml:modelId ?rootId ; ml:belongsToFamily/rdfs:label ?family .
} GROUP BY ?rootId ?family HAVING (COUNT(DISTINCT ?d) >= 4) ORDER BY DESC(?descendants) ?rootId
```

**19 row(s)**

| rootId | family | descendants |
|---|---|---|
| meta-llama/Llama-2-7b-hf | Llama | 32 |
| meta-llama/Meta-Llama-3-8B | Llama | 29 |
| meta-llama/Llama-3.1-8B | Llama | 23 |
| meta-llama/Llama-3.1-70B | Llama | 22 |
| meta-llama/Llama-2-13b-hf | Llama | 19 |
| meta-llama/Meta-Llama-3-70B | Llama | 17 |
| meta-llama/Llama-2-70b-hf | Llama | 14 |
| mistralai/Mistral-7B-v0.1 | Mistral | 14 |
| Qwen/Qwen2.5-7B | Qwen | 11 |
| Qwen/Qwen2.5-1.5B | Qwen | 7 |
| meta-llama/Llama-3.2-1B | Llama | 7 |
| Qwen/Qwen2.5-32B | Qwen | 6 |
| Qwen/Qwen2.5-0.5B | Qwen | 5 |
| Qwen/Qwen2.5-14B | Qwen | 5 |
| Qwen/Qwen3-0.6B-Base | Qwen | 4 |
| google/gemma-2-9b | Gemma | 4 |
| google/gemma-3-4b-pt | Gemma | 4 |
| google/gemma-7b | Gemma | 4 |
| meta-llama/Llama-3.2-3B | Llama | 4 |

## Q08_permissive_qwen_derivatives

```sparql
# CQ8  Which derived Qwen-family text-generation models are permissive all the way up their lineage (effective tier 1, every license stated)?
# Techniques: FILTER on inferred generation; inferred belongsToFamily (property chain) and effectiveTier (rule R4b); sequence path.
SELECT ?modelId ?license ?generation WHERE {
  ?m ml:belongsToFamily family:Qwen ;
     ml:effectiveTier ml:PermissiveTier ;
     ml:generation ?generation ;
     ml:supportsTask task:text-generation ;
     ml:modelId ?modelId ;
     ml:hasLicense/ml:licenseId ?license .
  FILTER (?generation >= 1)
  FILTER NOT EXISTS { ?m ml:hasLicense/ml:hasTier ml:UnknownTier }      # permissive means stated permissive licenses, not a missing license
  FILTER NOT EXISTS { ?m ml:unknownLicenseAncestor ?u }                 # (rule R8)
} ORDER BY ?generation ?modelId
```

**32 row(s)**

| modelId | license | generation |
|---|---|---|
| Qwen/QwQ-32B | apache-2.0 | 1 |
| Qwen/Qwen2-7B-Instruct | apache-2.0 | 1 |
| Qwen/Qwen2.5-0.5B-Instruct | apache-2.0 | 1 |
| Qwen/Qwen2.5-1.5B-Instruct | apache-2.0 | 1 |
| Qwen/Qwen2.5-14B-Instruct | apache-2.0 | 1 |
| Qwen/Qwen2.5-32B-Instruct | apache-2.0 | 1 |
| Qwen/Qwen2.5-7B-Instruct | apache-2.0 | 1 |
| Qwen/Qwen2.5-Coder-1.5B | apache-2.0 | 1 |
| Qwen/Qwen2.5-Coder-14B | apache-2.0 | 1 |
| Qwen/Qwen2.5-Coder-32B | apache-2.0 | 1 |
| Qwen/Qwen2.5-Coder-7B | apache-2.0 | 1 |
| Qwen/Qwen2.5-Math-1.5B | apache-2.0 | 1 |
| Qwen/Qwen2.5-Math-7B | apache-2.0 | 1 |
| Qwen/Qwen3-0.6B | apache-2.0 | 1 |
| Qwen/Qwen3-14B | apache-2.0 | 1 |
| Qwen/Qwen3-4B | apache-2.0 | 1 |
| Qwen/Qwen3-8B | apache-2.0 | 1 |
| deepseek-ai/DeepSeek-R1-Distill-Qwen-14B | mit | 1 |
| deepseek-ai/DeepSeek-R1-Distill-Qwen-32B | mit | 1 |
| Qwen/Qwen2.5-7B-Instruct-AWQ | apache-2.0 | 2 |
| Qwen/Qwen2.5-7B-Instruct-GGUF | apache-2.0 | 2 |
| Qwen/Qwen2.5-Coder-1.5B-Instruct | apache-2.0 | 2 |
| Qwen/Qwen2.5-Coder-14B-Instruct | apache-2.0 | 2 |
| Qwen/Qwen2.5-Coder-32B-Instruct | apache-2.0 | 2 |
| Qwen/Qwen2.5-Coder-7B-Instruct | apache-2.0 | 2 |

_(first 25 of 32 rows shown; full result in Results/Q08_permissive_qwen_derivatives.csv)_

## Q09_non_chat_tasks

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ9  Which models are vision-language, embedding, ranking, classification or sentence-similarity models, with family and license?
# Techniques: UNION of task patterns
SELECT ?modelId ?task ?family ?license WHERE {
  { ?m ml:supportsTask task:image-text-to-text } UNION { ?m ml:supportsTask task:feature-extraction } UNION { ?m ml:supportsTask task:text-ranking } UNION { ?m ml:supportsTask task:sentence-similarity } UNION { ?m ml:supportsTask task:text-classification }
  ?m ml:supportsTask/rdfs:label ?task ; ml:modelId ?modelId ; ml:belongsToFamily/rdfs:label ?family ; ml:hasLicense/ml:licenseId ?license .
} ORDER BY ?task ?modelId
```

**47 row(s)**

| modelId | task | family | license |
|---|---|---|---|
| BAAI/bge-multilingual-gemma2 | feature-extraction | Gemma | gemma |
| Qwen/Qwen3-Embedding-0.6B | feature-extraction | Qwen | apache-2.0 |
| Qwen/Qwen3-Embedding-4B | feature-extraction | Qwen | apache-2.0 |
| Qwen/Qwen3-Embedding-8B | feature-extraction | Qwen | apache-2.0 |
| Salesforce/SFR-Embedding-Mistral | feature-extraction | Mistral | cc-by-nc-4.0 |
| anon-9421/smb-structure-llama3-8b-curriculum | feature-extraction | Llama | cc-by-nc-4.0 |
| anon-9421/smb-structure-llama3-8b-multi-objective | feature-extraction | Llama | cc-by-nc-4.0 |
| hanhainebula/llama3_1-8b-ft-msmarco | feature-extraction | Llama | cc-by-nc-4.0 |
| intfloat/e5-mistral-7b-instruct | feature-extraction | Mistral | mit |
| leochen085/SLIP-Llama | feature-extraction | Llama | llama3.2 |
| reasonir/ReasonIR-8B | feature-extraction | Llama | cc-by-nc-4.0 |
| sorenmulli/dano-llama-7b-0.1 | feature-extraction | Llama | llama2 |
| OpenGVLab/InternVL-Chat-V1-1 | image-text-to-text | Llama | mit |
| OpenGVLab/InternVL-Chat-V1-1 | image-text-to-text | Other | mit |
| ggml-org/gemma-3-4b-it-GGUF | image-text-to-text | Gemma | gemma |
| google/gemma-3-12b-it | image-text-to-text | Gemma | gemma |
| google/gemma-3-12b-pt | image-text-to-text | Gemma | gemma |
| google/gemma-3-27b-it | image-text-to-text | Gemma | gemma |
| google/gemma-3-27b-pt | image-text-to-text | Gemma | gemma |
| google/gemma-3-4b-it | image-text-to-text | Gemma | gemma |
| google/gemma-3-4b-pt | image-text-to-text | Gemma | gemma |
| google/medgemma-4b-it | image-text-to-text | Gemma | hai-def |
| google/medgemma-4b-pt | image-text-to-text | Gemma | hai-def |
| llava-hf/llava-1.5-7b-hf | image-text-to-text | Llama | llama2 |
| meta-llama/Llama-3.2-11B-Vision | image-text-to-text | Llama | llama3.2 |

_(first 25 of 47 rows shown; full result in Results/Q09_non_chat_tasks.csv)_

## Q10_relatives_same_root

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ10  Which models share a root ancestor with zephyr-7b-beta, and how far down are they?
# Techniques: multi-hop up-then-down traversal (descendsFrom twice), FILTER, ordering by generation
SELECT ?relativeId ?generation ?license WHERE {
  model:HuggingFaceH4__zephyr-7b-beta ml:descendsFrom ?root .
  ?root a ml:FoundationModel .
  ?r ml:descendsFrom ?root ; ml:modelId ?relativeId ; ml:generation ?generation ; ml:hasLicense/ml:licenseId ?license .
  FILTER (?r != model:HuggingFaceH4__zephyr-7b-beta)
} ORDER BY ?generation ?relativeId
```

**13 row(s)**

| relativeId | generation | license |
|---|---|---|
| HuggingFaceH4/mistral-7b-sft-beta | 1 | mit |
| HuggingFaceH4/zephyr-7b-alpha | 1 | mit |
| Intel/neural-chat-7b-v3-1 | 1 | apache-2.0 |
| NousResearch/Nous-Hermes-2-Mistral-7B-DPO | 1 | apache-2.0 |
| Open-Orca/Mistral-7B-OpenOrca | 1 | apache-2.0 |
| intfloat/e5-mistral-7b-instruct | 1 | mit |
| mistralai/Mathstral-7B-v0.1 | 1 | apache-2.0 |
| mistralai/Mistral-7B-Instruct-v0.1 | 1 | apache-2.0 |
| openchat/openchat-3.5-0106 | 1 | apache-2.0 |
| teknium/OpenHermes-2.5-Mistral-7B | 1 | apache-2.0 |
| Salesforce/SFR-Embedding-Mistral | 2 | cc-by-nc-4.0 |
| TheBloke/Mistral-7B-Instruct-v0.1-GGUF | 2 | apache-2.0 |
| TheBloke/zephyr-7B-beta-GGUF | 2 | mit |

## Q11_generation_profile

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ11  How deep are the lineage chains in each family (models per generation)?
# Techniques: aggregation, GROUP BY on an inferred datatype property (generation)
SELECT ?family ?generation (COUNT(?m) AS ?models) WHERE {
  ?m ml:belongsToFamily/rdfs:label ?family ; ml:generation ?generation .
} GROUP BY ?family ?generation ORDER BY ?family ?generation
```

**19 row(s)**

| family | generation | models |
|---|---|---|
| Gemma | 0 | 9 |
| Gemma | 1 | 19 |
| Gemma | 2 | 4 |
| Llama | 0 | 19 |
| Llama | 1 | 133 |
| Llama | 2 | 23 |
| Llama | 3 | 7 |
| Llama | 4 | 2 |
| Mistral | 0 | 6 |
| Mistral | 1 | 18 |
| Mistral | 2 | 3 |
| Other | 0 | 5 |
| Other | 1 | 4 |
| Other | 2 | 1 |
| Other | 4 | 2 |
| Qwen | 0 | 13 |
| Qwen | 1 | 37 |
| Qwen | 2 | 12 |
| Qwen | 3 | 1 |

## Q12a_hallucination_check

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ12  Is meta-llama/Llama-3-70B-Super-Instruct a model in the KG?   (closed-world over the KG ONLY)
# false means "not in this KG" -- it is NOT proof that the model does not exist on the Hub (the KG holds a curated subset). See Q12c.
ASK { ?m ml:modelId "meta-llama/Llama-3-70B-Super-Instruct" }
```

**Result: False**


## Q12b_existence_control

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ12 control: a real model that IS in the KG must return true (shows that a false answer in Q12a is meaningful for the KG).
ASK { ?m ml:modelId "meta-llama/Llama-3.1-8B" }
```

**Result: True**


## Q12c_kg_coverage_status

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ12  Three-way answer for the advisor: a model that is not in the KG is reported as "not in KG (unknown)", never as "does not exist" and never invented.
SELECT ?modelId ?status WHERE {
  VALUES ?modelId { "meta-llama/Llama-3-70B-Super-Instruct" "meta-llama/Llama-3.1-8B" }
  BIND (IF(EXISTS { ?m ml:modelId ?modelId }, "in KG", "not in KG (unknown; check the Hub, do not guess)") AS ?status)
} ORDER BY ?modelId
```

**2 row(s)**

| modelId | status |
|---|---|
| meta-llama/Llama-3-70B-Super-Instruct | not in KG (unknown; check the Hub, do not guess) |
| meta-llama/Llama-3.1-8B | in KG |

## Q13_root_ancestor

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ13  What foundation model is DeepSeek-R1-Distill-Qwen-7B ultimately built from, and what family/license is that root?
# Techniques: multi-hop; combines inferred descendsFrom with inferred FoundationModel
SELECT ?rootId ?family ?rootLicense ?commercialUse WHERE {
  model:deepseek-ai__DeepSeek-R1-Distill-Qwen-7B ml:descendsFrom ?root .
  ?root a ml:FoundationModel ; ml:modelId ?rootId ; ml:belongsToFamily/rdfs:label ?family ; ml:hasLicense ?l .
  ?l ml:licenseId ?rootLicense ; ml:commercialUse ?commercialUse .
}
```

**1 row(s)**

| rootId | family | rootLicense | commercialUse |
|---|---|---|---|
| Qwen/Qwen2.5-7B | Qwen | apache-2.0 | allowed |

## Q14_indirect_training_data

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ14  Which models were never listed as trained on a dataset themselves but inherit it from an ancestor?
# Techniques: inference-dependent (property chain descendsFrom o trainedOn), FILTER NOT EXISTS
SELECT ?modelId ?datasetId ?viaAncestor WHERE {
  ?m ml:indirectlyTrainedOn ?d ; ml:modelId ?modelId .
  ?d rdfs:label ?datasetId .
  ?m ml:descendsFrom ?a . ?a ml:trainedOn ?d ; ml:modelId ?viaAncestor .
  FILTER NOT EXISTS { ?m ml:trainedOn ?d }
} ORDER BY ?modelId
```

**75 row(s)**

| modelId | datasetId | viaAncestor |
|---|---|---|
| Blackroot/Mirai-70B-1.0 | allenai/tulu-3-sft-mixture | allenai/Llama-3.1-Tulu-3-70B-SFT |
| Blackroot/Mirai-70B-1.0 | Setiaku/Stheno-3.4-Creative-2 | Sao10K/L3.1-70B-Euryale-v2.2 |
| Blackroot/Mirai-70B-1.0 | Setiaku/Stheno-v3.4-Instruct | Sao10K/L3.1-70B-Euryale-v2.2 |
| Blackroot/Mirai-70B-1.0 | allenai/RLVR-GSM-MATH-IF-Mixed-Constraints | allenai/Llama-3.1-Tulu-3-70B |
| Blackroot/Mirai-70B-1.0 | allenai/llama-3.1-tulu-3-70B-preference-mixture | allenai/Llama-3.1-Tulu-3-70B-DPO |
| Blackroot/Mirai-70B-1.0 | TsinghuaC3I/UltraMedical | TsinghuaC3I/Llama-3-70B-UltraMedical |
| Blackroot/Mirai-70B-1.0 | TsinghuaC3I/UltraMedical-Preference | TsinghuaC3I/Llama-3-70B-UltraMedical |
| Blackroot/Mirai-70B-2.1 | PKU-Alignment/ProgressGym-HistText | PKU-Alignment/ProgressGym-HistLlama3-70B-C013-pretrain-v0.1 |
| Blackroot/Mirai-70B-2.1 | Epiculous/SynthRP-Gens-v1.1-Filtered-n-Cleaned | EVA-UNIT-01/EVA-LLaMA-3.33-70B-v0.0 |
| Blackroot/Mirai-70B-2.1 | Epiculous/Synthstruct-Gens-v1.1-Filtered-n-Cleaned | EVA-UNIT-01/EVA-LLaMA-3.33-70B-v0.0 |
| Blackroot/Mirai-70B-2.1 | Gryphe/ChatGPT-4o-Writing-Prompts | EVA-UNIT-01/EVA-LLaMA-3.33-70B-v0.0 |
| Blackroot/Mirai-70B-2.1 | Gryphe/Sonnet3.5-Charcard-Roleplay | EVA-UNIT-01/EVA-LLaMA-3.33-70B-v0.0 |
| Blackroot/Mirai-70B-2.1 | Gryphe/Sonnet3.5-SlimOrcaDedupCleaned | EVA-UNIT-01/EVA-LLaMA-3.33-70B-v0.0 |
| Blackroot/Mirai-70B-2.1 | Nopm/Opus_WritingStruct | EVA-UNIT-01/EVA-LLaMA-3.33-70B-v0.0 |
| Blackroot/Mirai-70B-2.1 | allura-org/Celeste-1.x-data-mixture | EVA-UNIT-01/EVA-LLaMA-3.33-70B-v0.0 |
| Blackroot/Mirai-70B-2.1 | anthracite-org/kalo-opus-instruct-22k-no-refusal | EVA-UNIT-01/EVA-LLaMA-3.33-70B-v0.0 |
| Blackroot/Mirai-70B-2.1 | cognitivecomputations/dolphin-2.9.3 | EVA-UNIT-01/EVA-LLaMA-3.33-70B-v0.0 |
| Blackroot/Mirai-70B-2.1 | nothingiisreal/Reddit-Dirty-And-WritingPrompts | EVA-UNIT-01/EVA-LLaMA-3.33-70B-v0.0 |
| Blackroot/Mirai-70B-2.1 | TsinghuaC3I/UltraMedical | TsinghuaC3I/Llama-3-70B-UltraMedical |
| Blackroot/Mirai-70B-2.1 | TsinghuaC3I/UltraMedical-Preference | TsinghuaC3I/Llama-3-70B-UltraMedical |
| HuggingFaceH4/zephyr-7b-gemma-v0.1 | HuggingFaceH4/deita-10k-v0-sft | HuggingFaceH4/zephyr-7b-gemma-sft-v0.1 |
| OpenGVLab/InternVL-Chat-V1-1 | conceptual_captions | OpenGVLab/InternViT-6B-224px |
| OpenGVLab/InternVL-Chat-V1-1 | conceptual_captions | OpenGVLab/InternViT-6B-448px-V1-0 |
| OpenGVLab/InternVL-Chat-V1-1 | kakaobrain/coyo-700m | OpenGVLab/InternViT-6B-224px |
| OpenGVLab/InternVL-Chat-V1-1 | kakaobrain/coyo-700m | OpenGVLab/InternViT-6B-448px-V1-0 |

_(first 25 of 75 rows shown; full result in Results/Q14_indirect_training_data.csv)_

## Q15_restriction_evidence

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# CQ15  Which license-restriction conclusions rest on a direct base link that is NOT recorded in Hub metadata?
# Techniques: inference-dependent (R4a) joined with edge-level provenance (BaseLink evidence nodes), GROUP BY-free join, ORDER BY.
SELECT DISTINCT ?modelId ?directBaseId ?evidence WHERE {
  ?m ml:potentiallyRestrictedBy ?x ; ml:modelId ?modelId ; ml:hasBaseLink ?l .
  ?l ml:linkTarget ?p ; ml:baseLinkSource ?evidence .
  ?p ml:modelId ?directBaseId .
} ORDER BY ?evidence ?modelId
```

**100 row(s)**

| modelId | directBaseId | evidence |
|---|---|---|
| BAAI/bge-reranker-v2-gemma | google/gemma-2b | card-text |
| NousResearch/Nous-Hermes-Llama2-13b | meta-llama/Llama-2-13b-hf | card-text |
| NousResearch/Nous-Hermes-llama-2-7b | meta-llama/Llama-2-7b-hf | card-text |
| deepseek-ai/DeepSeek-R1-Distill-Llama-70B | meta-llama/Llama-3.3-70B-Instruct | card-text |
| deepseek-ai/DeepSeek-R1-Distill-Llama-8B | meta-llama/Llama-3.1-8B | card-text |
| 3adel25/Llama-3.1-8B-Customer-service-question-and-answer | meta-llama/Llama-3.1-8B | hub-metadata |
| AjayMukundS/Llama-2-7b-LTS-finetuned-v3 | meta-llama/Llama-2-7b-hf | hub-metadata |
| BidirLM/BidirLM-1B-Base | google/gemma-3-1b-pt | hub-metadata |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_5.0bpw | 152334H/miqu-1-70b-sf | hub-metadata |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_5.0bpw | meta-llama/Llama-2-70b-hf | hub-metadata |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_5.0bpw | sophosympatheia/Midnight-Rose-70B-v2.0.3 | hub-metadata |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_5.5bpw | 152334H/miqu-1-70b-sf | hub-metadata |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_5.5bpw | meta-llama/Llama-2-70b-hf | hub-metadata |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_5.5bpw | sophosympatheia/Midnight-Rose-70B-v2.0.3 | hub-metadata |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_6.0bpw | 152334H/miqu-1-70b-sf | hub-metadata |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_6.0bpw | meta-llama/Llama-2-70b-hf | hub-metadata |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_6.0bpw | sophosympatheia/Midnight-Rose-70B-v2.0.3 | hub-metadata |
| Blackroot/Mirai-70B-1.0 | Bllossom/llama-3-Korean-Bllossom-70B | hub-metadata |
| Blackroot/Mirai-70B-1.0 | PKU-Baichuan-MLSystemLab/Llama3-PBM-Nova-70B | hub-metadata |
| Blackroot/Mirai-70B-1.0 | Sao10K/L3.1-70B-Euryale-v2.2 | hub-metadata |
| Blackroot/Mirai-70B-1.0 | TsinghuaC3I/Llama-3-70B-UltraMedical | hub-metadata |
| Blackroot/Mirai-70B-1.0 | WhiteRabbitNeo/Llama-3.1-WhiteRabbitNeo-2-70B | hub-metadata |
| Blackroot/Mirai-70B-1.0 | allenai/Llama-3.1-Tulu-3-70B | hub-metadata |
| Blackroot/Mirai-70B-1.0 | hitachi-nlp/Llama-3.1-70B-FLDx2 | hub-metadata |
| Blackroot/Mirai-70B-1.0 | meta-llama/Meta-Llama-3-70B | hub-metadata |

_(first 25 of 100 rows shown; full result in Results/Q15_restriction_evidence.csv)_

## Q16_license_changes

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# Supporting query for CQ6 (not a separate CQ): every direct derivedFrom edge where the child's license differs from its parent's,
# with the direction of the tier change. Same-tier changes (e.g. Apache-2.0 -> MIT) are NOT flagged by rule R4a; this makes them visible.
SELECT ?modelId ?license ?parentId ?parentLicense ?change WHERE {
  ?m ml:derivedFrom ?p ; ml:modelId ?modelId ; ml:hasLicense ?l .
  ?p ml:modelId ?parentId ; ml:hasLicense ?pl .
  FILTER (?l != ?pl)
  ?l ml:licenseId ?license ; ml:hasTier/ml:tierRank ?r1 .
  ?pl ml:licenseId ?parentLicense ; ml:hasTier/ml:tierRank ?r2 .
  BIND (IF(?r1 = 0 || ?r2 = 0, "license not stated on one side", IF(?r1 > ?r2, "stricter than parent", IF(?r1 < ?r2, "more permissive than parent", "same tier"))) AS ?change)
} ORDER BY ?change ?modelId
```

**131 row(s)**

| modelId | license | parentId | parentLicense | change |
|---|---|---|---|---|
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_5.0bpw | unknown | meta-llama/Llama-2-70b-hf | llama2 | license not stated on one side |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_5.0bpw | unknown | sophosympatheia/Midnight-Rose-70B-v2.0.3 | llama2 | license not stated on one side |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_5.5bpw | unknown | meta-llama/Llama-2-70b-hf | llama2 | license not stated on one side |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_5.5bpw | unknown | sophosympatheia/Midnight-Rose-70B-v2.0.3 | llama2 | license not stated on one side |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_6.0bpw | unknown | meta-llama/Llama-2-70b-hf | llama2 | license not stated on one side |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_6.0bpw | unknown | sophosympatheia/Midnight-Rose-70B-v2.0.3 | llama2 | license not stated on one side |
| Blackroot/Mirai-70B-1.0 | unknown | meta-llama/Meta-Llama-3-70B | llama3 | license not stated on one side |
| Blackroot/Mirai-70B-1.0 | unknown | Bllossom/llama-3-Korean-Bllossom-70B | llama3 | license not stated on one side |
| Blackroot/Mirai-70B-1.0 | unknown | PKU-Baichuan-MLSystemLab/Llama3-PBM-Nova-70B | llama3 | license not stated on one side |
| Blackroot/Mirai-70B-1.0 | unknown | Sao10K/L3.1-70B-Euryale-v2.2 | cc-by-nc-4.0 | license not stated on one side |
| Blackroot/Mirai-70B-1.0 | unknown | TsinghuaC3I/Llama-3-70B-UltraMedical | llama3 | license not stated on one side |
| Blackroot/Mirai-70B-1.0 | unknown | WhiteRabbitNeo/Llama-3.1-WhiteRabbitNeo-2-70B | llama3.1 | license not stated on one side |
| Blackroot/Mirai-70B-1.0 | unknown | allenai/Llama-3.1-Tulu-3-70B | llama3.1 | license not stated on one side |
| Blackroot/Mirai-70B-1.0 | unknown | tokyotech-llm/Llama-3.1-Swallow-70B-v0.1 | llama3.1 | license not stated on one side |
| Blackroot/Mirai-70B-1.0 | unknown | yentinglin/Llama-3-Taiwan-70B-Instruct | llama3 | license not stated on one side |
| Blackroot/Mirai-70B-2.1 | unknown | meta-llama/Meta-Llama-3-70B | llama3 | license not stated on one side |
| Blackroot/Mirai-70B-2.1 | unknown | EVA-UNIT-01/EVA-LLaMA-3.33-70B-v0.0 | eva-llama3.3 | license not stated on one side |
| Blackroot/Mirai-70B-2.1 | unknown | Sao10K/L3.3-70B-Euryale-v2.3 | llama3 | license not stated on one side |
| Blackroot/Mirai-70B-2.1 | unknown | Bllossom/llama-3-Korean-Bllossom-70B | llama3 | license not stated on one side |
| Blackroot/Mirai-70B-2.1 | unknown | PKU-Baichuan-MLSystemLab/Llama3-PBM-Nova-70B | llama3 | license not stated on one side |
| Blackroot/Mirai-70B-2.1 | unknown | TsinghuaC3I/Llama-3-70B-UltraMedical | llama3 | license not stated on one side |
| Blackroot/Mirai-70B-2.1 | unknown | WhiteRabbitNeo/Llama-3.1-WhiteRabbitNeo-2-70B | llama3.1 | license not stated on one side |
| Blackroot/Mirai-70B-2.1 | unknown | tokyotech-llm/Llama-3.1-Swallow-70B-v0.1 | llama3.1 | license not stated on one side |
| Blackroot/Mirai-70B-2.1 | unknown | yentinglin/Llama-3-Taiwan-70B-Instruct | llama3 | license not stated on one side |
| Blackroot/Mirai-70B-2.1 | unknown | PKU-Alignment/ProgressGym-HistLlama3-70B-C013-pretrain-v0.1 | cc-by-4.0 | license not stated on one side |

_(first 25 of 131 rows shown; full result in Results/Q16_license_changes.csv)_

## Q17_data_quality_missing_language

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# Extra (data quality, not a competency question)
SELECT ?modelId WHERE {
  ?m ml:belongsToFamily family:Gemma ; ml:modelId ?modelId .
  OPTIONAL { ?m ml:supportsLanguage ?l }
  FILTER (!BOUND(?l))
} ORDER BY ?modelId
```

**26 row(s)**

| modelId |
|---|
| ggml-org/gemma-3-4b-it-GGUF |
| google/gemma-1.1-2b-it |
| google/gemma-1.1-7b-it |
| google/gemma-2-27b |
| google/gemma-2-27b-it |
| google/gemma-2-2b |
| google/gemma-2-2b-it |
| google/gemma-2-9b |
| google/gemma-2-9b-it |
| google/gemma-2b |
| google/gemma-2b-it |
| google/gemma-3-12b-it |
| google/gemma-3-12b-pt |
| google/gemma-3-1b-it |
| google/gemma-3-1b-pt |
| google/gemma-3-27b-it |
| google/gemma-3-27b-pt |
| google/gemma-3-4b-it |
| google/gemma-3-4b-pt |
| google/gemma-7b |
| google/gemma-7b-it |
| google/medgemma-4b-it |
| google/medgemma-4b-pt |
| google/shieldgemma-27b |
| google/shieldgemma-2b |

_(first 25 of 26 rows shown; full result in Results/Q17_data_quality_missing_language.csv)_
