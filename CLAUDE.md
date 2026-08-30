# Study-book digitiser — the method

Rebuild scanned pages of a printed study book as clean vector PDFs for
GoodNotes: printed content reproduced, the student's handwriting gone, blank
space left to write in.

The full method lives in `ca-book-digitizer/SKILL.md`. Read it before doing any
work. This file holds the rules and the decisions already settled — do not
relitigate them.

**One book, one profile.** Everything true of a particular book — trim size,
fonts, running head, page numbering — lives in `books/<slug>.json`, with its
notes alongside in `books/<slug>.md`. Everything else is shared: the method,
the stylesheet, the scripts, the gates. Adding a book is writing one profile,
never editing the template.

    python ca-book-digitizer/scripts/newbook.py --questions   # what to ask first
    python ca-book-digitizer/scripts/newbook.py --list        # books registered

Registered here: `sample-textbook`, a demonstration profile with invented
content so the pipeline can be run end to end. Replace it with your own.

---

## Hard rules

These were each arrived at the hard way. Breaking one means redoing a chapter.

**1. Strict 1:1 page parity.** Output page count equals source page count,
same page numbers. A chapter running 1C.1–1C.12 produces exactly twelve pages
numbered 1C.1–1C.12. No suffix pages (`1C.3a`), no merging two source pages,
no dropping a page that looks blank.

*Why:* lectures navigate by physical page. When the teacher says "go down a
page," the student must land where everyone with the printed book lands.
Matching page *numbers* is not enough — scroll position has to match too. A
suffix page shifts everything after it and puts the student out of step for
the rest of the lecture.

If content does not fit, shrink writing zones. Never split a page.

**2. Trim is the book's own, never a paper standard.** It comes from the book
profile. A4 is proportionally taller than most Indian exam texts and silently
stretches every page, leaving a dead band at the foot that no spacing work will
fix. **Measure a new book before starting, and ask if you cannot.** This and
the fonts are the two answers that force a full rebuild when wrong.

**3. The target is the source page.** A rebuilt page laid beside the scan
should read as the same page: same content, same order, same shapes, same
proportions. Not a redesign, not a tidy-up, not an improvement. Where a
judgement is open, the scan settles it — and where there is no scan, say so
rather than inventing.

**4. Printed stays, handwritten goes blank.** The single test for every mark:
publisher or student? Printed content is reproduced; handwriting is blanked —
all of it, without exception, including lecture notes, Hinglish explanations
and worked shortcuts. Do not typeset handwriting and do not offer to. The
student wrote it once and will write it again; reproducing it removes the
recall practice the notebook exists for.

**5. Pages must read as fully used.** No area crowded while another sits
empty. Run `fit_page.py`: it grows the page's own elements first (writing
zones freely, label boxes only slightly), then distributes what remains. Never
dump leftover height at the foot.

**6. A diagram is one object.** A label, its connector and its row of boxes
must never be separated by spacing passes. `fix_diagrams.py` wraps them in
`.grp`. Connector geometry stays tight — arrowheads touch the box tops.

**7. Reproduce shapes and line styles exactly.** Three arrow weights, all
vector, none interchangeable: `.barrow` (large hollow chevron between panels),
`.barrow.solid` (filled, a major step), `.farrow` (thin shaft + solid head,
along a row or down a chain). **Never a text glyph** — it cannot be weighted to
match the book and resolves through a fallback font, so it prints as an empty
box on a machine carrying only the two required fonts. Dashed borders stay
dashed; dotted stay dotted. Ruled surfaces use the sampled style (see below).

**8. Publisher typos are fixed silently; formula errors are never touched.**
Correct "quintiles" → "quantities" without annotating. But if a *formula*
looks wrong, reproduce it exactly as printed and flag it in the summary.

**9. Maths with structure is written as LaTeX.** Roots especially — the
pipeline typesets `\(\sqrt[a]{...}\)` with MathJax to vector SVG. Hand-built
radicals were tried six ways and never joined the sign to its bar. Load
`assets/mathjax/config.js` then `tex-mml-svg-mathjax-newcm.js` in the chapter
head; every script that measures a page waits for typesetting to finish.
The font is New Computer Modern, matched to LM Roman so LaTeX and hand-built
maths sit together without one looking bolder.

**10. Everything on the page is vector.** These pages get zoomed hard on an
iPad; one rasterised element is soft against sharp neighbours and defeats the
format. Never use `repeating-linear-gradient` for ruling — chromium exports it
as a scaled tiling pattern. Use real `.ws-line` elements. `review.py` checks
this.

**11. A fill-in box keeps the shape of the maths.** An exponent blank sits
raised at superscript height; on the baseline `2 ☐ = 8` reads as
multiplication rather than a power. The blank must not change what the
expression says.

**12. Nothing is handed over with a RED outstanding.** Run
`review.py`, then the eye pass in
`ca-book-digitizer/references/review-checklist.md`. RED = visually broken,
parity lost, maths wrong, printed content blanked, or non-vector output; keep
fixing until there are none. GREEN = a real fault that still leaves the page
usable; report it out loud, fix it when there is time, never let it pass
silently.

---

## Design decisions already settled

- **No tip strips.** Tried, rejected by the user.
- **No "Practice Space" labels.** Leftover room goes into writing zones, not
  labelled boxes.
- **Monochrome.** The student supplies colour with the Pencil; a colourful
  page underneath becomes noise by the third revision.
- **White means write.** Printed content sits on `--tint`; anything the
  student fills in is pure white (`.write`).
- **The chapter ribbon is one black banner**, full width, with the title panel
  cut into it — black above the panel, black down its right side, right end
  tapering, "CHAPTER" in a white box, the number large in white, and the white
  slash. It is not a small black block beside a bordered white box; built that
  way it reads as two unrelated objects and it is the first thing seen in the
  chapter. Section bars stay straight rectangles. The running head is a
  slanted dark tag echoing the chapter block.

- **A section bar hugs its content.** Put the bar and the block it heads in
  one `.grp`, or `.spread` opens a hollow band between a heading and the thing
  it heads. Where a page ends in a writing zone, let it `fill` the remainder
  rather than leaving the gap above it.

- **A hand-drawn diagram must be locked.** Mark its box heights
  `height:18mm/*lock*/` so `fit_page` leaves them alone. SVG coordinates
  computed against exact box heights slide off their corners when the boxes
  grow, and nothing flags it because the page still fits.

- **Fill the page by distributing, never by inflating.** Even gaps between
  tiers read as full; boxes grown around one line of text read as bloated. If
  a page is heavy at top and bottom with a hollow middle, `.spread` has too
  few units — usually one unit holding two tiers. Give every tier its own
  `.grp` and the gaps even out. Pick box heights by rendering two candidates
  and comparing by eye, not by arithmetic.
- **Ruled surfaces** are sampled from the user's own reference sheet:
  **white** ground, rule `#d0d2d3` at 0.5 pt, 8.82 mm pitch. Already in
  `.ruled`. It was cream until he supplied the sheet — the cream read as
  yellow beside the white `.write` blocks. Do not reintroduce a tinted ground:
  a ruled surface is a writing surface, so it is white like the rest.
- **`template.css` is shared by every book.** Nothing book-specific goes in it.
  Trim, margins and fonts arrive as custom properties from `books/<slug>.css`,
  which is generated from the profile.

---

## Workflow

```bash
# 0. read the source scans, note first and last page number
# 1. build chapter.html  (link ../ca-book-digitizer/assets/template.css,
#    and name it: <body data-chapter="Ratio and Proportion">)
python ca-book-digitizer/scripts/build.py chapters/src/<chapter>.html
#    try it now:  build.py chapters/src/sample.html
```

`build.py` runs the whole sequence — fix_diagrams, fit_page, check_layout,
render, review, preview — and stops at the first failure, so a long run cannot
quietly skip the review. It takes a glob, so a shelf of chapters is one
command: `build.py chapters/src/*.html`. The chapter name comes from
`data-chapter` and names the PDF. A non-zero exit means it is NOT ready.

The individual steps still exist and are worth running by hand when chasing one
fault:

```bash
python ca-book-digitizer/scripts/fix_diagrams.py chapters/src/<chapter>.html
python ca-book-digitizer/scripts/fit_page.py     chapters/src/<chapter>.html
python ca-book-digitizer/scripts/check_layout.py chapters/src/<chapter>.html   # must PASS
python ca-book-digitizer/scripts/render.py chapters/src/<chapter>.html \
       "chapters/out/<Chapter Name>.pdf" --title "<Chapter Name>" \
       --subject "Sample Subject"
python ca-book-digitizer/scripts/review.py chapters/src/<chapter>.html \
       "chapters/out/<Chapter Name>.pdf"
python ca-book-digitizer/scripts/preview.py "chapters/out/<Chapter Name>.pdf"
```

All the rewriting/checking scripts are **idempotent** — running them twice is
the same as running them once — so re-running the whole block on a finished
chapter is safe. `fit_page.py --reset` puts every grown box back to the size
it was authored at.

`check_layout.py` must print PASS. It fails on overflow (down *or* right),
missing fonts, missing `.pno`, and structural damage. `render.py` refuses to
write the PDF at all if page parity or the trim size is wrong.

`review.py` grades the chapter and exits non-zero while any RED stands. Then
**actually look at the pages** `preview.py` wrote, against the scans, page by
page, following `ca-book-digitizer/references/review-checklist.md`. Every fault
that ever mattered here — ballooned boxes, printed content blanked, an invented
arrow, a ribbon reading as two objects — passed every automated check while
being obvious to the eye.

Batch size: 10–15 source pages — not a limit on what the user may send, a limit
on attention. The tooling is unbothered by volume (120 pages build in about
eleven seconds and pass every gate). Take whatever arrives, split it internally,
build and commit each batch, and continue without handing the splitting back or
asking permission to carry on. Stop only for a different book or trim size, or
page numbers that cannot be read; everything else goes in the closing summary.

After changing anything in `scripts/`, run
`python ca-book-digitizer/scripts/selftest.py` — it feeds deliberately broken
pages through the tools and passes only when each one is refused.

---

## Environment

Python 3.9+ (verified on 3.11).

```bash
pip install -r requirements.txt
python -m playwright install chromium
```

If a chromium is already on the machine but playwright's pinned build is not,
the scripts fall back to it automatically; `CA_CHROMIUM=/path/to/chrome`
forces a specific binary.

Fonts must be present or pages reflow. This is now checked — every script
stops with an install hint rather than measuring against substituted metrics
and printing PASS:

```bash
# Debian/Ubuntu
sudo apt install fonts-crosextra-carlito fonts-lmodern
# macOS
brew install --cask font-carlito font-latin-modern
```

Which fonts, and how to install them, come from the book profile — the error
message names them. Do not substitute: metrics differ and pages reflow.

---

## Repository layout

```
CLAUDE.md                        this file — the method, shared by every book
requirements.txt                 pip deps (includes Pillow, needed by preview)
books/<slug>.json                one book's trim, margins, fonts, furniture
books/<slug>.css                 GENERATED from the json; never edit by hand
books/<slug>.md                  that book's notes: chapters done, flags, quirks
ca-book-digitizer/
  SKILL.md                       the method, in full
  assets/template.css            locked stylesheet — never restyle per chapter
  assets/mathjax/                MathJax 4 + New Computer Modern (vendored)
  references/layout-recipes.md   markup for every component
  references/review-checklist.md the eye pass; what RED and GREEN mean
  scripts/_book.py               book profiles: load, resolve, generate CSS
  scripts/newbook.py             register a new book (--questions first)
  scripts/_common.py             browser launch, font check, page probe
  scripts/check_layout.py        the gate; must PASS before render
  scripts/fit_page.py            grow + distribute so pages read as full
  scripts/fix_diagrams.py        connectors, node labels, diagram grouping
  scripts/render.py              HTML -> vector PDF at the book's trim, with bookmarks
  scripts/preview.py             rasterise a PDF so pages can be looked at
  scripts/review.py              grade a chapter RED/GREEN before handing over
  scripts/build.py               the whole sequence in one command; takes a glob
  scripts/selftest.py            proves the safety gates still refuse bad pages
chapters/
  src/*.html                     one file per chapter, the editable source
  out/*.pdf                      deliverables, imported into GoodNotes
```

Measurements live in the book profile only, and reach the stylesheet as custom
properties. They were once hard-coded in two scripts and the template, and
drifted.

---

## Chapters done

Per book, in `books/<slug>.md` — that file records what is built, what has been
checked against the scans, the deliberate flags, and the book's own quirks.
Update it as part of finishing a chapter, not afterwards.

## Working with the user

Studying off these pages daily, so small visual faults matter and are worth
fixing. Feedback is specific and accurate — when told something looks wrong,
it is wrong; find the actual cause rather than adjusting nearby.

Ask about anything that would force a rebuild *before* starting, not after.
Trim size, page count and design direction are the expensive ones.
