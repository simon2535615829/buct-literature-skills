"""Small SVG drawing surface for case-specific editable diagrams. Coordinates are in viewBox units."""
from xml.etree import ElementTree as E
from pathlib import Path
import math

NS = "http://www.w3.org/2000/svg"
E.register_namespace("", NS)


def el(parent, tag, **attrs):
    attrs = {k.replace("_","-"):str(v) for k,v in attrs.items() if v is not None}
    return E.SubElement(parent,"{%s}%s"%(NS,tag),attrs)


class Canvas:
    def __init__(self,w,h,title):
        self.root=E.Element("{%s}svg"%NS,{"width":str(w),"height":str(h),"viewBox":f"0 0 {w} {h}",
                                            "font-family":"Noto Sans CJK SC, DejaVu Sans, sans-serif"})
        el(self.root,"title").text=title
        self.defs=el(self.root,"defs")
        self.bg=el(self.root,"g",id="background")
        el(self.bg,"rect",x=0,y=0,width=w,height=h,fill="white")
        self.edges=el(self.root,"g",id="connections")
        self.nodes=el(self.root,"g",id="entities")
        self.labels=el(self.root,"g",id="annotations")

    def text(self,parent,x,y,lines,size=17,color="#19324a",anchor="start",weight="normal",id=None):
        lines=lines.split("\n") if isinstance(lines,str) else lines
        obj=el(parent,"text",x=x,y=y,font_size=size,fill=color,text_anchor=anchor,font_weight=weight,id=id)
        for i,line in enumerate(lines):
            el(obj,"tspan",x=x,dy=0 if i==0 else size*1.35).text=line
        return obj

    def panel(self,id,x,y,w,h,title):
        obj=el(self.bg,"g",id=id)
        el(obj,"rect",x=x,y=y,width=w,height=h,rx=8,fill="#f5f8fa",stroke="#b7c7cf")
        self.text(obj,x+14,y+25,title,15,weight="bold")
        return obj

    def node(self,id,x,y,w,h,label,source,fill="#e4f1ee"):
        obj=el(self.nodes,"g",id=id,data_source=source)
        el(obj,"rect",x=x,y=y,width=w,height=h,rx=8,stroke="#365767",fill=fill)
        lines=label.split("\n")
        self.text(obj,x+w/2,y+h/2+5-(len(lines)-1)*11,lines,16,anchor="middle")
        return obj

    def edge(self,id,points,source,style="arrow",uncertain=False,color="#355565"):
        if style not in {"arrow","inhibit","plain","open"} or len(points)<2:
            raise ValueError("Supply a supported edge and at least two points")
        obj=el(self.edges,"g",id=id,data_source=source)
        el(obj,"polyline",points=" ".join(f"{x},{y}" for x,y in points),fill="none",stroke=color,
           stroke_width=2.3,stroke_dasharray="6 4" if uncertain else None)
        (x0,y0),(x,y)=points[-2:]
        length=math.hypot(x-x0,y-y0)
        if not length:
            raise ValueError("Coincident edge endpoints")
        dx,dy=(x-x0)/length,(y-y0)/length
        if style=="inhibit":
            el(obj,"line",x1=x-6*dy,y1=y+6*dx,x2=x+6*dy,y2=y-6*dx,stroke=color,stroke_width=3)
        if style in {"arrow","open"}:
            base=(x-10*dx,y-10*dy)
            a=(base[0]-5*dy,base[1]+5*dx)
            b=(base[0]+5*dy,base[1]-5*dx)
            el(obj,"polyline",points=f"{a[0]},{a[1]} {x},{y} {b[0]},{b[1]}",
               stroke=color,fill=color if style=="arrow" else "none",stroke_width=2)
        return obj

    def save(self,path):
        path=Path(path)
        path.parent.mkdir(parents=True,exist_ok=True)
        E.ElementTree(self.root).write(path,encoding="utf-8",xml_declaration=True)
