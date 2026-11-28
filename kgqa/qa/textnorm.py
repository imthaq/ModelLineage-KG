"""Normalise typographic characters LLMs like to emit (non-breaking hyphen U+2011, en/em dashes, fullwidth brackets) so that
model ids, citations and gold-regex checks behave the same for 'Llama-3.1-8B' and 'Llama\u20113.1\u20118B'."""
import re

_DASH = re.compile("[\u2010\u2011\u2012\u2013\u2212]")


def norm(text):
    t = _DASH.sub("-", text or "")
    t = t.replace("\u3010", "[").replace("\u3011", "]").replace("\u00a0", " ").replace("\u202f", " ")
    return t
