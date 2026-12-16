"""Measure actual foreground contributions by rendering controlled leave-one-out variants."""
import tempfile,copy,hashlib,shutil,json
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image,ImageChops

def inspect_render(dst,job,render):
    rows=[]; masks={}
    root=ET.parse(dst).getroot()
    def rgba(p):
        with Image.open(p) as im:
            layer=im.convert('RGBA')
            return Image.alpha_composite(Image.new('RGBA',layer.size,'white'),layer).convert('RGB')
    final=rgba(dst.with_suffix('.png'))
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        for op in job['changes']:
            key=op['id']
            if not (op.get('check_visible') or 'allowed_px' in op or 'lines' in op):continue
            clone=copy.deepcopy(root)
            e=next(e for e in clone.iter() if e.get('id')==key)
            e.set('style',e.get('style','')+';display:none!important')
            e.set('display','none')
            svg=Path(tmp)/'minus.svg'
            ET.ElementTree(clone).write(svg,encoding='utf-8',xml_declaration=True)
            render(svg,svg.with_suffix('.png'))
            diff=ImageChops.difference(final,rgba(svg.with_suffix('.png')))
            r,g,b=diff.split()
            mask=ImageChops.lighter(ImageChops.lighter(r,g),b).point(lambda v:255 if v>3 else 0)
            rect=mask.getbbox()
            if not rect:raise ValueError(f'{key}: no visible change on white, check occlusion, font, clipping or intended white marks')
            x,y,u,v=rect
            L,T,R,B=op.get('allowed_px',[0,0,*final.size])
            if not(L<=x<u<=R and T<=y<v<=B):raise ValueError(f'{key}: rendered {rect} outside {(L,T,R,B)}')
            for protected in op.get('avoid_px',[]):
                if mask.crop(tuple(protected)).getbbox():raise ValueError(f'{key}: ink crosses protected region {protected}')
            rec={'id':key,'bounds_px':rect,'visible_pixels':mask.histogram()[255],
                 'edge_contact':x==0 or y==0 or u==final.width or v==final.height}
            if 'lines' in op:
                for other,m in masks.items():
                    if ImageChops.multiply(m,mask).getbbox():rec.setdefault('overlap_review',[]).append(other)
                masks[key]=mask
            rows.append(rec)
    return rows

def reusable(out,cfg,folder):
    pkg=copy.deepcopy(cfg)
    for role in pkg.get('roles',{}).values():
        if 'asset' not in role:continue
        p=folder/role['asset']
        dest=out/'assets'/(hashlib.sha256(p.read_bytes()).hexdigest()[:20]+p.suffix)
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(p,dest)
        role['asset']=dest.relative_to(out).as_posix()
    for job in pkg['figures']:
        p=folder/job['input']
        dest=out/'originals'/(hashlib.sha256(p.read_bytes()).hexdigest()[:20]+p.suffix)
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(p,dest)
        job['input']=dest.relative_to(out).as_posix()
    (out/'mapping.json').write_text(json.dumps(pkg,ensure_ascii=False,indent=2),encoding='utf8')
