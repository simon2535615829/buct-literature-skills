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
c=Canvas(600,270,"生物机制图与通路图")
c.text(c.labels,25,35,"信号、受体与读出",24,weight="bold")
c.panel("outside",25,62,160,125,"胞外")
c.panel("membrane",195,62,160,125,"膜")
c.panel("inside",365,62,203,125,"胞内")
c.node("signal",42,110,110,40,"信号 L",ref)
c.node("receptor",216,110,112,40,"受体 R",ref)
c.node("readout",412,110,112,40,"读出 S",ref)
c.edge("binding",[(152,130),(216,130)],ref,style="plain")
c.edge("association",[(328,130),(412,130)],ref,style="plain",uncertain=True)
c.text(c.labels,27,218,"实线：材料记载的结合　　虚线：待验证的关联",16)
c.save(OUT/"figure.svg")
ledger=[{"object":"association","file":"source.txt","locator":"L1","line":1,
         "quote":HERE.joinpath("source.txt").read_text(encoding="utf-8").strip()}]
(OUT/"source-map.json").write_text(json.dumps(ledger,ensure_ascii=False,indent=2),encoding="utf-8")
print(verify(ledger,HERE,OUT/"figure.svg"))
print(export(OUT/"figure.svg",OUT))
