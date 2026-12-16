"""Check page mapping, visible text, notes and timing against a talk plan."""
import json,subprocess,sys,re
from pathlib import Path
from pptx import Presentation
def strings(shapes):
    for s in shapes:
        if s.has_text_frame: yield s.text
        if s.has_table:
            for row in s.table.rows:
                for c in row.cells: yield c.text
        if hasattr(s,'shapes'): yield from strings(s.shapes)
def check(file,n,seconds,plan,pdf):
    prs=Presentation(file); rows=json.loads(Path(plan).read_text('utf8'))
    errors=[]
    if len(rows)!=n or len(prs.slides)!=n: errors.append('page count')
    if sum(r['seconds'] for r in rows)!=seconds: errors.append('duration')
    for i,(slide,r) in enumerate(zip(prs.slides,rows),1):
        text='\n'.join(strings(slide.shapes))
        if not r['source'] or r['seconds']<=0: errors.append([i,'plan'])
        if r.get('layout',slide.slide_layout.name)!=slide.slide_layout.name: errors.append([i,'layout'])
        if not slide.has_notes_slide or not slide.notes_slide.notes_text_frame or not slide.notes_slide.notes_text_frame.text.strip(): errors.append([i,'notes'])
        if slide.shapes.title and r['title'].strip()!=slide.shapes.title.text.strip(): errors.append([i,'title'])
        for phrase in [r['title']]+r.get('must',[]):
            if not phrase or phrase not in text: errors.append([i,'missing',phrase])
    info=subprocess.check_output(['pdfinfo',pdf]).decode(errors='replace')
    if int(re.search(r'Pages:\s+(\d+)',info).group(1))!=n: errors.append('render count')
    print(json.dumps(dict(pages=len(prs.slides),issues=errors),ensure_ascii=False))
    return bool(errors)
if __name__=='__main__':
    a,b,c,d,e=sys.argv[1:]
    sys.exit(check(a,int(b),int(c),d,e))
