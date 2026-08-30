# Study-book digitiser

Turn scans of a printed study book into clean vector PDFs for GoodNotes,
Notability or any handwriting app: the printed content rebuilt as real text and
vector shapes, the previous owner's handwriting gone, and blank space left to
write in.

Not OCR and not image cleanup. Every page is rebuilt as HTML and rendered to
vector PDF, so text is searchable, zoom is infinite, maths is typeset by LaTeX,
and the writing zones are genuine blank space rather than erased pixels.

Built for CA Foundation textbooks, but nothing in it is specific to one book —
each book is registered once as a profile.

---

## What makes it different from "print the scan to PDF"

**1:1 page parity is enforced, not hoped for.** Output page count equals source
page count, with the same page numbers. Lectures navigate by physical page, so
if the teacher says "go down a page" the student has to land where everyone
with the printed book lands. `render.py` refuses to write a PDF whose page
count does not match the source — a page whose text overflows gets reflowed by
the browser across as many sheets as it needs, and two source pages have been
observed rendering as fifteen while every page still measured correctly in the
DOM.

**A review gate that can say no.** `review.py` grades a chapter RED/GREEN and
exits non-zero while any RED stands: parity lost, maths wrong, printed content
blanked, wrong trim, missing fonts, or anything exported as a bitmap instead of
vector.

**Everything stays vector.** These pages get zoomed hard on a tablet, and one
rasterised element is soft against sharp neighbours. Ruled paper is real lines,
not a CSS gradient (which Chromium exports as a blurry tiling pattern). Arrows
are shapes, not text glyphs. Maths is LaTeX typeset to SVG paths.

---

## Setup

```bash
pip install -r requirements.txt
python -m playwright install chromium

# fonts — required, pages reflow without them. Which fonts depends on the
# book; each profile records its own install command.
sudo apt install fonts-crosextra-carlito fonts-lmodern      # Debian/Ubuntu
brew install --cask font-carlito font-latin-modern          # macOS
```

Check the setup:

```bash
python ca-book-digitizer/scripts/selftest.py
```

18 gates, each feeding a deliberately broken page through the tooling and
passing only when it is refused.

---

## Try it

A demonstration chapter is included. Every word in it is invented.

```bash
python ca-book-digitizer/scripts/build.py chapters/src/sample.html
```

One command runs diagram repair, page fitting, the layout gate, the render, the
review and the previews, stopping at the first failure. It takes a glob, so a
whole shelf is `build.py chapters/src/*.html`.

---

## Adding your own book

```bash
python ca-book-digitizer/scripts/newbook.py --questions   # what to establish first
python ca-book-digitizer/scripts/newbook.py --slug my-book --title "..." \
       --trim 204x277 --body-font Carlito --math-font "LM Roman 10"
```

**Trim size and fonts are the two answers that force a full rebuild if wrong.**
Measure the physical book; never assume A4, which is proportionally taller than
most Indian exam texts and leaves a dead band at the foot that no spacing work
will fix.

Everything else is shared. A book is one profile:

```
books/<slug>.json      trim, margins, fonts, running head, page numbering
books/<slug>.css       GENERATED from the json — never edited by hand
books/<slug>.md        that book's notes: chapters done, flags, quirks
```

Then start each chapter with:

```html
<link rel="stylesheet" href="../../books/<slug>.css">
<link rel="stylesheet" href="../../ca-book-digitizer/assets/template.css">
<script src="../../ca-book-digitizer/assets/mathjax/config.js"></script>
<script src="../../ca-book-digitizer/assets/mathjax/tex-mml-svg-mathjax-newcm.js"></script>
...
<body data-book="<slug>" data-chapter="Chapter Name">
```

---

## Layout

```
CLAUDE.md              the method — the rules, and why each one exists
books/                 one profile per book
chapters/src/          editable HTML, one file per chapter
chapters/out/          the PDFs to import
ca-book-digitizer/
  SKILL.md             the method in full
  assets/template.css  shared stylesheet — nothing book-specific
  assets/mathjax/      MathJax 4 + New Computer Modern (vendored)
  references/          component recipes, and the review checklist
  scripts/             the pipeline
```

---

## On copyright

This repository contains the **tool only**. Rebuilding a book you own, for your
own study, is one thing; publishing the result is redistributing someone's
textbook. Keep your rebuilt chapters private, and don't commit them here.

---

## Licence

MIT — see `LICENSE`. MathJax is vendored under `ca-book-digitizer/assets/mathjax/`
and carries its own Apache-2.0 licence.
