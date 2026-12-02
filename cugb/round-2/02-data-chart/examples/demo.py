"""Synthetic interface demonstration. Use the case materials for a real run."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
HERE=Path(__file__).resolve().parent
OUT=Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True,exist_ok=True)
from chart import draw
from evidence import verify
draw(HERE/"plan.json",OUT)
ledger=json.loads((OUT/"chart-map.json").read_text(encoding="utf-8"))
records=[{"object":r["id"],"file":"measure.csv","record":r["data_record"],"column":"value_mm",
          "raw":r["source_values"]["value_mm"],"locator":"data record "+str(r["data_record"])} for r in ledger]
print(verify(records,HERE,OUT/"chart.svg"))
