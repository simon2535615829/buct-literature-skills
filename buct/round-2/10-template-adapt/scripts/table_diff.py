"""Compare original editable slide cells to identified source records, without editing the slides."""
import argparse
import csv
import json
from decimal import Decimal, InvalidOperation
from pptx import Presentation


def equal(left, right):
    try:
        return Decimal(left) == Decimal(right)
    except InvalidOperation:
        return left.strip() == right.strip()


def compare(args):
    with open(args.csv, encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    by_key = {}
    for i, row in enumerate(rows, 1):
        key = row[args.key].strip()
        if not key or key in by_key:
            raise ValueError("Select a unique source key for each record")
        by_key[key] = (i, row[args.value].strip())
    findings = []
    seen = set()
    deck = Presentation(args.original)
    for page, slide in enumerate(deck.slides, 1):
        for shape in slide.shapes:
            if not shape.has_table:
                continue
            for number, row in enumerate(shape.table.rows, 1):
                cells = [c.text.strip() for c in row.cells]
                if max(args.group_col, args.value_col) > len(cells):
                    continue
                key = cells[args.group_col - 1]
                if key not in by_key:
                    continue
                index, source = by_key[key]
                actual = cells[args.value_col - 1]
                seen.add(key)
                findings.append(dict(page=page, shape=shape.shape_id, row=number, column=args.value_col,
                                     group=key, original=actual, source_record=index, published=source,
                                     match=equal(actual, source)))
    return dict(cells=findings, unmatched_source_keys=sorted(set(by_key) - seen))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("original", "csv", "key", "value"):
        parser.add_argument(field)
    parser.add_argument("--group-col", type=int, default=1)
    parser.add_argument("--value-col", type=int, default=2)
    args = parser.parse_args()
    if min(args.group_col, args.value_col) < 1:
        parser.error("Column numbers start at 1")
    print(json.dumps(compare(args), ensure_ascii=False, indent=2))
