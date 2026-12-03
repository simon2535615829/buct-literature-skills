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
c=Canvas(600,270,"实验装置与技术路线图")
c.text(c.labels,25,35,"测量装置的流体回路",24,weight="bold")
c.node("tank",35,90,120,48,"储槽",ref)
c.node("pump",225,90,120,48,"泵",ref)
c.node("cell",415,90,120,48,"测量池",ref)
c.edge("inlet",[(155,114),(225,114)],ref)
c.edge("feed",[(345,114),(415,114)],ref)
c.edge("return",[(475,138),(475,188),(95,188),(95,138)],ref)
c.text(c.labels,285,210,"回流",15,anchor="middle")
c.save(OUT/"figure.svg")
ledger=[{"object":"return","file":"source.txt","locator":"L1","line":1,
         "quote":HERE.joinpath("source.txt").read_text(encoding="utf-8").strip()}]
(OUT/"source-map.json").write_text(json.dumps(ledger,ensure_ascii=False,indent=2),encoding="utf-8")
print(verify(ledger,HERE,OUT/"figure.svg"))
print(export(OUT/"figure.svg",OUT))
