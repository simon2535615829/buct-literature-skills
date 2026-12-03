"""Read a whole paper table, including its named sections, then select exact rows and columns."""
import argparse
import csv
import json
import re
import subprocess
from pathlib import Path
from xml.etree import ElementTree as ET

def clean(s):
    return " ".join(s.split())
def txt(node):
    return clean("".join(node.itertext())) if node is not None else ""
def key(s):
    return clean(s).casefold()
def xml_tables(path):
    root=ET.parse(path).getroot()
    for e in root.iter():
        if isinstance(e.tag,str):e.tag=e.tag.rsplit("}",1)[-1]
    return {txt(w.find("label")):w for w in root.iter("table-wrap") if w.find(".//table") is not None}
def xml_grid(w):
    table=w.find(".//table")
    headers=[];rows=[];carry={};section=""
    header_ids={id(r) for h in table.findall("thead") for r in h.findall("tr")}
    # Some JATS correlation matrices place the axis names in an ordinary body row.
    trs=list(table.iter("tr"))
    if not header_ids and len(trs)>2:
        first=[txt(c) for c in trs[0] if c.tag in ("th","td")]
        row_keys={key(txt(r[0])) for r in trs[1:] if len(r)}
        if len(first)>2 and not first[0] and all(first[1:]) and sum(key(v) in row_keys for v in first[1:])>=max(2,len(first[1:])-1):
            header_ids.add(id(trs[0]))
    for i,tr in enumerate(table.iter("tr"),1):
        cells=[c for c in tr if c.tag in ("th","td")]
        if not cells:continue
        placed={col:v for col,(left,v) in carry.items()}
        carry={col:(left-1,v) for col,(left,v) in carry.items() if left>1}
        at=0
        for c in cells:
            while at in placed:at+=1
            v=txt(c)
            if c.find(".//bold") is not None and id(tr) not in header_ids and v:v+=" [bold]"
            if c.find(".//italic") is not None and id(tr) not in header_ids and v:v+=" [italic]"
            for col in range(at,at+int(c.get("colspan","1"))):
                placed[col]=v
                count=int(c.get("rowspan","1"))
                if count>1:carry[col]=(count-1,v)
            at+=int(c.get("colspan","1"))
        vals=[placed.get(col,"") for col in range(max(placed)+1)]
        if id(tr) in header_ids or (not rows and not headers and any(c.tag=='th' for c in cells)):
            headers.append(vals);continue
        column_keys={key(v) for h in headers for v in h[1:] if v}
        axis_member=key(vals[0]) in column_keys
        if not axis_member and vals[0] and len(set(v for v in vals if v))==1 and (len(cells)==1 or not any(vals[1:])):
            section=vals[0];continue
        rows.append((i,section,vals))
    width=max([len(a) for a in headers]+[len(a) for _,_,a in rows]+[0])
    names=[" / ".join(dict.fromkeys(a[i] for a in headers if i<len(a) and a[i])) or f"#{i+1}" for i in range(width)]
    return names,rows

def layout(path):
    if path.suffix.lower()==".pdf":
        data=subprocess.check_output(["pdftotext","-layout",str(path),"-"]).decode("utf8")
    else:data=path.read_text("utf-8-sig")
    return data.splitlines()

def source_index(path,table):
    if path.suffix.lower() in (".xml",".nxml",".jats"):
        names,rows=grid(path,table,None,None)
        return {"file":path.name,"table":table,"columns":names,
                "rows":[{"number":i,"section":s,"key":v[0]} for i,s,v in rows if v]}
    rows=[{"line":i,"text":s} for i,s in enumerate(layout(path),1) if s.strip()]
    return {"file":path.name,"table":table,"layout":rows}

def save_index(path,table,output):
    if output is None:return
    output.write_text(json.dumps(source_index(path,table),ensure_ascii=False,indent=2),"utf8")
    print(f"TABLE SOURCE = {path.name}, {table}. Use this exact file in the plotting plan. Its row inventory is saved to {output}.")
def chunks(s):
    return [c.strip() for c in re.split(r" {2,}|\t+",s.strip())]
def grid(path,table,section,header):
    if path.suffix.lower() in (".xml",".nxml",".jats"):
        tabs=xml_tables(path)
        matches=[w for n,w in tabs.items() if key(n)==key(table)]
        if len(matches)!=1:raise ValueError(f"Choose exact table label from {list(tabs)}")
        names,rows=xml_grid(matches[0])
    elif path.suffix.lower()==".csv":
        with path.open(encoding="utf-8-sig",newline="") as f:
            it=csv.reader(f);names=next(it);rows=[(i,"",r) for i,r in enumerate(it,2)]
    else:
        ls=layout(path)
        if not header:raise ValueError("Read layout first and supply --header-line (1-based); keep group and unit headers with the selected rows")
        names=chunks(ls[header-1]);rows=[];group=""
        for i,line in enumerate(ls[header:],header+1):
            if not line.strip():continue
            vals=chunks(line)
            if len(vals)==1:group=clean(vals[0]);continue
            rows.append((i,group,vals))
    return names,[(i,s,v) for i,s,v in rows if section is None or key(s)==key(section)]

def selected(path,table,section,header,requested,columns,correlations=False):
    names,rows=grid(path,table,section,header)
    out=[]
    for label in requested:
        matched=[(i,s,v) for i,s,v in rows if v and key(v[0])==key(label)]
        if len(matched)!=1:raise ValueError(f"{label!r}: {len(matched)} matching rows. Check table, section and full row key.")
        i,s,v=matched[0]
        if len(v)!=len(names):raise ValueError(f"R{i} has {len(v)} cells for {len(names)} columns. Check original layout.")
        for name in columns:
            ix=[int(name[1:])-1] if re.fullmatch(r"#\d+",name) else [j for j,n in enumerate(names) if key(n)==key(name)]
            if len(ix)!=1 or not 0<=ix[0]<len(v):raise ValueError(f"Ambiguous or missing column {name}: {names}")
            j=ix[0]
            cell=dict(file=path.name,table=table,section=s,row=v[0],row_number=i,column=names[j],column_number=j+1,raw=v[j])
            if correlations and not cell['raw'] and j and key(v[0])!=key(names[j]):
                axes={key(n) for n in names[1:]}
                peers=[(n,cv) for n,sect,cv in rows if sect==s and cv]
                if axes=={key(cv[0]) for _,cv in peers} and len(peers)==len(axes):
                    mirror=next(((n,cv) for n,cv in peers if key(cv[0])==key(names[j])),None)
                    idx=next((k for k,n in enumerate(names[1:],1) if key(n)==key(v[0])),None)
                    if mirror and idx and len(mirror[1])>idx and mirror[1][idx]:
                        n,cv=mirror
                        cell.update(requested_row=v[0],requested_column=names[j],row=cv[0],row_number=n,column=names[idx],column_number=idx+1,raw=cv[idx])
            out.append(cell)
    return out

def inspect(path,table=""):
    if path.suffix.lower() not in (".xml",".nxml",".jats"):
        for i,s in enumerate(layout(path),1):
            if s.strip():print(f"{i:>3} | {s}")
        return
    tabs=xml_tables(path)
    if not table:
        for n,w in tabs.items():print(n,txt(w.find("caption"))[:140])
        return
    w=next((w for n,w in tabs.items() if key(n)==key(table)),None)
    if w is None:raise ValueError(f"Available tables: {list(tabs)}")
    names,rows=xml_grid(w)
    print(table,txt(w.find('caption')))
    print("Columns:", " | ".join(f"#{i} {n}" for i,n in enumerate(names,1)))
    for i,s,v in rows:print(f"R{i} [{s}] "+" | ".join(v))
    print("Footnotes:",txt(w.find('table-wrap-foot')))

def verify_claims(source,claims):
    def identity(v):
        return tuple(v[k] for k in ("file","table","section","row","column_number"))
    expected={identity(v):v["raw"] for v in source}
    given={identity(v):v["raw"] for v in claims}
    if len(given)!=len(claims) or given!=expected:
        wrong=[(k,expected[k],given.get(k)) for k in expected if given.get(k)!=expected[k]]
        raise ValueError(f"Missing, duplicate or different plotted cells: {wrong}; extra keys: {given.keys()-expected.keys()}")
def preview(root,locator,output=None):
    """Show original row keys, not paragraph search hits, when the case identifies a table."""
    m=re.search(r"\b(?:Table\s+(S?\d+)|S(\d+)\s+Table)\b",locator,re.I)
    if not m:return
    label=(m[1] or 'S'+m[2]).upper()
    if label.startswith('S'):
        sources=[p for p in root.iterdir() if p.suffix.lower() in ('.txt','.pdf') and label.casefold() in p.stem.casefold()]
        text=next((p for p in sources if p.suffix.lower()=='.txt'),None)
        if sources:
            path=text or sources[0]
            save_index(path,'Supplement '+label,output)
            print("Original supplement layout:",path.name);inspect(path)
        else:print("Locate the supplementary table attachment; the main-text citation alone contains no cells.")
        return
    for path in sorted(root.glob('*')):
        if path.suffix.lower() not in ('.xml','.jats','.nxml'):continue
        name='Table '+label
        if any(key(n)==key(name) for n in xml_tables(path)):
            save_index(path,name,output)
            print("Original table:",path.name);inspect(path,name);return

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("mode",choices=["show","pick"]);ap.add_argument("file",type=Path)
    ap.add_argument("--table",default="");ap.add_argument("--section");ap.add_argument("--header-line",type=int)
    ap.add_argument("--rows",nargs="+");ap.add_argument("--columns",nargs="+");ap.add_argument("--out",type=Path)
    ap.add_argument("--check",type=Path,help="Compare the actual plotted-cell list with every requested source cell")
    a=ap.parse_args()
    if a.mode=="show":inspect(a.file,a.table)
    else:
        if not a.rows or not a.columns:ap.error("pick requires all requested --rows and --columns")
        data=selected(a.file,a.table,a.section,a.header_line,a.rows,a.columns)
        if a.check:verify_claims(data,json.loads(a.check.read_text('utf-8-sig')))
        body=json.dumps(data,ensure_ascii=False,indent=2)
        if a.out:a.out.write_text(body,'utf8')
        print(body)
