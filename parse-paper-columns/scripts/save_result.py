"""Atomically save the case's complete current JSON draft from standard input."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="JSON path required by the case")
    dest = parser.parse_args().output
    data = json.load(sys.stdin)
    encoded = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        pending.write_text(encoded + "\n", encoding="utf8")
        pending.replace(dest)
    finally:
        pending.unlink(missing_ok=True)
