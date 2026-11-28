# Explainability and provenance examples

## G02: Can DeepSeek-R1-Distill-Llama-70B be used commercially, and which ancestor causes any restriction?

**Plan:** lineage_up: ancestors of deepseek-ai/DeepSeek-R1-Distill-Llama-70B; license_risk: license, tier and restrictions for deepseek-ai/DeepSeek-R1-Distill-Llama-70B; license_changes: license of deepseek-ai/DeepSeek-R1-Distill-Llama-70B compared with its direct parents

**Explicit knowledge (stored in the graph)**

- [F1] deepseek-ai/DeepSeek-R1-Distill-Llama-70B is directly derived from meta-llama/Llama-3.3-70B-Instruct
- [F4] the base link deepseek-ai/DeepSeek-R1-Distill-Llama-70B -> meta-llama/Llama-3.3-70B-Instruct is documented as 'card-text' _(evidence: card-text)_
- [F5] commercial-use note of license llama3.1: conditional (acceptable use policy; special terms above 700M MAU)
- [F6] license llama3.1 is in Conditional / community-custom (tier 2)
- [F7] commercial-use note of license llama3.3: conditional (acceptable use policy; special terms above 700M MAU)
- [F8] license llama3.3 is in Conditional / community-custom (tier 2)
- [F9] meta-llama/Llama-3.1-70B belongs to family Llama
- [F11] meta-llama/Llama-3.1-70B declares license llama3.1
- [F13] meta-llama/Llama-3.3-70B-Instruct is directly derived from meta-llama/Llama-3.1-70B
- [F15] meta-llama/Llama-3.3-70B-Instruct declares license llama3.3
- [F16] the base link meta-llama/Llama-3.3-70B-Instruct -> meta-llama/Llama-3.1-70B is documented as 'hub-metadata' _(evidence: hub-metadata)_
- [F18] deepseek-ai/DeepSeek-R1-Distill-Llama-70B declares license mit
- [F24] commercial-use note of license mit: allowed
- [F25] license mit is in Permissive (tier 1)
- [F26] license mit has id mit

**Inferred knowledge (schema / rules)**

- [F2] deepseek-ai/DeepSeek-R1-Distill-Llama-70B descends from meta-llama/Llama-3.1-70B (directly or through intermediate models)
- [F3] deepseek-ai/DeepSeek-R1-Distill-Llama-70B descends from meta-llama/Llama-3.3-70B-Instruct (directly or through intermediate models)
- [F10] meta-llama/Llama-3.1-70B is at generation 0 (0 = foundation model)
- [F12] meta-llama/Llama-3.1-70B is classified as Foundation model
- [F14] meta-llama/Llama-3.3-70B-Instruct is at generation 1 (0 = foundation model)
- [F17] deepseek-ai/DeepSeek-R1-Distill-Llama-70B has effective license tier Conditional / community-custom (tier 2) (strictest tier across the model and its ancestors)
- [F19] deepseek-ai/DeepSeek-R1-Distill-Llama-70B is potentially restricted by ancestor meta-llama/Llama-3.1-70B (ancestor license tier is stricter than the model's own)
- [F20] deepseek-ai/DeepSeek-R1-Distill-Llama-70B is potentially restricted by ancestor meta-llama/Llama-3.3-70B-Instruct (ancestor license tier is stricter than the model's own)
- [F21] root-cause restricting ancestor of deepseek-ai/DeepSeek-R1-Distill-Llama-70B: meta-llama/Llama-3.1-70B
- [F22] deepseek-ai/DeepSeek-R1-Distill-Llama-70B is restricted by the license llama3.1
- [F23] deepseek-ai/DeepSeek-R1-Distill-Llama-70B is restricted by the license llama3.3

**Computed (aggregate / lookup)**

- [F27] NO MATCH: module M12_license_changes returned 0 rows for this question and its filters, so the graph has no record that satisfies them (this is not proof that none exist elsewhere). _(evidence: 0 rows)_

**Reasoning path (multi-hop, explicit derivedFrom edges)**

- deepseek-ai/DeepSeek-R1-Distill-Llama-70B -> meta-llama/Llama-3.3-70B-Instruct [F1] ; meta-llama/Llama-3.3-70B-Instruct -> meta-llama/Llama-3.1-70B [F13]

**Generated text** (status `answered`, written by `llm`)

> DeepSeek‑R1‑Distill‑Llama‑70B’s own license is MIT, which permits commercial use [F18][F24][F25]. However the model inherits a stricter “Conditional / community‑custom” tier from its ancestors, so the effective license is conditional [F17]. The restriction comes from its ancestor meta‑llama/Llama‑3.1‑70B, whose license (llama3.1) imposes conditional commercial‑use terms (acceptable‑use policy, special terms above 700 M MAU) [F5][F6][F21][F22]. Thus commercial use is possible only if those ancestor conditions are satisfied. (License notes are advisory, not legal advice.)

**Grounding check:** {'cited': ['F5', 'F6', 'F17', 'F18', 'F21', 'F22', 'F24', 'F25'], 'invalid_citations': [], 'ids_not_in_context': [], 'ids_not_in_kg': ['llama/Llama'], 'uncited': False, 'grounded': True}

**Supporting Hub pages:** https://huggingface.co/deepseek-ai/DeepSeek-R1-Distill-Llama-70B

## G04: What is the full lineage of TheBloke/CodeLlama-7B-Instruct-GGUF?

**Plan:** lineage_up: ancestors of TheBloke/CodeLlama-7B-Instruct-GGUF

**Explicit knowledge (stored in the graph)**

- [F1] TheBloke/CodeLlama-7B-Instruct-GGUF is directly derived from codellama/CodeLlama-7b-Instruct-hf
- [F5] the base link TheBloke/CodeLlama-7B-Instruct-GGUF -> codellama/CodeLlama-7b-Instruct-hf is documented as 'card-text' _(evidence: card-text)_
- [F6] codellama/CodeLlama-7b-Instruct-hf is directly derived from codellama/CodeLlama-7b-hf
- [F8] codellama/CodeLlama-7b-Instruct-hf declares license llama2
- [F9] codellama/CodeLlama-7b-hf is directly derived from meta-llama/Llama-2-7b-hf
- [F11] codellama/CodeLlama-7b-hf declares license llama2
- [F12] the base link codellama/CodeLlama-7b-Instruct-hf -> codellama/CodeLlama-7b-hf is documented as 'card-text' _(evidence: card-text)_
- [F13] the base link codellama/CodeLlama-7b-hf -> meta-llama/Llama-2-7b-hf is documented as 'card-text' _(evidence: card-text)_
- [F14] commercial-use note of license llama2: conditional (acceptable use policy; special terms above 700M MAU)
- [F15] license llama2 is in Conditional / community-custom (tier 2)
- [F16] meta-llama/Llama-2-7b-hf belongs to family Llama
- [F18] meta-llama/Llama-2-7b-hf declares license llama2

**Inferred knowledge (schema / rules)**

- [F2] TheBloke/CodeLlama-7B-Instruct-GGUF descends from codellama/CodeLlama-7b-Instruct-hf (directly or through intermediate models)
- [F3] TheBloke/CodeLlama-7B-Instruct-GGUF descends from codellama/CodeLlama-7b-hf (directly or through intermediate models)
- [F4] TheBloke/CodeLlama-7B-Instruct-GGUF descends from meta-llama/Llama-2-7b-hf (directly or through intermediate models)
- [F7] codellama/CodeLlama-7b-Instruct-hf is at generation 2 (0 = foundation model)
- [F10] codellama/CodeLlama-7b-hf is at generation 1 (0 = foundation model)
- [F17] meta-llama/Llama-2-7b-hf is at generation 0 (0 = foundation model)
- [F19] meta-llama/Llama-2-7b-hf is classified as Foundation model

**Reasoning path (multi-hop, explicit derivedFrom edges)**

- TheBloke/CodeLlama-7B-Instruct-GGUF -> codellama/CodeLlama-7b-Instruct-hf [F1] ; codellama/CodeLlama-7b-Instruct-hf -> codellama/CodeLlama-7b-hf [F6] ; codellama/CodeLlama-7b-hf -> meta-llama/Llama-2-7b-hf [F9]

**Generated text** (status `answered`, written by `llm`)

> TheBloke/CodeLlama-7B-Instruct‑GGUF → codellama/CodeLlama‑7b‑Instruct‑hf (direct base link) → codellama/CodeLlama‑7b‑hf (direct base link) → meta‑llama/Llama‑2‑7b‑hf (direct base link) [F1][F6][F9][F19].

**Grounding check:** {'cited': ['F1', 'F6', 'F9', 'F19'], 'invalid_citations': [], 'ids_not_in_context': [], 'ids_not_in_kg': ['TheBloke/CodeLlama-7B-Instruct', 'codellama/CodeLlama', 'llama/Llama'], 'uncited': False, 'grounded': True}

**Supporting Hub pages:** https://huggingface.co/TheBloke/CodeLlama-7B-Instruct-GGUF

## G07: Which training datasets does TheBloke/zephyr-7B-beta-GGUF inherit, and from which ancestor?

**Plan:** lineage_up: ancestors of TheBloke/zephyr-7B-beta-GGUF; training_data: datasets of TheBloke/zephyr-7B-beta-GGUF (own and inherited)

**Explicit knowledge (stored in the graph)**

- [F1] HuggingFaceH4/zephyr-7b-beta is directly derived from mistralai/Mistral-7B-v0.1
- [F3] HuggingFaceH4/zephyr-7b-beta declares license mit
- [F4] the base link HuggingFaceH4/zephyr-7b-beta -> mistralai/Mistral-7B-v0.1 is documented as 'hub-metadata' _(evidence: hub-metadata)_
- [F5] TheBloke/zephyr-7B-beta-GGUF is directly derived from HuggingFaceH4/zephyr-7b-beta
- [F8] the base link TheBloke/zephyr-7B-beta-GGUF -> HuggingFaceH4/zephyr-7b-beta is documented as 'hub-metadata' _(evidence: hub-metadata)_
- [F9] commercial-use note of license apache-2.0: allowed
- [F10] license apache-2.0 is in Permissive (tier 1)
- [F11] mistralai/Mistral-7B-v0.1 belongs to family Mistral
- [F13] mistralai/Mistral-7B-v0.1 declares license apache-2.0
- [F15] commercial-use note of license mit: allowed
- [F16] license mit is in Permissive (tier 1)
- [F17] HuggingFaceH4/zephyr-7b-beta lists training dataset HuggingFaceH4/ultrachat_200k
- [F18] HuggingFaceH4/zephyr-7b-beta lists training dataset HuggingFaceH4/ultrafeedback_binarized

**Inferred knowledge (schema / rules)**

- [F2] HuggingFaceH4/zephyr-7b-beta is at generation 1 (0 = foundation model)
- [F6] TheBloke/zephyr-7B-beta-GGUF descends from HuggingFaceH4/zephyr-7b-beta (directly or through intermediate models)
- [F7] TheBloke/zephyr-7B-beta-GGUF descends from mistralai/Mistral-7B-v0.1 (directly or through intermediate models)
- [F12] mistralai/Mistral-7B-v0.1 is at generation 0 (0 = foundation model)
- [F14] mistralai/Mistral-7B-v0.1 is classified as Foundation model
- [F19] TheBloke/zephyr-7B-beta-GGUF inherits training dataset HuggingFaceH4/ultrachat_200k from an ancestor
- [F20] TheBloke/zephyr-7B-beta-GGUF inherits training dataset HuggingFaceH4/ultrafeedback_binarized from an ancestor

**Reasoning path (multi-hop, explicit derivedFrom edges)**

- TheBloke/zephyr-7B-beta-GGUF -> HuggingFaceH4/zephyr-7b-beta [F5] ; HuggingFaceH4/zephyr-7b-beta -> mistralai/Mistral-7B-v0.1 [F1]

**Generated text** (status `answered`, written by `llm`)

> TheBloke/zephyr-7B-beta-GGUF inherits the training datasets **HuggingFaceH4/ultrachat_200k** and **HuggingFaceH4/ultrafeedback_binarized**. These datasets come from its ancestor **HuggingFaceH4/zephyr-7b-beta**, from which TheBloke/zephyr-7B-beta-GGUF is directly derived【F5】. The ancestor lists those datasets explicitly【F17】【F18】, and TheBloke/zephyr-7B-beta-GGUF is inferred to inherit them【F19】【F20】.

**Grounding check:** {'cited': [], 'invalid_citations': [], 'ids_not_in_context': [], 'ids_not_in_kg': [], 'uncited': True, 'grounded': False}

**Supporting Hub pages:** https://huggingface.co/TheBloke/zephyr-7B-beta-GGUF

## G08: Is meta-llama/Llama-3-70B-Super-Instruct in the knowledge graph?

**Plan:** coverage: 'meta-llama/Llama-3-70B-Super-Instruct' looks like a model id; check whether the KG knows it

**Computed (aggregate / lookup)**

- [F1] 'meta-llama/Llama-3-70B-Super-Instruct' is NOT in the knowledge graph (status: unknown - the graph has no record; this does not prove the model does not exist). _(evidence: ASK over ml:modelId)_

**Generated text** (status `not_in_kg`, written by `system`)

> 'meta-llama/Llama-3-70B-Super-Instruct' is not in the knowledge graph, so I cannot say anything about it. This does not prove that the model is non-existent: the graph only covers 312 models. Please check the Hugging Face Hub directly. [F1]
