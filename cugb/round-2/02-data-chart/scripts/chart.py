"""Plot actual CSV observations and retain a row/column to SVG-object ledger."""
import argparse
import csv
import json
import math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TABLEAU_COLORS


def number(row, key):
    n = float(row[key])
    if not math.isfinite(n):
        raise ValueError(f"Nonfinite value for {key}")
    return n


def draw(plan, output):
    spec = json.loads(plan.read_text(encoding="utf-8"))
    csv_path = plan.parent / spec["csv"]
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("No observations")
    kind = spec["kind"]
    if kind not in {"bar", "scatter", "line"}:
        raise ValueError("Use a case-specific plotting script for this chart type")
    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams["svg.fonttype"] = "none"
    if spec.get("font"):
        plt.rcParams["font.family"] = spec["font"]
    fig, ax = plt.subplots(figsize=spec.get("size_inches", [7, 4]), layout="constrained")
    xkey, ykey = spec["x"], spec["y"]
    names = list(dict.fromkeys(r[spec["series"]] if "series" in spec else ykey for r in rows))
    cats = list(dict.fromkeys(r[xkey] for r in rows))
    ledger = []
    colors = list(TABLEAU_COLORS.values())
    for index, name in enumerate(names):
        selected = [(i, r) for i, r in enumerate(rows, start=1)
                    if "series" not in spec or r[spec["series"]] == name]
        color = colors[index % len(colors)]
        xy = []
        bar_categories = set()
        for j, (rownum, row) in enumerate(selected):
            y = number(row, ykey)
            if kind == "bar" and row[xkey] in bar_categories:
                raise ValueError(f"Repeated bar for series {name} and {row[xkey]}. Use raw points or an explicitly sourced aggregation.")
            bar_categories.add(row[xkey])
            x = (cats.index(row[xkey]) + (index - (len(names)-1)/2) * .8 / len(names)
                 if kind == "bar" else number(row, xkey))
            label = name if j == 0 else "_nolegend_"
            if kind == "bar":
                mark = ax.bar(x, y, width=.8/len(names), color=color, label=label)[0]
            else:
                mark, = ax.plot([x], [y], "o", color=color, label=label)
            gid = f"obs-{rownum}"
            mark.set_gid(gid)
            if spec.get("error"):
                if not spec.get("error_definition"):
                    raise ValueError("Specify the sourced meaning of error bars")
                ax.errorbar(x, y, yerr=number(row, spec["error"]), color=color, capsize=3, fmt="none")
            ledger.append({"id": gid, "file": spec["csv"], "data_record": rownum,
                           "x_field": xkey, "y_field": ykey, "source_values": row})
            xy.append((x, y))
        if kind == "line":
            ax.plot(*zip(*xy), color=color, zorder=1)
    if kind == "bar":
        ax.set_xticks(range(len(cats)), cats)
    ax.set(xlabel=spec["xlabel"], ylabel=spec["ylabel"], title=spec.get("title",""))
    if len(names) > 1:
        ax.legend()
    if spec.get("error"):
        fig.text(.99,.003,spec["error_definition"],ha="right",fontsize=8)
    for fmt in ("svg", "png", "pdf"):
        fig.savefig(output / f"chart.{fmt}", dpi=spec.get("dpi", 300))
    plt.close(fig)
    from xml.etree import ElementTree as ET
    ids = {el.get("id") for el in ET.parse(output / "chart.svg").iter()}
    if not all(item["id"] in ids for item in ledger):
        raise ValueError("A source observation is missing from the SVG")
    (output/"chart-map.json").write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    draw(args.plan, args.out)
