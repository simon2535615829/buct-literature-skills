"""Correct one point by its exact CSV row and series, export, reopen and write its evidence."""
import argparse,csv,json,tempfile,shutil
from pathlib import Path
from pptx import Presentation
from chart_value import chart_value,number
from deck import apply_edit,render

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ("base","csv","out"):ap.add_argument(k,type=Path)
    for k in ("series","category","locator"):ap.add_argument("--"+k,required=True)
    ap.add_argument("--page",type=int,required=True)
    ap.add_argument("--shape-id",type=int)
    ap.add_argument("--csv-series");ap.add_argument("--csv-category")
    ap.add_argument("--old",required=True);ap.add_argument("--notes-old")
    ap.add_argument("--case",type=Path);ap.add_argument("--pdf",type=Path)
    ap.add_argument("--evidence",type=Path);ap.add_argument("--result",type=Path)
    a=ap.parse_args()
    if a.out.resolve()==a.base.resolve():raise ValueError("Keep original deck")
    with a.csv.open(encoding="utf-8-sig",newline="") as stream:
        reader=csv.DictReader(stream)
        col=a.csv_series or a.series;category=a.csv_category or reader.fieldnames[0]
        rows=[(i,row[col]) for i,row in enumerate(reader,1) if row[category]==a.category]
    if len(rows)!=1:raise ValueError("CSV must identify a unique category and series")
    record,raw=rows[0];number(raw)
    doc=Presentation(a.base)
    if not 1<=a.page<=len(doc.slides):raise ValueError("Invalid page")
    shapes=[s for s in doc.slides[a.page-1].shapes if s.has_chart and (a.shape_id is None or s.shape_id==a.shape_id)
            and a.series in [x.name for x in s.chart.series]]
    if len(shapes)!=1:raise ValueError("Select a unique native chart by --shape-id")
    target=shapes[0];point={"series":a.series,"category":a.category,"from":a.old,"to":raw}
    chart_value(target.chart,point,replace=True)
    if a.notes_old is not None:
        apply_edit(doc,{"surface":"notes","page":a.page,"from":a.notes_old,"to":raw})
    a.out.parent.mkdir(parents=True,exist_ok=True)
    doc.save(a.out)
    edited=next(s for s in Presentation(a.out).slides[a.page-1].shapes if s.shape_id==target.shape_id)
    address=chart_value(edited.chart,{**point,"from":raw})
    if a.pdf:
        with tempfile.TemporaryDirectory() as temp:
            render(a.out,Path(temp));a.pdf.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(Path(temp)/(a.out.stem+".pdf"),a.pdf)
    evidence=[dict(object=f"page-{a.page}",file=a.csv.name,locator=a.locator,record=record,column=col,raw=raw,
                   chart=dict(shape_id=target.shape_id,series=a.series,category=a.category,value=raw),workbook=address)]
    if a.evidence:a.evidence.write_text(json.dumps(evidence,ensure_ascii=False,indent=2),"utf8")
    if a.result:
        if not a.case:raise ValueError("Provide --case to preserve the case ID and contract")
        case=json.loads(a.case.read_text("utf-8-sig"))
        delivered=[p for p in (a.out,a.pdf,a.evidence) if p and p.is_file()]
        result={"case_id":case["case_id"],"output_paths":{p.suffix[1:]:str(p) for p in delivered}}
        for k,v in case.get("output_contract",{}).items():
            if isinstance(v,str):
                p=next((p for p in delivered if p.name==Path(v).name),None)
                if p:result[k]=str(p)
        a.result.write_text(json.dumps(result,ensure_ascii=False,indent=2),"utf8")
    print(json.dumps(evidence,ensure_ascii=False))
if __name__=="__main__":main()
