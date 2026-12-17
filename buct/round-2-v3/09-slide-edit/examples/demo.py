"""Synthetic interface demonstration. Use the case materials for a real run."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
HERE=Path(__file__).resolve().parent
OUT=Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True,exist_ok=True)
from pathlib import Path
import json
import sys
from pptx import Presentation
from pptx.util import Inches
from pptx.dml.color import RGBColor
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as X
from deck import run, apply_edit

def sample_template(path):
    prs = Presentation()
    prs.save(path)
    # Give the practice target an identifiable layout name and a distinct theme accent.
    with ZipFile(path) as z:
        parts={n:z.read(n) for n in z.namelist()}
    layout=X.fromstring(parts["ppt/slideLayouts/slideLayout2.xml"])
    layout[0].set("name","Practice results")
    parts["ppt/slideLayouts/slideLayout2.xml"]=X.tostring(layout,encoding="UTF-8")
    theme=X.fromstring(parts["ppt/theme/theme1.xml"])
    accent=theme.find(".//{*}accent1/{*}srgbClr")
    accent.set("val","267169")
    parts["ppt/theme/theme1.xml"]=X.tostring(theme,encoding="UTF-8")
    with ZipFile(path,"w",ZIP_DEFLATED) as z:
        for n,data in parts.items():
            z.writestr(n,data)

def write(name,data):
    p=OUT/name
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    return p

from deck import render
from evidence import verify
sample_template(OUT/"target.pptx")
from slides import export
prs=Presentation()
s=prs.slides.add_slide(prs.slide_layouts[1])
s.shapes.title.text="干燥环境的仪器复测"
s.placeholders[1].text="两块仪器在同一环境测量。"
s.notes_slide.notes_text_frame.text="仅测一轮。"
s=prs.slides.add_slide(prs.slide_layouts[1])
s.shapes.title.text="仪器偏差"
s.placeholders[1].text="A 为 3 mm；B 待补。"
s.notes_slide.notes_text_frame.text="来源：source.txt 第 1 行。"
prs.save(OUT/"starting.pptx")
export(OUT/'starting.pptx',OUT/'objects.json','objects')
cfg=write("edit-plan.json",{"base":"starting.pptx","protected_pages":[1],"expected_pages":2,"edits":[
    {"page":2,"from":"B 待补","to":"B 为 1 mm"}]})
run(cfg,OUT/"talk.pptx")
ledger=[{"object":"page-2","file":"source.txt","locator":"L1","line":1,"quote":"仅测一轮"}]
write("source-map.json",ledger)
print(verify(ledger,HERE,OUT/"talk.pptx"))
print(render(OUT/"talk.pptx",OUT))
from audit_slides import run as audit
from shutil import copyfile
copyfile(HERE/'source.txt',OUT/'source.txt')
pages=[dict(seconds=28,visible=['干燥']),dict(seconds=32,visible=['3 mm'],evidence=[{'file':'source.txt','quote':'仅测一轮'}])]
spec={'pages':pages,'seconds':60}
spec['starting']='starting.pptx'
pages[0]['allow']=[]
pages[1].update(allow=[s.placeholders[1].shape_id],must_change=[s.placeholders[1].shape_id])
if audit(write('verification.json',spec),OUT/'talk.pptx',OUT/'talk.pdf',OUT/'review.json'):
    raise RuntimeError('check rendered output against plan')
