# Layout Recipes

Copy-paste markup for every component seen in the book
books. Use these rather than inventing new structures — that is what keeps
chapter 12 looking like chapter 1.

## Contents
- [Page skeleton](#page-skeleton)
- [Flow charts & panels](#flow-charts--panels)
- [Chapter banner](#chapter-banner)
- [Section bars](#section-bars)
- [Formula box with fill-in](#formula-box-with-fill-in)
- [Example grids](#example-grids)
- [Math markup](#math-markup)
- [Crux / arrow rows](#crux--arrow-rows)
- [Step strips](#step-strips)
- [Tables](#tables)
- [Note pages](#note-pages)
- [Illegible source](#illegible-source)

---

## Page skeleton

Every page is this shell. `data-bookmark` drives the PDF outline.

```html
<div class="page" data-bookmark="B.2 | Indices">
  <div class="runhead">
    <div class="tag">Basic Mathematical Tools</div>
    <div class="brand">Sample Series &nbsp;·&nbsp; A. N. Author</div>
  </div>

  <div class="body">
    <!-- content -->
    <div class="spacer"></div>
  </div>

  <div class="runfoot">
    <div class="subj">Sample Subject</div>
    <div class="pno">B.2</div>
  </div>
</div>
```

`.spacer` absorbs leftover height so short pages don't stretch their boxes.
Drop it when the last element is a `.write.fill`.

---

## Flow charts & panels

Rounded node — **always wrap the label in a `<span>`**. `.node` is a flex
container, so bare text mixed with `<b>` tags becomes several flex items and
the label renders scrambled side by side:

```html
<div class="node"><span>Conversion of <b>Log</b> into <b>Indices</b></span></div>
<div class="node">Definition</div>
<div class="node open">Word Problems</div>   <!-- white = fill in -->
<div class="node solid">Compound Ratio</div> <!-- dark header node -->
```

Group panel with the label tab straddling the top border:

```html
<div class="panel">
  <div class="tab">Ratio</div>
  <div class="row" style="gap:2.6mm;">
    <div class="node">Definition</div>
    <div class="node">Features of Ratios</div>
  </div>
</div>
```

Connector fanning from a parent to N children. viewBox width is **718**
(190mm of content at 96dpi); child centres sit at `718*(i+0.5)/N`, so the
lines land under evenly-spaced `flex:1` children:

```html
<svg class="conn" viewBox="0 0 718 38" height="38" preserveAspectRatio="none">
  <path d="M359,0 V10 M119.7,10 H598.3 M119.7,10 V30 M359,10 V30 M598.3,10 V30"/>
  <polygon points="115.7,30 123.7,30 119.7,37"/>
  <polygon points="355,30 363,30 359,37"/>
  <polygon points="594.3,30 602.3,30 598.3,37"/>
</svg>
```

Centres for common N — 3: 119.7 / 359 / 598.3 · 4: 89.8 / 269.3 / 448.8 /
628.3 · 5: 71.8 / 215.4 / 359 / 502.6 / 646.2 · 6: 59.8 / 179.5 / 299.2 /
418.8 / 538.5 / 658.2

If the connector sits inside a padded `.box`, subtract the padding from 718
and recompute, or the lines will drift off the child centres.

---

## Chapter banner

First page of a chapter only.

```html
<div class="chapbanner">
  <div class="left">
    <div class="kicker">CHAPTER</div>
    <div class="name">Basics</div>
  </div>
  <div class="right">BASIC MATHEMATICAL TOOLS</div>
</div>
```

---

## Section bars

```html
<div class="bar">Product of Algebra</div>     <!-- full width, main heading -->
<div class="bar sm">Laws</div>                <!-- sub-heading            -->
<div class="bar tiny">Crux</div>              <!-- centred pill           -->
```

---

## Formula box with fill-in

Statement printed, answer left blank. Note the white `.write` band.

```html
<div class="box">
  <div class="write" style="height:11mm; padding:2.6mm 3.5mm; margin-top:0;">
    <span class="eq"><span class="m">(a + b)c</span> <span class="op">=</span></span>
  </div>
</div>
```

For a short inline answer use `.answerline` instead of a full band:

```html
<span class="eq"><span class="m">a<sup>&minus;n</sup></span> <span class="op">=</span></span>
<span class="answerline" style="min-width:30mm;"></span>
```

---

## Example grids

The workhorse. Printed prompt on tint, white answer zone underneath.

```html
<div class="dash">
  <div class="centerlbl"><b>Example:</b> Find the Product of Following</div>
  <div class="row">
    <div class="dash2">
      <div><span class="exlabel">1</span><span class="eq"><span class="m">(5 &minus; 2x) (3 + x)</span></span></div>
      <div class="write h-md"></div>
    </div>
    <div class="dash2">
      <div><span class="exlabel">2</span><span class="eq"><span class="m">(x<sup>2</sup> &minus; 5) (x + 5)</span></span></div>
      <div class="write h-md"></div>
    </div>
  </div>
</div>
```

Writing-zone sizing — pick by how much working the step actually needs:

| class  | height | use for |
|--------|--------|---------|
| `h-xs` | 14mm   | one-line answers (LCM result, sign of a power) |
| `h-sm` | 20mm   | 2–3 lines (expand a bracket, simple index law) |
| `h-md` | 30mm   | standard worked example — **the default** |
| `h-lg` | 42mm   | multi-step (fraction division, simplification) |
| `h-xl` | 58mm   | derivations, anything with transposition |
| `fill` | rest   | practice space at page bottom |

`fill` carries a 20mm minimum, so only add a "Practice Space" block when
`check_layout.py` reports at least **30mm of slack** (20mm zone + bar +
margins). Below that it overflows the footer. With less slack, either enlarge
an existing answer zone instead, or just leave the whitespace — a short page
is fine and looks like a normal book.

Pick the size by measuring the box in the source scan, not by what fits.
Splitting a page is never an option — page count must match the source exactly.
If a page overflows, come down a size.

---

## Math markup

Never use Unicode fraction or root characters — build them structurally so
they scale cleanly and stay searchable.

**Variables vs numerals** — `.m` is italic (variables), `.mn` upright (numerals):

```html
<span class="eq"><span class="m">x</span> <span class="op">+</span> <span class="mn">5</span></span>
```

**Fractions:**

```html
<span class="eq"><span class="frac"><span class="n mn">5</span><span class="d mn">3</span></span></span>
```

**Nested (complex) fractions** — inner `.frac` auto-resets its offset:

```html
<span class="frac">
  <span class="n"><span class="frac"><span class="n m">a</span><span class="d m">b</span></span></span>
  <span class="d"><span class="frac"><span class="n m">c</span><span class="d m">d</span></span></span>
</span>
```

**Roots, and anything else with real structure — write LaTeX.**

Maths is typeset by MathJax 4 to SVG, in **New Computer Modern** — the Latin
Modern lineage, so it sets in the same face as the book's maths and as the
hand-built markup beside it. Every glyph comes out as a vector path, so the PDF
carries no bitmap and no font dependency for the maths, and it survives any
amount of zoom.

```html
\(\sqrt[n]{a^{p}}\)
\(\sqrt[a]{\sqrt[a]{\sqrt[a]{a\ldots\ldots\infty}}}\)
\(\left(\frac{a}{b}\right)^{m/n}\)
```

The chapter must load MathJax in its head, config first:

```html
<script src="../../ca-book-digitizer/assets/mathjax/config.js"></script>
<script src="../../ca-book-digitizer/assets/mathjax/tex-mml-svg-mathjax-newcm.js"></script>
```

Use LaTeX for roots without exception. Hand-built radicals were tried and could
not be made to work: the `&radic;` glyph is a fixed height so it never covers
its radicand, and an SVG sign drawn to stretch still left a visible gap where
it met the vinculum. Six attempts, all wrong. LaTeX joins them by construction.

Fractions, powers and subscripts still have hand-built equivalents below and
those pages are verified, so they have not been converted wholesale — but new
maths should be written as LaTeX.

**Powers:** plain `<sup>` / `<sub>` — `2<sup>&minus;4</sup>`.
Always use `&minus;` for minus signs, never a hyphen.

`.eq` sets `white-space: nowrap`, so a long expression will push its box wide
rather than wrapping mid-formula. If it overflows, either widen the column
(`style="flex:1.4"`) or break the expression across two `.eq` lines yourself.

---

## Crux / arrow rows

Arrows are **shapes, never text glyphs**. A glyph cannot be weighted to match
the book, and it resolves through a fallback font — on a machine carrying only
Carlito and LM Roman it renders as an empty box. `review.py` fails a chapter
that contains one.

Three weights, and they are not interchangeable:

| class | use |
|---|---|
| `.barrow` | large hollow chevron, between panels |
| `.barrow.solid` | same shape filled, for a major step |
| `.farrow` | thin shaft + solid head, stepping along a row or down a chain |

```html
<div class="box">
  <div class="arrowrow">
    <div style="width:48mm; font-size:9.4pt; font-weight:700;">In Case of Multi / Division</div>
    <svg class="farrow" viewBox="0 0 48 16" preserveAspectRatio="none"><path d="M2,8 H29"/><polygon points="27,2 46,8 27,14"/></svg>
    <div class="write" style="flex:1; height:11mm; margin-top:0;"></div>
  </div>
</div>
```

Pointing left — mirror the geometry, do not flip with a transform:

```html
<svg class="farrow" viewBox="0 0 48 16" preserveAspectRatio="none"><path d="M46,8 H19"/><polygon points="21,2 2,8 21,14"/></svg>
```

Down the page — `.farrow.down` for a light step, `.barrow.solid.down` where
the book prints a heavy block arrow:

```html
<svg class="barrow solid down" viewBox="0 0 40 62" preserveAspectRatio="none"><path d="M13,1 H27 V36 H38 L20,60 L2,36 H13 Z"/></svg>
```

Down-arrow flow (e.g. negative powers):

```html
<div class="write" style="height:11mm; padding:2.2mm; text-align:center; background:var(--tint); border-color:var(--rule);">
  <span class="mn">(&minus;ve)</span><sup class="mn">Even Number</sup>
</div>
<svg class="farrow down" viewBox="0 0 16 48" preserveAspectRatio="none"><path d="M8,2 V29"/><polygon points="2,27 8,46 14,27"/></svg>
<div class="write" style="height:11mm; margin-top:0;"></div>
```

---

## Step strips

```html
<div class="steps">
  <div class="step">
    <div class="h">STEP-1</div>
    <div class="t">Take the <b>variable</b> you want on <b>one side</b>.</div>
  </div>
  <div class="step">
    <div class="h">STEP-2</div>
    <div class="t">Take it <b>common</b>.</div>
  </div>
</div>
```

---

## Tables

Data columns printed, answer column left white for working.

```html
<table class="calc">
  <tr><th>X</th><th>F</th><th>X &times; f</th></tr>
  <tr><td>15</td><td>3</td><td></td></tr>
  <tr><td class="tot" colspan="2">Total</td><td></td></tr>
</table>
```

---

## Note pages

For "Other Basics Concept" style blank pages, or any leftover half page:

```html
<div class="bar">Other Basics Concept</div>
<div style="flex:1 1 auto;">
  <div class="ws-line"></div>  <!-- repeat to fill; ~33 lines per full page -->
</div>
```

---

## Illegible source

When handwriting or a scan artefact genuinely obscures the printed text, do
not guess — mark it and report it in the summary so the user can check the
physical book.

```html
<div class="illegible">[source unclear — verify against printed book]</div>
```
