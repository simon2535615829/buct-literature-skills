"""Resolve an author's source ledger against the real files and the actual delivery."""
import argparse
import csv
import json
from pathlib import Path
from xml.etree import ElementTree as ET


def verify(rows, source_root, artifact):
    if not rows:
        raise ValueError("Empty evidence ledger")
    if artifact.suffix.lower()==".svg":
        objects={node.get("id") for node in ET.parse(artifact).iter() if node.get("id")}
    else:
        from pptx import Presentation
        objects={f"page-{i}" for i in range(1,len(Presentation(artifact).slides)+1)}
    checks=[]
    for row in rows:
        if row["object"] not in objects:
            raise ValueError(f"Object missing from delivered file: {row['object']}")
        file=(source_root/row["file"]).resolve()
        if not file.is_relative_to(source_root.resolve()) or not file.is_file():
            raise ValueError(f"Source unavailable: {row['file']}")
        if not row["locator"].strip():
            raise ValueError("Add the page/figure/table/record locator")
        if "record" in row:
            with file.open(encoding="utf-8-sig",newline="") as f:
                data=list(csv.DictReader(f))
            i=row["record"]
            if not 1<=i<=len(data) or data[i-1][row["column"]]!=str(row["raw"]):
                raise ValueError(f"Source cell changed: {row}")
            checked="exact csv cell"
        elif "line" in row:
            lines=file.read_text(encoding="utf-8-sig").splitlines()
            i=row["line"]
            if not 1<=i<=len(lines) or not row["quote"] or row["quote"] not in lines[i-1]:
                raise ValueError(f"Source passage changed: {row}")
            checked="literal passage on line"
        else:
            checked="object and source file exist; inspect cited location and scientific meaning"
        checks.append({"object":row["object"],"locator":row["locator"],"checked":checked})
    return checks


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("ledger","source_root","artifact"):
        p.add_argument(key,type=Path)
    a=p.parse_args()
    rows=json.loads(a.ledger.read_text(encoding="utf-8"))
    print(json.dumps(verify(rows,a.source_root,a.artifact),ensure_ascii=False,indent=2))
