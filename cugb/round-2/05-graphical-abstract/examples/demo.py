"""Synthetic interface demonstration. Use the case materials for a real run."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
HERE=Path(__file__).resolve().parent
OUT=Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True,exist_ok=True)
from canvas import Canvas, el
from figure import export
from evidence import verify
ref="source.txt:L1"
c=Canvas(600,270,"Graphical Abstract（图形摘要）")
c.text(c.labels,25,35,"同箱测量中的偏差",24,weight="bold")
c.panel("question",16,61,155,150,"研究问题")
c.text(c.labels,29,112,["同一干燥箱内","哪块表偏差更小？"],14)
c.panel("method",180,61,118,150,"方法")
c.text(c.labels,190,112,["两块表","同箱测量"],15)
c.panel("result",307,61,275,150,"偏差 · °C")
for j,(key,val) in enumerate([("A",3),("B",1)]):
    y=104+j*39
    c.text(c.labels,323,y+12,key,15)
    el(c.nodes,"rect",id="bar-"+key,x=354,y=y,width=val*49,height=17,fill="#25736a",data_source=ref)
    c.text(c.labels,363+val*49,y+14,str(val),15)
c.text(c.labels,24,238,"本轮 B 的偏差较小；重复性尚未测定。",17,weight="bold")
c.save(OUT/"figure.svg")
ledger=[{"object":"bar-B","file":"source.txt","locator":"L1","line":1,
         "quote":HERE.joinpath("source.txt").read_text(encoding="utf-8").strip()}]
(OUT/"source-map.json").write_text(json.dumps(ledger,ensure_ascii=False,indent=2),encoding="utf-8")
print(verify(ledger,HERE,OUT/"figure.svg"))
print(export(OUT/"figure.svg",OUT))
