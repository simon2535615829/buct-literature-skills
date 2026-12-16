"""Audit a delivered presentation and its PDF without writing either original."""
from pathlib import Path
from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
import json,sys,hashlib,subprocess,re,unicodedata

def sha(blob):return hashlib.sha256(blob).hexdigest()
def norm(text):return re.sub(r'\s+','',unicodedata.normalize('NFKC',text))
def shapes(seq):
    for shape in seq:
        yield shape
        if hasattr(shape,'shapes'):yield from shapes(shape.shapes)
def snapshot(slide):
    data={}
    for s in shapes(slide.shapes):
        obj=dict(type=str(s.shape_type))
        if s.has_text_frame:obj['text']=s.text
        if s.has_table:obj['table']=[[c.text for c in r.cells] for r in s.table.rows]
        if s.has_chart:
            obj['series']=[dict(name=a.name,values=list(a.values)) for a in s.chart.series]
            obj['chart']=sha(s.chart.part.blob)
            obj['books']=[sha(r.target_part.blob) for r in s.chart.part.rels.values() if not r.is_external and r.reltype==RT.PACKAGE]
        if hasattr(s,'image') and s._element.xpath('.//a:blip/@r:embed'):obj['image']=sha(s.image.blob)
        data[str(s.shape_id)]=obj
    data['notes']=slide.notes_slide.notes_text_frame.text if slide.has_notes_slide and slide.notes_slide.notes_text_frame else ''
    return data

def theme(layout):
    part=layout.slide_master.part.part_related_by(RT.THEME)
    return sha(part.blob)

def pdf_page(file,n):
    return subprocess.check_output(['pdftotext','-f',str(n),'-l',str(n),'-layout',str(file),'-'],timeout=30).decode('utf8','replace')

def run(plan,final,pdf,out):
    cfg=json.loads(plan.read_text('utf8'))
    deck=Presentation(final)
    src=Presentation(plan.parent/cfg['starting']) if cfg.get('starting') else None
    template=Presentation(plan.parent/cfg['template']) if cfg.get('template') else None
    info=subprocess.check_output(['pdfinfo',str(pdf)]).decode('utf8','replace')
    count=int(re.search(r'Pages:\s*(\d+)',info).group(1))
    if count!=len(deck.slides) or count!=len(cfg['pages']):raise ValueError('count mismatch between PDF, PPTX and plan')
    rows=[];errors=[]
    if template and (deck.slide_width,deck.slide_height)!=(template.slide_width,template.slide_height):
        errors.append('wrong slide dimensions')
    if 'seconds' in cfg and sum(p['seconds'] for p in cfg['pages'])!=cfg['seconds']:errors.append('time mismatch')
    for n,(slide,p) in enumerate(zip(deck.slides,cfg['pages']),1):
        objs=snapshot(slide); layout=slide.slide_layout
        page={'page':n,'layout':layout.name,'theme_sha256':theme(layout),'master':str(layout.slide_master.part.partname),'items':objs}
        rows.append(page)
        text=pdf_page(pdf,n)
        page['pdf_text']=text
        for phrase in p.get('visible',[]):
            if not norm(phrase) or norm(phrase) not in norm(text):errors.append([n,'not found in PDF text layer',phrase])
        if p.get('notes_include') and norm(p['notes_include']) not in norm(objs['notes']):errors.append([n,'notes'])
        if src:
            old=snapshot(src.slides[p.get('original_page',n)-1])
            changed=sorted(key for key in set(old)|set(objs) if old.get(key)!=objs.get(key))
            page['diff']={k:{'before':old.get(k),'after':objs.get(k)} for k in changed}
            if 'allow' in p:
                unexpected=set(changed)-set(map(str,p['allow']))
                if unexpected:errors.append([n,'unplanned content changes',sorted(unexpected)])
            for key in p.get('must_change',[]):
                if str(key) not in changed:errors.append([n,'expected edit absent',key])
        if template:
            ref=template.slide_masters[p.get('master',0)].slide_layouts[p['layout']]
            if layout.name!=ref.name or theme(layout)!=theme(ref):errors.append([n,'wrong layout or theme'])
            def slots(l):return sorted((s.placeholder_format.idx,str(s.placeholder_format.type),s.left,s.top,s.width,s.height) for s in l.placeholders)
            if slots(layout)!=slots(ref):errors.append([n,'layout slot geometry mismatch'])
        for s in slide.shapes:
            bounds=(s.left,s.top,s.width,s.height)
            if None not in bounds:
                x,y,w,h=bounds
                if min(x,y)<-9144 or x+w>deck.slide_width+9144 or y+h>deck.slide_height+9144:
                    page.setdefault('review_outside_slide',[]).append(s.shape_id)
        page['evidence']=[]
        for cite in p.get('evidence',[]):
            f=plan.parent/cite['file']; q=cite['quote']
            body=pdf_page(f,cite['page']) if f.suffix.lower()=='.pdf' else f.read_text('utf8')
            found=bool(norm(q)) and norm(q) in norm(body)
            page['evidence'].append(dict(**cite,matched=found,sha256=sha(f.read_bytes())))
            if not found:errors.append([n,'source quote unresolved',cite.get('page')])
    report=dict(pptx=sha(final.read_bytes()),pdf=sha(pdf.read_bytes()),pages=rows,issues=errors)
    if out.resolve() in (pdf.resolve(),final.resolve(),plan.resolve()):raise ValueError('separate review path needed')
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print('page review',len(rows),errors)
    return int(bool(errors))
if __name__=='__main__':sys.exit(run(*map(Path,sys.argv[1:])))
