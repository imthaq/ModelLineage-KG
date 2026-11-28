# Inference examples (Explicit Facts -> Rule / Schema Knowledge -> Inferred Fact)

Every triple below was looked up programmatically: `[STORED]` = present in kg_stored.ttl, `[INFERRED]` = present only in kg_inferred.ttl.


## 1. Transitive lineage (multi-generation ancestor)

**Explicit facts**

- `TheBloke/CodeLlama-7B-Instruct-GGUF derivedFrom codellama/CodeLlama-7b-Instruct-hf` [STORED]
- `codellama/CodeLlama-7b-Instruct-hf derivedFrom codellama/CodeLlama-7b-hf` [STORED]
- `codellama/CodeLlama-7b-hf derivedFrom meta-llama/Llama-2-7b-hf` [STORED]

**Rule / schema knowledge**

`ml:derivedFrom rdfs:subPropertyOf ml:descendsFrom` and `ml:descendsFrom a owl:TransitiveProperty` (OWL 2 RL rules prp-spo1, prp-trp).

**Inferred fact(s)**

- `TheBloke/CodeLlama-7B-Instruct-GGUF descendsFrom meta-llama/Llama-2-7b-hf` [INFERRED]
- `meta-llama/Llama-2-7b-hf ancestorOf TheBloke/CodeLlama-7B-Instruct-GGUF  (via owl:inverseOf)` [INFERRED]

## 2. Family inheritance through a property chain

**Explicit facts**

- `DeepSeek-R1-Distill-Qwen-7B derivedFrom Qwen2.5-Math-7B` [STORED]
- `Qwen2.5-Math-7B derivedFrom Qwen2.5-7B` [STORED]
- `Qwen2.5-7B belongsToFamily Qwen   (only roots store a family)` [STORED]

**Rule / schema knowledge**

`ml:belongsToFamily owl:propertyChainAxiom ( ml:derivedFrom ml:belongsToFamily )` (OWL 2 RL rule prp-spo2), applied twice.

**Inferred fact(s)**

- `Qwen2.5-Math-7B belongsToFamily Qwen` [INFERRED]
- `DeepSeek-R1-Distill-Qwen-7B belongsToFamily Qwen` [INFERRED]

## 3. License propagation (potential commercial-use restriction)

**Explicit facts**

- `Nous-Hermes-Llama2-13b hasLicense mit  (tier 1 Permissive)` [STORED]
- `Nous-Hermes-Llama2-13b derivedFrom meta-llama/Llama-2-13b-hf` [STORED]
- `meta-llama/Llama-2-13b-hf hasLicense llama2  (tier 2 Conditional)` [STORED]

**Rule / schema knowledge**

SPARQL rule R4a (SPARQL_Queries/rules/R4a_license_conflict.rq): if an ancestor's tier rank > the model's own tier rank, the model is *potentially restricted* by that ancestor. Advisory only, not legal advice.

**Inferred fact(s)**

- `Nous-Hermes-Llama2-13b potentiallyRestrictedBy meta-llama/Llama-2-13b-hf` [INFERRED]
- `Nous-Hermes-Llama2-13b restrictionLicense llama2` [INFERRED]
- `Nous-Hermes-Llama2-13b effectiveTier ConditionalTier  (rule R4b)` [INFERRED]

## 4. Indirect training data through a property chain

**Explicit facts**

- `TheBloke/zephyr-7B-beta-GGUF derivedFrom HuggingFaceH4/zephyr-7b-beta` [STORED]
- `HuggingFaceH4/zephyr-7b-beta trainedOn HuggingFaceH4/ultrachat_200k` [STORED]

**Rule / schema knowledge**

`ml:indirectlyTrainedOn owl:propertyChainAxiom ( ml:descendsFrom ml:trainedOn )`.

**Inferred fact(s)**

- `TheBloke/zephyr-7B-beta-GGUF indirectlyTrainedOn HuggingFaceH4/ultrachat_200k` [INFERRED]

## 5. Defined-class membership (DerivedModel) and closed-world FoundationModel

**Explicit facts**

- `Qwen3-8B derivedFrom Qwen3-8B-Base` [STORED]

**Rule / schema knowledge**

`ml:DerivedModel owl:equivalentClass (ml:Model and (ml:derivedFrom some ml:Model))` (OWL 2 RL rule cls-svf1 / cls-int2); rule R5 (closed world): a Model with NO derivedFrom link is a `ml:FoundationModel`.

**Inferred fact(s)**

- `Qwen3-8B rdf:type DerivedModel` [INFERRED]
- `Qwen3-8B-Base rdf:type FoundationModel` [INFERRED]

## 6. Root-cause restriction (rule R4c)

**Explicit facts**

- `DeepSeek-R1-Distill-Llama-70B derivedFrom meta-llama/Llama-3.3-70B-Instruct` [STORED]
- `Llama-3.3-70B-Instruct derivedFrom meta-llama/Llama-3.1-70B` [STORED]
- `DeepSeek-R1-Distill-Llama-70B hasLicense mit (tier 1)` [STORED]
- `meta-llama/Llama-3.1-70B hasLicense llama3.1 (tier 2)` [STORED]

**Rule / schema knowledge**

Rule R4a flags BOTH Llama ancestors as restricting (tier 2 > tier 1). Rule R4c (SPARQL_Queries/rules/R4c_primary_restriction.rq) keeps only the ancestor that has no restricting ancestor above it: Llama-3.3-70B-Instruct descends from Llama-3.1-70B, so it is a pass-through.

**Inferred fact(s)**

- `DeepSeek-R1-Distill-Llama-70B primaryRestriction meta-llama/Llama-3.1-70B` [INFERRED]
