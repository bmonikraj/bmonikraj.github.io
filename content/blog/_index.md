+++
title = "Blog"
description = "Notes on research, ideas and experiments"
sort_by = "date"
template = "blog.html"
page_template = "blog-post.html"

[extra]
eyebrow = "Writing"
+++

<!--
HOW BLOG POSTS WORK

Each post is one folder in content/blog/ holding everything it needs:

    content/blog/<folder>/
        index.md      front matter only: title, date, description, link (see below)
        post.html     the post itself, a complete self-contained HTML page
        figure.png    any images, videos, data files, ... the post uses

The site serves post.html exactly as written (no site header or styling is added),
and copies every other file in the folder next to it. So inside post.html, refer
to your files by bare name: <img src="figure.png">, <video src="demo.mp4" controls>.

The post's link is /blog/<folder>/ unless index.md sets `path` to choose it,
e.g. path = "blog/model-merging" or path = "notes/2027/spectral-merging".

A post hosted elsewhere (Medium, Substack, a lab page, ...) needs only index.md
with [extra] external_url = "https://..."; the Blog page links straight there,
its own link redirects there, and no post.html is needed.

Posts are listed newest first by date. `draft = true` keeps a post off the
live site; preview drafts with: zola serve --drafts

content/blog/example-post/ is a draft to copy from.
-->
