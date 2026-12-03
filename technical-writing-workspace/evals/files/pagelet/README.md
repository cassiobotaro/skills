# pagelet

pagelet builds a static site from a directory of Markdown pages. It is one Python file
with no dependencies.

## Requirements

Python 3.11 or later.

## Install

Copy `pagelet.py` from this repository to the directory where you keep your sites.

## Quick start

```bash
python3 pagelet.py init blog
cd blog
python3 ../pagelet.py build
```

pagelet writes the site to `blog/public/`. Open `public/index.html` in a browser.

## Documentation

- [Configuration](docs/configuration.md): the keys of `pagelet.toml`, the front matter of
  a page, and the placeholders of the layout.

[CHANGELOG.md](CHANGELOG.md) lists what changed in each version.

## Tests

```bash
python3 -m pytest
```
