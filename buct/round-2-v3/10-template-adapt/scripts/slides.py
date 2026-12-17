"""Index source pages, identify editable text, or enumerate real master slots."""
import sys, json, re, subprocess, hashlib
from pathlib import Path

def index(src):
    if src.suffix.lower()=='.pdf':
        data=subprocess.check_output(['pdftotext','-layout','-enc','UTF-8',str(src),'-']).decode('utf8')
        pages=data.split('\f')
        if pages and not pages[-1].strip():pages.pop()
    else:
        pages=[src.read_text('utf-8-sig')]
    for n,page in enumerate(pages,1):
        if not page.strip():
            yield dict(page=n,needs_visual_read=True)
        for k,line in enumerate(page.splitlines(),1):
            if not line.strip():continue
            yield dict(page=n,line=k,text=line.strip(),refs=re.findall(r'(?i)(?:fig(?:ure)?\.?|table|图|表)\s*[ＳS]?\d+[a-z]?',line),
                       quantities=re.findall(r'[+−-]?\d+(?:\.\d+)?(?:[eE][+−-]?\d+)?(?:\s*[%％°μµa-zA-Z]+)?',line))

def visit(seq):
    for s in seq:
        yield s
        if hasattr(s,'shapes'):yield from visit(s.shapes)

def targets(prs):
    for n,slide in enumerate(prs.slides,1):
        for shape in visit(slide.shapes):
            loc=dict(page=n,shape_id=shape.shape_id)
            if shape.has_text_frame and shape.text:yield dict(loc,text=shape.text)
            if shape.has_table:
                for i,row in enumerate(shape.table.rows):
                    for j,c in enumerate(row.cells):
                        if not c.is_spanned:yield dict(loc,cell=[i,j],text=c.text)
            if shape.has_chart:
                for series in shape.chart.series:
                    yield dict(loc,series=series.name,values=list(series.values))
        if slide.has_notes_slide:
            f=slide.notes_slide.notes_text_frame
            if f:yield dict(page=n,surface='notes',text=f.text)

def resolve(prs,change):
    if 'shape_id' in change or change.get('surface')=='notes':return change
    text=change['from']
    if not text:raise ValueError('nonempty exact text required')
    found=[x for x in targets(prs) if x['page']==change['page'] and 'surface' not in x
           and text in x.get('text','') and ('cell' not in change or change['cell']==x.get('cell'))]
    if len(found)!=1:raise ValueError('Choose a unique shape_id and cell from the inventory')
    return {**change,**{k:v for k,v in found[0].items() if k in ('shape_id','cell')}}

def layouts(prs):
    for i,m in enumerate(prs.slide_masters):
        for j,l in enumerate(m.slide_layouts):
            slots=[]
            for s in l.placeholders:
                geo=[round(x/914400,3) if x is not None else None for x in (s.left,s.top,s.width,s.height)]
                slots.append(dict(idx=s.placeholder_format.idx,type=str(s.placeholder_format.type),box_inches=geo,name=s.name))
            yield dict(master=i,layout=j,name=l.name,slots=slots)

def export(src,dest,mode):
    if src.resolve()==dest.resolve():raise ValueError('preserve source')
    if mode=='source':records=index(src)
    else:
        from pptx import Presentation
        records={'objects':targets,'layouts':layouts}[mode](Presentation(src))
    result=dict(file=src.name,sha256=hashlib.sha256(src.read_bytes()).hexdigest(),records=list(records))
    dest.write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')

if __name__=='__main__':export(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[1])
