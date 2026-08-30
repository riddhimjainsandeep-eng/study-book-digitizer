/* MathJax configuration for the digitiser. Load this BEFORE the engine.
 *
 * MathJax 4 with the **New Computer Modern** font — the Latin Modern lineage,
 * so LaTeX maths sets in the same face as the book's own maths and as the
 * hand-built markup it sits beside. MathJax's default TeX font is noticeably
 * larger and heavier; at scale 1.0 newcm matches LM Roman almost exactly,
 * measured by rendering the same expression both ways.
 *
 * Maths is written as LaTeX and typeset to SVG. Every glyph comes out as a
 * vector path, so the PDF carries no bitmap, no tiling pattern and no font
 * dependency for the maths, and it survives any amount of zoom.
 *
 * This replaced hand-built .frac/.rad/.vin markup, which could not join a
 * radical sign to its vinculum: six attempts, all with a visible gap. LaTeX
 * gets it right by construction.
 */
window.MathJax = {
  tex: {
    inlineMath: [['\\(', '\\)']],
    displayMath: [['$$', '$$']]
  },
  svg: {
    // 'local' keeps each formula's glyph paths inside its own <svg>. 'global'
    // shares one <defs> via <use>, which breaks when chromium splits content
    // across printed pages.
    fontCache: 'local',
    scale: 1.0
  },
  options: { enableMenu: false },
  startup: { typeset: true }
};

/* Readiness is NOT signalled here. MathJax 4 resolves startup.promise only
 * after its speech worker loads, and chromium blocks Web Workers on file://
 * URLs — so that promise never settles in this pipeline. _common.await_mathjax
 * instead counts the formulas in the source and waits for that many
 * <mjx-container> elements. The speech worker failing is harmless: it is an
 * accessibility feature and nothing here reads the page aloud. */
