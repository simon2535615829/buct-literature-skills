"""Attach actual target layouts to existing slide parts, leaving their media, notes and charts in place."""
import argparse
import json
import posixpath as pp
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as X
from pptx import Presentation

P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
ns = {"p":P, "a":A, "r":R}


def xml(element):
    return X.tostring(element, encoding="UTF-8", xml_declaration=True, standalone=True)


def relfile(part):
    return pp.join(pp.dirname(part), "_rels", pp.basename(part)+".rels")


def resolved(owner, link):
    return (link.lstrip("/") if link.startswith("/") else pp.normpath(pp.join(pp.dirname(owner),link)))


def migrate(start, template, plan, out):
    if out.resolve() in {start.resolve(), template.resolve()}:
        raise ValueError("Preserve both original files")
    with ZipFile(start) as z:
        src = {n:z.read(n) for n in z.namelist()}
    with ZipFile(template) as z:
        tpl = {n:z.read(n) for n in z.namelist()}
    dest_ct = X.fromstring(src["[Content_Types].xml"])
    tpl_ct = X.fromstring(tpl["[Content_Types].xml"])
    overrides = {e.get("PartName"):e.get("ContentType") for e in tpl_ct if e.get("PartName")}
    defaults = {e.get("Extension"):e.get("ContentType") for e in tpl_ct if e.get("Extension")}
    copied = {}

    def copy_part(old):
        if old in copied:
            return copied[old]
        new = "ppt/cugbTemplate/"+old
        if new in src:
            raise ValueError(f"Imported part name collision: {new}")
        copied[old] = new
        src[new] = tpl[old]
        content_type = overrides.get("/"+old) or defaults[old.rsplit(".",1)[-1]]
        X.SubElement(dest_ct, "{%s}Override"%CT, PartName="/"+new, ContentType=content_type)
        if relfile(old) in tpl:
            links = X.fromstring(tpl[relfile(old)])
            for link in links:
                if link.get("TargetMode") != "External":
                    imported = copy_part(resolved(old,link.get("Target")))
                    link.set("Target", pp.relpath(imported,pp.dirname(new)))
            src[relfile(new)] = xml(links)
        return new

    config = json.loads(plan.read_text(encoding="utf-8"))
    original, target = Presentation(start), Presentation(template)
    if len(config["pages"]) != len(original.slides):
        raise ValueError("Provide one layout mapping per existing page in presentation order")
    size_changed = (original.slide_width,original.slide_height)!=(target.slide_width,target.slide_height)
    pres = "ppt/presentation.xml"
    pr = X.fromstring(src[pres])
    size = pr.find("p:sldSz", ns)
    size.set("cx",str(target.slide_width))
    size.set("cy",str(target.slide_height))
    links = X.fromstring(src[relfile(pres)])
    master_list = pr.find("p:sldMasterIdLst", ns)
    used = set()
    master_ids = {int(v.get("id")) for v in master_list}
    # Master and layout numeric IDs share the high range. Allocate unique imported IDs.
    ooxml_ids = master_ids.copy()
    for m in original.slide_masters:
        ooxml_ids.update(int(v.get("id")) for v in m._element.xpath("./p:sldLayoutIdLst/p:sldLayoutId"))
    next_id = max(ooxml_ids | {2147483647}) + 1
    def alloc():
        nonlocal next_id
        if next_id > 4294967295:
            next_id = 2147483648
        while next_id in ooxml_ids:
            next_id += 1
        value = next_id
        ooxml_ids.add(value)
        next_id += 1
        return str(value)
    log = []
    for n,(s, cfg) in enumerate(zip(original.slides, config["pages"]),1):
        master = target.slide_masters[cfg.get("master",0)]
        layout = master.slide_layouts[cfg["layout"]]
        expected_name = cfg.get("expected_layout")
        if expected_name is not None and layout.name != expected_name:
            raise ValueError(f"Page {n}: selected {layout.name!r}, expected {expected_name!r}")
        ml = str(master.part.partname).lstrip("/")
        if ml not in used:
            used.add(ml)
            mpart = copy_part(ml)
            mx = X.fromstring(src[mpart])
            for lid in mx.findall("p:sldLayoutIdLst/p:sldLayoutId",ns):
                lid.set("id",alloc())
            src[mpart] = xml(mx)
            rid = "rIdCugb"+str(len(used))
            if any(r.get("Id")==rid for r in links):
                raise ValueError("Target master relationship ID already used")
            X.SubElement(links,"{%s}Relationship"%REL,Id=rid,Type=R+"/slideMaster",
                         Target=pp.relpath(mpart,"ppt"))
            X.SubElement(master_list,"{%s}sldMasterId"%P,id=alloc(),attrib={"{%s}id"%R:rid})
        part = str(s.part.partname).lstrip("/")
        lx = X.fromstring(src[relfile(part)])
        dest = copy_part(str(layout.part.partname).lstrip("/"))
        layoutlink = next(r for r in lx if r.get("Type").endswith("/slideLayout"))
        layoutlink.set("Target",pp.relpath(dest,pp.dirname(part)))
        src[relfile(part)] = xml(lx)
        page = X.fromstring(src[part])
        valid = {v.placeholder_format.idx:v for v in layout.placeholders}
        seen_slots = set()
        for shape in page.find("p:cSld/p:spTree",ns):
            ph = shape.find(".//p:ph",ns) if shape.tag != "{%s}grpSp"%P else None
            if ph is None:
                continue
            old = ph.get("idx","0")
            idx = int(cfg.get("slots",{}).get(old,old))
            if idx not in valid or idx in seen_slots:
                raise ValueError(f"Page {n}: incompatible or duplicated slot {old} -> {idx}")
            seen_slots.add(idx)
            dst = valid[idx]._element.xpath(".//p:ph")[0]
            ph.attrib.clear()
            ph.attrib.update(dst.attrib)
            if cfg.get("inherit_geometry",True):
                for x in shape.xpath("./p:spPr/a:xfrm",namespaces=ns):
                    x.getparent().remove(x)
        if cfg.get('boxes'):
            # Explicit boxes are in inches; free objects otherwise keep native source dimensions.
            for shape_id, rect in cfg.get("boxes",{}).items():
                shapes = page.xpath("./p:cSld/p:spTree/*[*/p:cNvPr/@id=$id]",namespaces=ns,id=shape_id)
                if len(shapes)!=1:
                    raise ValueError(f"Cannot locate free object {shape_id}")
                tr = shapes[0].xpath("./p:spPr/a:xfrm|./p:xfrm|./p:grpSpPr/a:xfrm",namespaces=ns)
                if len(tr)!=1:
                    raise ValueError("Cannot locate the object's geometry")
                off,ext = tr[0].find("a:off",ns),tr[0].find("a:ext",ns)
                if len(rect)!=4 or min(rect[2:])<=0: raise ValueError('invalid width or height')
                x,y,w,h = (str(round(float(v)*914400)) for v in rect)
                off.set("x",x); off.set("y",y); ext.set("cx",w); ext.set("cy",h)
        src[part] = xml(page)
        log.append({"page":n,"target_layout":layout.name,"size_changed":size_changed,
                    "mapped_slots":sorted(seen_slots)})
    src[pres],src[relfile(pres)],src["[Content_Types].xml"] = xml(pr),xml(links),xml(dest_ct)
    out.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(out,"w",ZIP_DEFLATED) as z:
        for key,value in src.items():
            z.writestr(key,value)
    check = Presentation(out)
    for s,expected in zip(check.slides,log):
        if s.slide_layout.name != expected["target_layout"]:
            raise ValueError("Saved layout mismatch")
    return log


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("starting_deck","template","plan","output"):
        p.add_argument(key,type=Path)
    a=p.parse_args()
    print(json.dumps(migrate(a.starting_deck,a.template,a.plan,a.output), ensure_ascii=False,indent=2))
