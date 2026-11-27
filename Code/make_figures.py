import os, collections
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.lines import Line2D
import networkx as nx
from rdflib import Graph, Namespace, RDF
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ML = Namespace("http://modellineage.example.org/ontology#")
g = Graph().parse(os.path.join(R, "RDF_Knowledge_Graph", "kg_full.ttl"))
TIER = {ML.UnknownTier: ("#9aa5b1", "License not stated"), ML.PermissiveTier: ("#2a9d8f", "Tier 1 permissive"), ML.ConditionalTier: ("#e9a23b", "Tier 2 conditional"), ML.NonCommercialTier: ("#c0392b", "Tier 3 non-commercial")}
mid = lambda n: str(g.value(n, ML.modelId)); short = lambda n: mid(n).split("/", 1)[1]
tier = {m: g.value(g.value(m, ML.hasLicense), ML.hasTier) for m in g.subjects(RDF.type, ML.Model)}
fam = {m: str(g.value(g.value(m, ML.belongsToFamily), ML.licenseId) or g.value(m, ML.belongsToFamily).split("/")[-1]) for m in tier}
gen = {m: int(g.value(m, ML.generation)) for m in tier}
restricted = {m for m, _ in g.subject_objects(ML.potentiallyRestrictedBy)}
D = nx.DiGraph([(b, m) for m, b in g.subject_objects(ML.derivedFrom)])
for m in tier: D.add_node(m)

# ---------- Fig 1: whole KG lineage overview ----------
fig, ax = plt.subplots(figsize=(11, 13)); pos = {}; y = 0; order = ["Llama", "Mistral", "Qwen", "Gemma"]; order += sorted(set(fam.values()) - set(order))   # families outside the four (e.g. "Other") still get a row
for f in order:
    roots = sorted([m for m in tier if fam[m] == f and gen[m] == 0], key=mid)
    for r in roots:
        comp = sorted([r] + list(nx.descendants(D, r)), key=lambda n: (gen[n], mid(n)))
        for i, n in enumerate(comp):
            pos[n] = (gen[n] * 4 + (i % 2) * 0.35, y - 0.0)  # temp
        # stack nodes of same generation vertically
        bygen = collections.defaultdict(list)
        for n in comp: bygen[gen[n]].append(n)
        h = max(len(v) for v in bygen.values())
        for gg, ns in bygen.items():
            for i, n in enumerate(ns): pos[n] = (gg * 4, y - i * 0.42)
        y -= (h * 0.42 + 0.5)
    y -= 1.2
# safety net: any model not reached above (odd family value, multi-parent corner case) gets its own block at the bottom
missing = sorted([n for n in tier if n not in pos], key=lambda n: (gen[n], mid(n)))
if missing:
    print("make_figures v2: %d model(s) placed in an extra block: %s" % (len(missing), ", ".join(short(n) for n in missing[:5])))
    y -= 1.0
    for i, n in enumerate(missing): pos[n] = (gen[n] * 4, y - i * 0.42)
    y -= len(missing) * 0.42
print("make_figures v2 running")
nx.draw_networkx_edges(D, pos, ax=ax, edge_color="#9aa5b1", arrows=True, arrowsize=7, width=0.6, alpha=0.8)
cols = [TIER[tier[n]][0] for n in D.nodes]
nx.draw_networkx_nodes(D, pos, ax=ax, node_color=cols, node_size=38, edgecolors=["#111" if n in restricted else "white" for n in D.nodes],
                       linewidths=[1.6 if n in restricted else 0.4 for n in D.nodes])
for n in D.nodes:
    if gen[n] == 0 and D.out_degree(n) >= 4: ax.text(pos[n][0] - 0.2, pos[n][1], short(n), ha="right", va="center", fontsize=7)
for f in order:
    ys = [pos[n][1] for n in tier if fam[n] == f and n in pos]
    if ys: ax.text(-4.2, (max(ys) + min(ys)) / 2, f.upper(), rotation=90, va="center", fontsize=13, fontweight="bold", color="#334")
ax.set_xlim(-5, max(13.5, max(gen.values()) * 4 + 1.5)); ax.set_title("ModelLineage-KG: %d models, columns = generation (0 = root, %d = deepest), node colour = declared license tier,\nblack ring = potentially restricted by a stricter ancestor license (inferred)" % (len(tier), max(gen.values())), fontsize=11)
ax.legend(handles=[Patch(color=c, label=l) for c, l in TIER.values()] + [Line2D([0], [0], marker="o", color="w", markerfacecolor="#ccc", markeredgecolor="#111", markeredgewidth=1.6, markersize=8, label="potentially restricted (R4a)")], loc="lower right")
ax.axis("off"); plt.tight_layout(); plt.savefig(os.path.join(R, "Visualization", "kg_lineage_overview.png"), dpi=170); plt.close()

# ---------- Fig 2: focused license-propagation subgraph ----------
focus = ["deepseek-ai/DeepSeek-R1-Distill-Llama-70B", "deepseek-ai/DeepSeek-R1-Distill-Llama-8B", "NousResearch/Nous-Hermes-Llama2-13b", "TheBloke/CodeLlama-7B-Instruct-GGUF", "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B"]
byid = {mid(m): m for m in tier}; keep = set()
for f in focus: keep |= {byid[f]} | nx.ancestors(D, byid[f])
S = D.subgraph(keep).copy(); fig, ax = plt.subplots(figsize=(15, 7.5))
cols_by_gen = collections.defaultdict(list)
for n in S: cols_by_gen[gen[n]].append(n)
pos = {}
for gg, ns in cols_by_gen.items():
    ns.sort(key=mid)
    for i, n in enumerate(ns): pos[n] = (gg * 5, -i * 1.6 + len(ns) * 0.8)
conf = [(m, a) for m, a in g.subject_objects(ML.potentiallyRestrictedBy) if m in S and a in S]
nx.draw_networkx_edges(S, pos, ax=ax, edge_color="#7b8794", arrowsize=14, width=1.3, node_size=900)
nx.draw_networkx_edges(nx.DiGraph([(a, m) for m, a in conf]), pos, ax=ax, edge_color="#c0392b", style="dashed", width=1.6, arrowsize=14, node_size=900, connectionstyle="arc3,rad=0.25")
nx.draw_networkx_nodes(S, pos, ax=ax, node_color=[TIER[tier[n]][0] for n in S], node_size=900,
                       edgecolors=["#111" if n in restricted else "white" for n in S], linewidths=[2.5 if n in restricted else 1 for n in S])
for n in S: ax.text(pos[n][0], pos[n][1] - 0.42, short(n), ha="center", va="top", fontsize=8, color="#111", fontweight="bold")
ax.set_title("License propagation: solid grey = derivedFrom (stored); dashed red = potentiallyRestrictedBy (inferred by rule R4a)\nMIT-declared models whose ancestors carry a stricter (tier 2) community licence", fontsize=11)
ax.legend(handles=[Patch(color=c, label=l) for c, l in TIER.values()], loc="upper right"); ax.set_xlim(-1.5, 16.5); ax.axis("off")
plt.tight_layout(); plt.savefig(os.path.join(R, "Visualization", "license_propagation_subgraph.png"), dpi=170); plt.close()

# ---------- Fig 3: ontology schema ----------
fig, ax = plt.subplots(figsize=(15, 9)); ax.set_xlim(0, 15); ax.set_ylim(0, 9); ax.axis("off")
B = {"Model": (6.2, 4.2), "FoundationModel": (3.6, 7.6), "DerivedModel": (7.2, 7.6), "FineTunedModel": (10.2, 8.6), "QuantizedModel": (10.2, 7.9), "AdapterModel": (10.2, 7.2), "MergedModel": (10.2, 6.5),
     "License": (1.7, 4.2), "LicenseTier": (1.7, 1.4), "ModelFamily": (4.6, 1.4), "Task": (7.6, 1.4), "Dataset": (10.4, 1.4), "Language": (13.2, 1.4), "Author": (13.2, 4.2), "SourceRecord": (13.2, 5.6), "FactType": (13.2, 8.0), "BaseLink": (10.2, 5.2)}
col = {"Model": "#264653", "FoundationModel": "#457b9d", "DerivedModel": "#457b9d", "FineTunedModel": "#8fb8de", "QuantizedModel": "#8fb8de", "AdapterModel": "#8fb8de", "MergedModel": "#8fb8de"}
for n, (x, y_) in B.items():
    c = col.get(n, "#e9a23b" if n in ("License", "LicenseTier") else "#2a9d8f")
    ax.add_patch(FancyBboxPatch((x - 0.95, y_ - 0.3), 1.9, 0.6, boxstyle="round,pad=0.04", fc=c, ec="white", lw=1.5)); ax.text(x, y_, n, ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
def arrow(a, b, label, rad=0.0, dy=0.0, color="#333", style="-|>", ls="-"):
    (x1, y1), (x2, y2) = B[a], B[b]
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle=style, color=color, lw=1.2, ls=ls, connectionstyle=f"arc3,rad={rad}", shrinkA=22, shrinkB=22))
    ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, label, fontsize=7.8, ha="center", color=color, bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.9))
for s in ("FoundationModel", "DerivedModel"): arrow(s, "Model", "subClassOf", color="#888", ls="--")
for s in ("FineTunedModel", "QuantizedModel", "AdapterModel", "MergedModel"): arrow(s, "DerivedModel", "", color="#888", ls="--")
ax.text(0.2, 0.75, "Model-to-Model links (not drawn): derivedFrom ⊑ descendsFrom (transitive; inverses hasDerivedModel / ancestorOf), potentiallyRestrictedBy (rule R4a), primaryRestriction (rule R4c)", fontsize=8, color="#c0392b")
arrow("Model", "License", "hasLicense (functional)", dy=0.12); arrow("License", "LicenseTier", "hasTier", dy=0)
arrow("Model", "ModelFamily", "belongsToFamily (property chain)", -0.1, dy=-0.1); arrow("Model", "Task", "supportsTask", dy=0.1)
arrow("Model", "Dataset", "trainedOn / indirectlyTrainedOn", 0.1, dy=-0.15); arrow("Model", "Language", "supportsLanguage", 0.15, dy=-0.2)
arrow("Model", "Author", "createdBy", dy=0.1); arrow("Model", "SourceRecord", "hasSource", dy=0.1); arrow("Model", "BaseLink", "hasBaseLink / linkTarget (edge evidence)", 0.12, dy=0.1); arrow("Model", "LicenseTier", "effectiveTier (R4b)", -0.25, dy=-0.9, color="#c0392b")
ax.text(0.2, 0.25, "Datatype properties: modelId, hubUrl, licenseId, rawLicense, tierRank, commercialUse, generation (inferred), verificationStatus, baseLinkSource, languageCode      FactType individuals: Stored / Inferred / LLMGenerated", fontsize=8, color="#444")
ax.set_title("ModelLineage-KG ontology (T-Box): 17 classes, 21 object properties, 10 datatype properties", fontsize=12)
plt.tight_layout(); plt.savefig(os.path.join(R, "Visualization", "ontology_schema.png"), dpi=170); plt.close(); print("figures done")
