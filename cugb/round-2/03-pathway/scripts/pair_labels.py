"""Check explicit endpoint and coefficient labels for overlapping relationship paths."""
import re
from itertools import combinations
from xml.etree import ElementTree as ET
from PIL import ImageChops
from check_layout import render,hidden,restore,mask

def crossing_labels(svg,source):
    root=ET.parse(svg).getroot()
    records=source.get('relationships',source.get('edges',[])) if isinstance(source,dict) else source
    if not isinstance(records,list):return []
    by_id={e.get('id'):e for e in root.iter() if e.get('id')}
    draw={'path','line','polyline','polygon','rect','circle','ellipse','image','use','text','foreignObject'}
    local=lambda e:e.tag.split('}')[-1]
    shapes=[e for e in root.iter() if local(e) in draw]
    edges=[]
    for row in records:
        if not isinstance(row,dict):continue
        value=next((str(row[k]) for k in ('r','coefficient','pearson_r') if k in row),None)
        if value is None:continue
        edge=next((by_id.get(str(row.get(k))) for k in ('figure_object','svg_object','svg_id','id','object') if str(row.get(k)) in by_id),None)
        if edge is None:continue
        path=next((e for e in edge.iter() if local(e) in ('line','path','polyline')),None)
        if path is None:continue
        pair=row.get('pair','')
        endpoints=re.split(r'\s*(?:↔|×|→|—|\s+vs\.?\s+)\s*',pair) if isinstance(pair,str) else []
        if len(endpoints)!=2:endpoints=[row.get('from') or row.get('predictor') or row.get('source'),row.get('to') or row.get('outcome') or row.get('target')]
        if not all(isinstance(s,str) and s for s in endpoints):continue
        saved=[(e,hidden(e)) for e in shapes if e is not path and path not in e.iter()]
        ink=mask(render(root).getchannel('A'))
        for e,style in saved:restore(e,style)
        edges.append((endpoints,value,ink,path))
    text=[' '.join(''.join(t.itertext()).split()).lower().replace('−','-') for t in root.iter() if local(t)=='text']
    issues=set()
    # With shared endpoint nodes, check simple absolute paths against their
    # visible node names. The id of an edge alone cannot prove its geometry.
    all_names={s for names,_,_,_ in edges for s in names}
    parents={child:par for par in root.iter() for child in par}
    def plain(node):
        while node is not None:
            if node.get('transform'):return False
            node=parents.get(node)
        return True
    locations={}
    for node in root.iter():
        if local(node)!='text' or not plain(node):continue
        text_value=' '.join(''.join(node.itertext()).split()).casefold()
        for name in all_names:
            if text_value.strip('()')==name.casefold() or '('+name.casefold()+')' in text_value:
                try:locations.setdefault(name,[]).append((float(node.get('x')),float(node.get('y'))))
                except (ValueError,TypeError):pass
    from math import dist
    for names,v,_,path in edges:
        if not plain(path) or not all(n in locations for n in names):continue
        if local(path)=='line':
            coords=[float(path.get(k,'0')) for k in ('x1','y1','x2','y2')]
        else:
            d=path.get('d','')
            if not d.startswith('M') or re.search('[a-zA-BD-FH-KN-PRSU-WYZ]',d):continue
            coords=[float(n) for n in re.findall(r'[-+]?(?:\d*\.\d+|\d+)',d)]
        if len(coords)<4:continue
        ends=[coords[:2],coords[-2:]]
        def distance(pt,n):return min(dist(pt,q) for q in locations[n])
        order=min((names,names[::-1]),key=lambda ns:sum(distance(pt,n) for pt,n in zip(ends,ns)))
        for pt,n in zip(ends,order):
            closest=min(locations,key=lambda name:distance(pt,name))
            if closest!=n and distance(pt,closest)+20<.6*distance(pt,n):
                issues.add('Edge touches '+closest+' instead of '+n+' for '+' × '.join(names))
    for a,b in combinations(edges,2):
        if set(a[0])&set(b[0]):continue
        crossed=ImageChops.multiply(a[2],b[2]).getbbox()
        shared_network=any(x[0][0]==a[0][0] and x[0][1]==b[0][1] for x in edges)
        if not crossed and not shared_network:continue
        for names,v,_,_ in (a,b):
            val=v.lower().replace('−','-').strip('+* ')
            if not any(all(n.lower() in label for n in names) and re.search(r'(?<![-\d.])'+re.escape(val)+r'(?!\d)',label) for label in text):
                issues.add('Crossing coefficient needs both endpoint names and its signed value in one label: '+' × '.join(names)+' '+v)
    return sorted(issues)
