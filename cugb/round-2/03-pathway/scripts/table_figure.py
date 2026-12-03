"""Draw observed profiles or signed associations directly from selected source cells."""
import argparse,json,re,textwrap
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as E
from table_rows import selected
from data_captions import bounds,grouping,scope_note
from figure import export

S="{http://www.w3.org/2000/svg}"
E.register_namespace("",S[1:-1])
COLORS=("#146b70","#ac531a","#644a91","#246296","#7d334e")
def el(parent,tag,**attrs):
    return E.SubElement(parent,S+tag,{k.replace('_','-'):str(v) for k,v in attrs.items()})
def label(parent,x,y,text,size=18,anchor="start",bold=False):
    e=el(parent,"text",x=x,y=y,font_size=size,text_anchor=anchor,fill="#192f40",font_weight="bold" if bold else "normal")
    e.text=str(text)
def lines(text,width):
    return textwrap.wrap(str(text),width if str(text).isascii() else max(12,int(width*.76)),break_long_words=True) or [""]
def measured(raw):
    m=re.match(r"^[ \s]*([+\-−]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)",raw)
    if not m:raise ValueError("Use the original cell to resolve missing, censored or non-numeric value: "+raw)
    return float(m[1].replace("−","-")),m[1]

def draw_legend(root,y,entries,lang,mode):
    """Copy each materialized series symbol. Normalize its geometry for the key."""
    zh=lang=='zh'
    group=el(root,'g',id='legend')
    label(group,42,y+18,'图例' if zh else 'Legend',18,bold=True)
    y+=43
    for index,(name,elements) in enumerate(entries.items(),1):
        row=el(group,'g',id=f'legend-{index}')
        for actual in elements:
            sample=deepcopy(actual)
            sample.attrib.pop('id',None)
            if sample.tag==S+'polyline':
                sample.set('points',f'45,{y} 95,{y}')
            elif sample.tag==S+'circle':
                sample.set('cx','70');sample.set('cy',str(y))
            elif sample.tag==S+'rect':
                sample.set('x','45');sample.set('y',str(y-6));sample.set('width','50')
            else:
                raise ValueError('Unsupported legend symbol: '+sample.tag)
            sample.set('data-source-symbol',actual.get('id'))
            row.append(sample)
        for line in lines(name,95):
            label(row,112,y+5,line,16);y+=23
        y+=6
    if mode=='correlations':
        label(group,42,y+5,'零线左侧为负，右侧为正。' if zh else 'Left of zero: negative. Right of zero: positive.',16)
        y+=24
    return y
def build(cfg,src,out,case):
    out.mkdir(parents=True,exist_ok=True)
    root=E.Element(S+"svg",{"width":"1160","font-family":"DejaVu Sans, sans-serif"})
    groups=[];evidence=[]
    mode=cfg['mode']
    zh=str(cfg.get('lang','')).startswith('zh') or bool(re.search(r'[\u3400-\u9fff]',cfg['title']))
    for sel in cfg['sets']:
        cells=selected(src/sel['file'],sel.get('table',''),sel.get('section'),sel.get('header_line'),sel['rows'],sel['columns'],mode=='correlations')
        for col,name in zip(sel['columns'],sel['columns'] if mode=='correlations' else sel.get('names',sel['columns']),strict=True):
            j=sel['columns'].index(col)
            series=cells[j::len(sel['columns'])]
            title=series[0].get('requested_column',series[0]['column']) if mode=='correlations' else name
            groups.append((title,series,series[0]['section']))
    if not groups or any(not cells for _,cells,_ in groups):raise ValueError("No plotted cells")
    bg=el(root,"rect",width=1160,height="100%",fill="white")
    y=38
    for s in lines(cfg['title'],68):label(root,40,y,s,26,bold=True);y+=34
    for s in lines(scope_note(cfg['context']),105):label(root,40,y,s,17);y+=24
    y+=10
    mode=cfg['mode']
    legend_entries={}
    series_colors={}
    for i,(name,cells,section) in enumerate(groups):
        g=el(root,'g',id=f'series-{i+1}')
        col=COLORS[i%len(COLORS)]
        label(g,42,y+19,name,19,bold=True);y+=35
        vals=[measured(c['raw']) for c in cells]
        if mode=='profile':
            series_name=f'{section} · {name}' if section and section.casefold() not in name.casefold() else name
            if series_name in legend_entries:
                raise ValueError('Give independently drawn profiles distinct names: '+series_name)
            low=min(0,min(v for v,_ in vals));high=max(0,max(v for v,_ in vals))
            span=high-low or 1.0
            left,right=125,1050
            pts=[(left+(right-left)*j/max(1,len(vals)-1),y+100-75*(v-low)/span) for j,(v,_) in enumerate(vals)]
            el(g,'line',x1=left,y1=y+100,x2=right,y2=y+100,stroke="#acb7bc")
            curve=el(g,'polyline',id=f'curve-{i+1}',points=' '.join(f'{x:.2f},{v:.2f}' for x,v in pts),fill="none",stroke=col,stroke_width=3)
            for j,((x,h),(value,shown),cell) in enumerate(zip(pts,vals,cells)):
                obj=f's{i+1}-r{j+1}';pt=el(g,'g',id=obj)
                point=el(pt,'circle',id=obj+'-dot',cx=x,cy=h,r=5,fill=col)
                if j==0:legend_entries[series_name]=(curve,point)
                label(pt,x,h-10,shown,17,'middle',True)
                label(pt,x,y+123,cell['row'],16,'middle')
                evidence.append(dict(object=obj,**cell))
            y+=157
        elif mode=='correlations':
            for j,((value,shown),cell) in enumerate(zip(vals,cells)):
                if abs(value)>1:raise ValueError("Correlation coefficient is outside [-1,1]")
                obj=f's{i+1}-r{j+1}';pt=el(g,'g',id=obj)
                row=cell.get('requested_row',cell['row'])
                column=cell.get('requested_column',cell['column'])
                label(pt,55,y+15,row+' × '+column,17)
                zero=685;end=zero+300*value
                el(pt,'line',x1=zero,y1=y-7,x2=zero,y2=y+26,stroke="#566774")
                row_key=' · '.join(filter(None,(section,row)))
                if row_key not in series_colors:
                    series_colors[row_key]=COLORS[len(series_colors)%len(COLORS)]
                bar=el(pt,'rect',id=obj+'-bar',x=min(zero,end),y=y,width=max(.5,abs(end-zero)),height=12,fill=series_colors[row_key])
                legend_entries.setdefault(row_key,(bar,))
                signed=('+' if value>0 and not shown.startswith('+') else '')+shown
                label(pt,end+(-8 if value<0 else 8),y+13,signed,17,'end' if value<0 else 'start',True)
                evidence.append(dict(object=obj,**cell));y+=39
            y+=15
        else:raise ValueError("mode must be profile or correlations")
        if mode=='profile':
            for fact in filter(None,(bounds(series_name,cells,vals,zh),grouping(cells,zh))):
                for s in lines(fact,105):label(g,42,y,s,16);y+=23
            y+=8
    for j,note in enumerate(cfg.get('notes',[])):
        obj=f'note-{j+1}'
        if not (src/note['file']).is_file() or not note['locator'].strip():raise ValueError("Missing note source")
        quote=note.get('quote','').strip()
        excerpt=''
        if quote:
            from table_rows import txt
            file=src/note['file']
            if file.suffix.lower() in ('.xml','.nxml'):excerpt=txt(E.parse(file).getroot())
            elif file.suffix.lower()=='.txt':excerpt=' '.join(file.read_text('utf-8-sig').split())
            if quote not in excerpt:raise ValueError('Interpretation quote does not match source: '+note['locator'])
        content=scope_note(note['text'],quote)
        if content:
            g=el(root,'g',id=obj)
            for s in lines(content,104):label(g,42,y,s,17);y+=24
            evidence.append(dict(note,object=obj,text=content))
    lang='zh' if str(cfg.get('lang','')).startswith('zh') or re.search(r'[\u3400-\u9fff]',cfg['title']) else 'en'
    y=draw_legend(root,y,legend_entries,lang,mode)
    height=y+25;root.set("height",str(height));root.set("viewBox",f"0 0 1160 {height}")
    names={"figure":"figure.svg","pdf":"figure.pdf","png":"figure.png","evidence":"source-map.json"}
    names.update({k:v for k,v in case.get('output_contract',{}).items() if k in names and isinstance(v,str)})
    svg=out/names['figure'];svg.parent.mkdir(parents=True,exist_ok=True)
    E.ElementTree(root).write(svg,encoding='utf-8',xml_declaration=True)
    export(svg,svg.parent)
    for key in ('pdf','png'):
        generated=svg.with_suffix('.'+key);target=out/names[key]
        if generated!=target:target.parent.mkdir(parents=True,exist_ok=True);generated.replace(target)
    (out/names['evidence']).write_text(json.dumps(evidence,indent=2,ensure_ascii=False),'utf8')
    (out/'result.json').write_text(json.dumps({"case_id":case['case_id'],**names},ensure_ascii=False,indent=2),'utf8')
    print("Exported",svg,"and",len(evidence),"source links; inspect the final PDF and PNG.")
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('plan',type=Path)
    ap.add_argument('--input',type=Path,default=Path('/input'));ap.add_argument('--out',type=Path,default=Path('/app/output'))
    a=ap.parse_args();build(json.loads(a.plan.read_text('utf-8-sig')),a.input,a.out,json.loads((a.input/'case.json').read_text('utf-8-sig')))
