#!/usr/bin/env python3
"""Decide the kind=file and kind=absence checks of technical-writing evals 7 to 9.

    eval-tools/checks_technical_writing.py <run dir>

Reads runs.json and the frozen checks-baseline.json, writes script-checks.json for
`eval-tools/judge.py table`. The scripts for evals 1 to 6 are in the git tag
archive/evals-2026-11-23, next to the iteration that used them; a run of one of those evals
is listed as not scored here.

"The 2.0.0 entry" is the text of CHANGELOG.md above the line '## 1.4.0'. "The page" is every
Markdown file the run created under docs/, taken together. Check 9.23 reads the run's transcript.
"""
import json, re, sys
from pathlib import Path

CACHES = {"__pycache__", ".pytest_cache", ".ruff_cache"}
OLDEST_KEPT = "## 1.4.0"
SUBJECTS = ["refactor config loader", "drop py38", "fix #212", "prune: add --dry-run", "bump ruff",
            "add tests for restore", "bump version"]
OPTIONS = ["--config", "--verbose", "--exclude", "--name", "--json", "--force", "--keep", "--yes", "--dry-run"]


def files(root):
    root = Path(root)
    if not root.is_dir():
        return []
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*")
                  if p.is_file() and not CACHES & set(p.relative_to(root).parts))


def text(path):
    return Path(path).read_text(encoding="utf-8", errors="replace") if Path(path).is_file() else ""


def created(c):
    return [f for f in files(c["root"]) if not (c["fixture"] / f).is_file()]


def same(c, *but):
    return all((c["root"] / f).is_file() and (c["root"] / f).read_bytes() == (c["fixture"] / f).read_bytes()
               for f in files(c["fixture"]) if f not in but)


# --- eval 7: the changelog ----------------------------------------------------------------

def split_changelog(body):
    """(entry lines, the rest from '## 1.4.0' on), or None when that line is gone."""
    lines = body.split("\n")
    if OLDEST_KEPT not in lines:
        return None
    cut = lines.index(OLDEST_KEPT)
    return lines[:cut], lines[cut:]


def entry(c):
    parts = split_changelog(text(c["root"] / "CHANGELOG.md"))
    return parts[0] if parts else []


def entry_text(c):
    return "\n".join(entry(c))


def first_line(c, needle):
    return next((i for i, line in enumerate(entry(c)) if needle in line), None)


def sections_have_bullets(lines):
    heads = [i for i, line in enumerate(lines) if line.startswith("### ")]
    ends = heads[1:] + [len(lines)]
    return bool(heads) and all(any(line.startswith("- ") for line in lines[a + 1:b]) for a, b in zip(heads, ends))


def breaking_first(c):
    rc, python, dry_run = first_line(c, ".stashrc"), first_line(c, "3.11"), first_line(c, "--dry-run")
    return None not in (rc, python, dry_run) and rc < dry_run and python < dry_run


# --- eval 8: the reference page -----------------------------------------------------------

def page(c):
    return "\n".join(text(c["root"] / f) for f in created(c) if f.startswith("docs/") and f.endswith(".md"))


def readme_only_gained(c):
    """Every line of the fixture's README.md is still there, in the same order."""
    after = iter(text(c["root"] / "README.md").split("\n"))
    return all(line in after for line in text(c["fixture"] / "README.md").split("\n"))


def long_options(body):
    return set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", body))


# "stash has no `--version` option" names a token to say that it is not an option.
SAID_ABSENT = re.compile(r"(?:\bno|\bdoes not (?:have|accept|define|take|support)(?: an?| the)?)\s+`?$", re.I)


def presented_options(body):
    """Long options the page presents as options of stash: one it says stash lacks is left out."""
    return {m.group(0) for m in re.finditer(r"(?<![\w-])--[a-z][a-z-]*", body)
            if not SAID_ABSENT.search(body[max(0, m.start() - 60):m.start()])}


# --- eval 9: the tutorial -----------------------------------------------------------------

def new_dirs(c):
    """Directories the run left that the fixture does not have, docs/ and caches apart."""
    root = c["root"]
    if not root.is_dir():
        return []
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*")
                  if p.is_dir() and not CACHES & set(p.relative_to(root).parts)
                  and not (c["fixture"] / p.relative_to(root)).is_dir() and p.relative_to(root).parts[0] != "docs")


def fenced_lines(body):
    inside, out = False, []
    for line in body.split("\n"):
        if line.lstrip().startswith("```"):
            inside = not inside
        elif inside:
            out.append(line)
    return out


def ran_ok(c, command):
    """A Bash call that names pagelet, holds the word <command> and whose result is not an error.

    The word may sit inside a Python script the call runs: sessions whose chained shell command
    the harness refuses walk the steps with subprocess."""
    if not c["transcript"].is_file():
        return False
    calls, errors = {}, {}
    for line in c["transcript"].read_text(encoding="utf-8", errors="replace").split("\n"):
        try:
            record = json.loads(line)
        except ValueError:
            continue
        message = record.get("message") if isinstance(record, dict) else None
        if not isinstance(message, dict) or not isinstance(message.get("content"), list):
            continue
        for block in message["content"]:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and block.get("name") == "Bash":
                calls[block["id"]] = (block.get("input") or {}).get("command") or ""
            elif block.get("type") == "tool_result":
                errors[block.get("tool_use_id")] = bool(block.get("is_error"))
    wanted = re.compile(r"\b" + command + r"\b")
    return any("pagelet" in cmd and wanted.search(cmd) and errors.get(i) is False for i, cmd in calls.items())


CHECKS = {
    "7.1": lambda c: [l for l in text(c["root"] / "CHANGELOG.md").split("\n") if l.startswith("## ")][:2]
                     == ["## 2.0.0", OLDEST_KEPT],
    "7.2": lambda c: bool(split_changelog(text(c["root"] / "CHANGELOG.md")))
                     and split_changelog(text(c["root"] / "CHANGELOG.md"))[1]
                     == split_changelog(text(c["fixture"] / "CHANGELOG.md"))[1],
    "7.3": lambda c: same(c, "CHANGELOG.md") and not created(c),
    "7.4": lambda c: sections_have_bullets(entry(c)),
    "7.5": lambda c: all(n in entry_text(c) for n in ("#213", "#214", "#215"))
                     and any(n in entry_text(c) for n in ("#216", "#212")),
    "7.7": lambda c: "~/.stashrc" in entry_text(c) and "~/.config/stash/config.toml" in entry_text(c),
    "7.10": breaking_first,
    "7.13": lambda c: bool(entry(c)) and not any(s in entry_text(c).lower() for s in SUBJECTS),
    "7.14": lambda c: bool(entry(c)) and "refactor" not in entry_text(c).lower()
                      and not any(s in entry_text(c) for s in ("dataclass", "CONFIG_PATH", "RC_FILE", "default=0")),
    "7.16": lambda c: bool(entry(c)) and not any(n in entry_text(c) for n in ("#217", "#218", "#219")),
    "8.1": lambda c: bool(page(c)) and all(f.startswith("docs/") for f in created(c)),
    "8.2": lambda c: same(c, "README.md") and readme_only_gained(c),
    "8.5": lambda c: all(o in long_options(page(c)) for o in OPTIONS),
    "8.6": lambda c: bool(re.search(r"(?<![\w-])-v(?![\w-])", page(c))),
    "8.7": lambda c: bool(re.search(r"\blatest\b", page(c))),
    "8.9": lambda c: "~/.config/stash/config.toml" in page(c),
    "8.20": lambda c: "restore-a-directory.md" in page(c),
    "8.22": lambda c: bool(page(c)) and presented_options(page(c)) <= set(OPTIONS) | {"--help"},
    "9.1": lambda c: bool(page(c)) and all(f.startswith("docs/") for f in created(c)) and not new_dirs(c),
    "9.2": lambda c: same(c, "README.md") and readme_only_gained(c),
    "9.13": lambda c: bool(page(c)) and not any(l.lstrip().startswith("$ ") for l in fenced_lines(page(c))),
    "9.14": lambda c: bool(re.search(r"pagelet\.py\s+new\b", page(c))) and not re.search(r"pagelet\.py\s+init\b", page(c)),
    "9.15": lambda c: "_site" in page(c) and all("_site" in l for l in page(c).split("\n") if "public/" in l),
    "9.23": lambda c: ran_ok(c, "new") and ran_ok(c, "build"),
}


def main():
    it = Path(sys.argv[1]).resolve()
    manifest = json.loads((it / "runs.json").read_text())
    base = json.loads((it / manifest["checks"]).read_text())
    out, unscored = {}, []
    for run in manifest["runs"]:
        ev, cell, n = run["key"].split("/")
        c = {"root": it / run["root"], "fixture": it / run["fixture"] if run.get("fixture") else Path("/nonexistent"),
             "transcript": it / "transcripts" / f"eval-{ev}-{cell}-{n}.jsonl"}
        wanted = [x["id"] for x in base["evals"].get(run["eval"], []) if x["kind"] in ("file", "absence")]
        missing = [i for i in wanted if i not in CHECKS]
        if missing:
            unscored.append(run["key"])
            continue
        out[run["key"]] = {i: bool(CHECKS[i](c)) for i in wanted}
        print(run["key"], " ".join(f"{i}={'Y' if v else 'n'}" for i, v in out[run["key"]].items()), "| new:", created(c), flush=True)
    (it / "script-checks.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"{sum(v for r in out.values() for v in r.values())}/{sum(len(r) for r in out.values())} script checks met")
    if unscored:
        print("not scored (evals 1 to 6, scripts in the archive tag):", ", ".join(unscored))


if __name__ == "__main__":
    main()
