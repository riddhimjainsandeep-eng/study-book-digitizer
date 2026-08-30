#!/usr/bin/env python3
"""
render.py — HTML -> 204x277mm vector PDF, with GoodNotes-friendly bookmarks.

Bookmarks come from a data-bookmark attribute on any .page element:
    <div class="page" data-bookmark="B.3 | LCM">
Pages without the attribute simply get no outline entry.

Usage:
    python render.py book.html out.pdf --title "Chapter Name" \
        --subject "Sample Subject"

BUG HISTORY — do not reintroduce.

  This script used to print "WRONG TRIM SIZE" and then exit 0, so a PDF at the
  wrong size was reported as a success and only discovered in GoodNotes.

  It also never checked page parity — the hardest rule in the project. A page
  whose content spills past 277mm makes chromium emit two PDF pages, silently
  shifting every page number after it and putting the student out of step with
  the lecture for the rest of the chapter. Worse, bookmarks are written by
  .page index, so a parity break also sends every bookmark to the wrong page.
  Both are now hard failures: nothing is written unless the PDF has exactly as
  many pages as the source has .page divs, at exactly the right trim.
"""
import argparse
import pathlib
import sys

from pypdf import PdfReader, PdfWriter

import _common as C

PT_PER_MM = 72.0 / 25.4
TOL_PT = 3.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("out")
    ap.add_argument("--title", default=None)
    ap.add_argument("--author", default=None)
    ap.add_argument("--subject", default=None)
    ap.add_argument("--book", help="book profile slug (default: from data-book)")
    ap.add_argument("--no-font-check", action="store_true")
    args = ap.parse_args()

    src = pathlib.Path(args.html)
    if not src.exists():
        sys.exit(f"no such file: {src}")
    book = C.resolve_book(src, args.book)
    title = args.title or book.title
    author = args.author or book.author
    subject = args.subject or book.subject
    n_src = C.count_page_divs(src.read_text())
    if not n_src:
        sys.exit(f"{src}: no .page divs found — nothing to render")

    out = pathlib.Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".raw.pdf")

    with C.open_page(src, book, wait_ms=700, check_fonts=not args.no_font_check) as pg:
        marks = pg.evaluate(
            """() => Array.from(document.querySelectorAll('.page'))
                 .map((el, i) => ({ i, label: el.dataset.bookmark || null }))
                 .filter(x => x.label)"""
        )
        pg.pdf(path=str(tmp),
               width=f"{book.trim_w:g}mm", height=f"{book.trim_h:g}mm",
               print_background=True,
               margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})

    reader = PdfReader(str(tmp))
    n_pdf = len(reader.pages)

    # ---- gate 1: 1:1 page parity ----------------------------------------
    if n_pdf != n_src:
        tmp.unlink(missing_ok=True)
        sys.exit(
            f"PARITY BROKEN: {n_src} source pages produced {n_pdf} PDF pages.\n"
            f"  A page's content is spilling past {book.trim_h:.0f}mm and chromium is "
            f"breaking it in two.\n"
            f"  Run check_layout.py, shrink the .write heights on the offending page,\n"
            f"  and re-render. Never split a page — page numbers must match the book.\n"
            f"  Nothing was written to {out.name}."
        )

    # ---- gate 2: trim size ----------------------------------------------
    box = reader.pages[0].mediabox
    w, h = float(box.width), float(box.height)
    want_w, want_h = book.trim_w * PT_PER_MM, book.trim_h * PT_PER_MM
    if abs(w - want_w) > TOL_PT or abs(h - want_h) > TOL_PT:
        tmp.unlink(missing_ok=True)
        sys.exit(
            f"WRONG TRIM SIZE: got {w / PT_PER_MM:.1f} x {h / PT_PER_MM:.1f}mm, "
            f"need {book.trim_w:.0f} x {book.trim_h:.0f}mm ({book.title}).\n"
            f"  Mixing trim sizes in one GoodNotes notebook cannot be undone by "
            f"re-importing.\n  Nothing was written to {out.name}."
        )

    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    for mk in marks:
        writer.add_outline_item(mk["label"], mk["i"])
    writer.add_metadata({
        "/Title": title,
        "/Author": author,
        "/Subject": subject,
        "/Creator": "ca-book-digitizer",
    })
    with open(out, "wb") as f:
        writer.write(f)
    tmp.unlink(missing_ok=True)

    print(f"wrote {out}")
    print(f"  pages     : {n_pdf}  (parity OK, matches {n_src} source pages)")
    print(f"  bookmarks : {len(marks)}")
    print(f"  page size : {w / PT_PER_MM:.1f} x {h / PT_PER_MM:.1f}mm  OK")
    if len(marks) != n_pdf:
        print(f"  note      : {n_pdf - len(marks)} page(s) have no data-bookmark")


if __name__ == "__main__":
    main()
