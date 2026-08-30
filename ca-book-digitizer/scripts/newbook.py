#!/usr/bin/env python3
"""
newbook.py — register a new book so the pipeline can digitise it.

    python newbook.py --slug my-book --title "Statistics" \
        --author "A. N. Author" --trim 204x277 \
        --body-font Carlito --math-font "LM Roman 10" \
        --subject "CA Foundation - Statistics" \
        --brand "Sample Series &nbsp;·&nbsp; A. N. Author"

    python newbook.py --list
    python newbook.py --regen <slug>       # rewrite books/<slug>.css
    python newbook.py --questions          # what to ask before writing one

Writes `books/<slug>.json` (the facts) and `books/<slug>.css` (the custom
properties template.css reads). Nothing else needs touching: the method, the
stylesheet, the scripts and the review gate are the same for every book.

Then start each chapter of that book with:

    <link rel="stylesheet" href="../../books/<slug>.css">
    <link rel="stylesheet" href="../../ca-book-digitizer/assets/template.css">
    ...
    <body data-book="<slug>" data-chapter="Chapter Name">
"""
import argparse
import re
import sys

import _book

QUESTIONS = """
Ask these before writing a profile. The first two are the expensive ones — get
either wrong and every chapter of the book has to be rebuilt.

 1. TRIM SIZE.  Measure the physical page, width x height in mm, to the nearest
    millimetre. Do not assume A4: A4 is proportionally taller than most Indian
    exam texts, and defaulting to it stretches every page and leaves a dead
    band at the foot that no spacing work can fix. If the book is only
    available as a scan, ask; do not infer it from the scan's aspect ratio,
    which includes whatever margin the scanner added.

 2. FONTS.  What is the body text set in, and what is the maths set in? Pick
    metric-compatible free equivalents (Calibri -> Carlito; Computer Modern ->
    LM Roman) and record the install commands. Everything is measured against
    these; substitutes silently invalidate every check.

 3. NAME AND AUTHOR, as they should appear in the PDF metadata.

 4. RUNNING HEAD.  What sits in the top-right corner of every page — usually
    the publisher or series line.

 5. FOOTER SUBJECT.  What sits bottom-left, e.g. "Business Mathematics".

 6. PAGE NUMBERING.  Give one real example from the book, e.g. "1C.5" or
    "B.12". This is documentation, not a format string — page numbers are
    copied from the scan, never generated.

 7. ANYTHING UNUSUAL about the book's layout worth recording in notes:
    two-column pages, colour that must stay, a section that breaks the pattern.
"""


def main():
    ap = argparse.ArgumentParser(description="register a book profile")
    ap.add_argument("--slug", help="short id, lowercase-with-hyphens")
    ap.add_argument("--title")
    ap.add_argument("--author", default="")
    ap.add_argument("--brand", default="")
    ap.add_argument("--subject", default="")
    ap.add_argument("--trim", help="WxH in mm, e.g. 204x277")
    ap.add_argument("--body-font", default="Carlito")
    ap.add_argument("--math-font", default="LM Roman 10")
    ap.add_argument("--install-debian", default="")
    ap.add_argument("--install-macos", default="")
    ap.add_argument("--page-number-example", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--pad-top", type=float, default=8.0)
    ap.add_argument("--pad-side", type=float, default=9.0)
    ap.add_argument("--footer-band", type=float, default=16.0)
    ap.add_argument("--list", action="store_true", help="list registered books")
    ap.add_argument("--regen", metavar="SLUG", help="rewrite that book's CSS")
    ap.add_argument("--questions", action="store_true",
                    help="print what to ask before writing a profile")
    args = ap.parse_args()

    if args.questions:
        print(QUESTIONS)
        return

    if args.list:
        slugs = _book.all_slugs()
        if not slugs:
            print("no books registered yet")
            return
        for s in slugs:
            b = _book.load(s)
            print(f"  {s:<28} {b.title:<28} {b.trim_w:g}x{b.trim_h:g}mm")
        return

    if args.regen:
        b = _book.load(args.regen)
        print(f"wrote {b.write_css()}")
        return

    missing = [n for n in ("slug", "title", "trim") if not getattr(args, n)]
    if missing:
        sys.exit(f"need --{', --'.join(missing)}\n"
                 f"  run  newbook.py --questions  for what to ask first")

    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", args.slug):
        sys.exit(f"--slug must be lowercase-with-hyphens, got {args.slug!r}")

    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\s*", args.trim)
    if not m:
        sys.exit(f"--trim must look like 204x277, got {args.trim!r}")
    w, h = float(m.group(1)), float(m.group(2))
    if not (80 <= w <= 400 and 80 <= h <= 500):
        sys.exit(f"--trim {w:g}x{h:g}mm is outside any plausible book size")

    if (_book.BOOKS / f"{args.slug}.json").exists():
        sys.exit(f"books/{args.slug}.json already exists — edit it, "
                 f"then: newbook.py --regen {args.slug}")

    install = {}
    if args.install_debian:
        install["debian"] = args.install_debian
    if args.install_macos:
        install["macos"] = args.install_macos

    data = {
        "slug": args.slug,
        "title": args.title,
        "author": args.author,
        "brand": args.brand or args.author,
        "subject": args.subject or args.title,
        "trim_mm": [w, h],
        "margins_mm": {"top": args.pad_top, "side": args.pad_side,
                       "footer_band": args.footer_band},
        "fonts": {"body": args.body_font, "math": args.math_font,
                  "body_fallback": "DejaVu Sans, sans-serif",
                  "math_fallback": "DejaVu Serif, serif",
                  "install": install},
        "page_number_example": args.page_number_example,
        "notes": args.notes,
    }
    b = _book.Book(data)
    print(f"wrote {b.save()}")
    print(f"wrote {b.write_css()}")
    print(f"\nStart each chapter of this book with:\n"
          f'  <link rel="stylesheet" href="../../books/{b.slug}.css">\n'
          f'  <link rel="stylesheet" href="../../ca-book-digitizer/assets/template.css">\n'
          f'  <body data-book="{b.slug}" data-chapter="Chapter Name">')
    if not install:
        print("\nNOTE: no font install commands recorded. Add them to "
              f"books/{b.slug}.json so a missing font reports how to fix it.")


if __name__ == "__main__":
    main()
