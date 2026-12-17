"""Apply a per-document SVG plan. Read back the serialized file before rendering."""
from pathlib import Path
import xml.etree.ElementTree as E
import json,sys,hashlib,subprocess,shutil,copy,mimetypes,base64,re
E.register_namespace('','http://www.w3.org/2000/svg')
E.register_namespace('xlink','http://www.w3.org/1999/xlink')
X='{http://www.w3.org/1999/xlink}href'
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def index(root):
    items=[(e.get('id'),e) for e in root.iter() if e.get('id')]
    if len(dict(items))!=len(items): raise ValueError('duplicate SVG id')
    return dict(items)
def content(e): return ''.join(e.itertext())
def render(src,dst):
    if shutil.which('rsvg-convert'):
        subprocess.run(['rsvg-convert','-o',str(dst),str(src)],check=True)
    else:
        import cairosvg
        cairosvg.svg2png(url=str(src),write_to=str(dst))
    from PIL import Image
    with Image.open(dst) as im:
        im.load()
        return im.size
from assets import inspect_render,reusable
def run(plan,out):
    cfg=json.loads(plan.read_text('utf-8-sig')); folder=plan.parent
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): raise ValueError('fresh output directory required')
    logs=[]; assets={}; counts={}
    for role,rule in cfg.get('roles',{}).items():
        if 'asset' in rule:
            path=folder/rule['asset']
            mime=mimetypes.guess_type(path)[0]
            if mime not in ('image/svg+xml','image/png','image/jpeg'): raise ValueError('check asset format')
            assets[role]=('data:'+mime+';base64,'+base64.b64encode(path.read_bytes()).decode(),digest(path))
    for job in cfg['figures']:
        src=folder/job['input']; dst=out/job['output']
        if dst.parent!=out or dst.suffix!='.svg' or dst.exists(): raise ValueError('unique SVG filename required')
        tree=E.parse(src); root=tree.getroot(); objects=index(root)
        ops=job['changes']; edited=set(); audit=[]; local={}
        for op in ops:
            key=op['id']; e=objects[key]; kind=e.tag.split('}')[-1]
            if key in edited: raise ValueError('combine edits for '+key)
            edited.add(key)
            rec=dict(id=key,change=op,old_attributes={})
            if 'role' in op:
                role=op['role']; rule=cfg['roles'][role]
                local[role]=local.get(role,0)+1
                counts[role]=counts.get(role,0)+1
                if role in assets:
                    if kind!='image': raise ValueError('map asset to an image slot')
                    url,sha=assets[role]
                    rec['asset_sha256']=sha
                    e.set(X,url); e.attrib.pop('href',None)
                    e.set('preserveAspectRatio',rule.get('fit','xMidYMid meet'))
                attrs=rule.get('style',{})
            else: attrs={}
            if 'lines' in op:
                if kind not in ['text','tspan'] or content(e)!=op['before']: raise ValueError('wrong label '+key)
                if any(c.tag.split('}')[-1]!='tspan' for c in e): raise ValueError('inspect rich text')
                lines=op['lines']
                if not lines or ''.join(lines)!=op['target']: raise ValueError('lossy line break')
                for child in list(e): e.remove(child)
                e.text=lines[0]
                for line in lines[1:]:
                    E.SubElement(e,'{http://www.w3.org/2000/svg}tspan',
                                 x=str(op.get('x',e.get('x','0'))),dy=str(op['leading'])).text=line
                if 'x' in op: e.set('x',str(op['x']))
                if 'y' in op: e.set('y',str(op['y']))
            style=dict(part.split(':',1) for part in map(str.strip,e.get('style','').split(';')) if ':' in part)
            for k,v in {**attrs,**op.get('style',{})}.items():
                if k not in ['font-size','font-family','font-weight','text-anchor','fill','stroke','stroke-width','stroke-linejoin','stroke-linecap','opacity']: raise ValueError(k)
                rec['old_attributes'][k]=style.get(k,e.get(k))
                style[k]=str(v)
                e.set(k,str(v))
            if style: e.set('style',';'.join(f'{k}:{v}' for k,v in style.items()))
            audit.append(rec)
        if 'expected' in job and local!=job['expected']: raise ValueError(('count mismatch',local))
        tree.write(dst,encoding='utf-8',xml_declaration=True)
        read=E.parse(dst).getroot(); now=index(read)
        def protected(node):
            clone=copy.deepcopy(node)
            for item in clone.iter():
                if item.get('id') in edited:
                    key=item.get('id'); tail=item.tail; item.clear();item.set('id',key);item.tail=tail
            return E.tostring(clone)
        assert protected(read)==protected(E.parse(src).getroot())
        for rec in audit:
            op=rec['change']; e=now[rec['id']]
            if 'target' in op: assert content(e)==op['target']
            if 'asset_sha256' in rec: assert hashlib.sha256(base64.b64decode(e.get(X).split(',',1)[1])).hexdigest()==rec['asset_sha256']
            for k,v in {**cfg.get('roles',{}).get(op.get('role'),{}).get('style',{}),**op.get('style',{})}.items(): assert e.get(k)==str(v)
        logs.append(dict(input=job['input'],sha256=digest(src),output=dst.name,output_sha256=digest(dst),counts=local,changes=audit,
                         preview_px=render(dst,dst.with_suffix('.png'))))
        logs[-1]['rendered_objects']=inspect_render(dst,job,render)
        (out/'checks.json').write_text(json.dumps(logs,ensure_ascii=False,indent=2),encoding='utf8')
    index_rows=[]
    for item in logs:
        obj=index(E.parse(out/item['output']).getroot())
        rendered={v['id']:v for v in item['rendered_objects']}
        for rec in item['changes']:
            op=rec['change']
            el=obj[rec['id']]
            attrs={k:el.get(k) for k in ('font-size','font-family','fill','stroke','stroke-width','style','x','y','width','height')}
            index_rows.append(dict(figure=item['output'],id=rec['id'],role=op.get('role'),asset=rec.get('asset_sha256'),
              attributes=attrs,original=op.get('before'),target=op.get('target'),actual=content(el) if 'target' in op else None,
              lines=op.get('lines'),rendered=rendered.get(rec['id'])))
    (out/'series.json').write_text(json.dumps(index_rows,ensure_ascii=False,indent=2),'utf8')
    reusable(out,cfg,folder)
    print(len(logs),counts)
if __name__=='__main__': run(*map(Path,sys.argv[1:]))
