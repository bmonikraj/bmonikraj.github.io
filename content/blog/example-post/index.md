+++
# Copy this folder to start a new post, then remove `draft = true`.
# The writing guide is in content/blog/_index.md.
title = "Example post"
date = 2026-12-19
description = "A one or two sentence summary, shown under the title and on the Blog page."
path = "blog/example-post"
draft = true

[extra]
authors = ["Monik Raj Behera", "A. Coauthor"]
venue = "Example venue · Main Track"
links = [
    { name = "Paper", url = "https://example.org" },
    { name = "Code", note = "to be released" },
]
+++

> **TL;DR** A blockquote makes a quiet callout, handy for a summary at the top.

## Text and lists

Plain Markdown: **bold**, *italic*, `code`, [a link](https://www.getzola.org/), and a footnote.[^1]

- A list item
- Another, with inline math $`\lVert \tau_i \rVert_F^2`$

## Math

Inline math in the safe form, $`\mathcal{L}(\theta) = \sum_{i=1}^{n} \ell(x_i; \theta)`$, or plain dollars for simple cases such as $e^{i\pi} + 1 = 0$.

A display equation:

```math
X_i = \begin{bmatrix} 0 & \tau_i \\ \tau_i^\top & 0 \end{bmatrix},
\qquad
\sum_{j=0}^{J} \lvert \hat g_j(\lambda) \rvert^2 = 1
```

### A subsection

Third level headings nest under their section in the contents list.

## Figures and video

{{ figure(src="figure.svg", alt="An example figure", caption="A figure with a *caption*.", width="80%") }}

> [!NOTE]
> GitHub style alerts work too: NOTE, TIP, IMPORTANT, WARNING, CAUTION.

## Tables and code

| Method | Score |
|:--|--:|
| Baseline | 38.1 |
| **Ours** | **41.3** |

```python
def merge(base, experts):
    return base + sum(e - base for e in experts)
```

[^1]: Footnotes collect at the end of the post.
