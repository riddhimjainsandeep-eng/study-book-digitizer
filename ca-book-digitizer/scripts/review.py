#!/usr/bin/env python3
"""
review.py — grade a chapter before it is handed over.

    python review.py chapters/src/sample.html "chapters/out/Sample Chapter.pdf"

Findings are graded the way the user grades them:

  RED    The page is unusable as a study page. Layout visually broken, 1:1
         page parity with the book lost, the maths or the trim wrong, the
         fonts missing, or a surface that should be infinitely zoomable
         exported as a bitmap. Weight 3. NEVER hand over a chapter with a RED
         outstanding — keep fixing and re-running until there are none.

  GREEN  A real mistake worth reporting, but the chapter can be studied from
         today. Weight 1. Fix it if there is time; otherwise say it exists,
         ship, and come back to it.

Exit code is 1 while any RED stands, so this can gate a build.

What this cannot do: judge whether a page LOOKS right. Ballooned boxes, an
arrow that misses its box, a ribbon that reads as two objects and content
blanked that the publisher actually printed all passed every automated check
in this repo for weeks. The eye pass in references/review-checklist.md is not
optional and is not replaced by a green run here.
"""
import argparse
import pathlib
import re
import sys

import _common as C

RED, GREEN = "RED", "GREEN"


class Findings:
    def __init__(self):
        self.items = []

    def add(self, level, page, what, why=""):
        self.items.append((level, page, what, why))

    def of(self, level):
        return [f for f in self.items if f[0] == level]


def check_html(path, book, f):
    text = pathlib.Path(path).read_text()
    rows = C.measure(path, book, check_fonts=False)

    with C.open_page(path, book, check_fonts=False) as pg:
        missing = C.missing_fonts(pg, book)
    if missing:
        f.add(RED, "-", f"fonts not installed: {', '.join(missing)}",
              "every measurement is taken against substituted metrics")

    right_limit = book.trim_w - book.pad_side + 0.5
    for r in rows:
        if r["over"] > 0:
            f.add(RED, r["label"], f"content runs {r['over']}mm under the footer",
                  f"deepest element: {r['el']}")
        if r["widest"] > right_limit:
            f.add(RED, r["label"], f"content runs off the right edge",
                  f"widest element: {r['wide_el']}")
        if not r["has_pno"]:
            f.add(RED, r["label"], "page has no .pno in its runfoot")
        # a page far emptier than the limit reads as unfinished
        if r["slack"] > 25:
            f.add(GREEN, r["label"], f"{r['slack']:.0f}mm of slack — page may read unfinished",
                  "distribute with .spread rather than growing boxes")

    # Rule 7: arrows are shapes, never glyphs. A glyph cannot be weighted to
    # match the book and resolves through a fallback font, so it renders as an
    # empty box on a machine carrying only the two required fonts.
    glyphs = re.findall(r"&#(?:8592|8594|8595|10229|10230|11015);|[→←↓⟶⟵⬇]", text)
    if glyphs:
        f.add(RED, "-", f"{len(glyphs)} text-glyph arrow(s) in the markup",
              "use .farrow / .barrow SVG shapes — see layout-recipes.md")

    # A flex container turns each contiguous inline run into its own flex item,
    # so bare text mixed with <span>/<b> is laid out side by side with the
    # spaces collapsed: "a, b, care in prop if". fix_diagrams handles this for
    # .node; any other flex box has to be caught here. Wrap the content in one
    # <span>.
    FLEX = re.compile(r'(<div[^>]*style="[^"]*display:\s*flex[^"]*"[^>]*>)(.*?)(</div>)', re.S)
    scrambled = 0
    for m in FLEX.finditer(text):
        inner = m.group(2)
        if "<div" in inner or inner.strip().startswith("<span>"):
            continue
        if re.search(r"<(span|b|i|sup|sub)\b", inner) and re.sub(r"<[^>]+>", "", inner).strip():
            scrambled += 1
    if scrambled:
        f.add(RED, "-", f"{scrambled} flex box(es) mixing bare text with inline tags",
              "renders scrambled side by side — wrap the content in one <span>")

    empty = len(re.findall(r'<div class="grp[^"]*">\s*</div>', text))
    if empty:
        f.add(RED, "-", f"{empty} empty .grp wrapper(s)", "structural damage")
    if text.count("<div") != text.count("</div>"):
        f.add(RED, "-", "unbalanced <div> tags")

    pages = C.count_page_divs(text)
    grps = len(re.findall(r'class="grp', text))
    if pages and grps > pages * 3:
        f.add(RED, "-", f"{grps} .grp across {pages} pages — runaway nesting")

    # a label box grown to the cap is the ballooning signature
    for m in re.finditer(r"min-height:(\d+(?:\.\d+)?)mm/\*h0:(\d+(?:\.\d+)?)mm\*/", text):
        cur, base = float(m.group(1)), float(m.group(2))
        if base >= 40:
            f.add(GREEN, "-", f"label box authored at {base:g}mm",
                  "boxes this tall around one line of text are the ballooning fault")
            break
    return rows, text


def check_pdf(pdf, html_text, book, f):
    from pypdf import PdfReader
    r = PdfReader(str(pdf))
    n_pdf, n_src = len(r.pages), C.count_page_divs(html_text)
    if n_pdf != n_src:
        f.add(RED, "-", f"1:1 parity lost — {n_src} source pages, {n_pdf} PDF pages")

    box = r.pages[0].mediabox
    w = float(box.width) * 25.4 / 72
    h = float(box.height) * 25.4 / 72
    if abs(w - book.trim_w) > 1 or abs(h - book.trim_h) > 1:
        f.add(RED, "-", f"trim is {w:.1f}x{h:.1f}mm, must be "
                        f"{book.trim_w:.0f}x{book.trim_h:.0f}mm ({book.title})")

    # Anything not drawn as vector defeats the point of the format: these pages
    # are zoomed hard on an iPad and everything else stays sharp.
    for i, p in enumerate(r.pages, 1):
        res = p.get("/Resources").get_object()
        raster = False
        if "/Pattern" in res:
            raster = True
        xo = res.get("/XObject")
        if xo:
            for _, ref in xo.get_object().items():
                o = ref.get_object()
                if o.get("/Subtype") == "/Image":
                    raster = True
                elif o.get("/Subtype") == "/Form" and b"/Pattern" in o.get_data():
                    raster = True
        if raster:
            f.add(RED, f"pdf p{i}", "page contains a bitmap or tiling pattern",
                  "it will blur under zoom while the rest of the page stays sharp")

    marks = 0
    for dest in (r.outline or []):
        marks += 1
    if marks and marks < n_pdf:
        f.add(GREEN, "-", f"{n_pdf - marks} page(s) have no bookmark")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("pdf", nargs="?")
    ap.add_argument("--book", help="book profile slug (default: from data-book)")
    args = ap.parse_args()

    src = pathlib.Path(args.html)
    if not src.exists():
        sys.exit(f"no such file: {src}")

    book = C.resolve_book(src, args.book)
    f = Findings()
    _, text = check_html(src, book, f)
    if args.pdf:
        pdf = pathlib.Path(args.pdf)
        if not pdf.exists():
            f.add(RED, "-", f"no rendered PDF at {pdf}")
        else:
            check_pdf(pdf, text, book, f)

    reds, greens = f.of(RED), f.of(GREEN)
    for level, items in ((RED, reds), (GREEN, greens)):
        if not items:
            continue
        print(f"\n{level}  ({len(items)})")
        for _, page, what, why in items:
            print(f"   [{page}] {what}")
            if why:
                print(f"          {why}")

    # Density, not a raw count. A flat "10 - 3xRED - GREEN" floors at zero
    # after ten findings, so a 120-page chapter with a dozen small faults
    # scored the same as one that was broken end to end. The scale is
    # anchored so "a RED on every page" is 0 and "nothing found" is 10.
    pages = max(1, C.count_page_divs(pathlib.Path(args.html).read_text()))
    penalty = (3 * len(reds) + len(greens)) / (3 * pages)
    score = max(0.0, min(10.0, 10 * (1 - penalty)))
    print(f"\nrating   : {score:.1f}/10 over {pages} pages of {book.title} "
          f"({len(reds)} red x3, {len(greens)} green x1)")
    if reds:
        print("verdict  : DO NOT HAND OVER — fix every RED and run this again.")
        print("           The rating is commentary; one RED is disqualifying "
              "whatever it says.")
        sys.exit(1)
    print("verdict  : automated checks clear.")
    print("           Still do the eye pass — references/review-checklist.md.")
    print("           No script has ever caught the faults that mattered here.")


if __name__ == "__main__":
    main()
