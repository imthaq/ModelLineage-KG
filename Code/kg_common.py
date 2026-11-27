"""Helpers shared by build_kg.py, expected_stats.py and prepare_from_hub.py (no rdflib needed)."""
import csv, os, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)
DATASET_CSV = os.environ.get("KG_DATASET") or P("Dataset", "curated_seed_models.csv")   # set KG_DATASET=Dataset/expanded_models.csv to build from the expanded dataset

FAMILIES = {"Llama": r"llama", "Mistral": r"mistral|mixtral", "Qwen": r"qwen", "Gemma": r"gemma"}
# ISO 639-1 codes (a Hub tag is only treated as a language if it is in this list)
ISO639_1 = set("""aa ab ae af ak am an ar as av ay az ba be bg bh bi bm bn bo br bs ca ce ch co cr cs cu cv cy da de dv dz ee el en eo es
et eu fa ff fi fj fo fr fy ga gd gl gn gu gv ha he hi ho hr ht hu hy hz ia id ie ig ii ik io is it iu ja jv ka kg ki kj kk kl km kn
ko kr ks ku kv kw ky la lb lg li ln lo lt lu lv mg mh mi mk ml mn mr ms mt my na nb nd ne ng nl nn no nr nv ny oc oj om or os pa pi
pl ps pt qu rm rn ro ru rw sa sc sd se sg si sk sl sm sn so sq sr ss st su sv sw ta te tg th ti tk tl tn to tr ts tt tw ty ug uk ur
uz ve vi vo wa wo xh yi yo za zh zu""".split())

def guess_family(model_id):
    s = model_id.lower()
    for fam, pat in FAMILIES.items():
        if re.search(pat, s): return fam
    return ""

def auto_license_row(raw):
    """Normalise a license string that is NOT in Dataset/license_normalization.csv (needed for real Hub data).
    Returns a row dict with the same keys as the CSV.  Rules are deliberately conservative and documented in the report."""
    r = (raw or "").strip().lower()
    key = r.split(":", 1)[1] if r.startswith("other:") else r
    lid = re.sub(r"[^a-z0-9.\-]+", "-", key).strip("-") or "unknown"
    if not r or r in ("other", "unknown", "none"):
        return dict(raw_license=raw, license_id="unknown", label="Unknown / not stated", tier="UnknownTier",
                    commercial_use="unknown - license not stated or only 'other'; check the model card")
    if re.search(r"(^|[-_.])nc([-_.]|$)|non-?commercial|research|cc-by-nc|academic", r):
        return dict(raw_license=raw, license_id=lid, label=raw, tier="NonCommercialTier", commercial_use="prohibited (non-commercial / research use)")
    if re.fullmatch(r"(apache-2\.0|mit|bsd(-\d-clause)?|isc|unlicense|cc0-1\.0|cc-by-4\.0|cc-by-sa-4\.0|wtfpl|bsl-1\.0|mpl-2\.0|lgpl.*|gpl.*|agpl.*|afl-3\.0|artistic-2\.0|zlib|ofl-1\.1|pddl|odc-by|odbl|cc-by-3\.0)", r):
        return dict(raw_license=raw, license_id=lid, label=raw, tier="PermissiveTier", commercial_use="allowed (attribution / copyleft terms may apply)")
    return dict(raw_license=raw, license_id=lid, label=raw, tier="ConditionalTier",
                commercial_use="conditional (custom or restricted terms apply; read the license)")

def load_licenses(rows):
    """raw license -> normalisation row; unseen strings are normalised by auto_license_row() instead of crashing."""
    lic = {r["raw_license"]: r for r in csv.DictReader(open(P("Dataset", "license_normalization.csv"), encoding="utf-8-sig"))}
    for r in rows:
        raw = r["raw_license"]
        if raw not in lic: lic[raw] = auto_license_row(raw)
    return lic

def load_gold_status():
    """model_id -> 'gold-verified' | 'base-link-from-card-text' (from Dataset/gold_set_to_verify.csv, checked by hand)."""
    path = P("Dataset", "gold_set_to_verify.csv")
    if not os.path.exists(path): return {}
    raw = open(path, "rb").read()
    try: text = raw.decode("utf-8-sig")
    except UnicodeDecodeError: text = raw.decode("cp1252")
    out = {}
    for r in csv.DictReader(text.splitlines()):
        mid, ok = r["model_id"].strip(), (r.get("correct? (Y/N)") or "").strip().upper()
        if ok == "Y": out[mid] = "gold-verified"
        elif ok == "N" and (r.get("kg_base_models") or "").strip() and not (r.get("verified_base_model") or "").strip() \
                and (r.get("verified_license") or "").strip() and not (r.get("verified_license") or "").lower().startswith("404"):
            out[mid] = "base-link-from-card-text"
    return out

def edge_source_map():
    """Evidence level of a base-model link, derived from the manual Hub check (edge-level provenance):
       gold-verified            -> 'hub-metadata'  (base shown in the Hub model tree / metadata)
       base-link-from-card-text -> 'card-text'     (documented only in the model card or paper)
       otherwise                -> 'unverified'"""
    status = load_gold_status()
    conv = {"gold-verified": "hub-metadata", "base-link-from-card-text": "card-text"}
    return status, (lambda mid: conv.get(status.get(mid), "unverified"))

def normalise_row(r, legacy=False):
    split = lambda s: [x.strip() for x in (s or "").split(";") if x.strip()]
    bases = split(r.get("base_models"))
    fam = (r.get("family_root") or "").strip()
    if not fam and not bases and not legacy: fam = guess_family(r["model_id"]) or "Other"
    rel = (r.get("relation") or "").strip()
    if bases and not rel and not legacy: rel = "finetune"          # never leave a derived model untyped (Q01 used to drop those silently)
    langs = split(r.get("languages"))
    if not legacy: langs = [l for l in langs if l in ISO639_1]
    return dict(model_id=r["model_id"].strip(), raw_license=(r.get("raw_license") or "").strip() or "unknown",
                pipeline_tag=(r.get("pipeline_tag") or "").strip() or "text-generation", bases=bases, relation=rel,
                datasets=split(r.get("datasets")), languages=langs, family_root=fam,
                base_source=(r.get("base_source") or "").strip())
