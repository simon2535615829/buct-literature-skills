from common import run

def notes(ctx):
    data = ctx.data
    required = data["required_fields"]
    sections = {s: [] for s in data["sections"]}
    seen, covered = set(), set()
    for n in data["notes"]:
        key = n["id"]
        if key in seen or n["section"] not in sections or not n["text"].strip():
            raise ValueError(f"Invalid note: {key}")
        seen.add(key)
        covered.add(n["field"])
        if n.get("state") == "unreported":
            if not n.get("searched"):
                raise ValueError(f"{key}: document search scope missing")
            ref = "查阅范围 " + n["searched"]
        else:
            ref = ctx.refs(n["evidence"])
        sections[n["section"]].append(f"- [{key}] {n['field']} · {n['text']} ({ref})")
    for f in sorted(set(required)-covered):
        ctx.issue(f, "Requested field has no note or documented gap")
    lines = []
    for summary in data.get("summary", []):
        if not summary["notes"] or set(summary["notes"])-seen:
            raise ValueError("Summary uses unknown or absent note IDs")
        lines.append(summary["text"] + " ["+", ".join(summary["notes"])+"]")
    for section, items in sections.items():
        if not items:
            ctx.issue(section,"Declared section not covered")
        lines += ["## " + section, *items]
    for e in ctx.evidence.values():
        lines.append(f"> [{e['id']}] {e['locator']} — {e['quote']}")
    return {"notes.md":"\n\n".join(lines), "cards.json":data["notes"]}

if __name__ == "__main__":
    run(notes)
