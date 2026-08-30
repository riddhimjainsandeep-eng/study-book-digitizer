#!/usr/bin/env python3
"""
fit_page.py — make every page read as fully used.

Two passes:

  1. GROW   — enlarge the page's own elements to take up the slack. Writing
              zones may grow a lot (up to 1.75x); label boxes only a little
              (1.15x), or they balloon around a single line of text.
  2. SPREAD — share whatever remains between top-level sections via
              `.body.spread` (justify-content: space-between).

Leftover height is never simply dumped at the foot of the page.

    python fit_page.py chapter.html [chapter2.html ...]

BUG HISTORY — do not reintroduce.

  1. An early version measured slack while the previous run's `.spread` was
     still applied. Spread pushes content to the bottom, so slack read ~0 and
     the script then stripped spread from every page, silently undoing itself.
     Always strip first, then measure.

  2. Growth used to compound. Each run scaled the value already in the file,
     so a box grew 1.15x per run forever and the authored size was gone for
     good — and README tells you to re-run this on existing chapters. Nodes
     that started at 20mm were found at 50mm. Every grown value now carries
     its original inline, `height:52mm/*h0:30mm*/`, and every run restores
     the baseline before measuring. Running this ten times is now the same as
     running it once, and the authored size is always recoverable.

  3. The height regex had no left boundary, so `max-height:40mm` matched on
     `height` and became `max-height:60mm`, and `line-height:12mm` was scaled
     into nonsense. It is anchored now.
"""
import argparse
import pathlib
import re
import sys

import _common as C

GROW_MAX  = 1.75    # writing zones
LABEL_MAX = 1.15    # min-height, i.e. label/node boxes
TARGET    = 6.0     # stop when this close to the limit

# Anchored so `max-height` and `line-height` are not swept up. `min-height`
# must precede `height` in the alternation or it never matches.
# Group 4 is the recorded original, present only on values a previous run grew.
H_RE = re.compile(
    r"(?<![-\w])(min-height|height)\s*:\s*(\d+(?:\.\d+)?)mm"
    r"(\s*/\*h0:(\d+(?:\.\d+)?)mm\*/)?"
    r"(\s*/\*lock\*/)?"
)

# `height:18mm/*lock*/` is never grown or reset. Some diagrams — the allegation
# cross on 1A.5 is the case that forced this — carry hand-computed SVG
# coordinates that assume exact box heights. Growing the boxes by different
# amounts slid the diagonals off the corners they were drawn to meet, and
# nothing flagged it because the page still fitted.


def restore_heights(text):
    """Put every grown value back to the size it was authored at."""
    def back(m):
        prop, cur, h0, lock = m.group(1), m.group(2), m.group(4), m.group(5)
        if lock:
            return m.group(0)
        return f"{prop}:{h0 or cur}mm"
    return H_RE.sub(back, text)


def grow(block, factor):
    def scale(m):
        prop, cur, h0, lock = m.group(1), float(m.group(2)), m.group(4), m.group(5)
        if lock:
            return m.group(0)
        base = float(h0) if h0 else cur
        cap = LABEL_MAX if prop == "min-height" else GROW_MAX
        new = min(base * factor, base * cap)
        if abs(new - base) < 0.5:
            return f"{prop}:{base:g}mm"
        return f"{prop}:{new:.0f}mm/*h0:{base:g}mm*/"
    return H_RE.sub(scale, block)


def strip_spread(text):
    text = re.sub(r'<div class="body(?: spread)?"[^>]*>', '<div class="body">', text)
    return text.replace('<div class="grp spread">', '<div class="grp">')


def reset(path):
    """Baseline the file: no spread, no accumulated growth."""
    p = pathlib.Path(path)
    p.write_text(restore_heights(strip_spread(p.read_text())))


def split_pages(text):
    parts = text.split('<div class="page"')
    return parts[0], parts[1:]


def join_pages(head, blocks):
    return '<div class="page"'.join([head] + blocks)


def fit(path, book=None, quiet=False):
    p = pathlib.Path(path)
    book = book or C.resolve_book(path)
    LIMIT = book.limit_mm
    reset(path)

    for _ in range(3):
        rows = C.measure(path, book, wait_ms=400)
        head, blocks = split_pages(p.read_text())
        changed, out = False, []
        for i, blk in enumerate(blocks):
            r = next((x for x in rows if x["i"] == i), None)
            if r and r["slack"] > TARGET:
                used = LIMIT - r["slack"]
                f = min(1.0 + (r["slack"] * 0.55) / max(used, 1), GROW_MAX)
                if f > 1.02:
                    grown = grow(blk, f)
                    changed = changed or grown != blk
                    blk = grown
            out.append(blk)
        p.write_text(join_pages(head, out))
        if not changed:
            break

    # strip spread first, then measure — see BUG HISTORY 1
    p.write_text(strip_spread(p.read_text()))
    rows = C.measure(path, book, wait_ms=400)
    head, blocks = split_pages(p.read_text())
    out, n = [], 0
    for i, blk in enumerate(blocks):
        r = next((x for x in rows if x["i"] == i), None)
        if r and r["slack"] > 4:
            blk = blk.replace('<div class="body">', '<div class="body spread">', 1)
            if r.get("only"):     # single .grp child: distribute inside it instead
                blk = blk.replace('<div class="grp">', '<div class="grp spread">', 1)
            n += 1
        out.append(blk)
    p.write_text(join_pages(head, out))

    final = C.measure(path, book, wait_ms=400)
    over = [r["page"] for r in final if r["over"] > 0]
    if not quiet:
        print(f"{path}: {n}/{len(blocks)} pages distributed")
        print("  slack:", ", ".join(f"{r['slack']:.0f}" for r in final), "mm")
        if over:
            print(f"  WARNING: pages {over} now overflow — run check_layout.py")
    return final


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("html", nargs="+")
    ap.add_argument("--book", help="book profile slug (default: from data-book)")
    ap.add_argument("--reset", action="store_true",
                    help="only undo previous growth and spread, then stop")
    args = ap.parse_args()

    for f in args.html:
        if not pathlib.Path(f).exists():
            sys.exit(f"no such file: {f}")
        if args.reset:
            reset(f)
            print(f"{f}: reset to authored sizes")
        else:
            fit(f, C.resolve_book(f, args.book))


if __name__ == "__main__":
    main()
