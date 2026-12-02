#!/usr/bin/env python3
"""Validate the whole examples the skills carry, with the tools the skills tell an agent to use.

    scripts/validate_examples.py            every skill
    scripts/validate_examples.py --list     name the examples and stop, without Docker

A skill's reference is read by an agent as correct. The images the skills validate with carry
no pinned tag, so an example that parsed when it was written can stop parsing when an image
moves (structurizr 1.6.4 carried two theme tags that a newer bundled theme had renamed). This
script finds, in every Markdown file under a `skills/` directory:

- a fenced block that is a whole Structurizr workspace (its first statement is `workspace`),
  and runs `validate` of the structurizr/structurizr image on it;
- a fenced block that is a whole Mermaid diagram (the fence says `mermaid`, or its first
  statement is `sequenceDiagram`, `flowchart` or `stateDiagram`), and renders it with the
  minlag/mermaid-cli image.

A block with a line that is only `...` is a fragment and is skipped, and so is a workspace
that names files the example does not carry (`!include`, `!docs`, `!adrs`, `extends`).

It also checks the theme names and the theme tags the structurizr skill teaches, against the
theme files inside the image: `validate` accepts a tag the theme does not define, and the
diagram then draws no icon and nothing reports it. A theme is a name such as
`amazon-web-services-2025.07`; a tag is `"Amazon Web Services - RDS"` in an example, or a
name in the list that follows "each prefixed with" in a reference.

Standard library only. It needs Docker, pulls the two images when they are missing, and
exits non-zero when an example fails. The last line counts what was checked: a pass that
checked nothing reads the same as a pass that checked everything, unless the counts are printed.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FENCE = re.compile(r"(?ms)^[ \t]*(`{3,}|~{3,})([^\n]*)\n(.*?)^[ \t]*\1[ \t]*$")
MERMAID_START = re.compile(r"(sequenceDiagram|flowchart|stateDiagram)\b")
NEEDS_FILES = re.compile(r"(?m)^\s*(!include|!docs|!adrs)\b|^\s*workspace\s+extends\b")
USER = f"{os.getuid()}:{os.getgid()}"
THEME_NAME = re.compile(r"\b((?:amazon-web-services|microsoft-azure|google-cloud-platform|oracle-cloud-infrastructure)-[0-9][0-9.]*[0-9])")
QUOTED_TAG = re.compile(r'"((?:Amazon Web Services|Microsoft Azure|Google Cloud Platform|Oracle Cloud Infrastructure) - [^"]+)"')
TAG_LIST = re.compile(r"each prefixed with `([^`]+?) ?`:\s*\n\s*\n(.*?)\n\s*\n", re.S)
THEMES_DIR = "/usr/local/structurizr-themes"


def first_statement(body: str) -> str:
    for line in body.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith(("%%", "//", "#")):
            return stripped
    return ""


def examples(root: Path):
    """Yields (file, line of the opening fence, kind, body, reason it is skipped or None)."""
    for path in sorted(root.glob("*/skills/*/**/*.md")):
        text = path.read_text(encoding="utf-8")
        for match in FENCE.finditer(text):
            info, body = match.group(2).strip().lower(), match.group(3)
            start = first_statement(body)
            if re.match(r"workspace\b", start):
                kind = "structurizr"
            elif info.split()[:1] == ["mermaid"] or MERMAID_START.match(start):
                kind = "mermaid"
            else:
                continue
            reason = None
            if re.search(r"(?m)^\s*(\.\.\.|…)\s*$", body):
                reason = "a fragment (a line that is only ...)"
            elif kind == "structurizr" and NEEDS_FILES.search(body):
                reason = "names files the example does not carry"
            yield path.relative_to(root), text.count("\n", 0, match.start()) + 1, kind, body, reason


def taught_themes(root: Path) -> tuple[dict[str, str], dict[str, str]]:
    """Returns ({theme name: where}, {tag: where}) for the structurizr skill's Markdown files."""
    themes: dict[str, str] = {}
    tags: dict[str, str] = {}
    for path in sorted(root.glob("structurizr/skills/*/**/*.md")):
        text = path.read_text(encoding="utf-8")
        relative = path.relative_to(root)
        line_of = lambda position: text.count("\n", 0, position) + 1
        for match in THEME_NAME.finditer(text):
            themes.setdefault(match.group(1), f"{relative}:{line_of(match.start())}")
        for match in QUOTED_TAG.finditer(text):
            tags.setdefault(match.group(1), f"{relative}:{line_of(match.start())}")
        for match in TAG_LIST.finditer(text):
            prefix = match.group(1).strip()
            for name in re.findall(r"`([^`]+)`", match.group(2)):
                tags.setdefault(f"{prefix} {name}", f"{relative}:{line_of(match.start(2))}")
    return themes, tags


def bundled_tags(theme: str, container: str) -> set[str] | None:
    """The tags a bundled theme defines, or None when the image has no such theme."""
    work = Path(tempfile.mkdtemp(prefix="example-theme-"))
    try:
        copied = subprocess.run(["docker", "cp", f"{container}:{THEMES_DIR}/{theme}/theme.json", str(work / "theme.json")],
                                capture_output=True, text=True)
        if copied.returncode != 0:
            return None
        return {element["tag"] for element in json.loads((work / "theme.json").read_text(encoding="utf-8"))["elements"]}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def check_themes(themes: dict[str, str], tags: dict[str, str]) -> int:
    """Prints one line per theme and per tag; returns the number of errors."""
    # The image has no shell, so the theme files are copied out of a container that never starts.
    created = subprocess.run(["docker", "create", "structurizr/structurizr", "version"], capture_output=True, text=True)
    if created.returncode != 0:
        print("ERROR theme       cannot create a container of structurizr/structurizr: " + created.stderr.strip()[-200:])
        return 1
    container = created.stdout.strip()
    errors = 0
    try:
        defined = {theme: bundled_tags(theme, container) for theme in themes}
        for theme, where in themes.items():
            ok = defined[theme] is not None
            errors += not ok
            print(f"{'ok   ' if ok else 'ERROR'} theme       {where}  {theme}" + ("" if ok else "  is not bundled in the image"))
        for tag, where in tags.items():
            slug = tag.split(" - ")[0].lower().replace(" ", "-")
            # A reference may name an older theme to say it was replaced: the tags are checked against the newest.
            newest = max((t for t in themes if t.startswith(slug) and defined[t] is not None), default=None)
            ok = newest is not None and tag in defined[newest]
            errors += not ok
            print(f"{'ok   ' if ok else 'ERROR'} tag         {where}  {tag}"
                  + ("" if ok else f"  is not defined by {newest}" if newest else "  has no bundled theme named in the references"))
    finally:
        subprocess.run(["docker", "rm", container], capture_output=True)
    return errors


def run(kind: str, body: str) -> tuple[bool, str]:
    work = Path(tempfile.mkdtemp(prefix=f"example-{kind}-"))
    work.chmod(0o777)  # the container runs as this user, and the mount must be writable for it
    try:
        if kind == "structurizr":
            (work / "workspace.dsl").write_text(body, encoding="utf-8")
            command = ["docker", "run", "--rm", "-u", USER, "-v", f"{work}:/usr/local/structurizr",
                       "-e", "STRUCTURIZR_THEMES=/usr/local/structurizr-themes",
                       "structurizr/structurizr", "validate", "-workspace", "workspace.dsl"]
        else:
            (work / "d.mmd").write_text(body, encoding="utf-8")
            command = ["docker", "run", "--rm", "-u", USER, "-v", f"{work}:/data", "minlag/mermaid-cli",
                       "-i", "d.mmd", "-o", "d.svg"]
        done = subprocess.run(command, capture_output=True, text=True, timeout=600)
        ok = done.returncode == 0 and (kind == "structurizr" or (work / "d.svg").is_file())
        return ok, (done.stdout + done.stderr).strip()
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list", action="store_true", help="Name the examples and stop")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="Repository root (default: this script's)")
    args = parser.parse_args()

    found = list(examples(args.root.resolve()))
    checked = failed = skipped = 0
    for path, line, kind, body, reason in found:
        where = f"{path}:{line}"
        if reason:
            skipped += 1
            print(f"skip  {kind:11} {where}  {reason}")
            continue
        if args.list:
            print(f"found {kind:11} {where}")
            continue
        checked += 1
        ok, output = run(kind, body)
        print(f"{'ok   ' if ok else 'ERROR'} {kind:11} {where}")
        if not ok:
            failed += 1
            print("      " + "\n      ".join(output.splitlines()[-8:]))
    themes, tags = taught_themes(args.root.resolve())
    if args.list:
        for name, where in {**themes, **tags}.items():
            print(f"found {'theme' if name in themes else 'tag':11} {where}  {name}")
    else:
        failed += check_themes(themes, tags)
    counts = {k: sum(1 for *_, kind, _, reason in found if kind == k and not reason) for k in ("structurizr", "mermaid")}
    print(f"{'FAILED' if failed else 'ok'}: {failed} error(s); {'listed' if args.list else 'checked'} "
          f"{counts['structurizr']} workspace(s), {counts['mermaid']} diagram(s), {len(themes)} theme name(s) and "
          f"{len(tags)} theme tag(s), skipped {skipped}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
