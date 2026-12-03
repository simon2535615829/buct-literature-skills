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
c=Canvas(600,270,"科研示意图生成与编辑")
c.text(c.labels,25,35,"光路中的两个组件",24,weight="bold")
c.node("filter",75,94,140,46,"滤光片",ref)
c.node("detector",340,94,140,46,"探测器",ref)
c.edge("optical-path",[(215,117),(340,117)],ref)
c.text(c.labels,276,100,"光路",15,anchor="middle")
c.save(OUT/"figure.svg")
ledger=[{"object":"optical-path","file":"source.txt","locator":"L1","line":1,
         "quote":HERE.joinpath("source.txt").read_text(encoding="utf-8").strip()}]
(OUT/"source-map.json").write_text(json.dumps(ledger,ensure_ascii=False,indent=2),encoding="utf-8")
print(verify(ledger,HERE,OUT/"figure.svg"))
print(export(OUT/"figure.svg",OUT))
