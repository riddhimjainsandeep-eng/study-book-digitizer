---
name: ca-book-digitizer
description: Convert scanned or photographed pages of any printed study book (CA/CS/CMA and similar professional-exam texts; the repo carries a profile per book) into clean vector PDF "digital notes editions" for GoodNotes, Notability or similar — stripping the user's existing handwriting, keeping printed content only, and leaving generous blank space to write in. Use this skill whenever the user uploads scans or PDFs of study-book pages and asks to digitise, convert, clean up, rebuild, re-typeset, or "make a GoodNotes version" of them, and also whenever they mention page parity with a physical book, importing chapters into a notebook, or continuing a previously digitised chapter — even if they don't name the skill or the format explicitly.
---

# CA Book Digitizer

Rebuild scanned study-book pages as clean vector PDFs at the book's own trim
size — never a paper standard: printed content faithfully reproduced, the
student's handwriting gone, writing space enlarged for an iPad.

Each book is registered once as a profile in `books/<slug>.json` (trim, fonts,
running head, page numbering) with its notes in `books/<slug>.md`. The method,
the stylesheet, the scripts and the gates below are shared by every book —
`newbook.py --questions` lists what to establish before starting a new one.

The user has only the physical book. Their scans have handwriting on them and
that is normal — read the printed layer underneath and ignore the pen.

## What this is not

Not OCR, and not an image cleanup. Every page is **rebuilt as HTML** and
rendered to vector PDF, so text is searchable, zoom is infinite, and the
writing zones are real blank space rather than erased pixels.

## Non-negotiables

**Strict 1:1 page parity — the hardest rule in this skill.** The output must
have exactly as many pages as the source, with exactly the same page numbers.
A chapter running 1A.1 to 1A.6 produces six pages numbered 1A.1 to 1A.6. Never
create suffix pages (`1A.3a`), never merge two source pages into one, never
drop a page because it looked empty in the scan.

The reason is lecture navigation. Students follow along while the teacher says
"go down a page" or "come back up." Matching *numbering* is not enough — the
physical scroll position has to match too, so that page 4 of the PDF is page 4
of everyone else's book. A suffix page silently shifts everything after it and
puts the student out of step for the rest of the lecture. This outranks
roomier writing space every time.

If content does not fit, shrink the writing zones. Never split the page.

**Only the user adds pages.** If a page genuinely needs an overflow sheet, say
so and offer the add-on template (below) — but never insert one unprompted.

**White means write.** Printed content sits on the light tint (`--tint`);
anything the student fills in is pure white (`.write`). After two pages the
eye learns it without being told. Never print text inside a `.write` block.

**Monochrome.** The student supplies the colour with their Pencil — blue ink,
yellow highlighter, red corrections. A colourful page underneath turns into
noise by the third revision pass. Keep the book greyscale.

**Fix publisher typos silently.** These books carry occasional errors
("quintiles" for "quantities"). Correct them without annotating the page —
a flagged typo mid-page is a distraction during revision. Formulas and values
are never "typos"; if a formula looks wrong, flag it and do not touch it.

**Reproduce the graphics, not just the text.** These books teach through
shape: rounded nodes, group panels with a label tab on the top edge, and
connector lines fanning from a parent to its children. Flattening a flow chart
into a row of rectangles loses the grouping that makes a background/map page
scannable. Use `.node`, `.panel` and `svg.conn`. For anything tabular, use a
real `<table>` — flex rows with borders drift out of alignment as soon as cell
text wraps to different heights.

**Size writing zones from the source, not from available space.** Measure the
answer box in the scan as a fraction of page height and reproduce roughly that,
plus a little. The student's handwriting already fits the printed book — a zone
three times larger wastes the page and pushes content toward a split, which
parity forbids. Leftover room at the bottom of a page is fine; inflating boxes
to fill it is not.

**A diagram is one object.** A label, its connector and the row of boxes it
points at must never be separated. Wrap them in `.grp` before distributing
space, or the arrows drift away from the boxes and the tree reads as three
unrelated things floating on the page. Keep connector geometry tight: short
stub under the label, bar close beneath it, arrowhead touching the box top.
Long stems are the fastest way to make a rebuilt page look wrong even when
every word is right.

**A page must read as fully used.** No area crowded while another sits empty.
When slack remains, first grow the page's own elements — writing zones freely
(up to ~1.75x), label boxes only slightly (~1.15x, or they balloon around one
line of text) — then share what is left between sections. Never dump leftover
height at the foot. A page that is 60% full looks unfinished even when every
element on it is correct, and that impression matters most on the opening page
of a chapter.

**Distribute the page, don't stack it.** After the layout passes, look at the
slack figure. More than ~25mm means the page is top-heavy: sections crammed at
the head, dead band at the foot. Add `.spread` to `.body` and remove the
trailing `.spacer` so the leftover height is shared between sections. This is
presentation, not padding — box sizes stay as measured from the source; only
the gaps between sections grow.

**Practice space is the exception, not the default.** Only where the page has
worked examples and genuine slack. Never on chapter-map, background,
definition or reference pages — those are read during revision, not written on.

**Printed stays, handwritten goes blank.** The single test for every mark on
the page: was it printed by the publisher, or written by the student? Printed
content is reproduced. Handwriting is blanked — all of it, without exception,
however useful it looks. That includes lecture notes, Hinglish explanations
and worked shortcuts written in open page space. The student wrote them once
and will write them again; reproducing them removes the recall practice that
is the whole point of the notebook. Do not typeset handwriting, and do not
offer to.

**Never invent content.** If handwriting or a scan artefact hides the printed
text, use the `.illegible` marker and list the page in the summary so the user
can check the physical book. A plausible guess is worse than a flagged gap.

**Fix language, not substance.** The source has ESL-flavoured capitalisation
("Before Starting Our CA Foundation Syllabus"). Correct grammar and sentence
case. Never alter a formula, a worked value, or the sequence of topics.

## Workflow

### 1. Inventory before building

Record the first and last page number in the scan. That fixes the output page
count before any layout happens, and every later decision bends to it.

Read every page. Then state back to the user, briefly: how many pages, what
sections each contains, which pages will need suffix splits, and anything
illegible. Cheap to do, and it catches misread page numbers before the
expensive part.

Page count is set by the source, never by the layout.

**Take however many pages you are given, and do the batching yourself.** The
tooling has no meaningful page limit — 120 pages render in under three seconds
and every gate holds. The limit is attention while rebuilding a page from its
scan, which is why 10–15 pages is the working batch. So when handed a whole
chapter, or several, split it internally, build and commit each batch, and go
straight on to the next. Do not hand the splitting back to the user and do not
stop to ask permission to continue; the natural unit is the chapter, and each
one is its own PDF, its own review and its own GoodNotes import.

Only two things are worth stopping for, because guessing wrong means rebuilding
everything: a different book or trim size, and page numbers that cannot be read
in the scan. Everything else — illegible patches, a formula that looks wrong,
any GREEN finding — is carried in the summary at the end, not raised mid-run.

### 2. Build the HTML

Start from `assets/template.css`, imported **unchanged** — that file is the
only reason chapter 12 matches chapter 1. Never restyle per chapter; if a
genuinely new component is needed, append it to the template and say so.

Consult `references/layout-recipes.md` for the markup of every component
(bars, example grids, fractions, roots, step strips, tables) and for the
writing-zone sizing table. Use `h-md` (30mm) as the default answer zone.

One HTML file per batch, one `.page` div per page, `data-bookmark` on each so
the PDF gets an outline.

### 3. Check the layout — do not skip this

The whole sequence from here to the previews is one command:

```bash
python scripts/build.py book.html          # or a glob for many chapters
```

It runs each step below in order and stops at the first failure. Run the steps
individually when chasing a specific fault.

```bash
python scripts/check_layout.py book.html
```

Content overflowing under the footer is invisible in the HTML source and is
the most common defect in this pipeline. The script reports per-page slack and
exits non-zero on overflow. Fix by shrinking `.write` heights.
Splitting the page is not an option — see the parity rule. Re-run until it
passes.

It also refuses the file when the required fonts are not installed (otherwise
every measurement is taken against substituted metrics and still prints PASS),
when content runs off the right edge, when a page has no `.pno`, and when the
markup carries empty or runaway `.grp` wrappers.

### 4. Render

```bash
python scripts/render.py book.html out.pdf \
  --title "Ratio & Proportion — Digital Notes Edition" \
  --subject "Sample Subject"
```

Writes nothing unless the PDF has exactly as many pages as the source has
`.page` divs, at exactly 204×277mm. Both are hard failures, because both are
silent otherwise: a page whose *text* overflows is reflowed by chromium across
as many sheets as it needs — two source pages have been observed rendering as
fifteen — while every `.page` still measures 277mm in the DOM. Nothing but
counting the PDF's own pages sees it, and bookmarks are written by `.page`
index, so a parity break also sends every bookmark to the wrong page.

Trim comes from the book profile. Match the physical book, never a paper
standard: A4 is proportionally taller than most Indian exam texts, so
defaulting to it silently stretches every page and leaves a dead band at the
foot that no amount of spacing work will fix. Measure the book, or ask — this
is one of the two answers that force a full rebuild when wrong.

### 5. Verify visually

Rasterise and actually look at the pages before presenting:

```bash
python scripts/preview.py out.pdf              # or --pages 1,5,9
```

View at least the maths-heavy pages. Fractions, roots and nested fractions are
where rendering breaks, and the failures are obvious to the eye but invisible
in code. Two known traps, both already handled in the template but worth
re-checking after edits: a `.bar` class inside `.rad` collides with the section
bar and renders black blocks (use `.vin`), and `.eq` inheriting `font-weight`
from a bold label makes maths look wrong.

### 6. Review before presenting

```bash
python scripts/review.py book.html out.pdf
```

Findings are graded RED (weight 3) and GREEN (weight 1). RED is visually
broken, 1:1 parity lost, maths wrong, printed content blanked, wrong trim,
missing fonts, or any non-vector surface — nothing is presented while one
stands. GREEN is a real fault that still leaves the page studiable: say it out
loud, fix it when there is time. The rating is fault density over the page
count, so it stays meaningful on a long chapter; the verdict, not the rating,
decides whether it ships.

Then do the eye pass in `references/review-checklist.md`. Every fault that has
mattered in this project passed the automated gates.

### 7. Present

Save to the outputs directory and call `present_files`. Summarise briefly:
pages produced, any suffix splits and why, and any `.illegible` flags needing
a check against the physical book.

## Continuing an existing subject

The user builds one GoodNotes notebook per paper and imports each batch into
it. So new batches must match earlier ones exactly. Import the same
`template.css` unchanged, keep the same running header and footer text, and
continue the page numbering from where the last batch ended. If the user
mentions a chapter already done, ask which page number the new batch starts at
rather than assuming.

## Add-on pages (on request only)

When the user asks for an extra page, append it *after* the last page of the
chapter so nothing in the numbered sequence shifts, and number it distinctly
(`1A — Extra 1`), never with a suffix that looks like a book page:

```html
<div class="page" data-bookmark="1A | Extra Notes 1">
  <div class="runhead">
    <div class="tag">Chapter Name</div>
    <div class="brand">Sample Series &nbsp;·&nbsp; A. N. Author</div>
  </div>
  <div class="body">
    <div class="bar">Extra Notes</div>
    <div style="flex:1 1 auto;">
      <div class="ws-line"></div>  <!-- repeat ~33x -->
    </div>
  </div>
  <div class="runfoot">
    <div class="subj">Sample Subject</div>
    <div class="pno">Extra 1</div>
  </div>
</div>
```

## Naming

Input scans are ideally named `Ch3_Ratio_B14-B22.pdf` so page numbers are
unambiguous. If a batch arrives without page numbers visible in the scan, ask
— do not guess footer numbers.

Output: `<Chapter>_Digital_Notes.pdf`, e.g. `Ratio_Proportion_Digital_Notes.pdf`.

## Environment notes

Requires `playwright` (chromium), `pypdf`, `pypdfium2` and `Pillow` — see
`requirements.txt`. Fonts come from the book profile; do not substitute, as
metrics differ and pages reflow. Do not assume they are installed either — the
scripts check, and stop with the profile's own install hint if they are
missing.

`scripts/selftest.py` runs deliberately broken pages through the tooling and
passes only when each is refused. Run it after touching anything in `scripts/`,
and on any new machine before trusting a chapter built there.

The rewriting scripts (`fix_diagrams.py`, `fit_page.py`) are idempotent, so
re-running the workflow on a finished chapter is safe. Keep them that way: both
once compounded their own output on every run — `.grp` wrappers multiplied and
box heights ratcheted up ~15% a run — and because they rewrite the source in
place, the authored sizes were unrecoverable. `fit_page.py` now records each
original inline (`height:52mm/*h0:30mm*/`) and restores it before measuring.
