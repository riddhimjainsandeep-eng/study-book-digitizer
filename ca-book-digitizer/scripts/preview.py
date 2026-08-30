#!/usr/bin/env python3
"""
preview.py — rasterise a rendered PDF so the pages can actually be looked at.

CLAUDE.md requires a visual pass before any chapter is called done: fractions,
roots and connectors fail in ways that are obvious to the eye and invisible in
code. That step used to be a snippet pasted from the docs, which meant it
needed Pillow that nothing installed and was quietly skipped whenever it threw.

    python preview.py chapters/out/Sample Chapter.pdf
    python preview.py chapters/out/Sample Chapter.pdf --pages 1,5,9 --out /tmp/look

Writes one PNG per page and prints the paths.
"""
import argparse
import pathlib
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--out", default=None,
                    help="directory for the PNGs (default: alongside the PDF)")
    ap.add_argument("--pages", default=None,
                    help="1-based list, e.g. 1,5,9 (default: all)")
    ap.add_argument("--scale", type=float, default=1.6)
    args = ap.parse_args()

    try:
        import pypdfium2 as pdfium
    except ImportError:
        sys.exit("pypdfium2 missing — pip install -r requirements.txt")
    try:
        import PIL  # noqa: F401
    except ImportError:
        sys.exit("Pillow missing — pip install -r requirements.txt\n"
                 "  (pypdfium2's .to_pil() needs it; this is why the visual "
                 "check used to get skipped)")

    src = pathlib.Path(args.pdf)
    if not src.exists():
        sys.exit(f"no such file: {src}")
    out = pathlib.Path(args.out) if args.out else src.parent / f"{src.stem}-preview"
    out.mkdir(parents=True, exist_ok=True)

    doc = pdfium.PdfDocument(str(src))
    idx = (range(len(doc)) if not args.pages
           else [int(x) - 1 for x in args.pages.split(",") if x.strip()])

    for i in idx:
        if not 0 <= i < len(doc):
            print(f"  skip page {i + 1}: out of range (1-{len(doc)})")
            continue
        p = out / f"{src.stem}-p{i + 1:02d}.png"
        doc[i].render(scale=args.scale).to_pil().save(p)
        print(f"  {p}")
    print(f"{len(doc)} page(s) in {src.name}; wrote previews to {out}")


if __name__ == "__main__":
    main()
