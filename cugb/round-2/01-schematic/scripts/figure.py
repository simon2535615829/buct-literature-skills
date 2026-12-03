"""Read back an editable SVG, apply named edits, and export the delivered file."""
import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path
from xml.etree import ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


def inspect(path):
    root = ET.parse(path).getroot()
    if root.tag != f"{{{SVG}}}svg":
        raise ValueError(f"No SVG root in {path}")
    by_id = {}
    for element in root.iter():
        key = element.get("id")
        if key:
            if key in by_id:
                raise ValueError(f"Duplicate id {key}")
            by_id[key] = element
    for element in root.iter():
        for value in element.attrib.values():
            for target in re.findall(r"url\(#([^)]+)\)", value):
                if target not in by_id:
                    raise ValueError(f"Broken SVG reference {target}")
    return root, by_id


def edit(source, plan, target):
    if source.resolve() == target.resolve():
        raise ValueError("Write the revision to a separate SVG")
    root, elements = inspect(source)
    changes = json.loads(plan.read_text(encoding="utf-8"))
    records = []
    for change in changes:
        element = elements[change["id"]]
        key = change["field"]
        before = element.text if key == "#text" else element.get(key)
        if key == "id" or before != change["from"]:
            raise ValueError(f"Cannot apply edit {change} to {before!r}")
        if key == "#text":
            element.text = change["to"]
        else:
            element.set(key, change["to"])
        records.append(change)
    target.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(target, encoding="utf-8", xml_declaration=True)
    inspect(target)
    return records


def export(source, out):
    root, elements = inspect(source)
    out.mkdir(parents=True, exist_ok=True)
    result = {"source": source.name, "viewBox": root.get("viewBox"),
              "editable_text_count": len(list(root.iter(f"{{{SVG}}}text"))),
              "named_objects": list(elements), "exports": []}
    for fmt in ("pdf", "png"):
        path = out / f"{source.stem}.{fmt}"
        # A failed conversion must not certify an old artifact.
        temp = out / f".{source.stem}.render.{fmt}"
        temp.unlink(missing_ok=True)
        if shutil.which("rsvg-convert"):
            subprocess.run(["rsvg-convert", "-f", fmt, "-o", str(temp), str(source)], check=True)
        elif shutil.which("inkscape"):
            subprocess.run(["inkscape", str(source), f"--export-filename={temp}"], check=True)
        else:
            import cairosvg
            getattr(cairosvg, f"svg2{fmt}")(url=str(source), write_to=str(temp))
        magic = b"%PDF-" if fmt == "pdf" else bytes.fromhex("89504e470d0a1a0a")
        with temp.open("rb") as stream:
            if stream.read(len(magic)) != magic:
                raise ValueError(f"Invalid {fmt}")
        temp.replace(path)
        result["exports"].append(path.name)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for command, args in {"inspect": ["svg"], "edit": ["svg", "plan", "target"],
                          "export": ["svg", "out"]}.items():
        parser = sub.add_parser(command)
        for arg in args:
            parser.add_argument(arg, type=Path)
    a = p.parse_args()
    if a.command == "edit":
        report = edit(a.svg, a.plan, a.target)
    elif a.command == "export":
        report = export(a.svg, a.out)
    else:
        root, items = inspect(a.svg)
        report = {k: {"tag": e.tag.split("}")[-1], "text": "".join(e.itertext()).strip()[:160]}
                  for k, e in items.items()}
    print(json.dumps(report, ensure_ascii=False, indent=2))
