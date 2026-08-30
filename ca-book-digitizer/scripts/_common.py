#!/usr/bin/env python3
"""
_common.py — one copy of the things every script here needs.

Before this existed, check_layout.py and fit_page.py each carried their own
copy of the page-measuring probe, the mm conversion and the 261mm limit. They
drifted: a fix to one was not a fix to the other. Constants and the probe now
live here so "the limit" means one thing across the pipeline.

Nothing in here renders or edits. It measures, it launches a browser, and it
tells you what is missing.
"""
import glob
import os
import pathlib
import re
import sys
from contextlib import contextmanager

import _book

# Trim, margins and fonts are per-book and live in books/<slug>.json.
# Nothing here hard-codes them: `resolve_book()` finds the profile from the
# chapter's data-book attribute, an explicit --book, or the only profile
# present. Getting a trim size wrong means rebuilding the chapter, so an
# ambiguous case stops rather than guessing.
resolve_book = _book.resolve
load_book = _book.load

PAGE_DIV_RE = re.compile(r'<div class="page[\s"]')


def count_page_divs(html_text):
    """How many pages the source claims. The PDF must match this exactly."""
    return len(PAGE_DIV_RE.findall(html_text))


# ---------------------------------------------------------------- browser

def _chromium_candidates():
    pats = [
        "/opt/pw-browsers/chromium-*/chrome-linux/chrome",
        os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux/chrome"),
        os.path.expanduser("~/Library/Caches/ms-playwright/chromium-*/chrome-linux/chrome"),
    ]
    out = []
    for pat in pats:
        out += sorted(glob.glob(pat))
    return out


def launch_chromium(p):
    """
    Launch chromium, preferring whatever playwright is configured to use.

    Falls back to a browser already present in the image when playwright's
    own pinned build is absent — a version skew between the pip package and a
    preinstalled browser otherwise stops the whole pipeline with a stack
    trace that says nothing about fonts, layout or pages.

    Set CA_CHROMIUM to force a specific binary.
    """
    args = ["--no-sandbox"] if os.name == "posix" and os.geteuid() == 0 else []
    forced = os.environ.get("CA_CHROMIUM")
    if forced:
        return p.chromium.launch(executable_path=forced, args=args)
    try:
        return p.chromium.launch(args=args)
    except Exception as first:
        for exe in _chromium_candidates():
            try:
                return p.chromium.launch(executable_path=exe, args=args)
            except Exception:
                continue
        raise SystemExit(
            f"cannot start chromium: {first}\n"
            "  fix: python -m playwright install chromium\n"
            "  or:  set CA_CHROMIUM=/path/to/chrome"
        )


FONT_PROBE = """(FONTS) => {
  const probe = (font) => {
    const c = document.createElement('canvas').getContext('2d');
    const t = 'mmmmmmmmmmlliWWWWQQQ';
    c.font = '72px monospace';
    const base = c.measureText(t).width;
    c.font = `72px "${font}", monospace`;
    return c.measureText(t).width !== base;
  };
  return FONTS.filter(f => !probe(f));
}"""


def missing_fonts(pg, book):
    """Font names the browser cannot actually resolve."""
    return pg.evaluate(FONT_PROBE, book.required_fonts)


def warn_or_die_on_fonts(pg, book, fatal=True):
    miss = missing_fonts(pg, book)
    if not miss:
        return
    hints = "\n".join(f"    {k:<14} {v}" for k, v in book.font_install.items())
    msg = (
        f"FONT ERROR: not installed: {', '.join(miss)}\n"
        f"  {book.title} is measured against these. Substituted metrics make\n"
        "  every number below fiction, and the checks still say PASS.\n"
        + (hints or "    (no install hints in the book profile)")
    )
    if fatal:
        sys.exit(msg)
    print(msg, file=sys.stderr)


# ---------------------------------------------------------------- measuring

# One probe, used by check_layout and fit_page alike.
#
# `.body *` is deliberately not the whole story: content placed directly under
# .page (outside .body) used to be invisible to the checker, so it walks
# .page > * as well and reports the deepest of either.
#
# `.body` itself is skipped, and so is `.runfoot`. `.body` is `flex:1 1 auto`,
# so its own bottom edge always sits exactly on the limit — measuring it makes
# every page report zero slack and quietly stops fit_page from ever growing
# anything. Only what is *inside* the body counts.
PROBE = """(LIMIT) => Array.from(document.querySelectorAll('.page')).map((pg, i) => {
    const pr = pg.getBoundingClientRect();
    const mm = v => +(v * 25.4 / 96).toFixed(1);
    const SKIP = ['spacer', 'runfoot', 'body'];

    // Measure what is VISIBLE, not what the box claims. Content deliberately
    // clipped by an overflow:hidden ancestor (a ruled surface holds more lines
    // than it shows, so the count survives fit_page growing it) otherwise
    // reports its full extent and fails the page for overflow that never
    // reaches the paper.
    const visible = (el, r) => {
        let bottom = r.bottom, right = r.right;
        for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
            const cs = getComputedStyle(p);
            if (cs.overflowY !== 'visible' || cs.overflowX !== 'visible') {
                const pr = p.getBoundingClientRect();
                if (cs.overflowY !== 'visible') bottom = Math.min(bottom, pr.bottom);
                if (cs.overflowX !== 'visible') right  = Math.min(right,  pr.right);
            }
        }
        return { bottom, right };
    };

    let maxB = 0, who = '', maxR = 0, wide = '';
    const consider = (el) => {
        if (SKIP.some(c => el.classList.contains(c))) return;
        const r = el.getBoundingClientRect();
        if (r.height === 0 && r.width === 0) return;
        const v = visible(el, r);
        if (v.bottom > maxB) { maxB = v.bottom; who = el.className || el.tagName; }
        if (v.right  > maxR) { maxR = v.right;  wide = el.className || el.tagName; }
    };
    pg.querySelectorAll('.body *').forEach(consider);
    Array.from(pg.children).forEach(consider);

    const body = pg.querySelector('.body');
    const kids = body ? body.children.length : 0;
    const only = (kids === 1 && body.children[0].classList.contains('grp'));
    const foot = pg.querySelector('.runfoot');
    const pno  = foot ? foot.querySelector('.pno') : null;

    const deepest = mm(maxB - pr.top);
    return {
        i: i,
        page: i + 1,
        label: pno ? pno.textContent.trim() : `#${i + 1}`,
        has_pno: !!pno,
        deepest: deepest,
        slack: +(LIMIT - deepest).toFixed(1),
        over: +(deepest - LIMIT).toFixed(1),
        widest: mm(maxR - pr.left),
        wide_el: String(wide).slice(0, 44),
        pageH: mm(pr.height),
        kids: kids,
        only: only,
        el: String(who).slice(0, 44)
    };
})"""


MATH_DELIMS = (r"\\(", "$$")


def count_formulas(html_text):
    """How many LaTeX formulas the source contains."""
    return html_text.count("\\(") + html_text.count("$$") // 2


def await_mathjax(pg, html_text, timeout_ms=60000):
    """
    Block until MathJax has typeset every formula in the source.

    Every measurement here happens after the browser has laid the page out.
    Maths typeset by MathJax appears a moment later, so measuring without
    waiting reports the page BEFORE the formulas had size — silently
    under-measuring every page that carries maths.

    Readiness is counted, not signalled. MathJax 4 resolves startup.promise
    only after its speech worker loads, and chromium blocks Web Workers on
    file:// URLs, so that promise never settles in this pipeline. Counting
    <mjx-container> against the formulas in the source is exact and does not
    depend on MathJax's internal state.
    """
    expected = count_formulas(html_text)
    if not expected:
        return
    try:
        pg.wait_for_function(
            "n => document.querySelectorAll('mjx-container').length >= n",
            arg=expected, timeout=timeout_ms)
    except Exception:
        got = pg.evaluate("() => document.querySelectorAll('mjx-container').length")
        sys.exit(
            f"MathJax typeset {got} of {expected} formulas within "
            f"{timeout_ms // 1000}s.\n"
            "  Check the chapter loads assets/mathjax/config.js and then\n"
            "  assets/mathjax/tex-mml-svg-mathjax-newcm.js, in that order."
        )


@contextmanager
def open_page(html_path, book, wait_ms=700, check_fonts=True, fatal_fonts=True):
    """Open the HTML in chromium and hand back the playwright page."""
    from playwright.sync_api import sync_playwright

    src = pathlib.Path(html_path).resolve()
    if not src.exists():
        sys.exit(f"no such file: {src}")
    with sync_playwright() as p:
        b = launch_chromium(p)
        try:
            pg = b.new_page()
            pg.goto(src.as_uri())
            await_mathjax(pg, src.read_text())
            pg.wait_for_timeout(wait_ms)
            if check_fonts:
                warn_or_die_on_fonts(pg, book, fatal=fatal_fonts)
            yield pg
        finally:
            b.close()


def measure(html_path, book, limit=None, wait_ms=700,
            check_fonts=True, fatal_fonts=True):
    with open_page(html_path, book, wait_ms, check_fonts, fatal_fonts) as pg:
        return pg.evaluate(PROBE, book.limit_mm if limit is None else limit)
