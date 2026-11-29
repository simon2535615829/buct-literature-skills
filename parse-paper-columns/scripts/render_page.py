"""Render a physical PDF page or its top-origin bounding box to a PNG."""
import argparse
import math
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile


def render(args):
    import pdfplumber

    if args.output.suffix.lower() != ".png":
        raise ValueError("Choose a .png output in the work directory")
    with pdfplumber.open(args.pdf, pages=[args.page]) as pdf:
        if not pdf.pages:
            raise ValueError(f"Physical page {args.page} is absent")
        page = pdf.pages[0]
        # pdfplumber rasterizes the base page before applying a crop.
        width, height = page.width, page.height
        resolution = min(args.dpi, 72 * math.sqrt(8_000_000 / (width * height)),
                         72 * 8192 / max(width, height))
        if args.bbox:
            left, top, right, bottom = args.bbox
            if not all(map(math.isfinite, args.bbox)) or right <= left or bottom <= top:
                raise ValueError("Expected left top right bottom in PDF points")
            page = page.crop(tuple(args.bbox))
        pixels = page.to_image(resolution=resolution, force_mediabox=True).original
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=args.output.parent, suffix=".png", delete=False) as tmp:
            pending = Path(tmp.name)
        try:
            pixels.save(pending, format="PNG")
            pending.replace(args.output)
        finally:
            pending.unlink(missing_ok=True)
    print(f"SHOW_IMAGE {args.output.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("page", type=int, help="Physical PDF page, starting at 1")
    parser.add_argument("--bbox", type=float, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    parser.add_argument("--dpi", type=int, default=240)
    parser.add_argument("--output", type=Path, default=Path("/app/work/view.png"))
    args = parser.parse_args()
    if args.page < 1 or args.dpi < 1:
        parser.error("Page and dpi must be positive")
    try:
        render(args)
    except Exception as exc:
        sys.exit(f"Could not render physical page {args.page}: {exc}")
