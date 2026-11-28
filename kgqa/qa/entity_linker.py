"""Entity linking: find the models, datasets, tasks, families, languages and licenses a question talks about.

Order of matching (longest match first, matched text is removed so it cannot match twice):
  1. full Hub ids  org/name   -> model, dataset, or UNKNOWN id (looks like a model id but is not in the KG)
  2. repository names without the organisation (case / punctuation insensitive, e.g. "llama-3.1-8b")
  3. keywords for tasks, families, languages, license ids
"""
import re
from dataclasses import dataclass, field

from kgqa.paths import ML, TASK, LANG, FAMILY, DATASET

ID_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.\-]*/[A-Za-z0-9_][A-Za-z0-9_.\-]*")
squash = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())

TASK_WORDS = {
    r"summari[sz]": "summarization", r"translat": "translation", r"embedding|feature[- ]extraction": "feature-extraction",
    r"question[- ]answering": "question-answering", r"text[- ]generation": "text-generation",
    r"text[- ]classification|classifier|classification": "text-classification", r"token[- ]classification|\bner\b": "token-classification",
    r"rank(ing|er)": "text-ranking", r"sentence[- ]similarity": "sentence-similarity", r"fill[- ]mask": "fill-mask",
    r"vision|image[- ]text|multimodal": "image-text-to-text",
}
LANG_WORDS = {"english": "en", "french": "fr", "german": "de", "spanish": "es", "chinese": "zh", "japanese": "ja", "arabic": "ar",
              "hindi": "hi", "russian": "ru", "korean": "ko", "portuguese": "pt", "italian": "it", "dutch": "nl", "turkish": "tr", "urdu": "ur"}
FAMILY_WORDS = {"llama": "Llama", "mistral": "Mistral", "qwen": "Qwen", "gemma": "Gemma"}


@dataclass
class Linked:
    models: list = field(default_factory=list)       # [(hub_id, uri)]
    ambiguous: dict = field(default_factory=dict)     # alias text -> [hub ids]
    unknown_ids: list = field(default_factory=list)   # org/name strings that are not in the KG
    datasets: list = field(default_factory=list)      # [(label, uri)]
    tasks: list = field(default_factory=list)         # [uri]
    families: list = field(default_factory=list)
    languages: list = field(default_factory=list)
    license_ids: list = field(default_factory=list)   # e.g. ["mit", "apache-2.0"]
    not_task: bool = False                            # "task other than text generation"
    tiers: list = field(default_factory=list)         # ['NonCommercialTier'] etc. (license-tier constraint in the question)
    tier_scope: str = "declared"                      # 'declared' (own license) or 'effective' (incl. ancestors)

    def summary(self):
        return {"models": [m for m, _ in self.models], "unknown_ids": self.unknown_ids, "datasets": [d for d, _ in self.datasets],
                "tasks": [str(t).rsplit("/", 1)[-1] for t in self.tasks], "families": [str(f).rsplit("/", 1)[-1] for f in self.families],
                "languages": [str(l).rsplit("/", 1)[-1] for l in self.languages], "license_ids": self.license_ids,
                "negated_task": self.not_task, "tiers": self.tiers, "tier_scope": self.tier_scope, "ambiguous": self.ambiguous}


class EntityLinker:
    def __init__(self, store):
        self.store = store
        self.lower_ids = {k.lower(): k for k in store.model_ids}
        self.ds_lower = {k.lower(): k for k in store.dataset_ids}
        self.alias = {}                                   # squashed repo name -> [hub ids]
        for hub in store.model_ids:
            name = hub.split("/", 1)[1]
            for a in {squash(name), squash(re.sub(r"[-_.]hf$", "", name, flags=re.I))}:
                if len(a) >= 5:
                    self.alias.setdefault(a, []).append(hub)
        self.alias_order = sorted(self.alias, key=len, reverse=True)
        self.ds_alias = {squash(k.split("/", 1)[-1]): k for k in store.dataset_ids if len(squash(k.split("/", 1)[-1])) >= 5}
        self.langs = {code: LANG[code] for code in set(LANG_WORDS.values())}

    @staticmethod
    def _looks_like_model_id(low: str) -> bool:
        """org/name that is not a number pair, 'and/or' or a license list such as MIT/Apache."""
        if re.fullmatch(r"\d+/\d+|and/or|w/o|n/a", low) or re.match(r"(mit|apache)\b", low):
            return False
        return "/" in low

    def link(self, question: str) -> Linked:
        out = Linked()
        rest = question
        # 1. full ids
        for m in ID_RE.findall(question):
            cand = m.rstrip(".-")
            low = cand.lower()
            if low in self.lower_ids:
                hub = self.lower_ids[low]
                if hub not in [h for h, _ in out.models]:
                    out.models.append((hub, self.store.model_ids[hub]))
            elif low in self.ds_lower:
                hub = self.ds_lower[low]
                out.datasets.append((hub, self.store.dataset_ids[hub]))
            elif self._looks_like_model_id(low):
                out.unknown_ids.append(cand)
            else:
                continue                      # e.g. "MIT/Apache" - leave the text for the keyword step
            rest = rest.replace(m, " ")
        # 2. repo names / dataset names without organisation
        sq = squash(rest)
        for a in self.alias_order:
            if a in sq:
                hubs = self.alias[a]
                sq = sq.replace(a, "#" * len(a), 1)
                if len(hubs) == 1:
                    if hubs[0] not in [h for h, _ in out.models]:
                        out.models.append((hubs[0], self.store.model_ids[hubs[0]]))
                else:
                    out.ambiguous[a] = hubs
                    for h in hubs[:3]:
                        if h not in [x for x, _ in out.models]:
                            out.models.append((h, self.store.model_ids[h]))
        for a, hub in self.ds_alias.items():
            if a in sq and hub not in [d for d, _ in out.datasets]:
                out.datasets.append((hub, self.store.dataset_ids[hub])); sq = sq.replace(a, "#" * len(a), 1)
        # 3. keywords (on the text without matched ids; model names inside ids can no longer trigger a family)
        low = rest.lower()
        for pat, task in TASK_WORDS.items():
            if re.search(pat, low):
                out.tasks.append(TASK[task])
        out.not_task = bool(out.tasks) and bool(re.search(r"(other than|rather than|not|non-?|except|besides)\s+(for\s+)?(a\s+)?(task\s+)?(of\s+)?[\w\- ]{0,20}" + r"(text[- ]generation|generation)", low))
        if out.not_task and TASK["text-generation"] not in out.tasks:
            out.tasks.append(TASK["text-generation"])
        for w, fam in FAMILY_WORDS.items():
            if re.search(rf"\b{w}\b(?!-?\d)", low) and re.search(rf"\b{w}[- ]?(family|models?|based)\b|\bin the {w}\b|\b{w} (family|models)\b", low):
                out.families.append(FAMILY[fam])
        for w, code in LANG_WORDS.items():
            if re.search(rf"\b{w}\b", low):
                out.languages.append(LANG[code])
        # license-tier constraint ("non-commercial license", "restricted", "permissive")
        if re.search(r"non-?commercial|\bnc\b|cc-by-nc", low):
            out.tiers.append("NonCommercialTier")
        elif re.search(r"\bpermissive\b", low):
            out.tiers.append("PermissiveTier")
        elif re.search(r"\b(conditional|community)\b", low):
            out.tiers.append("ConditionalTier")
        if out.tiers and re.search(r"effective|ancestor|inherit|ultimately|upstream|restricted by", low):
            out.tier_scope = "effective"
        if re.search(r"\bmit\b", low):
            out.license_ids.append("mit")
        if re.search(r"\bapache\b", low):
            out.license_ids.append("apache-2.0")
        return out
