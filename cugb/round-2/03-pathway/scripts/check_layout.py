"""Render the delivered SVG and check whether its editable labels can be read."""
import argparse, subprocess
from io import BytesIO
from itertools import combinations
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image,ImageChops

def render(root):
    cmd=['rsvg-convert','-w','1000','-f','png']
    blob=subprocess.check_output(cmd,input=ET.tostring(root,encoding='utf-8'))
    return Image.open(BytesIO(blob)).convert('RGBA')

def hidden(node):
    old=node.get('style')
    node.set('style',(old or '')+';display:none!important')
    return old

def restore(node,old):
    if old is None:node.attrib.pop('style',None)
    else:node.set('style',old)

def opaque(im):
    result=Image.new('RGB',im.size,'white');result.paste(im,mask=im.getchannel('A'))
    return result

def mask(im):
    return im.point(lambda n:255 if n>24 else 0)

def audit(path):
    root=ET.parse(path).getroot()
    tag=lambda node:node.tag.rsplit('}',1)[-1]
    labels=[n for n in root.iter() if tag(n)=='text' and ''.join(n.itertext()).strip()]
    actual=opaque(render(root));boxes=[];issues=[]
    draw={'path','line','polyline','polygon','rect','circle','ellipse','image','use','text','foreignObject'}
    def painted(node):
        for child in node:
            if tag(child) in ('defs','clipPath','mask','marker','symbol'):continue
            if tag(child) in draw:yield child
            else:yield from painted(child)
    primitives=list(painted(root))
    for node in labels:
        if node not in primitives:continue
        name=' '.join(''.join(node.itertext()).split())[:85]
        old=hidden(node);without=opaque(render(root));restore(node,old)
        diff=ImageChops.difference(actual,without)
        visible=mask(ImageChops.lighter(diff.getchannel('R'),ImageChops.lighter(diff.getchannel('G'),diff.getchannel('B'))))
        saved=[(n,hidden(n)) for n in primitives if n is not node]
        ink=mask(render(root).getchannel('A'))
        for n,style in saved:restore(n,style)
        count=ink.histogram()[255]
        exposed=ImageChops.multiply(ink,visible).histogram()[255]
        if count and exposed/count<.72:issues.append(f'{name}: only {exposed/count:.0%} of label ink visible')
        if ink.getbbox():boxes.append((name,ink.getbbox()))
    for (a,(l,t,r,b)),(c,(x,y,u,v)) in combinations(boxes,2):
        area=max(0,min(r,u)-max(l,x))*max(0,min(b,v)-max(t,y))
        if area>.27*min((r-l)*(b-t),(u-x)*(v-y)):issues.append(f'overlapping text: {a} / {c}')
    return issues

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('svg',type=Path)
    args=ap.parse_args();issues=audit(args.svg)
    evidence=args.svg.parent/'source-map.json'
    if evidence.is_file():
        import json
        from pair_labels import crossing_labels
        issues+=crossing_labels(args.svg,json.loads(evidence.read_text('utf-8-sig')))
    for msg in issues:print(msg)
    print('Inspect exported PDF for clipping and edge endpoints.' if not issues else 'Move flagged objects, export and recheck.')
    raise SystemExit(bool(issues))
