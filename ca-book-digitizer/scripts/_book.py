#!/usr/bin/env python3
"""
_book.py — everything that is true of one book rather than of the method.

The method (1:1 page parity, printed stays / handwriting goes, white means
write, vector only, the RED/GREEN gate) is the same for every study book. What
changes from book to book is a short list of facts: how big the page is, what
the fonts are, what goes in the running head, how pages are numbered.

Those live in `books/<slug>.json`, one file per book. Nothing else in the
pipeline carries a book-specific value, so adding a second book is writing one
profile — not editing the stylesheet or the scripts.

A profile also generates `books/<slug>.css`: a small :root block of custom
properties that template.css reads. The stylesheet stays shared and locked.
"""
import json
import os
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent.parent
# CA_BOOKS_DIR lets the selftest register a throwaway book without touching the
# real books/ directory.
BOOKS = pathlib.Path(os.environ.get("CA_BOOKS_DIR", REPO / "books"))

BOOK_ATTR = re.compile(r'<body[^>]*\bdata-book="([^"]+)"')

REQUIRED = ["slug", "title", "trim_mm", "fonts"]


class Book:
    """One book's measurements and furniture."""

    def __init__(self, data, path=None):
        self.path = path
        self.data = data
        missing = [k for k in REQUIRED if k not in data]
        if missing:
            sys.exit(f"{path or 'book profile'}: missing {', '.join(missing)}")

        self.slug = data["slug"]
        self.title = data["title"]
        self.author = data.get("author", "")
        self.brand = data.get("brand", self.author)
        self.subject = data.get("subject", self.title)

        w, h = data["trim_mm"]
        self.trim_w = float(w)
        self.trim_h = float(h)

        m = data.get("margins_mm", {})
        self.pad_top = float(m.get("top", 8))
        self.pad_side = float(m.get("side", 9))
        self.footer_band = float(m.get("footer_band", 16))

        f = data["fonts"]
        self.font_body = f["body"]
        self.font_math = f["math"]
        self.font_body_fallback = f.get("body_fallback", "DejaVu Sans, sans-serif")
        self.font_math_fallback = f.get("math_fallback", "DejaVu Serif, serif")
        self.font_install = f.get("install", {})

        self.page_number_example = data.get("page_number_example", "")
        self.notes = data.get("notes", "")

    # content must stop here — the footer band is reserved
    @property
    def limit_mm(self):
        return self.trim_h - self.footer_band

    @property
    def required_fonts(self):
        return [self.font_body, self.font_math]

    @property
    def css_path(self):
        return BOOKS / f"{self.slug}.css"

    def css(self):
        return f"""/* GENERATED from books/{self.slug}.json — do not edit by hand.
   Regenerate with: python ca-book-digitizer/scripts/newbook.py --regen {self.slug}

   {self.title}{f' — {self.author}' if self.author else ''}
   Trim {self.trim_w:g} x {self.trim_h:g} mm. Everything else lives in
   ca-book-digitizer/assets/template.css, which is shared by every book. */
:root {{
  --trim-w: {self.trim_w:g}mm;
  --trim-h: {self.trim_h:g}mm;
  --pad-top: {self.pad_top:g}mm;
  --pad-side: {self.pad_side:g}mm;
  --foot-band: {self.footer_band:g}mm;
  --font-body: "{self.font_body}", {self.font_body_fallback};
  --font-math: "{self.font_math}", {self.font_math_fallback};
}}
@page {{ size: var(--trim-w) var(--trim-h); margin: 0; }}
"""

    def write_css(self):
        BOOKS.mkdir(exist_ok=True)
        self.css_path.write_text(self.css())
        return self.css_path

    def save(self):
        BOOKS.mkdir(exist_ok=True)
        p = self.path or BOOKS / f"{self.slug}.json"
        p.write_text(json.dumps(self.data, indent=2) + "\n")
        self.path = p
        return p


def load(slug):
    p = BOOKS / f"{slug}.json"
    if not p.exists():
        have = ", ".join(sorted(x.stem for x in BOOKS.glob("*.json"))) or "none"
        sys.exit(f"no book profile '{slug}'. Profiles present: {have}")
    return Book(json.loads(p.read_text()), p)


def all_slugs():
    return sorted(x.stem for x in BOOKS.glob("*.json")) if BOOKS.exists() else []


def resolve(html_path=None, slug=None):
    """
    Work out which book a chapter belongs to.

    1. an explicit --book
    2. <body data-book="..."> in the chapter
    3. the only profile there is
    Otherwise stop and ask, rather than guessing a trim size — getting that
    wrong means rebuilding the chapter.
    """
    if slug:
        return load(slug)
    if html_path:
        m = BOOK_ATTR.search(pathlib.Path(html_path).read_text())
        if m:
            return load(m.group(1))
    slugs = all_slugs()
    if len(slugs) == 1:
        return load(slugs[0])
    if not slugs:
        sys.exit("no book profiles in books/. Create one:\n"
                 "  python ca-book-digitizer/scripts/newbook.py --help")
    sys.exit(
        f"which book? profiles: {', '.join(slugs)}\n"
        f'  add   <body data-book="{slugs[0]}">   to the chapter, or pass --book'
    )
