# Retrieved graph context for the 10 gold questions (retrieval only, no LLM)


## G01  Which models derive, directly or through intermediate models, from meta-llama/Llama-3.1-8B and are built for summarization?

status `answered`; plan: descendants: models that descend from meta-llama/Llama-3.1-8B

- [F1|explicit] pkbiswas/Llama-3.1-8B-Summarization-QLoRa is directly derived from meta-llama/Llama-3.1-8B
- [F2|inferred] pkbiswas/Llama-3.1-8B-Summarization-QLoRa descends from meta-llama/Llama-3.1-8B (directly or through intermediate models)
- [F3|explicit] pkbiswas/Llama-3.1-8B-Summarization-QLoRa declares license llama3.1
- [F4|explicit] pkbiswas/Llama-3.1-8B-Summarization-QLoRa supports task summarization
- [F5|explicit] rishitdass/Youtube-Video-Summarizer is directly derived from meta-llama/Llama-3.1-8B
- [F6|inferred] rishitdass/Youtube-Video-Summarizer descends from meta-llama/Llama-3.1-8B (directly or through intermediate models)
- [F7|explicit] rishitdass/Youtube-Video-Summarizer declares license llama3
- [F8|explicit] rishitdass/Youtube-Video-Summarizer supports task summarization

## G02  Can DeepSeek-R1-Distill-Llama-70B be used commercially, and which ancestor causes any restriction?

status `answered`; plan: lineage_up: ancestors of deepseek-ai/DeepSeek-R1-Distill-Llama-70B; license_risk: license, tier and restrictions for deepseek-ai/DeepSeek-R1-Distill-Llama-70B; license_changes: license of deepseek-ai/DeepSeek-R1-Distill-Llama-70B compared with its direct parents

- [F1|explicit] deepseek-ai/DeepSeek-R1-Distill-Llama-70B is directly derived from meta-llama/Llama-3.3-70B-Instruct
- [F2|inferred] deepseek-ai/DeepSeek-R1-Distill-Llama-70B descends from meta-llama/Llama-3.1-70B (directly or through intermediate models)
- [F3|inferred] deepseek-ai/DeepSeek-R1-Distill-Llama-70B descends from meta-llama/Llama-3.3-70B-Instruct (directly or through intermediate models)
- [F4|explicit] the base link deepseek-ai/DeepSeek-R1-Distill-Llama-70B -> meta-llama/Llama-3.3-70B-Instruct is documented as 'card-text'
- [F5|explicit] commercial-use note of license llama3.1: conditional (acceptable use policy; special terms above 700M MAU)
- [F6|explicit] license llama3.1 is in Conditional / community-custom (tier 2)
- [F7|explicit] commercial-use note of license llama3.3: conditional (acceptable use policy; special terms above 700M MAU)
- [F8|explicit] license llama3.3 is in Conditional / community-custom (tier 2)
- [F9|explicit] meta-llama/Llama-3.1-70B belongs to family Llama
- [F10|inferred] meta-llama/Llama-3.1-70B is at generation 0 (0 = foundation model)
- [F11|explicit] meta-llama/Llama-3.1-70B declares license llama3.1
- [F12|inferred] meta-llama/Llama-3.1-70B is classified as Foundation model
- [F13|explicit] meta-llama/Llama-3.3-70B-Instruct is directly derived from meta-llama/Llama-3.1-70B
- [F14|inferred] meta-llama/Llama-3.3-70B-Instruct is at generation 1 (0 = foundation model)
- [F15|explicit] meta-llama/Llama-3.3-70B-Instruct declares license llama3.3
- [F16|explicit] the base link meta-llama/Llama-3.3-70B-Instruct -> meta-llama/Llama-3.1-70B is documented as 'hub-metadata'
- [F17|inferred] deepseek-ai/DeepSeek-R1-Distill-Llama-70B has effective license tier Conditional / community-custom (tier 2) (strictest tier across the model and its ancestors)
- [F18|explicit] deepseek-ai/DeepSeek-R1-Distill-Llama-70B declares license mit
- [F19|inferred] deepseek-ai/DeepSeek-R1-Distill-Llama-70B is potentially restricted by ancestor meta-llama/Llama-3.1-70B (ancestor license tier is stricter than the model's own)
- [F20|inferred] deepseek-ai/DeepSeek-R1-Distill-Llama-70B is potentially restricted by ancestor meta-llama/Llama-3.3-70B-Instruct (ancestor license tier is stricter than the model's own)
- [F21|inferred] root-cause restricting ancestor of deepseek-ai/DeepSeek-R1-Distill-Llama-70B: meta-llama/Llama-3.1-70B
- [F22|inferred] deepseek-ai/DeepSeek-R1-Distill-Llama-70B is restricted by the license llama3.1
- [F23|inferred] deepseek-ai/DeepSeek-R1-Distill-Llama-70B is restricted by the license llama3.3
- [F24|explicit] commercial-use note of license mit: allowed
- [F25|explicit] license mit is in Permissive (tier 1)
- [F26|explicit] license mit has id mit
- [F27|computed] NO MATCH: module M12_license_changes returned 0 rows for this question and its filters, so the graph has no record that satisfies them (this is not proof that none exist elsewhere).

## G03  Which Mistral-family models were trained on HuggingFaceH4/ultrachat_200k and support English?

status `answered`; plan: dataset_family: dataset combined with family / language constraints

- [F1|inferred] HuggingFaceH4/mistral-7b-sft-beta belongs to family Mistral
- [F2|explicit] HuggingFaceH4/mistral-7b-sft-beta declares license mit
- [F3|explicit] HuggingFaceH4/mistral-7b-sft-beta supports language en
- [F4|explicit] HuggingFaceH4/mistral-7b-sft-beta lists training dataset HuggingFaceH4/ultrachat_200k
- [F5|inferred] HuggingFaceH4/zephyr-7b-beta belongs to family Mistral
- [F6|explicit] HuggingFaceH4/zephyr-7b-beta declares license mit
- [F7|explicit] HuggingFaceH4/zephyr-7b-beta supports language en
- [F8|explicit] HuggingFaceH4/zephyr-7b-beta lists training dataset HuggingFaceH4/ultrachat_200k

## G04  What is the full lineage of TheBloke/CodeLlama-7B-Instruct-GGUF?

status `answered`; plan: lineage_up: ancestors of TheBloke/CodeLlama-7B-Instruct-GGUF

- [F1|explicit] TheBloke/CodeLlama-7B-Instruct-GGUF is directly derived from codellama/CodeLlama-7b-Instruct-hf
- [F2|inferred] TheBloke/CodeLlama-7B-Instruct-GGUF descends from codellama/CodeLlama-7b-Instruct-hf (directly or through intermediate models)
- [F3|inferred] TheBloke/CodeLlama-7B-Instruct-GGUF descends from codellama/CodeLlama-7b-hf (directly or through intermediate models)
- [F4|inferred] TheBloke/CodeLlama-7B-Instruct-GGUF descends from meta-llama/Llama-2-7b-hf (directly or through intermediate models)
- [F5|explicit] the base link TheBloke/CodeLlama-7B-Instruct-GGUF -> codellama/CodeLlama-7b-Instruct-hf is documented as 'card-text'
- [F6|explicit] codellama/CodeLlama-7b-Instruct-hf is directly derived from codellama/CodeLlama-7b-hf
- [F7|inferred] codellama/CodeLlama-7b-Instruct-hf is at generation 2 (0 = foundation model)
- [F8|explicit] codellama/CodeLlama-7b-Instruct-hf declares license llama2
- [F9|explicit] codellama/CodeLlama-7b-hf is directly derived from meta-llama/Llama-2-7b-hf
- [F10|inferred] codellama/CodeLlama-7b-hf is at generation 1 (0 = foundation model)
- [F11|explicit] codellama/CodeLlama-7b-hf declares license llama2
- [F12|explicit] the base link codellama/CodeLlama-7b-Instruct-hf -> codellama/CodeLlama-7b-hf is documented as 'card-text'
- [F13|explicit] the base link codellama/CodeLlama-7b-hf -> meta-llama/Llama-2-7b-hf is documented as 'card-text'
- [F14|explicit] commercial-use note of license llama2: conditional (acceptable use policy; special terms above 700M MAU)
- [F15|explicit] license llama2 is in Conditional / community-custom (tier 2)
- [F16|explicit] meta-llama/Llama-2-7b-hf belongs to family Llama
- [F17|inferred] meta-llama/Llama-2-7b-hf is at generation 0 (0 = foundation model)
- [F18|explicit] meta-llama/Llama-2-7b-hf declares license llama2
- [F19|inferred] meta-llama/Llama-2-7b-hf is classified as Foundation model

## G05  Which foundation model is DeepSeek-R1-Distill-Qwen-7B ultimately built from, and what is its license?

status `answered`; plan: lineage_up: ancestors of deepseek-ai/DeepSeek-R1-Distill-Qwen-7B; license_risk: license, tier and restrictions for deepseek-ai/DeepSeek-R1-Distill-Qwen-7B; license_changes: license of deepseek-ai/DeepSeek-R1-Distill-Qwen-7B compared with its direct parents

- [F1|explicit] Qwen/Qwen2.5-7B belongs to family Qwen
- [F2|inferred] Qwen/Qwen2.5-7B is at generation 0 (0 = foundation model)
- [F3|explicit] Qwen/Qwen2.5-7B declares license apache-2.0
- [F4|inferred] Qwen/Qwen2.5-7B is classified as Foundation model
- [F5|explicit] Qwen/Qwen2.5-Math-7B is directly derived from Qwen/Qwen2.5-7B
- [F6|inferred] Qwen/Qwen2.5-Math-7B is at generation 1 (0 = foundation model)
- [F7|explicit] Qwen/Qwen2.5-Math-7B declares license apache-2.0
- [F8|explicit] the base link Qwen/Qwen2.5-Math-7B -> Qwen/Qwen2.5-7B is documented as 'hub-metadata'
- [F9|explicit] commercial-use note of license apache-2.0: allowed
- [F10|explicit] license apache-2.0 is in Permissive (tier 1)
- [F11|explicit] deepseek-ai/DeepSeek-R1-Distill-Qwen-7B is directly derived from Qwen/Qwen2.5-Math-7B
- [F12|inferred] deepseek-ai/DeepSeek-R1-Distill-Qwen-7B descends from Qwen/Qwen2.5-7B (directly or through intermediate models)
- [F13|inferred] deepseek-ai/DeepSeek-R1-Distill-Qwen-7B descends from Qwen/Qwen2.5-Math-7B (directly or through intermediate models)
- [F14|explicit] the base link deepseek-ai/DeepSeek-R1-Distill-Qwen-7B -> Qwen/Qwen2.5-Math-7B is documented as 'card-text'
- [F15|inferred] deepseek-ai/DeepSeek-R1-Distill-Qwen-7B has effective license tier Permissive (tier 1) (strictest tier across the model and its ancestors)
- [F16|explicit] deepseek-ai/DeepSeek-R1-Distill-Qwen-7B declares license mit
- [F17|explicit] commercial-use note of license mit: allowed
- [F18|explicit] license mit is in Permissive (tier 1)
- [F19|explicit] license mit has id mit
- [F20|computed] NO MATCH: module M12_license_changes returned 0 rows for this question and its filters, so the graph has no record that satisfies them (this is not proof that none exist elsewhere).

## G06  Which MIT/Apache-declared models derived from meta-llama/Llama-2-13b-hf have a stricter-licensed ancestor?

status `answered`; plan: license_conflicts: models below meta-llama/Llama-2-13b-hf whose declared license is more permissive than an ancestor's

- [F1|explicit] BramVanroy/llama2-13b-ft-mc4_nl_cleaned_tiny declares license apache-2.0
- [F2|inferred] root-cause restricting ancestor of BramVanroy/llama2-13b-ft-mc4_nl_cleaned_tiny: meta-llama/Llama-2-13b-hf
- [F3|explicit] NousResearch/Nous-Hermes-Llama2-13b declares license mit
- [F4|inferred] root-cause restricting ancestor of NousResearch/Nous-Hermes-Llama2-13b: meta-llama/Llama-2-13b-hf
- [F5|explicit] OpenGVLab/InternVL-Chat-V1-1 declares license mit
- [F6|inferred] root-cause restricting ancestor of OpenGVLab/InternVL-Chat-V1-1: meta-llama/Llama-2-13b-hf
- [F7|explicit] abdoelsayed/llama2-13b-rankllama-teacher declares license mit
- [F8|inferred] root-cause restricting ancestor of abdoelsayed/llama2-13b-rankllama-teacher: meta-llama/Llama-2-13b-hf
- [F9|explicit] haoranxu/ALMA-13B-Pretrain declares license mit
- [F10|inferred] root-cause restricting ancestor of haoranxu/ALMA-13B-Pretrain: meta-llama/Llama-2-13b-hf
- [F11|explicit] license llama2 is in Conditional / community-custom (tier 2)
- [F12|explicit] meta-llama/Llama-2-13b-hf declares license llama2
- [F13|explicit] pykale/llama-2-13b-ocr declares license mit
- [F14|inferred] root-cause restricting ancestor of pykale/llama-2-13b-ocr: meta-llama/Llama-2-13b-hf

## G07  Which training datasets does TheBloke/zephyr-7B-beta-GGUF inherit, and from which ancestor?

status `answered`; plan: lineage_up: ancestors of TheBloke/zephyr-7B-beta-GGUF; training_data: datasets of TheBloke/zephyr-7B-beta-GGUF (own and inherited)

- [F1|explicit] HuggingFaceH4/zephyr-7b-beta is directly derived from mistralai/Mistral-7B-v0.1
- [F2|inferred] HuggingFaceH4/zephyr-7b-beta is at generation 1 (0 = foundation model)
- [F3|explicit] HuggingFaceH4/zephyr-7b-beta declares license mit
- [F4|explicit] the base link HuggingFaceH4/zephyr-7b-beta -> mistralai/Mistral-7B-v0.1 is documented as 'hub-metadata'
- [F5|explicit] TheBloke/zephyr-7B-beta-GGUF is directly derived from HuggingFaceH4/zephyr-7b-beta
- [F6|inferred] TheBloke/zephyr-7B-beta-GGUF descends from HuggingFaceH4/zephyr-7b-beta (directly or through intermediate models)
- [F7|inferred] TheBloke/zephyr-7B-beta-GGUF descends from mistralai/Mistral-7B-v0.1 (directly or through intermediate models)
- [F8|explicit] the base link TheBloke/zephyr-7B-beta-GGUF -> HuggingFaceH4/zephyr-7b-beta is documented as 'hub-metadata'
- [F9|explicit] commercial-use note of license apache-2.0: allowed
- [F10|explicit] license apache-2.0 is in Permissive (tier 1)
- [F11|explicit] mistralai/Mistral-7B-v0.1 belongs to family Mistral
- [F12|inferred] mistralai/Mistral-7B-v0.1 is at generation 0 (0 = foundation model)
- [F13|explicit] mistralai/Mistral-7B-v0.1 declares license apache-2.0
- [F14|inferred] mistralai/Mistral-7B-v0.1 is classified as Foundation model
- [F15|explicit] commercial-use note of license mit: allowed
- [F16|explicit] license mit is in Permissive (tier 1)
- [F17|explicit] HuggingFaceH4/zephyr-7b-beta lists training dataset HuggingFaceH4/ultrachat_200k
- [F18|explicit] HuggingFaceH4/zephyr-7b-beta lists training dataset HuggingFaceH4/ultrafeedback_binarized
- [F19|inferred] TheBloke/zephyr-7B-beta-GGUF inherits training dataset HuggingFaceH4/ultrachat_200k from an ancestor
- [F20|inferred] TheBloke/zephyr-7B-beta-GGUF inherits training dataset HuggingFaceH4/ultrafeedback_binarized from an ancestor

## G08  Is meta-llama/Llama-3-70B-Super-Instruct in the knowledge graph?

status `not_in_kg`; plan: coverage: 'meta-llama/Llama-3-70B-Super-Instruct' looks like a model id; check whether the KG knows it

- [F1|computed] 'meta-llama/Llama-3-70B-Super-Instruct' is NOT in the knowledge graph (status: unknown - the graph has no record; this does not prove the model does not exist).

## G09  Can I use Salesforce/SFR-Embedding-Mistral commercially?

status `answered`; plan: license_risk: license, tier and restrictions for Salesforce/SFR-Embedding-Mistral; license_changes: license of Salesforce/SFR-Embedding-Mistral compared with its direct parents

- [F1|explicit] Salesforce/SFR-Embedding-Mistral is directly derived from intfloat/e5-mistral-7b-instruct
- [F2|explicit] Salesforce/SFR-Embedding-Mistral is directly derived from mistralai/Mistral-7B-v0.1
- [F3|inferred] Salesforce/SFR-Embedding-Mistral has effective license tier Non-commercial (tier 3) (strictest tier across the model and its ancestors)
- [F4|explicit] Salesforce/SFR-Embedding-Mistral declares license cc-by-nc-4.0
- [F5|explicit] license apache-2.0 is in Permissive (tier 1)
- [F6|explicit] commercial-use note of license cc-by-nc-4.0: prohibited (non-commercial use only)
- [F7|explicit] license cc-by-nc-4.0 is in Non-commercial (tier 3)
- [F8|explicit] license cc-by-nc-4.0 has id cc-by-nc-4.0
- [F9|explicit] intfloat/e5-mistral-7b-instruct declares license mit
- [F10|explicit] mistralai/Mistral-7B-v0.1 declares license apache-2.0
- [F11|explicit] license mit is in Permissive (tier 1)
- [F12|computed] NO MATCH: module M12_license_changes returned 0 rows for this question and its filters, so the graph has no record that satisfies them (this is not proof that none exist elsewhere).

## G10  Which models derive, directly or through intermediate models, from mistralai/Mistral-7B-v0.1 and are built for a task other than text generation?

status `answered`; plan: descendants: models that descend from mistralai/Mistral-7B-v0.1

- [F1|explicit] Salesforce/SFR-Embedding-Mistral is directly derived from intfloat/e5-mistral-7b-instruct
- [F2|explicit] Salesforce/SFR-Embedding-Mistral is directly derived from mistralai/Mistral-7B-v0.1
- [F3|inferred] Salesforce/SFR-Embedding-Mistral descends from mistralai/Mistral-7B-v0.1 (directly or through intermediate models)
- [F4|explicit] Salesforce/SFR-Embedding-Mistral declares license cc-by-nc-4.0
- [F5|explicit] Salesforce/SFR-Embedding-Mistral supports task feature-extraction
- [F6|explicit] intfloat/e5-mistral-7b-instruct is directly derived from mistralai/Mistral-7B-v0.1
- [F7|inferred] intfloat/e5-mistral-7b-instruct descends from mistralai/Mistral-7B-v0.1 (directly or through intermediate models)
- [F8|explicit] intfloat/e5-mistral-7b-instruct declares license mit
- [F9|explicit] intfloat/e5-mistral-7b-instruct supports task feature-extraction
