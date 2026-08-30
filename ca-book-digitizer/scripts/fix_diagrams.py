#!/usr/bin/env python3
"""
fix_diagrams.py — repair the diagram faults that keep recurring.

    python fix_diagrams.py chapter.html [chapter2.html ...]

1. LOOSE CONNECTORS. Long stems make a tree read as three unrelated objects
   floating on the page. Rewrites every `svg.conn` to tight geometry: short
   stub under the label, bar close beneath it, arrowhead touching the box top.

2. SPLIT NODE LABELS. `.node` is a flex container, so bare text mixed with
   <b> tags becomes several flex items and the label renders scrambled side by
   side ("Conversion of | LogintoIndices Vice | & Versa"). Wraps node content
   in a single <span>.

3. DIAGRAMS TORN APART BY SPACING. A label, its connector and the row of boxes
   it points at are one object. Wraps each such triple in `.grp` so fit_page's
   distribute pass cannot pull the arrows away from their boxes.

BUG HISTORY — do not reintroduce.

  Grouping used to run over whatever it was given, including its own previous
  output. Every run wrapped the wrapper: `.grp` count on sample.html went
  14 -> 17 -> 19 -> 21 across three runs, leaving empty `.grp` shells behind
  (5 of the 14 in the shipped file were empty, and 2 of 4 in another), and
  check_layout still said PASS because nothing looked at structure. README
  tells you to re-run this on existing chapters, so the damage accumulated
  every rebuild.

  Grouping is now idempotent: a page that already carries `.grp` wrappers is
  left alone, and empty shells are swept up, so ten runs give exactly what one
  run gives. Connector geometry and node-span wrapping were already
  deterministic and stay that way.
"""
import argparse
import pathlib
import re
import sys

import _common as C

SVG = re.compile(r'<svg class="conn"[^>]*viewBox="0 0 ([\d.]+) [\d.]+"[^>]*>(.*?)</svg>', re.S)
# Only wrap a node whose content is plain inline markup. `(?!\s*<span)` skips
# one already wrapped even when a newline follows the opening tag.
NODE = re.compile(r'(<div class="node[^"]*"[^>]*>)(?!\s*<span)((?:(?!</?div\b).)*?)(</div>)', re.S)

BAR, TIP, H = 5.0, 11.0, 17.0   # tight connector geometry, in viewBox units


def rebuild_connector(m):
    w, inner = float(m.group(1)), m.group(2)
    centres = [float(x) for x in re.findall(
        r'polygon points="[\d.\-]+,[\d.]+ [\d.\-]+,[\d.]+ ([\d.]+),[\d.]+"', inner)]
    if not centres:
        return m.group(0)
    parent = re.search(r"M([\d.]+),0", inner)
    d = []
    if parent:                                   # omit for continuation elbows
        d.append(f"M{float(parent.group(1))},0 V{BAR}")
    d.append(f"M{centres[0]},{BAR} H{centres[-1]}")
    d += [f"M{c},{BAR} V{TIP}" for c in centres]
    heads = "".join(
        f'\n  <polygon points="{c-3.6},{TIP} {c+3.6},{TIP} {c},{H}"/>' for c in centres)
    return (f'<svg class="conn" viewBox="0 0 {w:g} {H:g}" height="{H:g}" '
            f'preserveAspectRatio="none">\n  <path d="{" ".join(d)}"/>{heads}\n</svg>')


RULED_EMPTY = re.compile(r'(<div class="[^"]*\bruled\b[^"]*"([^>]*)>)\s*</div>')
# strip passes, so re-running rebuilds the lines instead of stacking them
STRIP_WRAPPED = re.compile(
    r'\s*<div class="rules">(?:\s*<div class="ws-line"></div>)*\s*</div>')
STRIP_BARE = re.compile(
    r'(<div class="[^"]*\bruled\b[^"]*"[^>]*>)(?:\s*<div class="ws-line"></div>)+\s*(</div>)')
RULE_PITCH_MM = 8.82
FIT_MAX = 1.75          # fit_page may grow a .write this much after this runs


def fill_ruled(text):
    """
    Put real .ws-line elements inside every .ruled surface.

    A CSS gradient would be simpler, but chromium exports one as a PDF tiling
    pattern drawn into a form scaled 3.125x: it goes soft as soon as you zoom
    in GoodNotes while every other line on the page stays crisp. Real bordered
    divs export as vector strokes.

    The lines go in a .rules wrapper that the stylesheet lifts out of flow, so
    they never add height to the surface holding them, and are over-provisioned
    because fit_page runs after this and may grow the box.
    """
    text = STRIP_WRAPPED.sub("", text)
    text = STRIP_BARE.sub(r"\1\2", text)

    def fill(m):
        open_tag, attrs = m.group(1), m.group(2)
        h = re.search(r"height:\s*(\d+(?:\.\d+)?)mm", attrs)
        n = 40 if not h else int(float(h.group(1)) * FIT_MAX / RULE_PITCH_MM) + 2
        lines = "".join('\n        <div class="ws-line"></div>' for _ in range(n))
        return f'{open_tag}\n      <div class="rules">{lines}\n      </div>\n    </div>'
    return RULED_EMPTY.subn(fill, text)


def drop_empty_groups(text):
    n = 0
    while True:
        new, k = re.subn(r'[ \t]*<div class="grp[^"]*">\s*</div>\n?', "", text)
        n += k
        text = new
        if not k:
            return text, n


def group_diagrams(page):
    m = re.search(r'(<div class="body[^"]*">\n)(.*?)(\n  </div>\n  <div class="runfoot")',
                  page, re.S)
    if not m:
        return page
    lines = m.group(2).split("\n")

    # Base indent is derived rather than assumed to be 4 spaces. A hard-coded
    # 4 silently produced one giant chunk (so nothing grouped) on any page
    # whose body content sits at a different depth.
    indents = [len(l) - len(l.lstrip(" ")) for l in lines if l.strip().startswith("<")]
    if not indents:
        return page
    base = min(indents)

    chunks, cur = [], []
    for line in lines:
        is_top = line.strip().startswith("<") and (len(line) - len(line.lstrip(" "))) == base
        if is_top and cur:
            chunks.append(cur)
            cur = [line]
        else:
            cur.append(line)
    if cur:
        chunks.append(cur)

    groups, i = [], 0
    while i < len(chunks):
        g = [chunks[i]]
        while i + 1 < len(chunks) and '<svg class="conn"' in "\n".join(chunks[i + 1]):
            g.append(chunks[i + 1])
            if i + 2 < len(chunks):
                g.append(chunks[i + 2])
            i += 2
        groups.append(g)
        i += 1

    pad = " " * base
    out = []
    for g in groups:
        text = "\n".join("\n".join(c) for c in g)
        if len(g) > 1 and text.strip():
            body = "\n".join("  " + l if l.strip() else l for l in text.split("\n"))
            out.append(f'{pad}<div class="grp">\n' + body + f"\n{pad}</div>")
        else:
            out.append(text)
    return page[:m.start(2)] + "\n".join(out) + page[m.end(2):]


def process(text):
    text, n_conn = SVG.subn(rebuild_connector, text)
    text, n_node = NODE.subn(
        lambda m: m.group(1) + "<span>" + m.group(2).strip() + "</span>" + m.group(3), text)

    text, n_ruled = fill_ruled(text)
    text, n_empty = drop_empty_groups(text)

    # A page that already carries .grp wrappers is left alone — re-grouping an
    # already-grouped page is exactly what produced the runaway nesting.
    #
    # There is deliberately no --regroup flag. It was written and removed: to
    # rebuild grouping you must first strip the existing wrappers, and finding
    # a wrapper's matching </div> by regex gets it wrong on nested markup, so
    # the "rebuild" silently unbalanced the page (the guard in main() caught it
    # every time). If a page needs regrouping, delete its .grp wrappers by hand
    # and run this again.
    parts = text.split('<div class="page"')
    rebuilt = [pg if 'class="grp' in pg else group_diagrams(pg) for pg in parts[1:]]
    text = '<div class="page"'.join([parts[0]] + rebuilt)
    text, more = drop_empty_groups(text)

    n_grp = len(re.findall(r'class="grp', text))
    n_skipped = sum(1 for pg in parts[1:] if 'class="grp' in pg)
    return text, dict(conn=n_conn, node=n_node, empty=n_empty + more,
                      grp=n_grp, skipped=n_skipped, ruled=n_ruled)


def main():
    ap = argparse.ArgumentParser(description="repair recurring diagram faults")
    ap.add_argument("html", nargs="+")
    args = ap.parse_args()

    for f in args.html:
        p = pathlib.Path(f)
        if not p.exists():
            sys.exit(f"no such file: {f}")
        before = p.read_text()
        after, st = process(before)

        # Never write markup this script has just unbalanced. Regex surgery on
        # HTML is the risk this whole file runs, and a lost </div> reflows the
        # rest of the chapter without any error appearing anywhere.
        opens, closes = after.count("<div"), after.count("</div>")
        if opens != closes:
            sys.exit(f"{f}: ABORTED — rewrite would leave {opens} <div> vs "
                     f"{closes} </div>. File not written.")
        if C.count_page_divs(after) != C.count_page_divs(before):
            sys.exit(f"{f}: ABORTED — rewrite changed the page count. File not written.")
        p.write_text(after)
        print(f"{f}: {st['conn']} connectors tightened, {st['node']} node labels "
              f"wrapped, {st['ruled']} ruled surfaces lined, "
              f"{st['empty']} empty groups removed, {st['grp']} groups"
              + (f", {st['skipped']} page(s) already grouped"
                 if st["skipped"] else ""))


if __name__ == "__main__":
    main()
