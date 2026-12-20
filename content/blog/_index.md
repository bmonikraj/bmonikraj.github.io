+++
title = "Blog"
description = "Notes on research, ideas and experiments"
sort_by = "date"
template = "blog.html"
page_template = "blog-post.html"
insert_anchor_links = "right"

[extra]
eyebrow = "Writing"
+++

<!--
HOW BLOG POSTS WORK

A post is a folder holding one Markdown file plus the files it uses:

    content/blog/<folder>/
        index.md      the post: front matter + Markdown
        figure.png    images, videos, data ... referred to by bare file name
        demo.mp4

Every post gets the same layout (header, contents list, typography, colours, light
and dark mode) from templates/blog-post.html and sass/_blog.scss. A post only
writes content; to change how all posts look, edit those two files.

Front matter (all of [extra] is optional):

    +++
    title = "Post title"
    date = 2027-01-15
    description = "One line, shown under the title and in the blog list"
    # path = "blog/custom-link"      optional; default link is /blog/<folder>/
    # draft = true                    keeps it off the live site

    [extra]
    authors = ["Monik Raj Behera", "Coauthor"]
    venue = "ICLR 2027 · Main Track"
    links = [
        { name = "Paper", url = "https://..." },
        { name = "Code", note = "to be released" },   # no url: shown greyed out
    ]
    # toc = false                     hide the contents list
    # math = false                    skip loading KaTeX
    +++

In the Markdown:

    ## Section           second level headings form the contents list (### nest under)
    ![Alt text](figure.png)
    {{ figure(src="figure.png", alt="...", caption="Caption", width="70%") }}
    {{ video(src="demo.mp4", poster="demo.jpg", caption="Caption") }}
    {%/* algorithm(title="Algorithm 1: Name") */%}   a ruled algorithm box; the body is
    ... Markdown lists and $`math`$ ...               Markdown, up to the closing tag
    {%/* end */%}
    $`x_i^2`$            inline math (safe form: Markdown never touches it)
    ```math              display math (safe form)
    \mathcal{L} = \sum_i \lVert x_i \rVert^2
    ```
    $x^2$, $$x^2$$       also work for simple formulas
    > [!NOTE]            callouts: NOTE, TIP, IMPORTANT, WARNING, CAUTION
    Text[^1]             footnotes, with [^1]: the note, anywhere below

A post hosted elsewhere: front matter only, with template = "blog-redirect.html"
and [extra] external_url = "https://...". The blog list links straight there.

Posts are listed newest first. Preview drafts with: zola serve --drafts
content/blog/example-post/ is a draft showing every feature.
-->
