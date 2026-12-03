"""Render a source-keyed treatment schematic and check each card in the exported files."""
import csv
import json
import re
import subprocess
import sys
import textwrap
import unicodedata
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image
from canvas import Canvas, el
from figure import export


def norm(text):
    return "".join(unicodedata.normalize("NFKC", text).casefold().split())


def verify(pdf, png, width, height, bodies):
    raw = subprocess.check_output(["pdftotext", "-bbox", str(pdf), "-"])
    page = ET.fromstring(raw).find(".//{*}page")
    pw, ph = float(page.get("width")), float(page.get("height"))
    words = [(float(w.get("xMin")) * width / pw, float(w.get("yMin")) * height / ph,
              w.text or "") for w in page.findall(".//{*}word")]
    with Image.open(png) as img:
        gray = img.convert("L")
        for (left, top, right, bottom), lines in bodies:
            region = norm(" ".join(word for x, y, word in words if left <= x < right and top <= y < bottom))
            box = (round(left*img.width/width), round(top*img.height/height),
                   round(right*img.width/width), round(bottom*img.height/height))
            ink = sum(gray.crop(box).histogram()[:145])
            if not ink or any(norm(line) not in region for line in lines):
                raise ValueError("Check exported panel body: " + " / ".join(lines))


def main(table, plan, output):
    with table.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    cfg = json.loads(plan.read_text(encoding="utf-8-sig"))
    key = cfg.get("key", "group")
    metric_key, unit_key = cfg.get("metric_column","metric"), cfg.get("unit_column","unit")
    groups = [r[key].strip() for r in rows]
    defs = cfg["groups"]
    if not groups or len(groups)!=len(set(groups)) or set(groups)!=set(defs):
        raise ValueError("Need exactly one meaning per source group: " + repr(groups))
    if cfg["reference"] not in groups:
        raise ValueError("Reference must be an observed group")
    if any(not val.strip() for val in defs.values()):
        raise ValueError("Supply the treatment meaning for each row")
    if "paper" in cfg:
        paper = Path(cfg["paper"])
        if not paper.is_absolute():
            paper = table.parent / paper
        lines = [norm(line) for line in paper.read_text(encoding="utf-8-sig").splitlines()]
        for group, phrase in defs.items():
            if not any(norm(phrase) in line and norm(group) in line for line in lines):
                raise ValueError(f"{group}: choose wording from a source line defining this group")
    metrics = {(r[metric_key].strip(),r[unit_key].strip()) for r in rows}
    if len(metrics)!=1:
        raise ValueError("Select the rows for one focal endpoint before plotting")
    metric,unit = metrics.pop()
    cards = []
    for g,r in zip(groups,rows):
        header = g + ("  ·  " + cfg.get("reference_label","Reference") if g==cfg["reference"] else "")
        value = r.get(cfg.get("value_column","published_mean"), "").strip()
        cards.append((header, [defs[g]] + ([f"{metric}: {value} {unit}"] if value else [])))
    cards.extend([(cfg.get("measurement_label","Measurement"), [f"{metric} ({unit})", cfg["measurement"]]),
                  (cfg.get("comparison_label","Comparison"), [cfg["comparison"]]),
                  (cfg.get("source_label","Evidence"), [cfg["source"]])])
    def wrap(s):
        return textwrap.wrap(s, width=78, break_long_words=False, break_on_hyphens=False)
    blocks = [(wrap(head), [line for s in body for line in wrap(s)]) for head,body in cards]
    title = wrap(cfg["title"])
    start = 40+len(title)*27
    heights = [22*len(head)+22*len(lines)+31 for head,lines in blocks]
    width,height = 1050,start+sum(h+12 for h in heights)+15
    canvas = Canvas(width,height,cfg["title"])
    canvas.text(canvas.labels,42,37,title,20,weight="bold")
    y = start
    bodies=[]
    centers=[]
    for i,((head,lines),h) in enumerate(zip(blocks,heights)):
        obj = el(canvas.nodes,"g",id=f"card-{i+1}")
        color = "#eaf3fc" if i<len(groups) else "#eaf5ed" if i==len(groups) else "#f9f3e7"
        el(obj,"rect",x=40,y=y,width=width-80,height=h,rx=10,fill=color,stroke="#647787")
        canvas.text(obj,62,y+25,head,16,weight="bold")
        bodies.append(((52,y+3,width-49,y+22*len(head)+7),head))
        body_y=y+28+22*len(head)
        canvas.text(obj,62,body_y,lines,15)
        bodies.append(((52,y+22*len(head)+7,width-49,y+h-3),lines))
        centers.append(y+h/2)
        y+=h+12
    for i,cy in enumerate(centers[:len(groups)]):
        canvas.edge(f"group-feed-{i+1}",[(40,cy),(20,cy)],cfg["source"],style="plain")
    my=centers[len(groups)]
    canvas.edge("groups-to-measurement",[(20,centers[0]),(20,my),(40,my)],cfg["source"])
    cy=centers[len(groups)+1]
    canvas.edge("measurement-to-comparison",[(width-40,my),(width-20,my),(width-20,cy),(width-40,cy)],cfg["source"])
    canvas.save(output)
    export(output,output.parent)
    verify(output.with_suffix(".pdf"),output.with_suffix(".png"),width,height,bodies)
    print(f"Verified {len(groups)} source groups and {len(cards)} rendered card titles and bodies.")


if __name__=="__main__":
    if len(sys.argv)!=4:
        sys.exit("design.py SOURCE.csv PLAN.json OUTPUT.svg")
    main(*(Path(arg) for arg in sys.argv[1:]))
