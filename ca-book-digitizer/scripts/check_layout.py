#!/usr/bin/env python3
"""
check_layout.py — the gate. Nothing renders until this passes.

Checks, in the order they bite:

  FONTS      Carlito and LM Roman must actually resolve. Without them the
             browser substitutes different metrics and every number below is
             fiction — while still printing PASS. This used to be unchecked.
  VERTICAL   Content running under the footer rule. Invisible in the HTML.
  HORIZONTAL Content running off the right edge — a wide table or an .eq with
             white-space:nowrap. Was never checked at all.
  STRUCTURE  Empty or runaway .grp wrappers and unbalanced <div>s, the damage
             the rewriting scripts leave behind.
  PAGE SHELL Every page needs a .pno, or render.py's bookmarks and the page
             labels here silently fall back to an index.

Usage:
    python check_layout.py book.html
    python check_layout.py book.html --limit 281
    python check_layout.py book.html --no-font-check   # not recommended
"""
import argparse
import pathlib
import re
import sys

import _common as C


def structural_faults(text):
    """Text-level damage the browser will happily render anyway."""
    faults = []

    empty = len(re.findall(r'<div class="grp[^"]*">\s*</div>', text))
    if empty:
        faults.append(f"{empty} empty .grp wrapper(s) — fix_diagrams left these behind")

    opens = len(re.findall(r"<div\b", text))
    closes = len(re.findall(r"</div>", text))
    if opens != closes:
        faults.append(f"<div> imbalance: {opens} open vs {closes} close")

    pages = C.count_page_divs(text)
    grps = len(re.findall(r'class="grp', text))
    if pages and grps > pages * 3:
        faults.append(
            f"{grps} .grp wrappers across {pages} pages — runaway nesting, "
            f"re-run of fix_diagrams on an already-grouped file"
        )
    return faults


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--limit", type=float, default=None,
                    help="mm from page top where content must stop "
                         "(default: from the book profile)")
    ap.add_argument("--book", help="book profile slug (default: from data-book)")
    ap.add_argument("--no-font-check", action="store_true",
                    help="skip the font preflight (measurements become unreliable)")
    args = ap.parse_args()

    path = pathlib.Path(args.html)
    if not path.exists():
        sys.exit(f"no such file: {path}")
    text = path.read_text()
    book = C.resolve_book(path, args.book)
    limit = args.limit if args.limit is not None else book.limit_mm

    rows = C.measure(path, book, limit=limit, check_fonts=not args.no_font_check)

    right_limit = book.trim_w - book.pad_side + 0.5   # content box + tolerance
    bad_v = bad_h = 0
    print(f"{'page':>5}  {'label':>7}  {'deepest':>8}  {'slack':>7}   status")
    print("-" * 68)
    for r in rows:
        over = r["over"]
        if over > 0:
            bad_v += 1
            status = f"OVER by {over}mm  <- {r['el']}"
        elif over > -4:
            status = "ok (tight)"
        else:
            status = f"ok ({-over:.0f}mm free)"
        if r["widest"] > right_limit:
            bad_h += 1
            status += f" | WIDE by {r['widest'] - right_limit + 0.5:.1f}mm <- {r['wide_el']}"
        print(f"{r['page']:>5}  {r['label']:>7}  {r['deepest']:>7}mm  "
              f"{-over:>6.1f}mm   {status}")

    print("-" * 68)

    problems = []
    if bad_v:
        problems.append(
            f"{bad_v} page(s) overflow the footer. Shrink .write heights. Do NOT "
            f"split the page — strict 1:1 page parity with the source.")
    if bad_h:
        problems.append(
            f"{bad_h} page(s) overflow the right edge. Widen the column "
            f"(style=\"flex:1.4\") or break the .eq across two lines.")

    missing_pno = [r["page"] for r in rows if not r["has_pno"]]
    if missing_pno:
        problems.append(f"pages with no .runfoot .pno: {missing_pno}")

    problems += structural_faults(text)

    n_src = C.count_page_divs(text)
    if n_src != len(rows):
        problems.append(f"{n_src} .page divs in source but {len(rows)} found in DOM")

    if problems:
        for p in problems:
            print(f"FAIL: {p}")
        sys.exit(1)

    print(f"PASS: all {len(rows)} pages fit ({n_src} source pages of "
          f"{book.title}, fonts present, structure clean).")


if __name__ == "__main__":
    main()
