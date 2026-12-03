# Configuration

This page lists what pagelet reads from a site directory: the keys of `pagelet.toml`, the
front matter of a page, and the placeholders of `layout.html`.

## `pagelet.toml`

| Key | Type | Default | Meaning |
|---|---|---|---|
| `title` | string | `"Untitled site"` | The name of the site. `build` puts it where the layout has `{{ site }}`. |
| `out` | string | `"_site"` | The directory `build` writes to, inside the site directory. |
| `nav` | boolean | `true` | Whether `build` fills `{{ nav }}` with a link to every page. |

`build --out DIR` wins over the `out` key.

## Front matter

A page starts with its front matter: lines of `key: value` between two lines of `---`.

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | The title of the page. `build` stops with an error when a page has none. |
| `draft` | no | `true` keeps the page out of the build. `build --drafts` builds it. |

## Layout placeholders

`build` replaces these in `layout.html`, once per page.

| Placeholder | Replaced with |
|---|---|
| `{{ title }}` | The `title` of the page. |
| `{{ site }}` | The `title` key of `pagelet.toml`. |
| `{{ nav }}` | A `<nav>` element with a link to every page built, in file name order. |
| `{{ content }}` | The body of the page as HTML. |

## Markdown

pagelet converts headings (`#`, `##`, `###`), paragraphs and links. It writes every other
construct as plain text.
