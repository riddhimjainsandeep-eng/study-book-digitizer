#!/usr/bin/env python3
"""
build.py — take a chapter from source HTML to a reviewed PDF in one command.

    python ca-book-digitizer/scripts/build.py chapters/src/sample.html
    python ca-book-digitizer/scripts/build.py chapters/src/*.html

Runs, in order, stopping at the first failure:

    fix_diagrams -> fit_page -> check_layout -> render -> review -> preview

The chapter's name comes from `<body data-chapter="...">`, which also names the
PDF, so a whole shelf of chapters can be built with one glob. Pass --title to
override for a file that has no attribute yet.

Nothing here is new behaviour — it is the documented five-command sequence with
the gates wired together, so a long run cannot quietly skip the review step. A
non-zero exit means the chapter is NOT ready to hand over.

The eye pass is still yours. build.py leaves the previews in place and says so;
every fault that has ever mattered in this project passed the automated gates.
"""
import argparse
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
BODY_CHAPTER = re.compile(r'<body[^>]*\bdata-chapter="([^"]+)"')


def chapter_title(html_path, override=None):
    if override:
        return override
    m = BODY_CHAPTER.search(html_path.read_text())
    if m:
        return m.group(1)
    sys.exit(
        f'{html_path}: no chapter name.\n'
        f'  Add   <body data-chapter="Compound Interest">   to the file,\n'
        f"  or pass --title. It names the PDF, so it cannot be guessed from\n"
        f"  the filename (ci.html -> 'Compound Interest')."
    )


def run(script, *args, quiet_ok=True):
    r = subprocess.run([sys.executable, str(HERE / script), *map(str, args)],
                       capture_output=True, text=True)
    out = (r.stdout + r.stderr).rstrip()
    return r.returncode, out


def build(html, title_override, subject, do_preview):
    src = pathlib.Path(html)
    if not src.exists():
        sys.exit(f"no such file: {src}")
    title = chapter_title(src, title_override)
    out = pathlib.Path("chapters/out") / f"{title}.pdf"

    print(f"\n=== {title}  ({src}) ===")

    steps = [
        ("fix_diagrams", ("fix_diagrams.py", src)),
        ("fit_page",     ("fit_page.py", src)),
        ("check_layout", ("check_layout.py", src)),
        ("render",       ("render.py", src, out, "--title", title,
                          "--subject", subject)),
        ("review",       ("review.py", src, out)),
    ]
    for name, args in steps:
        code, out_text = run(*args)
        tail = [l for l in out_text.splitlines() if l.strip()]
        if code != 0:
            print(f"  {name:<13} FAILED")
            for l in tail:
                print(f"     {l}")
            print(f"\n{title}: NOT ready to hand over — {name} failed.")
            return False
        # keep the run readable: the line that carries the news, not the last
        note = ""
        if tail:
            key = next((l for l in tail if l.startswith(("rating", "PASS"))), None)
            note = (key or tail[-1]).strip()
        print(f"  {name:<13} ok   {note[:90]}")

    if do_preview:
        code, out_text = run("preview.py", out)
        if code == 0:
            print(f"  preview       ok   {out_text.splitlines()[-1][:90]}")
    print(f"  -> {out}")
    return True


def main():
    ap = argparse.ArgumentParser(description="build a chapter end to end")
    ap.add_argument("html", nargs="+")
    ap.add_argument("--title", help="override the chapter name (single file only)")
    ap.add_argument("--subject", default="Sample Subject")
    ap.add_argument("--no-preview", action="store_true",
                    help="skip rasterising; you still owe the page-by-page look")
    args = ap.parse_args()

    if args.title and len(args.html) > 1:
        sys.exit("--title works with a single file; the rest read data-chapter")

    ok = [build(h, args.title, args.subject, not args.no_preview)
          for h in args.html]

    n, total = sum(ok), len(ok)
    print(f"\n{n}/{total} chapter(s) built and reviewed clean.")
    if n != total:
        sys.exit(1)
    print("Now look at the pages against the scans — "
          "ca-book-digitizer/references/review-checklist.md")


if __name__ == "__main__":
    main()
