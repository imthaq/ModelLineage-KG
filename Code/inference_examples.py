"""Write Results/inference_examples.md : Explicit Facts -> Rule/Schema Knowledge -> Inferred Fact, each fact checked against the graphs."""
import os
from rdflib import Graph, Namespace, RDF
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ML = Namespace("http://modellineage.example.org/ontology#"); M = Namespace("http://modellineage.example.org/resource/model/")
S = Graph().parse(os.path.join(R, "RDF_Knowledge_Graph", "kg_stored.ttl")); I = Graph().parse(os.path.join(R, "RDF_Knowledge_Graph", "kg_inferred.ttl"))
F = Graph().parse(os.path.join(R, "RDF_Knowledge_Graph", "kg_full.ttl"))
mid = lambda n: str(F.value(n, ML.modelId)); lic = lambda n: str(F.value(F.value(n, ML.hasLicense), ML.licenseId))
def chk(g, t): return "STORED" if t in S else ("INFERRED" if t in I else "MISSING!")
out = ["# Inference examples (Explicit Facts -> Rule / Schema Knowledge -> Inferred Fact)\n",
       "Every triple below was looked up programmatically: `[STORED]` = present in kg_stored.ttl, `[INFERRED]` = present only in kg_inferred.ttl.\n"]
def ex(n, title, explicit, rule, inferred):
    out.append(f"\n## {n}. {title}\n\n**Explicit facts**\n")
    for t, txt in explicit:
        out.append(f"- `{txt}` [{chk(S, t)}]"); assert t in S, txt
    out.append(f"\n**Rule / schema knowledge**\n\n{rule}\n\n**Inferred fact(s)**\n")
    for t, txt in inferred:
        out.append(f"- `{txt}` [{chk(I, t)}]"); assert t in I and t not in S, txt
a, b, c, d = M["TheBloke__CodeLlama-7B-Instruct-GGUF"], M["codellama__CodeLlama-7b-Instruct-hf"], M["codellama__CodeLlama-7b-hf"], M["meta-llama__Llama-2-7b-hf"]
ex(1, "Transitive lineage (multi-generation ancestor)",
   [((a, ML.derivedFrom, b), "TheBloke/CodeLlama-7B-Instruct-GGUF derivedFrom codellama/CodeLlama-7b-Instruct-hf"),
    ((b, ML.derivedFrom, c), "codellama/CodeLlama-7b-Instruct-hf derivedFrom codellama/CodeLlama-7b-hf"),
    ((c, ML.derivedFrom, d), "codellama/CodeLlama-7b-hf derivedFrom meta-llama/Llama-2-7b-hf")],
   "`ml:derivedFrom rdfs:subPropertyOf ml:descendsFrom` and `ml:descendsFrom a owl:TransitiveProperty` (OWL 2 RL rules prp-spo1, prp-trp).",
   [((a, ML.descendsFrom, d), "TheBloke/CodeLlama-7B-Instruct-GGUF descendsFrom meta-llama/Llama-2-7b-hf"),
    ((d, ML.ancestorOf, a), "meta-llama/Llama-2-7b-hf ancestorOf TheBloke/CodeLlama-7B-Instruct-GGUF  (via owl:inverseOf)")])
x, y, z = M["deepseek-ai__DeepSeek-R1-Distill-Qwen-7B"], M["Qwen__Qwen2.5-Math-7B"], M["Qwen__Qwen2.5-7B"]
fam = list(S.objects(z, ML.belongsToFamily))[0]
ex(2, "Family inheritance through a property chain",
   [((x, ML.derivedFrom, y), "DeepSeek-R1-Distill-Qwen-7B derivedFrom Qwen2.5-Math-7B"),
    ((y, ML.derivedFrom, z), "Qwen2.5-Math-7B derivedFrom Qwen2.5-7B"),
    ((z, ML.belongsToFamily, fam), "Qwen2.5-7B belongsToFamily Qwen   (only roots store a family)")],
   "`ml:belongsToFamily owl:propertyChainAxiom ( ml:derivedFrom ml:belongsToFamily )` (OWL 2 RL rule prp-spo2), applied twice.",
   [((y, ML.belongsToFamily, fam), "Qwen2.5-Math-7B belongsToFamily Qwen"),
    ((x, ML.belongsToFamily, fam), "DeepSeek-R1-Distill-Qwen-7B belongsToFamily Qwen")])
n = M["NousResearch__Nous-Hermes-Llama2-13b"]; p = M["meta-llama__Llama-2-13b-hf"]
LL = F.value(p, ML.hasLicense); T = list(F.objects(n, ML.effectiveTier))[0]
ex(3, "License propagation (potential commercial-use restriction)",
   [((n, ML.hasLicense, F.value(n, ML.hasLicense)), f"Nous-Hermes-Llama2-13b hasLicense {lic(n)}  (tier 1 Permissive)"),
    ((n, ML.derivedFrom, p), "Nous-Hermes-Llama2-13b derivedFrom meta-llama/Llama-2-13b-hf"),
    ((p, ML.hasLicense, LL), f"meta-llama/Llama-2-13b-hf hasLicense {lic(p)}  (tier 2 Conditional)")],
   "SPARQL rule R4a (SPARQL_Queries/rules/R4a_license_conflict.rq): if an ancestor's tier rank > the model's own tier rank, the model is *potentially restricted* by that ancestor. Advisory only, not legal advice.",
   [((n, ML.potentiallyRestrictedBy, p), "Nous-Hermes-Llama2-13b potentiallyRestrictedBy meta-llama/Llama-2-13b-hf"),
    ((n, ML.restrictionLicense, LL), "Nous-Hermes-Llama2-13b restrictionLicense llama2"),
    ((n, ML.effectiveTier, T), "Nous-Hermes-Llama2-13b effectiveTier ConditionalTier  (rule R4b)")])
g = M["TheBloke__zephyr-7B-beta-GGUF"]; zb = M["HuggingFaceH4__zephyr-7b-beta"]
from rdflib import URIRef
d1 = URIRef("http://modellineage.example.org/resource/dataset/HuggingFaceH4__ultrachat_200k")
ex(4, "Indirect training data through a property chain",
   [((g, ML.derivedFrom, zb), "TheBloke/zephyr-7B-beta-GGUF derivedFrom HuggingFaceH4/zephyr-7b-beta"),
    ((zb, ML.trainedOn, d1), "HuggingFaceH4/zephyr-7b-beta trainedOn HuggingFaceH4/ultrachat_200k")],
   "`ml:indirectlyTrainedOn owl:propertyChainAxiom ( ml:descendsFrom ml:trainedOn )`.",
   [((g, ML.indirectlyTrainedOn, d1), "TheBloke/zephyr-7B-beta-GGUF indirectlyTrainedOn HuggingFaceH4/ultrachat_200k")])
q = M["Qwen__Qwen3-8B"]; qb = M["Qwen__Qwen3-8B-Base"]
DM = ML.DerivedModel
ex(5, "Defined-class membership (DerivedModel) and closed-world FoundationModel",
   [((q, ML.derivedFrom, qb), "Qwen3-8B derivedFrom Qwen3-8B-Base")],
   "`ml:DerivedModel owl:equivalentClass (ml:Model and (ml:derivedFrom some ml:Model))` (OWL 2 RL rule cls-svf1 / cls-int2); rule R5 (closed world): a Model with NO derivedFrom link is a `ml:FoundationModel`.",
   [((q, RDF.type, DM), "Qwen3-8B rdf:type DerivedModel"), ((qb, RDF.type, ML.FoundationModel), "Qwen3-8B-Base rdf:type FoundationModel")])

x6, y6, z6 = M["deepseek-ai__DeepSeek-R1-Distill-Llama-70B"], M["meta-llama__Llama-3.3-70B-Instruct"], M["meta-llama__Llama-3.1-70B"]
ex(6, "Root-cause restriction (rule R4c)",
   [((x6, ML.derivedFrom, y6), "DeepSeek-R1-Distill-Llama-70B derivedFrom meta-llama/Llama-3.3-70B-Instruct"),
    ((y6, ML.derivedFrom, z6), "Llama-3.3-70B-Instruct derivedFrom meta-llama/Llama-3.1-70B"),
    ((x6, ML.hasLicense, F.value(x6, ML.hasLicense)), "DeepSeek-R1-Distill-Llama-70B hasLicense mit (tier 1)"),
    ((z6, ML.hasLicense, F.value(z6, ML.hasLicense)), "meta-llama/Llama-3.1-70B hasLicense llama3.1 (tier 2)")],
   "Rule R4a flags BOTH Llama ancestors as restricting (tier 2 > tier 1). Rule R4c (SPARQL_Queries/rules/R4c_primary_restriction.rq) keeps only the ancestor that has no restricting ancestor above it: Llama-3.3-70B-Instruct descends from Llama-3.1-70B, so it is a pass-through.",
   [((x6, ML.primaryRestriction, z6), "DeepSeek-R1-Distill-Llama-70B primaryRestriction meta-llama/Llama-3.1-70B")])
open(os.path.join(R, "Results", "inference_examples.md"), "w").write("\n".join(out) + "\n"); print("ok - 6 inference examples verified")
