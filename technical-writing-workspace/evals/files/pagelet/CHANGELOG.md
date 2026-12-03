# Changelog

## 0.3.0

### Changed

- `init` is now `new`. pagelet no longer accepts `init`.
- `build` writes the site to `_site/` (was `public/`). To keep the old directory, set
  `out = "public"` in `pagelet.toml`.

### Added

- `list` prints the pages of a site with their titles.
- A page with `draft: true` in its front matter stays out of the build. `build --drafts`
  builds it.

## 0.2.0

### Added

- A link to another page (`[About](about.md)`) points to the built `.html` file.
- `nav = false` in `pagelet.toml` leaves the navigation out of every page.

## 0.1.0

First release: `init` and `build`.
