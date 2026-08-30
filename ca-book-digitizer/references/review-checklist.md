# The review pass

Nothing is handed over until it has been through this. Every item below is
here because it actually went wrong on a real page, not because it might.

```bash
python ca-book-digitizer/scripts/review.py chapters/src/<chapter>.html \
       "chapters/out/<Chapter>.pdf"
```

Then do the eye pass. **The script has never caught the faults that mattered.**
Ballooned boxes, printed content blanked, an invented arrow, a ribbon that read
as two objects — all of them passed every automated check in this repo while
being obviously wrong to anyone looking at the page.

---

## How faults are graded

**RED — weight 3. Do not hand it over.** Keep fixing and re-running until there
are none. A chapter with one RED is not "mostly fine", it is not deliverable.

- The page is visually broken — content under the footer, off the right edge,
  a diagram torn apart, boxes ballooned around one line of text.
- 1:1 page parity with the book is lost. Any page-count mismatch at all.
- The maths is wrong, or printed maths has been altered.
- Printed content has been blanked, or handwriting has been reproduced.
- Wrong trim size, or the required fonts are missing.
- Anything on the page is a bitmap or a tiling pattern instead of vector.

**GREEN — weight 1. Say it out loud, then ship if you must.** A real mistake
that does not stop the page being studied from today. Fix it when there is
time; never silently leave it unmentioned.

Rating is fault density, not a raw count: `10 × (1 − (3×RED + GREEN) ÷ 3×pages)`,
so a RED on every page is 0 and nothing found is 10, and a long chapter is not
punished for being long. The rating is commentary. The verdict is the rule:
**any RED means it does not go out.**

---

## The eye pass

Rasterise and look. `python ca-book-digitizer/scripts/preview.py <pdf>`.
Compare against the scan page by page — not a sample, every page.

### 1. Printed or handwritten?

The one question for every mark on the page. Publisher's ink stays, student's
pen goes blank. Zoom in when unsure: printed maths is crisp and typeset,
handwriting is not.

- A boxed formula in the book's own typeface is **printed** — reproduce it.
  1C.2 lost its printed `aᵐ = n` → `logₐ n = m` panel, its chevron and its
  printed "Note:" label because they sat among handwritten annotations.
- A printed label attached to a blank ("Note:", "Technique:", "Crux:") stays;
  only the filled-in part goes.

### 2. Does the maths still read correctly?

- Brackets. `a/b` followed by a superscript reads as a product, not a power —
  1B.2 shipped that way. Wrap with `.paren`.
- Nested radicals need real room between vinculums or the bars print as one
  black smudge. Sizing this took three attempts (1.6px, 4.5px, 7px) because
  the first two were judged on a zoomed screenshot, where they looked fine.
- **Judge every rendering fix at 100%, at the size it prints.** Zooming in is
  for identifying *what* is wrong, never for deciding whether it is fixed.
- Bare text mixed with `<span>`/`<b>` inside a `display:flex` box is split into
  separate flex items and renders scrambled with the spaces collapsed
  ("a, b, care in prop if"). Wrap the content in a single `<span>`.

- A fill-in box for an exponent must sit **raised**, at superscript height.
  Sitting on the baseline, `2 ☐ = 8` reads as multiplication, not a power.
- Sub/superscripts, fractions, radicals: check the shape, not just presence.
- Never correct a formula that looks wrong. Reproduce it and flag it.

### 3. Diagrams — is everything joined up?

- Arrowheads touch the tops of the boxes they point at.
- A block arrow touches **both** things it sits between, and sits level with
  them, not floating at mid-height.
- A connector's stem reaches the box above it. If the box is short and the row
  is tall, the stem starts below a gap and the diagram reads as two unrelated
  halves — run a rule down from the box to close it.
- Count the arrows against the scan. 1C.9 had two block arrows where the book
  has one. An invented arrow is as wrong as a missing one.
- Arrows are vector shapes, never text glyphs. `review.py` fails on a glyph.
- A hand-computed diagram (the 1A.5 allegation cross) needs its boxes locked
  with `/*lock*/`, or `fit_page` grows them and the lines miss their corners.

### 4. Does the page read as full, without being inflated?

These pull against each other and the difference matters.

- **Filling** is even distribution — `.spread`, and gaps of similar size.
- **Ballooning** is growing boxes around a single line of text. A 50mm label
  box is always wrong.
- Top-and-bottom heavy with a hollow middle usually means `.spread` has too
  few units to work with, or one unit secretly contains two tiers. Split it
  so every tier is its own `.grp`, then the gaps even out on their own.
- Set box heights from the scan, then adjust by eye — render two candidates
  and compare them side by side rather than reasoning about millimetres.

### 5. Is it still vector?

The format exists so pages survive being zoomed hard on an iPad. Anything
rasterised betrays that and looks soft next to everything around it.

- Never use `repeating-linear-gradient` for ruled paper. Chromium exports it
  as a scaled tiling pattern that blurs. Use real `.ws-line` elements.
- `review.py` checks this automatically. Believe it.

### 6. The furniture

- The chapter ribbon is **one** black banner running the full width with the
  title panel cut into it — not a small black block sitting beside a white
  box. It is the first thing seen on the chapter and it is worth getting right.
- Running head, footer and page number present and consistent on every page.
- Ruled surfaces: white ground, `#d0d2d3` rule, 8.82mm pitch. Never tinted.

---

## Reporting

State the rating, then list findings by grade, then say plainly what is left
undone and why. If a GREEN is being deferred, say so — do not let it pass
silently on the assumption it will be noticed later. It will not be.
