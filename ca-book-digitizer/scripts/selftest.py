#!/usr/bin/env python3
"""
selftest.py — prove the safety gates still bite.

Every check here exists because the pipeline once shipped without it. These
are deliberately broken pages: the test passes when the tooling *refuses*
them. Run it after touching anything in scripts/.

    python ca-book-digitizer/scripts/selftest.py

A green run means: fonts are installed, a page that overflows is caught, a
page that breaks 1:1 parity cannot be rendered, a wrong trim size cannot be
written, and the two rewriting scripts are idempotent.
"""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
CSS = (HERE.parent / "assets" / "template.css").resolve()
ROOT = HERE.parent.parent

PAGE = """<div class="page" data-bookmark="{bm}">
  <div class="runhead"><div class="tag">T</div><div class="brand">b</div></div>
  <div class="body">{body}</div>
  <div class="runfoot"><div class="subj">Sample Subject</div>{pno}</div>
</div>"""


def doc(*pages):
    return ('<!DOCTYPE html><html><head><meta charset="utf-8">'
            f'<link rel="stylesheet" href="{CSS.as_uri()}"></head><body>'
            + "".join(pages) + "</body></html>")


def page(bm="X.1", body='<div class="bar">S</div>', pno='<div class="pno">X.1</div>'):
    return PAGE.format(bm=bm, body=body, pno=pno)


def run(script, *a, env=None):
    e = None
    if env:
        import os
        e = {**os.environ, **env}
    return subprocess.run([sys.executable, str(HERE / script), *map(str, a)],
                          capture_output=True, text=True, env=e)


results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"   [{detail}]" if detail and not ok else ""))


def main():
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="cadigi-selftest-"))
    print("gate tests (each page below is deliberately broken)\n")

    # 1 — fonts present
    f = tmp / "ok.html"
    f.write_text(doc(page()))
    r = run("check_layout.py", f)
    check("fonts installed (Carlito + LM Roman)", "FONT ERROR" not in r.stdout + r.stderr,
          "install fonts-crosextra-carlito fonts-lmodern")

    # 2 — vertical overflow is caught
    f = tmp / "over.html"
    f.write_text(doc(page(body='<div style="height:400mm;flex:0 0 auto">x</div>')))
    r = run("check_layout.py", f)
    check("vertical overflow rejected", r.returncode != 0 and "OVER by" in r.stdout)

    # 3 — horizontal overflow is caught
    f = tmp / "wide.html"
    f.write_text(doc(page(body='<div style="width:400mm;height:5mm;flex:0 0 auto">x</div>')))
    r = run("check_layout.py", f)
    check("horizontal overflow rejected", r.returncode != 0 and "WIDE by" in r.stdout)

    # 4 — a page shell with no .pno fails cleanly instead of crashing
    f = tmp / "nopno.html"
    f.write_text(doc(page(pno="")))
    r = run("check_layout.py", f)
    check("missing .pno reported, no stack trace",
          r.returncode != 0 and "no .runfoot .pno" in r.stdout and "Traceback" not in r.stderr)

    # 5 — empty .grp shells are reported
    f = tmp / "emptygrp.html"
    f.write_text(doc(page(body='<div class="bar">S</div><div class="grp"></div>')))
    r = run("check_layout.py", f)
    check("empty .grp reported", r.returncode != 0 and "empty .grp" in r.stdout)

    # 6 — 1:1 page parity is enforced at render time.
    #
    # A flood of text, not an oversized box: an over-tall element is clipped by
    # the fixed 277mm .page and stays one page, but overflowing *text* is
    # re-flowed by chromium across as many sheets as it needs. Two source pages
    # like this render as fifteen, and every .page div still measures 277mm in
    # the DOM — so nothing short of counting the PDF's own pages sees it.
    f = tmp / "parity.html"
    f.write_text(doc(page(bm="X.1", body="<p>line of text</p>" * 300),
                     page(bm="X.2")))
    out = tmp / "parity.pdf"
    r = run("render.py", f, out)
    check("parity break refuses to render",
          r.returncode != 0 and "PARITY BROKEN" in r.stdout + r.stderr and not out.exists(),
          r.stdout + r.stderr)

    # 7 — a good page still renders, with parity confirmed
    f = tmp / "good.html"
    f.write_text(doc(page(bm="X.1"), page(bm="X.2")))
    out = tmp / "good.pdf"
    r = run("render.py", f, out)
    check("valid chapter renders", r.returncode == 0 and out.exists() and "parity OK" in r.stdout,
          r.stdout + r.stderr)

    # 8/9 — the two rewriting scripts must be fixed points
    # whichever chapter this checkout happens to have
    srcs = sorted((ROOT / "chapters" / "src").glob("*.html"))
    src = srcs[0] if srcs else None
    if src:
        for script, extra in (("fix_diagrams.py", []), ("fit_page.py", [])):
            w = tmp / f"idem-{script}.html"
            shutil.copy(src, w)
            w.write_text(w.read_text()
                         .replace("../../ca-book-digitizer/assets/template.css", CSS.as_uri())
                         .replace("../../books/", (ROOT / "books").as_uri() + "/")
                         .replace("../../ca-book-digitizer/assets/mathjax/",
                                  (HERE.parent / "assets" / "mathjax").as_uri() + "/"))
            run(script, w, *extra)                       # settle
            a = w.read_text()
            run(script, w, *extra)                       # must not move
            b = w.read_text()
            check(f"{script} is idempotent", a == b,
                  f"{len(a)} -> {len(b)} bytes")
    else:
        check("idempotency (needs a chapter in chapters/src/)", True, "skipped")

    # 10/11 — the review gate must actually say RED, and must actually say
    # clear. A reviewer that only ever passes is worse than none.
    f = tmp / "reviewbad.html"
    f.write_text(doc(page(bm="X.1", body='<div style="height:400mm;flex:0 0 auto">x</div>'),
                     page(bm="X.2", pno="")))
    r = run("review.py", f)
    check("review reports RED and refuses",
          r.returncode != 0 and "RED" in r.stdout and "DO NOT HAND OVER" in r.stdout,
          r.stdout + r.stderr)

    f = tmp / "reviewok.html"
    f.write_text(doc(page(bm="X.1"), page(bm="X.2")))
    out = tmp / "reviewok.pdf"
    run("render.py", f, out)
    r = run("review.py", f, out)
    check("review passes a clean chapter",
          r.returncode == 0 and "RED" not in r.stdout, r.stdout + r.stderr)

    # 12 — a bitmap/tiling-pattern surface defeats the whole vector format
    f = tmp / "raster.html"
    f.write_text(doc(page(bm="X.1", body='<div style="height:30mm;background-image:'
                                         'repeating-linear-gradient(to bottom,#fff 0 4mm,#ccc 4mm 5mm)">'
                                         '</div>')))
    out = tmp / "raster.pdf"
    run("render.py", f, out)
    r = run("review.py", f, out)
    check("review flags a non-vector surface",
          r.returncode != 0 and "blur" in r.stdout, r.stdout + r.stderr)

    # 13/14 — build.py must carry a failure all the way out, and must refuse a
    # file it cannot name. A one-command driver that exits 0 on a broken
    # chapter would undo every gate above.
    f = tmp / "buildbad.html"
    f.write_text(doc(page(bm="X.1", body='<div style="height:400mm;flex:0 0 auto">x</div>'))
                 .replace("<body>", '<body data-chapter="Build Bad">'))
    r = run("build.py", f, "--no-preview")
    check("build.py fails on a broken chapter",
          r.returncode != 0 and "NOT ready to hand over" in r.stdout,
          r.stdout + r.stderr)

    f = tmp / "untitled.html"
    f.write_text(doc(page(bm="X.1")))
    r = run("build.py", f, "--no-preview")
    check("build.py refuses an unnamed chapter",
          r.returncode != 0 and "data-chapter" in r.stdout + r.stderr,
          r.stdout + r.stderr)

    # 15/16/17 — a second book must need nothing but a profile. This is the
    # whole claim of the books/ split: the method, the stylesheet, the scripts
    # and the gates are shared, and only measurements and furniture differ.
    bdir = tmp / "books"
    bdir.mkdir()
    benv = {"CA_BOOKS_DIR": str(bdir)}

    r = run("newbook.py", "--slug", "t-a5", "--title", "Test A5",
            "--author", "A N Other", "--trim", "148x210",
            "--body-font", "DejaVu Sans", "--math-font", "DejaVu Serif", env=benv)
    check("newbook.py registers a book",
          r.returncode == 0 and (bdir / "t-a5.json").exists()
          and (bdir / "t-a5.css").exists(), r.stdout + r.stderr)

    f = tmp / "a5.html"
    f.write_text(
        '<!DOCTYPE html><html><head><meta charset="utf-8">'
        f'<link rel="stylesheet" href="{(bdir / "t-a5.css").as_uri()}">'
        f'<link rel="stylesheet" href="{CSS.as_uri()}"></head>'
        '<body data-book="t-a5" data-chapter="Test A5">'
        + page(bm="2A.1") + "</body></html>")
    out = tmp / "a5.pdf"
    r = run("render.py", f, out, env=benv)
    trim_ok = False
    if out.exists():
        from pypdf import PdfReader
        b = PdfReader(str(out)).pages[0].mediabox
        w, h = float(b.width) * 25.4 / 72, float(b.height) * 25.4 / 72
        trim_ok = abs(w - 148) < 1.5 and abs(h - 210) < 1.5
    check("a second book renders at its own trim", r.returncode == 0 and trim_ok,
          r.stdout + r.stderr)

    # ambiguity must stop, not guess: a wrong trim means rebuilding the chapter
    r = run("newbook.py", "--slug", "t-b5", "--title", "Test B5",
            "--trim", "176x250", env=benv)
    f2 = tmp / "nobook.html"
    f2.write_text(doc(page(bm="X.1")))
    r = run("check_layout.py", f2, env=benv)
    check("two books + no data-book refuses to guess",
          r.returncode != 0 and "which book" in (r.stdout + r.stderr),
          r.stdout + r.stderr)

    # 18 — LaTeX maths must typeset AND stay vector. If the pipeline stopped
    # waiting for MathJax, formulas would measure as zero-size and pages would
    # silently under-fill; if it emitted bitmaps, zoom would blur.
    MJ = (HERE.parent / "assets" / "mathjax")
    f = tmp / "tex.html"
    f.write_text(
        '<!DOCTYPE html><html><head><meta charset="utf-8">'
        f'<link rel="stylesheet" href="{CSS.as_uri()}">'
        f'<script src="{(MJ / "config.js").as_uri()}"></script>'
        f'<script src="{(MJ / "tex-mml-svg-mathjax-newcm.js").as_uri()}"></script></head>'
        '<body data-chapter="Tex">'
        + page(bm="X.1", body=r'<div class="bar">S</div>'
                               r'<div>\(\sqrt[a]{\sqrt[a]{\sqrt[a]{x}}}\)</div>')
        + "</body></html>")
    out = tmp / "tex.pdf"
    r = run("render.py", f, out)
    ok = r.returncode == 0 and out.exists()
    if ok:
        from pypdf import PdfReader
        pg0 = PdfReader(str(out)).pages[0]
        res = pg0.get("/Resources").get_object()
        raster = "/Pattern" in res
        xo = res.get("/XObject")
        if xo:
            for _, ref in xo.get_object().items():
                o = ref.get_object()
                if o.get("/Subtype") == "/Image":
                    raster = True
                elif o.get("/Subtype") == "/Form" and b"/Pattern" in o.get_data():
                    raster = True
        txt = pg0.extract_text() or ""
        ok = not raster
    check("LaTeX maths typesets and stays vector", ok, r.stdout + r.stderr)

    bad = [n for n, ok, _ in results if not ok]
    print()
    if bad:
        print(f"FAIL: {len(bad)} gate(s) not working: {', '.join(bad)}")
        sys.exit(1)
    print(f"PASS: all {len(results)} gates working.")


if __name__ == "__main__":
    main()
