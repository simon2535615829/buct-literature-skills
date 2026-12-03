"""Append a sourced, editable qualitative trend to a mechanism diagram and check its PDF."""
import argparse,math,re,shutil,subprocess,textwrap,unicodedata
from pathlib import Path
from xml.etree import ElementTree as E
from figure import export
S="{http://www.w3.org/2000/svg}"
E.register_namespace("",S[1:-1])
def add(parent,tag,attrs,content=None):
    obj=E.SubElement(parent,S+tag,{k:str(v) for k,v in attrs.items()})
    obj.text=content
    return obj
def norm(s):return "".join(unicodedata.normalize("NFKC",s).casefold().split()).replace("−","-")
def lines(s,width):
    if any('\u4e00'<=c<='\u9fff' for c in s):
        return textwrap.wrap(s,max(7,width//2),break_long_words=True)
    return textwrap.wrap(s,width)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("svg",type=Path);ap.add_argument("output",type=Path)
    ap.add_argument("--kind",choices=("negative","peak"),required=True)
    for k in ("x","y","detail","source"):ap.add_argument("--"+k,required=True)
    ap.add_argument("--zh",action="store_true")
    a=ap.parse_args()
    if a.svg.resolve()==a.output.resolve():raise ValueError("Keep the original")
    root=E.parse(a.svg).getroot()
    vx,vy,w,h=map(float,root.get("viewBox").replace(","," ").split())
    if min(w,h)<=0:raise ValueError("Invalid original viewBox")
    zh=a.zh
    if a.kind=="negative":
        meaning="负相关（观测关联）" if zh else "Negative correlation (observed association)"
        shape=[(23,27),(72,43),(120,65)]
        direction="负相关" if zh else "Negative correlation"
    else:
        meaning="先上升，中段达峰，随后回落" if zh else "Rises to an intermediate peak, then falls"
        shape=[(23,65),(73,25),(120,64)]
        direction="中段达峰" if zh else "intermediate peak"
    relation=f"{a.x} / {a.y}"
    rows=[(meaning,19,"bold"),(relation,17,"bold")]
    for body in (a.detail,a.source):
        rows += [(t,14,"normal") for t in lines(body,65)]
    ht=max(118,32+25*len(rows))
    scale=w/760
    g=add(root,"g",{"id":"visible-trend-"+a.kind,"transform":f"translate({vx} {vy+h}) scale({scale})","font-family":"DejaVu Sans, sans-serif"})
    add(g,"rect",dict(x=0,y=0,width=760,height=ht,fill="white"))
    add(g,"polyline",{"points":"18,17 18,78 137,78","fill":"none","stroke":"#7f8994","stroke-width":2})
    add(g,"polyline",{"points":" ".join(f"{x},{y}" for x,y in shape),"fill":"none","stroke":"#246357","stroke-width":4})
    for i,(content,size,weight) in enumerate(rows):
        add(g,"text",{"x":154,"y":25+i*25,"fill":"#172d36","font-size":size,"font-weight":weight},content)
    add(g,"text",{"x":18,"y":99,"font-size":11,"fill":"#435c63"},"趋势示意" if zh else "Qualitative pattern")
    root.set("viewBox",f"{vx:g} {vy:g} {w:g} {h+ht*scale:g}")
    # Preserve the original width and its aspect ratio, including physical units.
    original=root.get("height","")
    m=re.fullmatch(r"([0-9.]+)(px|pt|in|cm|mm)?",original)
    if m:root.set("height",f"{float(m[1])*(h+ht*scale)/h:g}{m[2] or ''}")
    else:root.set("width",str(w));root.set("height",str(h+ht*scale))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    E.ElementTree(root).write(a.output,encoding="utf-8",xml_declaration=True)
    export(a.output,a.output.parent)
    if shutil.which("pdftotext"):
        text=norm(subprocess.check_output(["pdftotext",str(a.output.with_suffix(".pdf")),"-"]).decode("utf8"))
        for term in (direction,a.x,a.y,a.detail):
            if norm(term) not in text:raise ValueError("Check final PDF, missing visible text: "+term)
    print("Exported trend, check the rendered figure and cite object visible-trend-"+a.kind)
if __name__=="__main__":main()
