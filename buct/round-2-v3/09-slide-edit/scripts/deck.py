"""Inspect actual PPTX layouts and objects, fill a template, or edit a starting deck."""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches


def inventory(prs):
    layouts = [{"master": m, "layout": j, "name": l.name,
                "slots": {p.placeholder_format.idx: p.name for p in l.placeholders}}
               for m, master in enumerate(prs.slide_masters)
               for j, l in enumerate(master.slide_layouts)]
    slides = []
    for n, s in enumerate(prs.slides, 1):
        shapes = []
        for shape in s.shapes:
            obj = {"id": shape.shape_id, "name": shape.name, "type": str(shape.shape_type)}
            if shape.has_text_frame:
                obj["text"] = shape.text
            if shape.has_table:
                obj["table"] = [[c.text for c in row.cells] for row in shape.table.rows]
            if shape.has_chart:
                obj["series"] = [x.name for x in shape.chart.series]
            if shape.is_placeholder:
                obj["slot"] = shape.placeholder_format.idx
            shapes.append(obj)
        slides.append({"page": n, "layout": s.slide_layout.name, "shapes": shapes})
    return {"layouts": layouts, "slides": slides}


def placeholder(slide, idx):
    try:
        return slide.placeholders[int(idx)]
    except KeyError as e:
        raise ValueError(f"Layout lacks placeholder idx={idx}") from e


def set_text(target, value):
    if not target.has_text_frame:
        raise ValueError(f"{target.name} does not hold text")
    target.text_frame.clear()
    lines = value.split("\n")
    for n, line in enumerate(lines):
        p = target.text_frame.paragraphs[0] if n == 0 else target.text_frame.add_paragraph()
        p.text = line


def fill_slide(slide, page, root):
    for k, value in page.get("slots", {}).items():
        set_text(placeholder(slide, k), value)
    for item in page.get("objects", []):
        box = [Inches(x) for x in item["box_inches"]]
        kind = item["type"]
        if kind == "table":
            cells = item["cells"]
            table = slide.shapes.add_table(len(cells), len(cells[0]), *box).table
            for r, row in enumerate(cells):
                if len(row) != len(cells[0]):
                    raise ValueError("Uneven table")
                for c, val in enumerate(row):
                    table.cell(r,c).text = str(val)
        elif kind == "chart":
            data = CategoryChartData()
            data.categories = item["categories"]
            for key, values in item["series"].items():
                if len(values) != len(data.categories):
                    raise ValueError("Mismatched series")
                data.add_series(key, values)
            slide.shapes.add_chart(getattr(XL_CHART_TYPE, item["chart_type"]), *box, data)
        elif kind == "picture":
            from PIL import Image
            src = root/item["file"]
            with Image.open(src) as image:
                w, h = image.size
            x, y, width, height = box
            scale = min(width / w, height / h)
            pw, ph = round(scale*w), round(scale*h)
            slide.shapes.add_picture(str(src), x+(width-pw)//2, y+(height-ph)//2, pw, ph)
        else:
            raise ValueError(f"Unsupported object type {kind}")
    if "notes" in page:
        slide.notes_slide.notes_text_frame.text = page["notes"]


def apply_edit(prs, change):
    from slides import resolve,visit
    change=resolve(prs,change)
    page = change["page"]
    if not 1 <= page <= len(prs.slides):
        raise ValueError(f"Invalid page {page}")
    slide = prs.slides[page-1]
    if change.get("surface") == "notes":
        if not slide.has_notes_slide:
            raise ValueError("No existing speaker notes on this slide")
        frame = slide.notes_slide.notes_text_frame
    else:
        shape = next(s for s in visit(slide.shapes) if s.shape_id == change["shape_id"])
        if shape.has_chart:
            from chart_value import chart_value
            return chart_value(shape.chart,change,replace=True)
        if "cell" in change:
            r,c = change["cell"]
            frame = shape.table.cell(r,c).text_frame
        else:
            frame = shape.text_frame
    old = change["from"]
    if not old:
        raise ValueError("Empty search text")
    matches = []
    for para in frame.paragraphs:
        # Breaks and fields are not part of a contiguous run of editable text.
        batch = []
        run_lookup = {run._r: run for run in para.runs}
        for element in [*para._p, None]:
            if element in run_lookup:
                batch.append(run_lookup[element])
                continue
            text = "".join(run.text for run in batch)
            at = text.find(old)
            while at != -1:
                matches.append((batch, at))
                at = text.find(old, at+1)
            batch = []
    if len(matches) != 1:
        raise ValueError("Search text is absent or ambiguous in the selected object")
    runs, start = matches[0]
    end = start+len(old)
    pos = 0
    for run in runs:
        value = run.text
        stop = pos+len(value)
        if pos < end and stop > start and value:
            left = value[:max(0,start-pos)]
            right = value[max(0,end-pos):]
            run.text = left+(change["to"] if pos<=start<stop else "")+right
        pos = stop


def run(plan, target):
    data = json.loads(plan.read_text(encoding="utf-8"))
    base = plan.parent/data["base"]
    if base.resolve() == target.resolve():
        raise ValueError("Keep the input deck")
    prs = Presentation(base)
    if data.get("drop_template_samples"):
        if data.get("edits"):
            raise ValueError("Sample removal is only for new decks")
        for item in list(prs.slides._sldIdLst):
            prs.part.drop_rel(item.rId)
            prs.slides._sldIdLst.remove(item)
    if set(data.get("protected_pages",[])) & {x['page'] for x in data.get('edits',[])}:
        raise ValueError("requested edit hits protected page")
    for change in data.get("edits", []):
        apply_edit(prs, change)
    for page in data.get("append", []):
        layout = prs.slide_masters[page.get("master",0)].slide_layouts[page["layout"]]
        fill_slide(prs.slides.add_slide(layout), page, plan.parent)
    if "expected_pages" in data and len(prs.slides) != data["expected_pages"]:
        raise ValueError(f"Unexpected page count {len(prs.slides)}")
    target.parent.mkdir(parents=True, exist_ok=True)
    prs.save(target)
    return inventory(Presentation(target))


def render(path, out):
    office = shutil.which("libreoffice") or shutil.which("soffice")
    if not office:
        raise RuntimeError("Office renderer missing; consult environment/resources.yaml")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        from signed_export import rendering_copy
        source=root/"input"/path.name
        source.parent.mkdir()
        rendering_copy(path,source)
        subprocess.run([office, "-env:UserInstallation="+(root/"profile").as_uri(),
                        "--headless", "--convert-to", "pdf", "--outdir", str(root),
                        str(source.resolve())], check=True, timeout=120)
        result = root/(path.stem+".pdf")
        if not result.is_file() or not result.read_bytes().startswith(b"%PDF"):
            raise RuntimeError("Fresh PDF export missing")
        shutil.copyfile(result, out/result.name)
    return {"pdf":result.name, "slide_count": len(Presentation(path).slides)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    for cmd, names in {"inspect":["deck"],"apply":["plan","output"],"render":["deck","directory"]}.items():
        group = sub.add_parser(cmd)
        for name in names:
            group.add_argument(name, type=Path)
    a = p.parse_args()
    if a.mode == "apply":
        report = run(a.plan, a.output)
    elif a.mode == "render":
        report = render(a.deck, a.directory)
    else:
        report = inventory(Presentation(a.deck))
    print(json.dumps(report, ensure_ascii=False, indent=2))
