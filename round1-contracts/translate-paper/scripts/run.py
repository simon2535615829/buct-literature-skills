import re
from collections import Counter

# Match whole scientific tokens before individual numbers. Differences are review flags.
LOCK = re.compile(r"\\\([^\\]*?\\\)|\$[^$\n]+\$|\\(?:cite|ref|eqref)\{[^}]+\}|\[\d+(?:\s*[,–-]\s*\d+)*\]|[−+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[Ee][+-]?\d+)?(?:\s*(?:%|°C|kg|mg|μm|µm|nm|mm|mL|Hz|kPa|MPa|ms|km))?")
def signatures(text):
    return Counter(re.sub(r"\s+", "", t).replace("−", "-").replace("µ","μ") for t in LOCK.findall(text))

def check_tokens(ctx, key, old, new, protected):
    a, b = signatures(old), signatures(new)
    if a != b:
        ctx.issue(key, f"Verify quantities, equations or references: removed {dict(a-b)}, added {dict(b-a)}")
    for term in protected:
        if old.count(term) != new.count(term):
            ctx.issue(key, f"Protected literal changed: {term}")

from common import run
from quantities import quantities


def translate(ctx):
    d = ctx.data
    blocks = d["source_blocks"]
    ids = [s["id"] for s in blocks]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("source_blocks needs unique paragraph IDs")
    translations = {}
    for item in d["translations"]:
        key = item["id"]
        if key not in ids or key in translations:
            raise ValueError(f"Unexpected or duplicate translated block: {key}")
        translations[key] = item["text"]
    text, aligned = [], []
    for b in blocks:
        key, original = b["id"], b["text"]
        new = translations.get(key, "")
        if not new.strip():
            ctx.issue(key, "Missing translation")
        check_tokens(ctx, key, original, new, b.get("protect", []))
        if Counter(quantities(original)) != Counter(quantities(new)):
            ctx.issue(key, "Verify measured values, comparison signs, units and their assignment to groups")
        for label, pattern in (
            ("negation", r"\b(?:not|never|without|no)\b|未|不|无|没有|并非"),
            ("qualification", r"\b(?:might|may|could|possibly|suggests?)\b|可能|或许|提示"),
        ):
            if re.search(pattern, original, re.I) and not re.search(pattern, new, re.I):
                ctx.issue(key, f"Check {label} against original (lexical screening)")
        for term in b.get("terms", []):
            item = d["glossary"][term]
            if term not in original or item["target"] not in new:
                ctx.issue(key, f"Review glossary entry {term}: expected {item['target']}")
        aligned.append(dict(b, translation=new))
        text.extend([f"### {key} · {b['locator']}", original, new or "[待译]"])
    return {"bilingual.md": "\n\n".join(text), "alignment.json": aligned, "glossary.json": d["glossary"]}


if __name__ == "__main__":
    run(translate)
