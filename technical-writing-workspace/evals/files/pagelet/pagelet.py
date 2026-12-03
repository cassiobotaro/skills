#!/usr/bin/env python3
"""pagelet: build a static site from a directory of Markdown pages."""
import argparse
import html
import re
import sys
import tomllib
from pathlib import Path

__version__ = "0.3.0"

CONFIG = "pagelet.toml"
DEFAULT_OUT = "_site"

STARTER = {
    CONFIG: 'title = "My site"\n',
    "layout.html": (
        "<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        "<title>{{ title }} - {{ site }}</title>\n</head>\n"
        "<body>\n{{ nav }}\n<main>\n{{ content }}\n</main>\n</body>\n</html>\n"
    ),
    "pages/index.md": "---\ntitle: Home\n---\n\n# Welcome\n\nThis is the first page of your site.\n",
}


class Error(Exception):
    pass


def load_config(site):
    path = site / CONFIG
    if not path.is_file():
        raise Error(f"{path} not found: run this command from the site directory or pass --site")
    with path.open("rb") as f:
        return tomllib.load(f)


def read_page(path):
    """Return (front matter, body). The front matter sits between two '---' lines at the top."""
    lines = path.read_text(encoding="utf-8").split("\n")
    meta, body = {}, lines
    if lines and lines[0].strip() == "---":
        for i, line in enumerate(lines[1:], start=1):
            if line.strip() == "---":
                body = lines[i + 1:]
                break
            key, sep, value = line.partition(":")
            if sep:
                meta[key.strip()] = value.strip()
    if not meta.get("title"):
        raise Error(f"{path}: no title in front matter")
    return meta, "\n".join(body)


def link(match):
    target = match.group(2)
    if target.endswith(".md") and "://" not in target:
        target = target[:-3] + ".html"
    return f'<a href="{target}">{match.group(1)}</a>'


def inline(text):
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, html.escape(text, quote=False))


def render(body):
    """Headings (#, ##, ###), paragraphs and links. Nothing else of Markdown."""
    out = []
    for block in re.split(r"\n\s*\n", body.strip()):
        block = block.strip()
        if not block:
            continue
        heading = re.fullmatch(r"(#{1,3}) +(.+)", block)
        if heading:
            level = len(heading.group(1))
            out.append(f"<h{level}>{inline(heading.group(2))}</h{level}>")
        else:
            out.append("<p>" + inline(" ".join(block.split("\n"))) + "</p>")
    return "\n".join(out)


def pages_of(site, drafts):
    """Return (pages to build, number of drafts left out), in file name order."""
    pages, skipped = [], 0
    for path in sorted((site / "pages").glob("*.md")):
        meta, body = read_page(path)
        draft = meta.get("draft") == "true"
        if draft and not drafts:
            skipped += 1
            continue
        pages.append({"path": path, "stem": path.stem, "title": meta["title"], "draft": draft, "body": body})
    return pages, skipped


def plural(count, word):
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def cmd_new(args):
    site = Path(args.directory)
    if site.exists():
        raise Error(f"{site} already exists")
    (site / "pages").mkdir(parents=True)
    for name, body in STARTER.items():
        (site / name).write_text(body, encoding="utf-8")
        print(f"created {site / name}")


def cmd_build(args):
    site = Path(args.site)
    config = load_config(site)
    layout_path = site / "layout.html"
    if not layout_path.is_file():
        raise Error(f"{layout_path} not found")
    layout = layout_path.read_text(encoding="utf-8")
    pages, skipped = pages_of(site, args.drafts)
    if not pages:
        raise Error(f"no pages to build in {site / 'pages'}")
    nav = ""
    if config.get("nav", True):
        links = " | ".join(f'<a href="{p["stem"]}.html">{html.escape(p["title"])}</a>' for p in pages)
        nav = f"<nav>{links}</nav>"
    out = site / (args.out or config.get("out", DEFAULT_OUT))
    out.mkdir(parents=True, exist_ok=True)
    for page in pages:
        target = out / f"{page['stem']}.html"
        values = {"title": html.escape(page["title"]), "site": html.escape(config.get("title", "Untitled site")),
                  "nav": nav, "content": render(page["body"])}
        target.write_text(re.sub(r"\{\{ *(\w+) *\}\}", lambda m: values.get(m.group(1), m.group(0)), layout),
                          encoding="utf-8")
        print(f"wrote {target}")
    print(f"built {plural(len(pages), 'page')}" + (f", skipped {plural(skipped, 'draft')}" if skipped else ""))


def cmd_list(args):
    site = Path(args.site)
    load_config(site)
    pages, _ = pages_of(site, drafts=True)
    for page in pages:
        print(f"{page['path'].name}  {page['title']}" + ("  (draft)" if page["draft"] else ""))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pagelet.py", description=__doc__.split(": ", 1)[1])
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    new = commands.add_parser("new", help="create a site with a starter page")
    new.add_argument("directory", help="directory to create")
    new.set_defaults(run=cmd_new)

    build = commands.add_parser("build", help="write the HTML pages")
    build.add_argument("--site", default=".", metavar="DIR", help="site directory (default: the current one)")
    build.add_argument("--out", metavar="DIR", help="output directory, inside the site directory")
    build.add_argument("--drafts", action="store_true", help="build the drafts too")
    build.set_defaults(run=cmd_build)

    list_ = commands.add_parser("list", help="print the pages and their titles")
    list_.add_argument("--site", default=".", metavar="DIR", help="site directory (default: the current one)")
    list_.set_defaults(run=cmd_list)

    args = parser.parse_args(argv)
    try:
        args.run(args)
    except Error as error:
        print(f"pagelet: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
