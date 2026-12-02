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
pages=[["本轮应优先复测哪块仪器？","目标是给同组同学安排下一轮复测。","20 秒。先说明干燥条件，听众已熟悉仪器。"],["A 的偏差更大，值得先复测","A 为 3 mm，B 为 1 mm。","40 秒。问：能推广到长期表现吗？答：仅测一轮，暂无长期证据。依据：source.txt 第 1 行。"]]
cfg=write("plan.json",{"base":"target.pptx","expected_pages":2,"append":[
    {"layout":1,"slots":{"0":title,"1":body},"notes":notes+" 来源：source.txt L1"} for title,body,notes in pages]})
run(cfg,OUT/"talk.pptx")
ledger=[{"object":"page-2","file":"source.txt","locator":"L1","line":1,"quote":"仅测一轮"}]
write("source-map.json",ledger)
print(verify(ledger,HERE,OUT/"talk.pptx"))
print(render(OUT/"talk.pptx",OUT))
