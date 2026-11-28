# Iteration 2 SPARQL results


## Q18_multihop_restricted_inherited_data

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# Iteration 2 / multi-hop: models at least two hops below a root that (a) inherit training data from an ancestor and (b) are potentially restricted
# by a root-cause ancestor.  Combines inferred descendsFrom, indirectlyTrainedOn (property chain), primaryRestriction (rules R4a + R4c) and generation.
SELECT ?modelId ?generation ?inheritedDataset ?rootCause ?restrictionLicense WHERE {
  ?m ml:generation ?generation ; ml:modelId ?modelId ;
     ml:indirectlyTrainedOn/rdfs:label ?inheritedDataset ;
     ml:primaryRestriction ?rc .
  ?rc ml:modelId ?rootCause ; ml:hasLicense/ml:licenseId ?restrictionLicense .
  FILTER (?generation >= 2)
} ORDER BY DESC(?generation) ?modelId ?rootCause ?inheritedDataset ?restrictionLicense LIMIT 40
```

**40 row(s)**

| modelId | generation | inheritedDataset | rootCause | restrictionLicense |
|---|---|---|---|---|
| Blackroot/Mirai-70B-1.0 | 4 | Setiaku/Stheno-3.4-Creative-2 | PKU-Baichuan-MLSystemLab/Llama3-PBM-Nova-70B | llama3 |
| Blackroot/Mirai-70B-1.0 | 4 | Setiaku/Stheno-v3.4-Instruct | PKU-Baichuan-MLSystemLab/Llama3-PBM-Nova-70B | llama3 |
| Blackroot/Mirai-70B-1.0 | 4 | TsinghuaC3I/UltraMedical | PKU-Baichuan-MLSystemLab/Llama3-PBM-Nova-70B | llama3 |
| Blackroot/Mirai-70B-1.0 | 4 | TsinghuaC3I/UltraMedical-Preference | PKU-Baichuan-MLSystemLab/Llama3-PBM-Nova-70B | llama3 |
| Blackroot/Mirai-70B-1.0 | 4 | allenai/RLVR-GSM-MATH-IF-Mixed-Constraints | PKU-Baichuan-MLSystemLab/Llama3-PBM-Nova-70B | llama3 |
| Blackroot/Mirai-70B-1.0 | 4 | allenai/llama-3.1-tulu-3-70B-preference-mixture | PKU-Baichuan-MLSystemLab/Llama3-PBM-Nova-70B | llama3 |
| Blackroot/Mirai-70B-1.0 | 4 | allenai/tulu-3-sft-mixture | PKU-Baichuan-MLSystemLab/Llama3-PBM-Nova-70B | llama3 |
| Blackroot/Mirai-70B-1.0 | 4 | Setiaku/Stheno-3.4-Creative-2 | Sao10K/L3.1-70B-Euryale-v2.2 | cc-by-nc-4.0 |
| Blackroot/Mirai-70B-1.0 | 4 | Setiaku/Stheno-v3.4-Instruct | Sao10K/L3.1-70B-Euryale-v2.2 | cc-by-nc-4.0 |
| Blackroot/Mirai-70B-1.0 | 4 | TsinghuaC3I/UltraMedical | Sao10K/L3.1-70B-Euryale-v2.2 | cc-by-nc-4.0 |
| Blackroot/Mirai-70B-1.0 | 4 | TsinghuaC3I/UltraMedical-Preference | Sao10K/L3.1-70B-Euryale-v2.2 | cc-by-nc-4.0 |
| Blackroot/Mirai-70B-1.0 | 4 | allenai/RLVR-GSM-MATH-IF-Mixed-Constraints | Sao10K/L3.1-70B-Euryale-v2.2 | cc-by-nc-4.0 |
| Blackroot/Mirai-70B-1.0 | 4 | allenai/llama-3.1-tulu-3-70B-preference-mixture | Sao10K/L3.1-70B-Euryale-v2.2 | cc-by-nc-4.0 |
| Blackroot/Mirai-70B-1.0 | 4 | allenai/tulu-3-sft-mixture | Sao10K/L3.1-70B-Euryale-v2.2 | cc-by-nc-4.0 |
| Blackroot/Mirai-70B-1.0 | 4 | Setiaku/Stheno-3.4-Creative-2 | meta-llama/Llama-3.1-70B | llama3.1 |

## Q19_three_hop_explicit_chain

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# Iteration 2 / multi-hop over EXPLICIT edges only: a 3-hop derivedFrom property path (no reasoner needed) and the license at each end.
SELECT ?childId ?rootId ?childLicense ?rootLicense WHERE {
  ?c ml:derivedFrom/ml:derivedFrom/ml:derivedFrom ?r .
  ?c ml:modelId ?childId ; ml:hasLicense/ml:licenseId ?childLicense .
  ?r ml:modelId ?rootId ; ml:hasLicense/ml:licenseId ?rootLicense .
} ORDER BY ?rootId ?childId
```

**16 row(s)**

| childId | rootId | childLicense | rootLicense |
|---|---|---|---|
| Qwen/Qwen2.5-Coder-7B-Instruct-GGUF | Qwen/Qwen2.5-7B | apache-2.0 | apache-2.0 |
| Blackroot/Mirai-70B-1.0 | allenai/Llama-3.1-Tulu-3-70B-SFT | unknown | llama3.1 |
| TheBloke/CodeLlama-7B-Instruct-GGUF | meta-llama/Llama-2-7b-hf | llama2 | llama2 |
| yrju/CodeLlaMa-7B-dare-ties | meta-llama/Llama-2-7b-hf | apache-2.0 | llama2 |
| yrju/CodeLlaMa-7B-dare-ties | meta-llama/Llama-2-7b-hf | apache-2.0 | llama2 |
| Blackroot/Mirai-70B-2.1 | meta-llama/Llama-3.1-70B | unknown | llama3.1 |
| Blackroot/Mirai-70B-2.1 | meta-llama/Llama-3.1-70B | unknown | llama3.1 |
| EVA-UNIT-01/EVA-LLaMA-3.33-70B-v0.1 | meta-llama/Llama-3.1-70B | eva-llama3.3 | llama3.1 |
| allenai/Llama-3.1-Tulu-3-70B | meta-llama/Llama-3.1-70B | llama3.1 | llama3.1 |
| sophosympatheia/Nova-Tempus-70B-v0.1 | meta-llama/Llama-3.1-70B | llama3.3 | llama3.1 |
| sophosympatheia/Nova-Tempus-70B-v0.1 | meta-llama/Llama-3.1-70B | llama3.3 | llama3.1 |
| sophosympatheia/Nova-Tempus-70B-v0.1 | meta-llama/Llama-3.3-70B-Instruct | llama3.3 | llama3.3 |
| Blackroot/Mirai-70B-1.0 | meta-llama/Meta-Llama-3-70B | unknown | llama3 |
| Blackroot/Mirai-70B-2.1 | meta-llama/Meta-Llama-3-70B | unknown | llama3 |
| anakin87/Llama-3-8b-ita-ties | meta-llama/Meta-Llama-3-8B | llama3 | llama3 |

## Q20_predictions_vs_stored

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# Iteration 2 / run on kg_full.ttl + kg_predicted.ttl: top-ranked PREDICTED base for each held-out model, and whether the stored graph confirms it.
# Predictions are hypotheses (ml:Predicted); confirmedByStoredLink compares them with the explicit derivedFrom facts.
SELECT ?modelId ?predictedBaseId ?score ?confirmedByStoredLink WHERE {
  ?p a ml:LinkPrediction ; ml:predictionFor ?m ; ml:predictedBase ?b ; ml:predictionRank 1 ; ml:predictionScore ?score ;
     ml:confirmedByStoredLink ?confirmedByStoredLink ; ml:hasFactType ml:Predicted .
  ?m ml:modelId ?modelId . ?b ml:modelId ?predictedBaseId .
} ORDER BY DESC(?score)
```

**44 row(s)**

| modelId | predictedBaseId | score | confirmedByStoredLink |
|---|---|---|---|
| bartowski/dolphin-2.9.1-llama-3-70b-GGUF | lxj285/dolphin-2.9.1-llama-3-70b-GGUF | 6.4389 | false |
| rinna/llama-3-youko-8b-instruct | rinna/llama-3-youko-8b | 6.3959 | true |
| google/gemma-2-2b-it | google/gemma-2b | 6.2022 | false |
| google/gemma-1.1-7b-it | google/gemma-7b | 6.095 | true |
| QuantFactory/Meta-Llama-3-8B-GGUF | meta-llama/Meta-Llama-3-8B | 6.0675 | true |
| google/gemma-3-4b-it | google/gemma-3-4b-pt | 6.0031 | true |
| anon-9421/smb-structure-llama3-8b-curriculum | anon-9421/smb-structure-llama3-8b-multi-objective | 5.9865 | false |
| rinna/llama-3-youko-70b-instruct | meta-llama/Meta-Llama-3-70B | 5.795 | true |
| anakin87/Llama-3-8b-ita-ties | DeepMount00/Llama-3-8b-Ita | 5.7666 | true |
| mistralai/Mistral-7B-Instruct-v0.1 | mistralai/Mistral-7B-v0.1 | 5.6678 | true |
| TheBloke/CodeLlama-7B-Instruct-GGUF | codellama/CodeLlama-7b-hf | 5.6423 | false |
| HuggingFaceH4/mistral-7b-sft-beta | HuggingFaceH4/zephyr-7b-beta | 5.6369 | false |
| Qwen/Qwen2.5-7B-Instruct-GGUF | Qwen/Qwen2.5-7B-Instruct | 5.6352 | true |
| Qwen/Qwen2.5-7B-Instruct | Qwen/Qwen2.5-7B | 5.6332 | true |
| BigHuggyD/jukofyork_miquplus-midnight-70b_exl2_5.5bpw | sophosympatheia/Midnight-Rose-70B-v2.0.3 | 5.5019 | true |

## Q21_license_change_vs_prediction

```sparql
PREFIX ml: <http://modellineage.example.org/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX model: <http://modellineage.example.org/resource/model/>
PREFIX task: <http://modellineage.example.org/resource/task/>
PREFIX family: <http://modellineage.example.org/resource/family/>
PREFIX lang: <http://modellineage.example.org/resource/lang/>
PREFIX dataset: <http://modellineage.example.org/resource/dataset/>

# Iteration 2 / hybrid: for predictions that are NOT confirmed, which license tier would the predicted base add?  (what-if view; never stored as fact)
SELECT ?modelId ?predictedBaseId ?ownTier ?predictedBaseTier WHERE {
  ?p a ml:LinkPrediction ; ml:predictionFor ?m ; ml:predictedBase ?b ; ml:predictionRank 1 ; ml:confirmedByStoredLink false .
  ?m ml:modelId ?modelId ; ml:hasLicense/ml:hasTier/rdfs:label ?ownTier .
  ?b ml:modelId ?predictedBaseId ; ml:hasLicense/ml:hasTier/rdfs:label ?predictedBaseTier .
} ORDER BY ?modelId
```

**21 row(s)**

| modelId | predictedBaseId | ownTier | predictedBaseTier |
|---|---|---|---|
| AjayMukundS/Llama-2-7b-LTS-finetuned-v3 | NousResearch/Nous-Hermes-llama-2-7b | Permissive (tier 1) | Permissive (tier 1) |
| BidirLM/BidirLM-0.6B-Base | BidirLM/BidirLM-1B-Base | Permissive (tier 1) | Permissive (tier 1) |
| BramVanroy/llama2-13b-ft-mc4_nl_cleaned_tiny | ReliableAI/UCCIX-Llama2-13B | Permissive (tier 1) | Permissive (tier 1) |
| HuggingFaceH4/mistral-7b-sft-beta | HuggingFaceH4/zephyr-7b-beta | Permissive (tier 1) | Permissive (tier 1) |
| TheBloke/CodeLlama-7B-Instruct-GGUF | codellama/CodeLlama-7b-hf | Conditional / community-custom (tier 2) | Conditional / community-custom (tier 2) |
| anon-9421/smb-structure-llama3-8b-curriculum | anon-9421/smb-structure-llama3-8b-multi-objective | Non-commercial (tier 3) | Non-commercial (tier 3) |
| bartowski/dolphin-2.9.1-llama-3-70b-GGUF | lxj285/dolphin-2.9.1-llama-3-70b-GGUF | Conditional / community-custom (tier 2) | Conditional / community-custom (tier 2) |
| facebook/layerskip-llama2-70B | facebook/layerskip-llama2-7B | Conditional / community-custom (tier 2) | Conditional / community-custom (tier 2) |
| google/gemma-2-2b-it | google/gemma-2b | Conditional / community-custom (tier 2) | Conditional / community-custom (tier 2) |
| google/shieldgemma-2b | google/gemma-2b | Conditional / community-custom (tier 2) | Conditional / community-custom (tier 2) |
| iamshnoo/alpaca-2-70b-persian | iamshnoo/alpaca-2-70b-english | Permissive (tier 1) | Permissive (tier 1) |
| jhu-clsp/rank1-0.5b | Qwen/Qwen2.5-0.5B-Instruct | Permissive (tier 1) | Permissive (tier 1) |
| meta-llama/Llama-Guard-3-8B | meta-llama/Llama-3.1-8B-Instruct | Conditional / community-custom (tier 2) | Conditional / community-custom (tier 2) |
| mistralai/Mathstral-7B-v0.1 | mistralai/Mistral-7B-Instruct-v0.1 | Permissive (tier 1) | Permissive (tier 1) |
| mlabonne/Meta-Llama-3.1-8B-Instruct-abliterated | bartowski/Meta-Llama-3.1-8B-Instruct-GGUF | Conditional / community-custom (tier 2) | Conditional / community-custom (tier 2) |
