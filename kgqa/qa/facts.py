"""A retrieved fact = one triple (or one computed row) with a stable id, provenance kind and a readable sentence."""
from dataclasses import dataclass, field, asdict
from typing import Optional

from rdflib import RDF, URIRef

from kgqa.paths import ML

KINDS = ("explicit", "inferred", "computed", "predicted")


@dataclass
class Fact:
    fid: str                      # F1, F2 ...
    text: str                     # sentence given to the LLM and shown to the user
    kind: str                     # explicit | inferred | computed | predicted
    module: str                   # retrieval module that produced it
    triple: Optional[tuple] = None        # (s, p, o) as short strings, None for computed rows
    evidence: str = ""            # e.g. base-link evidence level or Hub URL
    sort_key: tuple = field(default_factory=tuple, repr=False)

    def to_dict(self):
        d = asdict(self); d.pop("sort_key", None); return d


PRED_TEXT = {
    ML.hasLicense: "{s} declares license {o}",
    ML.hasTier: "license {s} is in {o}",
    ML.commercialUse: "commercial-use note of license {s}: {o}",
    ML.licenseId: "license {s} has id {o}",
    ML.supportsTask: "{s} supports task {o}",
    ML.createdBy: "{s} was published by {o}",
    ML.derivedFrom: "{s} is directly derived from {o}",
    ML.descendsFrom: "{s} descends from {o} (directly or through intermediate models)",
    ML.primaryFamily: "{s} belongs to model family {o}",
    ML.belongsToFamily: "{s} belongs to family {o}",
    ML.generation: "{s} is at generation {o} (0 = foundation model)",
    ML.verificationStatus: "verification status of {s}: {o}",
    ML.trainedOn: "{s} lists training dataset {o}",
    ML.indirectlyTrainedOn: "{s} inherits training dataset {o} from an ancestor",
    ML.supportsLanguage: "{s} supports language {o}",
    ML.effectiveTier: "{s} has effective license tier {o} (strictest tier across the model and its ancestors)",
    ML.potentiallyRestrictedBy: "{s} is potentially restricted by ancestor {o} (ancestor license tier is stricter than the model's own)",
    ML.primaryRestriction: "root-cause restricting ancestor of {s}: {o}",
    ML.restrictionLicense: "{s} is restricted by the license {o}",
    ML.unknownLicenseAncestor: "{s} has an ancestor whose license is not stated: {o}",
    ML.hasBaseLink: None,       # handled specially
    ML.linkTarget: None,
    ML.baseLinkSource: None,
}


def verbalize(store, s, p, o):
    """Triple -> (sentence, evidence). Returns (None, '') for triples that carry no information on their own."""
    if p == RDF.type:
        return f"{store.label(s)} is classified as {store.label(o)}", ""
    if p == ML.baseLinkSource:
        child, base = store.link_info(s)
        if child is None or base is None:
            return None, ""
        return f"the base link {store.label(child)} -> {store.label(base)} is documented as '{o}'", str(o)
    if p in (ML.hasBaseLink, ML.linkTarget):
        return None, ""
    tpl = PRED_TEXT.get(p)
    if tpl is None:
        return f"{store.label(s)} {store.label(p)} {store.label(o)}", ""
    obj = str(o) if not isinstance(o, URIRef) else store.label(o)
    return tpl.format(s=store.label(s), o=obj), ""
