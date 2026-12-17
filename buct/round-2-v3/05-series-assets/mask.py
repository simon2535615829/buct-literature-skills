"""Compose the allowed region of a model edit over a registered original."""
from PIL import Image,ImageChops
from pathlib import Path
import sys,json,hashlib

def changed(a,b):
    planes=ImageChops.difference(a,b).split()
    mask=planes[0]
    for band in planes[1:]:mask=ImageChops.lighter(mask,band)
    return mask.point(lambda x:255 if x else 0)
def apply(src,candidate,mask,out):
    if out.suffix.lower()!='.png' or out.exists():raise ValueError('choose new PNG output')
    a,b=[Image.open(p).convert('RGBA') for p in [src,candidate]]
    m=Image.open(mask).convert('L')
    if a.size!=b.size or a.size!=m.size:raise ValueError('register inputs to original canvas first')
    if not m.getbbox() or sum(m.histogram()[1:255]):raise ValueError('use binary mask, white for editable pixels')
    protected=ImageChops.invert(m)
    result=Image.composite(b,a,m)
    result.save(out)
    actual=Image.open(out).convert('RGBA')
    diff=changed(a,actual)
    if ImageChops.multiply(diff,protected).getbbox():raise ValueError('unapproved changes')
    def count(im):return im.histogram()[255]
    info=dict(canvas=a.size,changed_bbox=diff.getbbox(),changed_pixels=count(diff),
        discarded_outside_pixels=count(ImageChops.multiply(changed(a,b),protected)),protected_pixels=count(protected),
        sha256={name:hashlib.sha256(p.read_bytes()).hexdigest() for name,p in zip(['original','candidate','mask','output'],[src,candidate,mask,out])})
    out.with_suffix('.mask.json').write_text(json.dumps(info,indent=2),'utf8')
    return info
if __name__=='__main__':print(apply(*map(Path,sys.argv[1:])))
