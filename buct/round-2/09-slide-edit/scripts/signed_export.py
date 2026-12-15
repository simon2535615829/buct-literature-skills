"""Prepare a LibreOffice rendering copy for ordinary signed category bar charts."""
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as ET

C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"

def set_render_flag(parent, after):
    flag = parent.find(C+"invertIfNegative")
    if flag is None:
        flag = ET.Element(C+"invertIfNegative")
        index=max((i for i,c in enumerate(parent) if c.tag in {C+k for k in after}),default=-1)
        parent.insert(index+1,flag)
    flag.set("val","0")

def rendering_copy(source, target):
    changed=[]
    with ZipFile(source) as inp, ZipFile(target,"w") as out:
        for item in inp.infolist():
            data=inp.read(item)
            if item.filename.startswith("ppt/charts/") and item.filename.endswith(".xml") and "/_rels/" not in item.filename:
                chart=ET.fromstring(data)
                edited=False
                for group in chart.iter(C+"barChart"):
                    for series in group.findall(C+"ser"):
                        vals=series.find(C+"val")
                        if vals is None:continue
                        negative={p.get("idx") for p in vals.iter(C+"pt") if p.findtext(C+"v") and is_negative(p.findtext(C+"v"))}
                        if not negative:continue
                        set_render_flag(series,("idx","order","tx","spPr"))
                        for point in series.findall(C+"dPt"):
                            idx=point.find(C+"idx")
                            if idx is not None and idx.get("val") in negative and point.find(C+"invertIfNegative") is not None:
                                set_render_flag(point,("idx",))
                        edited=True
                if edited:
                    changed.append(item.filename)
                    data=ET.tostring(chart,encoding="UTF-8",xml_declaration=True,standalone=True)
            out.writestr(item,data)
    return changed

def is_negative(text):
    try:
        n=Decimal(text)
        return n.is_finite() and n<0
    except ArithmeticError:
        return False
