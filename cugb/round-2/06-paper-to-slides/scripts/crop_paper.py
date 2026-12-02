"""Render a page from the original PDF, inspect it, then crop an evidence panel by normalised visible-page coordinates."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from PIL import Image

def take(pdf,page,crop,dest,dpi):
    if page<1 or not (0<=crop[0]<crop[2]<=1 and 0<=crop[1]<crop[3]<=1):
        raise ValueError("Use a 1-based page and a positive left,top,right,bottom fraction of its rendered area")
    with tempfile.TemporaryDirectory() as t:
        prefix=Path(t)/"page"
        subprocess.run(["pdftoppm","-f",str(page),"-l",str(page),"-singlefile","-png",
                        "-cropbox","-r",str(dpi),str(pdf),str(prefix)],check=True)
        with Image.open(prefix.with_suffix(".png")) as image:
            w,h=image.size
            coords=tuple(round(x*wh) for x,wh in zip(crop,(w,h,w,h)))
            dest.parent.mkdir(exist_ok=True,parents=True)
            image.crop(coords).save(dest,format="PNG")
    return {"source":pdf.name,"page":page,"visible_box_fraction":crop,"box_px":coords,"dpi":dpi,
            "sha256":hashlib.sha256(dest.read_bytes()).hexdigest()}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf",type=Path)
    p.add_argument("page",type=int)
    p.add_argument("crop",type=float,nargs=4)
    p.add_argument("png",type=Path)
    p.add_argument("--dpi",type=int,default=180)
    a=p.parse_args()
    print(json.dumps(take(a.pdf,a.page,a.crop,a.png,a.dpi),indent=2))
