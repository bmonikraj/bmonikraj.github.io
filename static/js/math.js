// Renders the LaTeX in a blog post with KaTeX (static/vendor/katex), in the browser.
// The Markdown forms it understands are the same as GitHub's:
//
//   ```math              a display equation, in a fenced block. Markdown leaves the
//   \sum_i x_i \\ y      inside untouched, so backslashes, _ and * need no escaping.
//   ```
//   $`x_i^2`$            inline math in a code span, equally safe from Markdown
//   $x^2$  $$ x^2 $$     plain dollar signs: fine for simple formulas, but Markdown
//                        may eat \\, \{, \, or pairs of _ or * inside them first
(function () {
  "use strict";

  function render(tex, el, display) {
    try {
      katex.render(tex, el, { displayMode: display, throwOnError: false });
    } catch (e) {
      el.textContent = tex;
    }
  }

  function run() {
    var root = document.querySelector(".post-body");
    if (!root || typeof katex === "undefined") return;

    // ```math blocks: Zola marks them <pre><code data-lang="math"> (see syntaxes/math.json).
    root.querySelectorAll('pre > code[data-lang="math"]').forEach(function (code) {
      var pre = code.parentElement;
      var div = document.createElement("div");
      div.className = "math-display";
      render(pre.textContent.trim(), div, true);
      pre.replaceWith(div);
    });

    // $`...`$ : a code span with a dollar sign directly on each side.
    root.querySelectorAll("code").forEach(function (code) {
      if (code.closest("pre")) return;
      var before = code.previousSibling, after = code.nextSibling;
      if (!before || !after || before.nodeType !== 3 || after.nodeType !== 3) return;
      if (!before.data.endsWith("$") || !after.data.startsWith("$")) return;
      before.data = before.data.slice(0, -1);
      after.data = after.data.slice(1);
      var span = document.createElement("span");
      span.className = "math-inline";
      render(code.textContent, span, false);
      code.replaceWith(span);
    });

    // Plain $...$ and $$...$$ (code and pre are skipped by default).
    if (typeof renderMathInElement === "function") {
      renderMathInElement(root, {
        delimiters: [
          { left: "$$", right: "$$", display: true },
          { left: "\\[", right: "\\]", display: true },
          { left: "$", right: "$", display: false },
          { left: "\\(", right: "\\)", display: false }
        ],
        throwOnError: false
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", run);
  } else {
    run();
  }
})();
