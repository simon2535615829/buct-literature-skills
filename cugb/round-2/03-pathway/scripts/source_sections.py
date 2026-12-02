"""Find contextual evidence in JATS body sections, figure captions and tables."""
import argparse
import re
from xml.etree import ElementTree as ET

def plain(element):
    return " ".join("".join(element.itertext()).split()) if element is not None else ""

def sections(source):
    root=ET.parse(source).getroot()
    for node in root.iter():
        node.tag=node.tag.split("}")[-1]
    body=root.find(".//body")
    if body is None:
        raise ValueError("No article body; use the rendered PDF or original text.")
    parents={child:parent for parent in body.iter() for child in parent}
    for node in body.iter():
        if node.tag not in {"p","fig","table-wrap"}:continue
        path=[]
        parent=parents.get(node)
        while parent is not None:
            if parent.tag in {"fig","table-wrap"}:break
            if parent.tag=="sec":path.append(plain(parent.find("title")))
            parent=parents.get(parent)
        if parent is not None:continue
        where=" / ".join(reversed(path))
        if node.tag=="p":
            yield where,plain(node)
        else:
            head=" ".join((where,plain(node.find("label"))))
            yield head,plain(node.find("caption"))
            if node.tag=="table-wrap":
                for row in node.iter("tr"):
                    yield head," | ".join(plain(c) for c in row if c.tag in {"th","td"})
                yield head,plain(node.find("table-wrap-foot"))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("xml");p.add_argument("pattern",help="case-insensitive regex; quotes protect spaces")
    p.add_argument("--section",default="");p.add_argument("--limit",type=int,default=12)
    args=p.parse_args()
    hits=0
    for index,(where,passage) in enumerate(sections(args.xml),1):
        if re.search(args.section,where,re.I) and re.search(args.pattern,passage,re.I):
            print(f"[{index} | {where}] {passage}")
            hits+=1
            if hits>=args.limit:break
