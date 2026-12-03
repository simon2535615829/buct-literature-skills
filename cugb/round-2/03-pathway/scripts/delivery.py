"""Render a complete output pair in staging, then open both outputs before publishing."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,shutil
from PIL import Image

def open_pair(pdf,png,work):
    with Image.open(png) as im:
        if im.format!='PNG':raise ValueError('Expected PNG')
        im.verify()
    with Image.open(png) as im:im.load()
    prefix=work/'decoded-page'
    subprocess.run(['pdftoppm','-scale-to','240','-png',str(pdf),str(prefix)],check=True,stdout=subprocess.DEVNULL)
    pages=list(work.glob('decoded-page-*.png'))
    if not pages:raise ValueError('PDF has no readable pages')
    for page in pages:
        with Image.open(page) as im:im.load()

def render_pair(svg,out,preferred=None):
    engines=list(dict.fromkeys([preferred or 'rsvg-convert','rsvg-convert','inkscape','cairosvg']))
    errors=[]
    for engine in engines:
        try:
            with TemporaryDirectory(dir=out) as tmp:
                work=Path(tmp)
                for fmt in ('pdf','png'):
                    dst=work/(svg.stem+'.'+fmt)
                    if engine=='cairosvg':
                        import cairosvg
                        getattr(cairosvg,'svg2'+fmt)(url=str(svg),write_to=str(dst))
                    elif engine=='inkscape':
                        subprocess.run(['inkscape',str(svg),'--export-filename='+str(dst)],check=True)
                    elif engine=='rsvg-convert':
                        subprocess.run(['rsvg-convert','-f',fmt,'-o',str(dst),str(svg)],check=True)
                    else:raise ValueError('Unknown renderer: '+engine)
                pdf=work/(svg.stem+'.pdf');png=work/(svg.stem+'.png')
                open_pair(pdf,png,work)
                pdf.replace(out/pdf.name);png.replace(out/png.name)
                return engine,errors
        except (ImportError,OSError,ValueError,RuntimeError,subprocess.SubprocessError) as exc:
            errors.append(engine+': '+str(exc))
    raise RuntimeError('No renderer produced a readable PDF and PNG. '+' | '.join(errors))
